# iptables、IPVS 模式与后端分发策略的核心原理和生产边界是什么？

# 题目：iptables、IPVS 模式与后端分发策略的核心原理和生产边界是什么？

## 面试官考察点

- 能否清晰对比 iptables 和 IPVS 两种模式在规则结构、更新机制、负载均衡算法上的本质差异。
- 是否理解 iptables 模式下规则链的组织方式：KUBE-SERVICES → KUBE-SVC-xxxx → KUBE-SEP-xxxx，每条链的职责。
- 能否说明 IPVS 的调度算法（rr、lc、wlc、sh、dh）的适用场景。

## 回答思路

1. 先画 iptables 模式的规则链结构：从进包到最终 DNAT，经过了哪些链。
2. 再讲 IPVS 模式为什么在大规模下更优：哈希查找 vs 顺序匹配，O(1) vs O(n)。
3. 最后对比负载均衡策略：iptables 只能随机，IPVS 可以有多种选择。

## 标准答案

iptables 模式下，kube-proxy 为每个 Service 创建以下规则链：

1. KUBE-SERVICES：入口链，匹配 ClusterIP:Port 的包跳转到对应 KUBE-SVC 链。
2. KUBE-SVC-xxxx：Service 专用链，为每个后端创建一条规则，用 `statistic --mode random --probability 1/n` 做等概率随机分发，跳到 KUBE-SEP 链。
3. KUBE-SEP-xxxx：Endpoint 专用链，做 DNAT 将目标 IP 改为 Pod IP:targetPort。
4. KUBE-NODEPORTS：处理 NodePort 的外部流量。

这些规则是线性的——包在 KUBE-SVC 链中逐条匹配，时间复杂度 O(n)，n 是后端数量。当 Service 有数百个后端时，每个新连接的包都要遍历几百条 iptables 规则。大规模集群中 iptables 规则总数可能达到数万条，iptables-restore 全量更新一次需要数秒甚至数十秒。

IPVS 模式完全不同。kube-proxy 通过 Netlink 直接操作 IPVS 内核模块，创建一个虚拟服务器（VIP:Port），后端是真实服务器列表（Pod IP:Port）。IPVS 内核用哈希表查找虚拟服务器——O(1)——然后按配置的调度算法选择一个后端。后端增删时只需增量更新哈希表条目，不需要全量重建。这就是为什么上千个 Service、上万个后端的集群必须用 IPVS。

调度算法选择：rr（轮询）适合无状态短连接；lc/wlc（最少连接/加权最少连接）适合长连接多的场景（gRPC、WebSocket）；sh（源哈希）类似 sessionAffinity，但基于连接而非 iptables recent 模块；dh（目标哈希）用于缓存服务器。

边界：IPVS 需要内核模块支持（ip_vs, ip_vs_rr, ip_vs_wrr 等），一些精简的容器操作系统可能默认不加载。IPVS 的 strictARP 模式也需要配置，否则 Service 的 externalIP 可能 ARP 响应异常。

## 简短回答

iptables 模式用线性规则链做随机转发，规则数 O(Services × Endpoints)，大规模下 iptables-restore 慢。IPVS 用内核哈希表做 O(1) 查找，支持 rr/lc/wlc/sh/dh 等调度算法，后端增删只做增量更新。超过 1000 Service 或 10000 后端强烈建议 IPVS。IPVS 需要内核模块支持。

## 实战场景

集群从 500 Service 增长到 1500 后，每次 Deployment 滚动更新都触发 30 秒左右的 Service 不可用。排查发现：每个 EndpointSlice 变化 → kube-proxy 全量重建该节点的 iptables 规则 → iptables-restore 耗时 15-25 秒 → 期间新连接无规则匹配被 drop。切换到 IPVS 模式后增量更新耗时 < 100ms，滚动更新完全平滑。如果暂时不能切 IPVS，可以通过调大 kube-proxy 的 `minSyncPeriod` 降低规则重建频率（但会增加变更延迟）。

## 常见追问

### 追问 1：iptables 模式下的"随机"是真正的均匀随机吗？

它是通过 `--probability` 参数实现的统计随机：第 1 个后端概率 1/1（全中），第 2 个后端概率 1/2（和第一个交叉），第 3 个 1/3……最终每个后端被选中的概率是 1/n。短时间窗口内可能不均匀，统计意义上均匀。后端数量少时（2-3 个）不均更明显。

### 追问 2：IPVS 的 wlc（加权最少连接）权重从哪来？

Weight 默认来自每个后端 Pod。如果 Pod 的 CPU request 不同，理论上可以分配不同权重，但 Kubernetes kube-proxy 当前（1.30 之前）不根据 Pod 资源分配 IPVS 权重，所有后端权重相等。权重差异化需要通过 Service Mesh 或自定义 controller 实现。

### 追问 3：能同时运行 iptables 和 IPVS 吗？

技术上可以在同一节点上并存，但极其不推荐。kube-proxy 根据 `mode` 配置选择一种。切换时用 `--cleanup` 清理旧模式的规则，避免残留。

## 易错点

- 以为切到 IPVS 模式后 sessionAffinity 还生效——IPVS 的持久连接（persistence）需要额外配置，默认行为与 iptables 不完全一致。
- iptables 模式下删除 Service 后规则可能残留（如果不是 kube-proxy 正常清理的话），导致 ClusterIP 还被 DNAT 到已删除的 Pod。
- IPVS 模式下忘记加载 `ip_vs_wrr` 等调度算法模块，kube-proxy 报错但降级回 iptables（某些版本），行为不符合预期。

## 相关命令 / 配置 / 示例

```bash
# iptables 规则分析
iptables-save -t nat | grep -c KUBE-SEP-     # 统计后端规则数
iptables-save -t nat | grep 'KUBE-SVC-' | head -5
iptables-save -t nat | grep -A5 'KUBE-SVC-<hash>'  # 看某个 Service 的后端规则

# IPVS 规则分析
ipvsadm -Ln
ipvsadm -Ln --stats --rate
lsmod | grep ip_vs
```

```bash
# 切换到 IPVS 模式的命令
kubectl edit cm kube-proxy -n kube-system
# 修改 mode: "ipvs"
kubectl delete pod -n kube-system -l k8s-app=kube-proxy
# 节点上确认
ipvsadm -Ln | head -10
```
