# Kubernetes 核心组件如何支撑高可用集群设计？

# 题目：Kubernetes 核心组件如何支撑高可用集群设计？

## 面试官考察点

- 能否把每个核心组件的故障影响和高可用手段对应起来。
- 是否理解 etcd 的 Raft/quorum 是 HA 的硬约束。
- 能否区分"组件多副本"和"真正高可用"的差别。

## 回答思路

1. 逐组件分析：单点故障会怎样、怎么做高可用。
2. 重点讲 etcd 的 quorum 约束和 API Server 的负载均衡。
3. 区分 scheduler/controller-manager 的"主备选主"模式。

## 标准答案

高可用要逐组件看其故障影响和应对。etcd 是地基，用 Raft 协议，写入需要多数派（quorum）确认，所以节点数要奇数：3 节点容忍挂 1 个、5 节点容忍挂 2 个。偶数节点不划算（4 节点和 3 节点一样只容忍挂 1 个，还多了一台的协调成本）。etcd 失去 quorum，集群就无法写入，控制面瘫痪——这是 HA 的硬约束。

API Server 是无状态的（状态都在 etcd），所以可以水平多副本，前面挂一个负载均衡（云 LB、HAProxy+Keepalived、或 kube-vip），客户端访问 VIP，任一副本挂了流量切到其他副本。这是 API Server HA 的标准做法。

scheduler 和 controller-manager 不能"全都同时干活"，否则会重复调度/重复操作。它们采用 leader election（基于 Lease 的选主），同一时刻只有一个 leader 真正工作，其他副本待命，leader 挂了重新选举。所以它们的"高可用"是主备而非负载分担。

kubelet、kube-proxy、CNI 是节点级组件，靠节点本身的冗余（多节点 + 工作负载多副本 + 反亲和性分散）来保证业务高可用。

完整的 HA 集群设计 = 至少 3 个控制面节点（各跑 API Server/scheduler/controller-manager）+ 3 节点 etcd（可与控制面共置或独立）+ API Server 前置负载均衡 + 工作负载多副本跨节点/跨可用区分布。光"每个组件起两个副本"不等于高可用——如果 etcd 只有 2 个节点，挂 1 个就失去 quorum，反而更脆弱。

## 简短回答

etcd 用 Raft，需奇数节点保 quorum（3 容 1、5 容 2），是 HA 硬约束。API Server 无状态，多副本 + 前置负载均衡。scheduler 和 controller-manager 用 leader election 主备选主，同时只有一个干活。节点组件靠多节点 + 工作负载多副本反亲和分散。HA 集群 = 3 控制面 + 3 etcd + API Server LB + 工作负载跨节点分布，而非简单"每个起两份"。

## 实战场景

某团队搭了"高可用"集群：2 个控制面 + 2 个 etcd。结果一台控制面维护重启，etcd 立刻失去 quorum，整个集群无法写入、kubectl 全部超时。问题就在 etcd 用了偶数 2 节点。改成 3 节点 etcd 后，单节点维护不再影响 quorum。

## 常见追问

### 追问 1：为什么 etcd 一定要奇数节点？

Raft 多数派写入。N 节点能容忍 (N-1)/2 个故障。3→容 1，5→容 2。4 节点的容错和 3 节点一样（都是容 1），却要多维护一台、多一份网络协调开销，性价比低。所以选奇数。

### 追问 2：scheduler 为什么不能多副本同时工作？

如果两个 scheduler 同时调度，可能对同一个 Pod 做出冲突决策，或把资源重复分配。leader election 保证同一时刻只有一个在调度，其余热备，既避免冲突又能快速接管。

### 追问 3：控制面挂了，已经在跑的业务会立刻挂吗？

通常不会立刻挂。已运行的 Pod 由节点 kubelet 维持，控制面短暂不可用期间它们继续服务。但新调度、扩缩容、故障自愈、配置变更都会停摆，且持续不可用最终会影响业务（比如节点挂了无法重建 Pod）。

## 易错点

- etcd 用偶数节点，自以为更冗余实则更脆弱。
- 以为 scheduler/controller-manager 是负载分担式多活。
- 把"组件多副本"等同于"高可用"，忽略 quorum 和 LB。

## 相关命令 / 配置 / 示例

```bash
# 看 etcd 成员和健康（在控制面节点）
ETCDCTL_API=3 etcdctl --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key member list -w table
# 看 controller-manager / scheduler 当前 leader
kubectl get lease -n kube-system kube-controller-manager kube-scheduler
```
