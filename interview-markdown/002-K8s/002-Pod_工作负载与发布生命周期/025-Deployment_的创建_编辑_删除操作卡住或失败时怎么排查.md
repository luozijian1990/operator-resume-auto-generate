# Deployment 的创建、编辑、删除操作卡住或失败时怎么排查？

# 题目：Deployment 的创建、编辑、删除操作卡住或失败时怎么排查？

## 面试官考察点

- 能否针对"创建 Deployment 后 Pod 没出现""edit 后滚动不推进""delete 后 Pod 仍在"三类卡住场景给出排查路径。
- 是否知道 Deployment 的 `status.conditions` 和 `ProgressDeadlineSeconds` 的诊断价值。
- 能否识别出不属于 Deployment 本身的问题——如准入 webhook 拒绝、ResourceQuota 限制、RBAC 不全。

## 回答思路

1. 按操作阶段分三类卡住场景：创建卡住、编辑更新卡住、删除卡住。
2. 每类给出第一步诊断命令和关键信息源。
3. 补充跨切面排查：准入控制 webhook、ResourceQuota、LimitRange、RBAC。

## 标准答案

Deployment 操作卡住的排查，按发生阶段分为三类。

创建 Deployment 后 Pod 没出现（或长时间 Pending）。第一步 `kubectl get deploy <name>` 看 DESIRED/CURRENT/UP-TO-DATE/AVAILABLE 四列——全是 0 说明控制器没生效，可能是 Deployment 对象写入 etcd 失败或控制器没 watch 到；DESIRED=3 但 CURRENT=0 说明 RS 被创建了但 Pod 没生成。第二步 `kubectl get rs -l app=<name>` 看 RS 是否存在、DESIRED 和 CURRENT 是否一致。第三步 `kubectl describe rs <name>` 看 Events——可能是 template 问题导致 Pod 创建失败、ResourceQuota 耗尽、RBAC 权限不够。第四步检查是否有准入 webhook 静默拒绝——`kubectl get deploy <name> -o yaml | grep -A20 conditions` 看是否有相关提示。

编辑 Deployment 后滚动更新卡住（stuck rollout）。第一步 `kubectl rollout status deploy/<name>` 看是否显示超时及 `ProgressDeadlineExceeded`。第二步 `kubectl get rs -l app=<name> --sort-by=.metadata.creationTimestamp` 看新旧 RS 的副本数分布——新 RS 的 READY 为 0 或一直没有新 RS 出现。第三步 `kubectl describe deploy <name>` 看 Conditions 部分——`Progressing: False` 带 Reason 说明为什么不推进（如 `ReplicaSetUpdated` 超时、`NewReplicaSetAvailable` 失败等）。第四步如果新 RS 的 Pod 在 CrashLoopBackOff，按 Pod 排障流程走。第五步 `kubectl rollout pause` 会暂停滚动——有时是人为操作遗留，`kubectl rollout resume` 恢复。

删除 Deployment 后 Pod 仍在（删除卡住）。第一步确认是否有 finalizer 阻止删除——`kubectl get deploy <name> -o jsonpath='{.metadata.finalizers}'`。第二步确认 delete 操作的 propagationPolicy——默认 Background 模式下 GC 异步清理，正常情况下几秒到几十秒内 Pod 就该消失；如果长时间还在，可能是 GC queue 堵塞或 kube-controller-manager 有问题。第三步检查 Pod 本身有没有 finalizer 阻止删除。第四步 `kubectl get events --sort-by='.lastTimestamp' | grep <deploy-name>` 看是否有删除相关的错误。

跨切面排查：检查 ResourceQuota 和 LimitRange——`kubectl get resourcequota,limitrange -n <ns>`，配额耗尽会导致创建失败但报错可能不直观。检查 RBAC——控制器使用的 ServiceAccount 是否有足够权限。检查准入 webhook（ValidatingWebhookConfiguration 和 MutatingWebhookConfiguration）——webhook 超时或不响应可能导致请求挂起。

## 简短回答

