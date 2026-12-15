# 线上扩缩容操作出问题怎么排查？ReplicaSet 异常怎么定位？

# 题目：线上扩缩容操作出问题怎么排查？ReplicaSet 异常怎么定位？

## 面试官考察点

- 能否针对"scale 后副本数不变""scale 后旧 Pod 不被删""scale 后新 Pod 没创建"三种场景给出排查路径。
- 是否理解 ReplicaSet 的 OWNER 字段——看非 Deployment 管理的 RS 是什么控制器持有的。
- 能否区分"RS Controller 不工作"（控制面问题）和"Pod 创建失败"（节点/配置问题）。

## 回答思路

1. scale 无响应排查：是从 Deployment 层面还是 RS 层面卡住？确认控制器是否运行。
2. RS 异常定位：DESIRED/CURRENT/READY 三列分析 + Events + ownerReferences。
3. 区分控制面故障和节点侧故障。

## 标准答案

扩缩容问题排查的核心是判断卡在哪个环节。从"kubectl scale deploy"到"Pod 数量实际变化"，链路经过 Deployment Controller → RS Controller → Scheduler → Kubelet。

场景一：`kubectl scale` 命令本身报错。可能是 RBAC 权限不足——`kubectl auth can-i update deployments/scale --as=<user> -n <ns>`。也可能是 Deployment 被暂停了——`kubectl rollout status deploy/<name>` 显示 paused。

场景二：scale 成功但 Pod 数不变。先看 `kubectl get deploy <name>` 的 DESIRED 是否已经是你设的值——如果没变，说明 Deployment Controller 没生效，检查 `kubectl get deploy <name> -o yaml` 中 spec.replicas 的值。如果 DESIRED 已变但 `kubectl get rs <name>` 的 DESIRED 没变——说明 Deployment → RS 的传递出问题，可能是 Deployment Controller 挂了或正在做其他操作（如 rolling update）阻塞了。`kubectl get events` 和 `kubectl describe deploy` 查看 conditions。

场景三：RS DESIRED 已变但 Pod 数没变，且 RS Events 显示 `FailedCreate` 或根本没创建事件。最常见原因：ResourceQuota 耗尽（`kubectl describe resourcequota -n <ns>`）、节点资源不足（`kubectl top nodes`、`kubectl describe nodes` 看 conditions）、或准入 webhook 拒绝。若 Events 完全为空——kube-controller-manager 的 RS Controller 可能故障，检查控制面组件状态。

对没有 Deployment 管理的裸 RS，先看 ownerReferences：`kubectl get rs <name> -o jsonpath='{.metadata.ownerReferences}'`。如果是空的说明是独立 RS，如果有 owner 但 owner 不存在——说明是孤儿 RS，原控制器已删除但 propagationPolicy 为 Orphan 留下它。也可以看 RS 的 Conditions 和 Events——`kubectl describe rs <name>`。需要注意的是，如果 RS selector 和已存在的 Pod labels 匹配，RS 会"认领"这些 Pod 并认为副本数已满足——即使这些 Pod 不是你期望由该 RS 创建的。

## 简短回答

尺度不变：看链路 deploy.spec.replicas → rs.spec.replicas → pod count，每层确认值是否传递。常见原因：ResourceQuota 耗尽、节点资源不足、准入 webhook 拒绝、控制器不工作。裸 RS 异常：看 ownerReferences 确认归属，看 Events 看是否有创建/删除 Pod 动作，注意 selector 可能"认领"了不属于自己的 Pod 导致副本数看似满足但实际 Pod template 不一致。

## 实战场景

扩缩容到 30 副本后只起了 25 个新 Pod。`kubectl get rs` 显示 DESIRED=30、CURRENT=25。RS Events 显示 `FailedCreate: pods is forbidden: exceeded quota`。`kubectl describe resourcequota -n prod` 发现 `count/pods: 100/100` 硬限制——命名空间最多 100 个 Pod，而集群目前已有 100 个。其中有 20 个是已完成的 Job Pod（Completed 状态未清理）。清理旧 Job Pod 后，新 Pod 立即创建。

另一个场景：`kubectl scale deploy web --replicas=2` 后发现还是 5 个 Pod 在跑。排查发现 Deployment 的 YAML 中 replicas 已被 HPA 接管——HPA 的 minReplicas=5，每次手动 scale 到 2 后几十秒内 HPA 就改回 5。删除 HPA 后手动 scale 生效。

## 常见追问

### 追问 1：怎么快速对比 RS 管理的 Pod 应该有几个、实际有几个？

`kubectl get rs <name>` 的三列——DESIRED（RS spec.replicas）、CURRENT（controller 已创建的总 Pod 数）、READY（readiness 通过的 Pod 数）。CURRENT - DESIRED > 0 说明 RS 管了多余的 Pod（可能被其他 Pod 的标签匹配到了）。CURRENT < DESIRED 说明 Pod 创建失败或还在创建中。

### 追问 2：裸 RS 的 replicas 改了没生效，可能是什么原因？

除了常见的 ResourceQuota 和资源不足，一个特殊原因是 RS 被 PDB（PodDisruptionBudget）限制——如果 `kubectl get pdb -n <ns>` 显示 `MAX UNAVAILABLE=0`，缩容操作会被阻止。但如果是一直保持原副本数不变（不缩也不扩），大概率是 controller-manager 的问题。

### 追问 3：Pod 删除时 RS Controller 如何选择删哪个 Pod？

RS Controller 的缩容排序：第一优先删除 Pending/Unknown 状态的 Pod；其次是 `controller.kubernetes.io/pod-deletion-cost` annotation 值低的；然后按节点分布（优先删除同一节点上过多的 Pod）；最后按 Pod 年龄（优先删除更新的 Pod）和 restartCount。这个排序保证缩容时优先清"坏"的 Pod。

## 易错点

- 忘记检查 ResourceQuota 和 LimitRange——错误信息可能在 RS Events 或 Pod Events 中，不在 Deployment Events。
- 看到 DESIRED=CURRENT=READY 就认为正常——如果 RS 认领了不属于它的 Pod，这些 Pod 使用不同的镜像，实际"健康"数量可能为 0。
- 扩缩容前不检查 HPA 是否在运行——手动 scale 被 HPA 覆盖是常见"bug"。

## 相关命令 / 配置 / 示例

```bash
# 扩缩容不生效排查三部曲
kubectl get deploy <name> -o jsonpath='{.spec.replicas}'         # 1. Deployment replicas
kubectl get rs -l app=<name> -o jsonpath='{.items[*].spec.replicas}'  # 2. RS replicas
kubectl get pods -l app=<name> --no-headers | wc -l               # 3. 实际 Pod 数

# RS 异常定位
kubectl get rs <name> -o yaml | grep -A20 "status:"
kubectl describe rs <name> | tail -30
kubectl get events --field-selector involvedObject.name=<rs-name>

# 资源限制排查
kubectl describe resourcequota -n <ns>
kubectl get hpa -n <ns>                     # 看 HPA 是否在干扰 scale

# 孤儿 RS 识别
kubectl get rs <name> -o jsonpath='{.metadata.ownerReferences}'
```
