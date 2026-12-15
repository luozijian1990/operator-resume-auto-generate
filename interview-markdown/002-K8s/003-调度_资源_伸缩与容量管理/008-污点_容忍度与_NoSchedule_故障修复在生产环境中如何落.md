# 污点、容忍度与 NoSchedule 故障修复在生产环境中如何落地和排查？

# 题目：污点、容忍度与 NoSchedule 故障修复在生产环境中如何落地和排查？

## 面试官考察点

- 能否建立"节点分组隔离"的完整解决方案：标签（吸引）+ 污点（排斥）+ 容忍（允许），三者配合使用。
- 是否理解 drain 操作背后是 taint + eviction 的组合，以及 drain 被 PDB 阻塞时的排查思路。
- 能否讲清楚 Node Problem Detector 如何配合污点实现节点自愈。

## 回答思路

1. 先讲生产里污点的标准用途：专用节点隔离（GPU、高内存、控制面）和故障节点自动隔离。
2. 再讲 drain 操作和 PDB 的交互——这是运维最常碰到的污点相关排障场景。
3. 最后讲 Node Problem Detector——它是如何检测节点异常并自动打污点的。

## 标准答案

生产里污点的标准分层用法有三种。第一层，控制面节点隔离：kubeadm 自动给 control-plane 节点打 `node-role.kubernetes.io/control-plane:NoSchedule`，普通工作负载不会调度到控制面。第二层，专用硬件节点：GPU 节点打 `nvidia.com/gpu:NoSchedule`，只有带 GPU toleration 的 Pod 才能上来。第三层，故障节点自动隔离：Node Problem Detector（NPD）检测到节点故障（如内核死锁、文件系统只读、Conntrack 满）后，通过 condition → taint 的映射自动给节点打污点，配合 tolerationSeconds 让 Pod 逐步迁移。NPD 常用 condition-to-taint 的映射如：KernelDeadlock → `kernel-deadlock:NoSchedule`、ReadonlyFilesystem → `readonly-filesystem:NoSchedule`。

drain 的本质是三步组合：`kubectl cordon`（打 `node.kubernetes.io/unschedulable:NoSchedule` 阻止新调度）+ `kubectl drain`（逐个 evict 已有 Pod）。drain 被阻塞的常见原因是 PodDisruptionBudget——如果一个 Deployment 配了 `maxUnavailable: 0` 或 StatefulSet 配了 `maxUnavailable: 1`，但当前只有一个副本，drain 就无法驱逐该 Pod。排查步骤：`kubectl drain <node> --dry-run` 预检哪些 Pod 会被驱逐 → 看哪些 Pod 被 PDB 保护 → 临时调高 PDB 的 maxUnavailable 或手动 `kubectl delete pod` 强制驱逐。

排查污点导致 Pending 的流程：`kubectl describe pod` → 看 Events 里 `node(s) had taint` → `kubectl describe node <node>` 看 Taints 段 → 对比 Pod spec 的 tolerations。如果 Pod 确实需要跑到该节点，加对应的 toleration。同时确认节点上是否有不应该存在的多余污点——有时前一个人打的 taint 忘了删。

## 简短回答

污点用于节点隔离：控制面隔离、专用硬件隔离、故障自动隔离（NPD）。drain = cordon（加 unschedulable taint）+ evict。drain 被卡通常是 PDB 保护了单副本——临时放宽 PDB 或手动删 Pod。排查 Pending 流程：describe Pod 看 taint 报错 → describe node 看 Taints → 对比 Pod tolerations。

## 实战场景

凌晨节点 `/var/log` 分区打满触发了 NPD 的 ReadonlyFilesystem 检测，节点被打上 `readonly-filesystem:NoExecute` 污点（带 tolerationSeconds: 60）。60 秒内，该节点上 40+ 个 Pod 全部被驱逐。但同时节点上有 fluentd DaemonSet——fluentd 本身不需要 toleration 容忍 readonly-filesystem，也被驱逐，导致整个集群其他节点的日志采集也中断（fluentd 新 Pod 调度到了该问题节点又被驱逐，循环）。教训：DaemonSet 的关键组件应该配 `tolerations: [{operator: Exists}]` 让它能容忍所有污点始终运行，或对 NoExecute 的关键 taint 设很长的 tolerationSeconds。

## 常见追问

### 追问 1：cordon 和 taint NoSchedule 有什么区别？

cordon 本质就是给节点打 `node.kubernetes.io/unschedulable:NoSchedule` taint。kubectl cordon/uncordon 是快捷命令，底层操作同一个污点。区别是 cordon 没有"值"的概念——它就是一个开关；手动 taint 可以自定义 key/value/effect 组合。

### 追问 2：DaemonSet 怎么自动容忍所有污点？

从 K8s 1.6 开始，DaemonSet 自动给每个 Pod 添加对 `node.kubernetes.io/not-ready` 和 `node.kubernetes.io/unreachable` 的容忍（NoExecute + 无 tolerationSeconds，即永不驱逐）。但其他污点（如用户自定义的 `dedicated=gpu:NoSchedule`、NPD 打的 `kernel-deadlock:NoSchedule`）DaemonSet 不会自动容忍——需要手动在 DaemonSet template 里加 toleration。

### 追问 3：怎么找出集群里哪些 Pod 缺少关键 toleration？

```bash
# 找出节点上有哪些污点
kubectl get nodes -o json | jq '.items[] | {name: .metadata.name, taints: .spec.taints}'

# 找出某个命名空间里没有 toleration 的 Pod（可能被"无辜"驱逐）
kubectl get pods -n <ns> -o json | jq '.items[] | select(.spec.tolerations == null) | .metadata.name'
```

对于生产集群，建议用准入控制器（OPA/Kyverno）给所有新建 Pod 自动注入基础的 not-ready/unreachable toleration。

## 易错点

- kubectl drain 时忘了加 `--ignore-daemonsets`——DaemonSet 的 Pod 无法被驱逐（因为它必须在每个节点运行），不加这个标志 drain 直接卡住。
- 手动 taint 覆盖了系统自带的污点——如 `kubectl taint node <node> node.kubernetes.io/not-ready=...:NoExecute` 覆盖了节点控制器的默认行为，导致节点故障时 Pod 迁移行为异常。
- 把 DaemonSet 的自动 toleration 误以为对所有 taint 生效——它只对 not-ready 和 unreachable 两个 taint 自动容忍。

## 相关命令 / 配置 / 示例

```bash
# 安全排空一个节点（生产标准流程）
kubectl cordon <node>                                    # 阻止新调度
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=5m  # 排空
# 维护完成后
kubectl uncordon <node>                                  # 恢复调度

# 看 drain 会驱逐哪些 Pod（预演模式，不做实际操作）
kubectl drain <node> --dry-run=client

# 批量查节点 taint
kubectl get nodes -o custom-columns="NAME:.metadata.name,TAINTS:.spec.taints[*].key"
```