三类卡住：创建后无 Pod → 看 deploy→rs→pod 的 DESIRED/CURRENT 链，查 RS Events；编辑后滚动卡住 → rollout status 看超时原因，rs 分布看新旧进度，conditions 看 Progressing 的 Reason；删除后 Pod 仍在 → 查 finalizer（deploy 和 pod 级别）、确认 propagationPolicy。跨切面：ResourceQuota、准入 webhook、RBAC 都可能阻断。

## 实战场景

CI 流水线中 `kubectl apply -f deploy.yaml` 成功但 Pod 一直不出现。`kubectl get deploy` 显示 DESIRED=3 但 CURRENT=0。`kubectl describe deploy` 的 conditions 显示 `Progressing: False, Reason: NewReplicaSetCreated`，但 `kubectl get rs` 找不到对应 RS。最终发现是一个 MutatingWebhookConfiguration 对所有 Deployment 做注入，但 webhook 服务挂了导致所有 Deployment 创建请求在 API Server 中挂起超时。`kubectl get mutatingwebhookconfigurations` 发现了问题 webhook，临时删除后 Deployment 立刻恢复正常。

## 常见追问

### 追问 1：`ProgressDeadlineSeconds` 默认是多少，为什么很重要？

默认 600 秒（10 分钟）。如果在这个时间内滚动更新没有任何可衡量的进展（新 RS 没创建、已有 Pod 数没变化），Deployment 就会被标记为 ProgressDeadlineExceeded，Condition 中 Progressing 变为 False，表示"卡住了"。这个机制阻止了无限等待——比如新 Pod 因 ImagePullBackOff 永远起不来，Deployment 不会永远等待，而是在 10 分钟后明确发出信号。

### 追问 2：怎么快速判断 Deployment 是否在滚动更新中？

`kubectl get deploy <name>` 中 UP-TO-DATE 列显示的是已更新到最新 template 的 Pod 数——如果 UP-TO-DATE < DESIRED，说明滚动还在进行。AVAILABLE < DESIRED 且 UP-TO-DATE > 0，说明"有部分新 Pod 还没 Ready"。同时 `kubectl get rs` 能看到两个 RS 都有 Pod——一个在缩，一个在扩。

### 追问 3：`kubectl delete deploy --force` 和普通 delete 有什么区别？

`--force` 等同于 `--grace-period=0 --force`，会对 Pod 执行强制删除（跳过优雅终止）。这和 `propagationPolicy` 是两个正交维度——`--force` 影响的是 Pod 怎么被终止（优雅 vs 暴力），propagationPolicy 影响的是 Deployment/RS 之间的级联方式。普通 delete 走优雅终止，`--force` 直接 SIGKILL Pod。

## 易错点

- Deployment conditions 显示 ProgressDeadlineExceeded 就直接 scale 0 再 scale up——这确实能"修复"但丢失了现场，看不到是哪个新 Pod 出了问题。
- 忽略 ResourceQuota 是创建失败的根因——错误可能显示在 RS 的 Events 而非 Deployment 上。
- `rollout pause` 后忘记 resume——`kubectl rollout status` 会一致卡在 paused 状态。

## 相关命令 / 配置 / 示例

```bash
# 排查 Deployment 操作卡住的标准流程
# 1. 创建卡住
kubectl get deploy <name> -w
kubectl get rs -l app=<name>
kubectl describe rs <name> | tail -20

# 2. 滚动卡住
kubectl rollout status deploy/<name> --timeout=5m
kubectl get deploy <name> -o jsonpath='{.status.conditions}' | jq .
kubectl get rs -l app=<name> --sort-by=.metadata.creationTimestamp

# 3. 删除卡住
kubectl get deploy <name> -o jsonpath='{.metadata.deletionTimestamp}{" "}{.metadata.finalizers}'
kubectl get events --sort-by='.lastTimestamp' | grep <deploy-name>

# 跨切面排查
kubectl get resourcequota -n <ns>
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations | grep -v "kube-system"
```
