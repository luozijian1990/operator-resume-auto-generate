# Deployment 扩缩容的内部机制是怎样的？ReplicaSet 在其中的角色是什么？删除操作如何级联？

# 题目：Deployment 扩缩容的内部机制是怎样的？ReplicaSet 在其中的角色是什么？删除操作如何级联？

## 面试官考察点

- 能否讲清 `kubectl scale` 修改的究竟是 Deployment 的哪个字段，以及该变更如何逐层传递到 RS 再到 Pod。
- 是否理解 Deployment 做扩缩容时不创建新 RS——扩缩容只是改 RS 的 replicas。
- 能否区分 Deployment 删除和 Pod 删除在级联链路上的不同行为。

## 回答思路

1. 扩缩容链路：改 Deployment.spec.replicas → Deployment Controller 计算新 RS 应得副本数 → 改 RS.spec.replicas → RS Controller 创建/删除 Pod。
2. 关键认知：扩缩容不创建新 RS，只有 PodTemplate 变化才创建新 RS。
3. 删除级联：讲三种 propagationPolicy 在生产中的实际效果。

## 标准答案

Deployment 扩缩容的内部机制可以理解为"期望值的逐层传递"。当你执行 `kubectl scale deploy <name> --replicas=5` 时，修改的是 Deployment 对象的 `spec.replicas` 字段。Deployment Controller 在下一轮调谐中检测到这个变化，执行它的副本分配算法：如果只有单个 RS（无滚动更新进行中），直接把 RS 的 `spec.replicas` 也设为 5；如果正在进行滚动更新（有两个 RS），则按 maxSurge 和 maxUnavailable 的约束分别调整新旧 RS 的副本数——比如 maxSurge=1, maxUnavailable=1，replicas 从 3 扩到 5，新 RS 可能揽下增量部分的 Pod，旧 RS 保持不变。

RS Controller 随后检测到自己 RS 的 replicas 变化，对比当前匹配的 Pod 数，差额部分按 PodTemplate 创建/删除 Pod。删除 Pod 时遵循优雅终止流程（terminationGracePeriodSeconds + preStop）。整个链路的延迟取决于控制器调谐间隔（默认 1 秒左右）+ Pod 创建/优雅终止时间。

关键认知：扩缩容不创建新 RS！只有 PodTemplate 的变化（改镜像、环境变量、探针配置等）才会触发 Deployment Controller 创建新的 RS。你可以通过观察 RS 列表验证——对一个 Deployment 做多次 scale 操作，RS 数量不变，变的是 RS 的 DESIRED/CURRENT 数字。这一点往往被面试者混淆。

删除操作的级联机制：当你 `kubectl delete deploy <name>` 时，Garbage Collector 根据 `propagationPolicy` 三种模式工作。`Background`（默认）：ApiServer 立即删除 Deployment 对象并返回成功，GC 后台异步删除该 Deployment 关联的所有 RS，RS 删除触发关联的 Pod 被删——这是异步的，你在 delete 命令返回后几秒内可能还看到 Pod 在 Terminating。`Foreground`：ApiServer 给 Deployment 加 deletionTimestamp，然后先删所有依赖对象（Pod → RS → Deployment），全部依赖删完后才删 Deployment 自己——这是同步的树形级联。`Orphan`：只删 Deployment，RS 和 Pod 原封不动保留——此时 RS 成为独立的"孤儿"对象，可以手动管理也可以被其他控制器 label selector 认领。

## 简短回答

扩缩容：改 `deploy.spec.replicas` → Deployment Controller 分配副本给 RS → RS Controller 创建/删 Pod。扩缩容不创建新 RS（只有 PodTemplate 变化才创建新 RS）。删除级联：Background（默认，异步先删 Deployment，后台 GC 清 RS 和 Pod）、Foreground（同步树形级联，先子后父）、Orphan（只删 Deployment，留 RS 和 Pod 孤儿）。

## 实战场景

运维发现一个 Deployment 的 CPU 使用率飙升，执行 `kubectl scale deploy api --replicas=10`（原 5 副本）。`kubectl get rs -l app=api` 看到只有一个 RS，其 DESIRED 从 5 变成 10，RS Controller 开始创建 5 个新 Pod。整个过程中 Deployment 的 revision 历史没增加。5 个新 Pod 逐步 Ready 后，CPU 使用率回落到正常。如果此时有人修改了 Deployment 的镜像，才会出现第二个 RS 接管滚动更新。

## 常见追问

### 追问 1：`kubectl scale` 和修改 YAML 的 replicas 字段后 apply 有什么区别？

最终效果一样——都是改 Deployment 的 spec.replicas。区别在操作方式：scale 是命令式一行命令，apply 是声明式需要完整的 YAML。如果 YAML 中 replicas 和当前集群不一样，apply 会 update；如果还有其他字段改了，一起生效。scale 只改一个字段。

### 追问 2：HPA（水平自动扩缩）怎么和 Deployment 的 replicas 交互？

HPA 控制器周期性读取 metrics，计算出期望副本数，直接修改 Deployment（或 RS 的 scale 子资源）的 spec.replicas。这个修改和手动 scale 走的是一模一样的路径——Deployment Controller 无法区分 replicas 是被人改的还是被 HPA 改的。唯一要注意的是如果同时有手动 scale 和 HPA，HPA 会在下一次调和时覆盖手动值。

### 追问 3：扩缩容选择先删旧 Pod 还是先创建新 Pod？

Deployment Controller 在缩容时删除 Pod 的选择策略：优先删除 Pending 状态的 Pod（还没调度/没启动的），其次是按 `pod-deletion-cost` annotation、节点分布、Pod 年龄等排序。扩容时先创建 Pod，调度器再分配节点。具体删除哪些 Pod 不由 Deployment 控制，由 RS Controller 内部的排序算法决定。

## 易错点

- 以为 scale 会创建新 RS——只有改 template 才会。scale 和 template 变更可以并行发生：正在滚动的 Deployment 被 scale，新 replicas 按照 rolling update 算法分配给新旧 RS。
- 忘记级联删除会清掉 PVC 之外的资源——ConfigMap、Secret 如果没被其他对象引用，不会自动删，需要单独管理。
- scale 到 0 后 PVC 仍在——但 Pod 不存在了无法访问数据，记得这会留下计费资源。

## 相关命令 / 配置 / 示例

```bash
# 扩缩容操作
kubectl scale deploy <name> --replicas=10 -n <ns>
kubectl get rs -l app=<name> -w                     # watch RS 变化（数量不变）
kubectl get pods -l app=<name> -w                   # watch Pod 增减

# 验证扩缩容没创建新 RS
kubectl rollout history deploy/<name> -n <ns>       # revision 数量不变

# 删除控制
kubectl delete deploy <name> --cascade=orphan       # 留 RS 和 Pod
kubectl delete deploy <name>                         # 默认 Background

# 看哪些 Pod 会被优先删（缩容时）
kubectl get pods -l app=<name> -o yaml | grep -E "name:|deletion-cost|creationTimestamp"
```
