# kube-proxy 作用、Service 转发与负载均衡基础应该怎么向面试官讲清楚？

# 题目：kube-proxy 作用、Service 转发与负载均衡基础应该怎么向面试官讲清楚？

## 面试官考察点

- 能否用一句话把 kube-proxy 的定位讲清楚：它不是"代理"，是每节点上维护转发规则的守护进程。
- 是否理解 kube-proxy 的三种模式（userspace、iptables、IPVS）及其演进原因而非背诵列表。
- 能否区分 kube-proxy 的职责边界：它只处理 Service ClusterIP 和 NodePort 的转发，不管 Pod 间直连、不管 DNS、不管 CNI 路由。

## 回答思路

1. 先定位问题：kube-proxy 解决的是"Service ClusterIP 不是真实设备，怎么把包送到 Pod"这个问题。
2. 展开三种模式：userspace（历史）→ iptables（主流）→ IPVS（大规模），解释每次演进解决什么瓶颈。
3. 最后强调 kube-proxy 的"不负责"清单，避免面试中被追问到盲区。

## 标准答案

kube-proxy 是运行在 Kubernetes 每个节点上的网络组件。它的唯一职责是：监听 API Server 中 Service 和 EndpointSlice 的变化，在节点上创建和维护网络转发规则，使得发往 Service ClusterIP:Port 的流量能被正确 DNAT 到某个就绪的后端 Pod。

名字有"proxy"，但它不是一个集中式的代理服务器——kube-proxy 不做流量中转，不解析 HTTP，不解密 TLS。它只在内核 netfilter 框架中写入规则（iptables 模式）或通过 Netlink 配置 IPVS（IPVS 模式），实际的包转发由内核完成。

演进历史：
- userspace 模式（已弃用）：kube-proxy 在用户态监听端口，每个连接在用户态和内核态之间切换，性能差。
- iptables 模式（长期默认）：kube-proxy 直接写 iptables 规则，纯内核态转发，性能好。但规则数量 O(Service × Endpoints)，大规模集群（几千 Service、几万 Pod）时规则同步慢，且规则是随机匹配——没有真正的负载均衡算法。
- IPVS 模式（1.11 GA）：kube-proxy 使用 Linux IPVS（内核 L4 负载均衡），支持多种调度算法（rr、lc、wlc、sh 等），规则复杂度 O(Service)，后端变化时更新 O(1)。大规模集群推荐 IPVS。

kube-proxy 的职责边界需要明确：它不管 Pod 间直接通信（那是 CNI 的事）；它不管 DNS 解析（那是 CoreDNS 的事）；它不做七层路由（那是 Ingress Controller 的事）；它不处理 NetworkPolicy（那是 CNI 的事，虽然 kube-proxy 也有 iptables 规则但这些不冲突）。

## 简短回答

kube-proxy 是每节点守护进程，watch Service/EndpointSlice 变化后在节点上写 iptables 或 IPVS 规则，让访问 ClusterIP 的流量 DNAT 到后端 Pod。三种模式：userspace（已弃用）→ iptables（随机均衡，大规模规则多）→ IPVS（多种算法，大规模性能好）。它不管 Pod 直连、DNS、七层路由和 NetworkPolicy。

## 实战场景

集群升级后运维发现 `kubectl exec` 进 Pod 卡住，但 Pod 本身 Running。排查发现 kube-proxy 日志刷 "Failed to sync iptables rules"——因为 Service 数量从 500 增长到 2000，iptables 规则同步超时（默认 syncing period 30s 内写不完上万条规则）。切换所有节点 kube-proxy 到 IPVS 模式（`--proxy-mode=ipvs`），规则同步时间从 20s 降到 1s 以内，问题解决。

## 常见追问

### 追问 1：kube-proxy 和 CNI 插件的关系是什么？

独立但协作。CNI 负责给 Pod 分配 IP、创建 veth pair、配置路由，保证 Pod 之间可以直接通信。kube-proxy 负责 Service 到 Pod 的虚拟 IP 转发。一个请求从 Pod A 到 Service 的路径：Pod A → CNI 路由到节点网络栈 → iptables/IPVS 规则匹配 ClusterIP → DNAT 到 Pod B IP → CNI 路由到 Pod B。

### 追问 2：kube-proxy 挂了对已建立的连接有影响吗？

iptables 模式下，已建立的连接由 conntrack 跟踪，kube-proxy 挂了不影响已有连接。但新连接会找不到 DNAT 规则（iptables 规则还在内核里，但规则不会更新——新的 Pod 不会被加入，已删除 Pod 的规则残留会导致连接 Reset）。IPVS 模式类似，已有连接靠 IPVS 连接表维持。

### 追问 3：可以不用 kube-proxy 吗？

可以。Cilium 用 eBPF 完全替代了 kube-proxy 的 Service 转发功能，性能和可观测性更好。还有一些 Service Mesh（如 Istio + ambient mesh）也在绕过 kube-proxy。但大多数集群仍然依赖 kube-proxy。

## 易错点

- 把 kube-proxy 当代理用——试图通过 kube-proxy 日志排查 HTTP 错误，但 kube-proxy 根本不解 HTTP。
- iptables 模式下误以为 kube-proxy 做了"轮询"——iptables 规则是概率性的随机分配，不是轮询。
- kube-proxy 切换模式后忘记重启节点上的相关 Pod 或清理旧 iptables 规则，导致新旧规则并存。

## 相关命令 / 配置 / 示例

```bash
# 查看 kube-proxy 模式和配置
kubectl logs -n kube-system <kube-proxy-pod> | grep -E "Using|mode"
kubectl get cm kube-proxy -n kube-system -o yaml | grep mode

# 查看 iptables 规则中 Service 相关链
iptables-save -t nat | grep -E 'KUBE-SVC|KUBE-SEP|KUBE-NODEPORTS' | head -20

# IPVS 模式查看规则
ipvsadm -Ln --stats
```

```yaml
# kube-proxy ConfigMap 切换到 IPVS
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-proxy
  namespace: kube-system
data:
  config.conf: |
    apiVersion: kubeproxy.config.k8s.io/v1alpha1
    kind: KubeProxyConfiguration
    mode: ipvs
    ipvs:
      scheduler: wrr
      strictARP: true
```
