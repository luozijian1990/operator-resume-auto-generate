# 网络模型、CNI 模型与 Flannel/Calico 基础在生产环境中如何落地和排查？

# 题目：网络模型、CNI 模型与 Flannel/Calico 基础在生产环境中如何落地和排查？

## 面试官考察点

- 能否在生产中排查 CNI 相关故障：Pod 无法获取 IP、跨节点 Pod 不通、Pod 到 Service 不通但 Pod 间直连通。
- 是否理解 CNI 插件"不负责 Service 转发"这一职责边界——很多运维把 CNI 当万能网络层。
- 能否给出 CNI 选型的生产决策框架：网络规模、安全需求、性能要求、运维能力。

## 回答思路

1. 分三类故障讨论：IP 分配问题（CNI 配置/IP 池耗尽）、路由问题（跨节点不通）、职责混淆（把 Service 问题当 CNI 问题）。
2. 每类给出排查命令和根因分析。
3. 最后给生产 CNI 选型 Checklist。

## 标准答案

CNI 故障在生产中分三类，每类有明确的排查路径。

故障一：Pod 一直 ContainerCreating，`kubectl describe pod` 显示 "network: failed to allocate" 或 "CNI plugin not initialized"。根因：CNI 插件没安装或没运行。所有节点上 `ls /etc/cni/net.d/` 应该有 CNI 配置文件。Calico 的话 `kubectl get pods -n kube-system -l k8s-app=calico-node` 应全部 Running。Flannel 同理。CNI 插件在每个节点上以 DaemonSet 形式运行。

如果 Pod 能 Running 但没分配到 IP（`kubectl get pod -o wide` 显示 IP 为 None）：CNI 插件调用了但 IPAM（IP Address Management）失败——IP 池耗尽了。查 Calico IPPool 的 `available` 和 `assigned`：`calicoctl get ippool -o wide`。扩容 IP 池 CIDR 或回收不再使用的 IP Block。

故障二：Pod 跨节点 ping 不通（同节点能通）。排查步骤：
1. 源节点：`ip route` 查看有没有到目标 Pod CIDR 的路由。Calico BGP 模式应该看到 proto bird 的路由，Flannel VXLAN 应该看到 dev flannel.1 的路由。
2. 目标节点：同上确认有到源 Pod CIDR 的返回路由。
3. 中间网络：如果有路由器或防火墙，确认放行了 VXLAN 端口（UDP 8472 for Flannel, UDP 4789 for Calico VXLAN）或 IPIP 协议（IP proto 4）。
4. CNI 接口：`ip link show | grep -E 'cali|flannel'` 确认 CNI 接口 up。`ethtool -S <interface>` 看丢包。

故障三（职责混淆）：Pod 到 Service 不通，运维把 CNI 重启了一遍。但 CNI 不管 Service 转发——那是 kube-proxy 的活。判断方法：Pod 到目标 Pod IP 直连通 → CNI 没问题；Pod 到 Service ClusterIP 不通 → kube-proxy 问题或 Service/EndpointSlice 问题。用 `kubectl run tmp --rm -it --image=busybox -- ping <pod-ip>` 和 `ping <cluster-ip>` 区分。

生产选型 Checklist：
- 网络规模 < 50 节点，不需要 NetworkPolicy → Flannel VXLAN 最简单。
- 需要 NetworkPolicy → Calico 或 Cilium。
- > 200 节点，性能敏感 → Calico BGP 或 Cilium eBPF。
- 多集群/混合云 → Calico BGP + Route Reflector 或 Cilium Cluster Mesh。
- 团队运维能力强 → Cilium（功能最强但复杂），能力中等 → Calico，初级 → Flannel。

## 简短回答

CNI 故障三类：Pod 无 IP（CNI 未装或 IP 池耗尽）、跨节点不通（路由/VXLAN/防火墙）、Service 不通但 Pod 直连通（那不是 CNI 问题，是 kube-proxy）。排查：ip route、CNI Pod 状态、IPPool 容量。CNI 选型：小规模 Flannel、需 NetworkPolicy 选 Calico、大规模+高性能选 Cilium。

## 实战场景

Pod 跨节点间歇性不通——大部分时间正常，偶尔超时。排查发现 Calico IPIP tunnel 开启但部分节点间的 IPIP 包被云厂商 SDN 防火墙丢包（因为 IP proto 4 被识别为异常流量）。关闭 IPIP 改为 VXLAN（UDP 封装，防火墙友好）后问题消失。教训：选 CNI 封装方式时要考虑底层网络的防火墙策略。

## 常见追问

### 追问 1：怎么看一个集群的 CNI 插件是什么？

`kubectl get pods -A | grep -E 'calico|flannel|cilium|weave'` 快速判断。`ls /etc/cni/net.d/` 看 CNI 配置文件（节点上）。`kubectl get crd | grep -E 'calico|cilium'` 看是否有对应 CRD。

### 追问 2：CNI 插件挂了对已有 Pod 有什么影响？

已有 Pod 的 veth pair 和 IP 分配已经完成，不会立刻断开。但如果 kubelet 重启或 Pod 需要重建——新的 ADD 调用会失败。Calico 的 felix 进程挂了后 iptables 规则不更新——NetworkPolicy 和 Service 转发受影响。所以 CNI 插件必须用 DaemonSet + 高优先级 + 资源预留保证不 evict。

### 追问 3：能同时装两个 CNI 吗？

不可以。每个节点只能有一个 CNI 配置文件被加载（取 `/etc/cni/net.d/` 下字母序第一个）。两个 CNI 插件会冲突（双重 IP 分配、路由冲突）。但可以有些节点装 CNI A、另一些用 CNI B（通过 nodeSelector），用来做 CNI 迁移的灰度。

## 易错点

- Service 不通就去重启 CNI——CNI 不管 Service，先区分是 Pod 直连通（CNI）还是 Service 转发不通（kube-proxy）。
- Calico IP 池 /24 子网只用了一个 Node（默认 blockSize 是 /26），其他 Node 没子网可分配。
- VXLAN MTU 没调导致大包丢包——节点 MTU 1500 时 VXLAN pod MTU 应该是 1450。

## 相关命令 / 配置 / 示例

```bash
# CNI 故障排查
kubectl describe pod <pod> | grep -A5 'Events\|Failed'
kubectl get pods -n kube-system | grep -E 'calico|flannel|cilium'
calicoctl get ippool -o wide
calicoctl ipam show

# 跨节点网络验证
kubectl get pods -o wide | grep <pod-name>
kubectl exec <src-pod> -- ping -c 3 <target-pod-ip>
kubectl exec <src-pod> -- traceroute <target-pod-ip>
```
