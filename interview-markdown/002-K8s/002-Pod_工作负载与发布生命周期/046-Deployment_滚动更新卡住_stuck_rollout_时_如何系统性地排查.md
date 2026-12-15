# Deployment 滚动更新卡住（stuck rollout）时，如何系统性地排查和恢复？

# 题目：Deployment 滚动更新卡住（stuck rollout）时，如何系统性地排查和恢复？

## 面试官考察点

- 能否识别滚动更新卡住的三类原因：新 Pod 起不来、新 Pod Ready 但不足、Deployment 自身条件阻止。
- 是否知道 `kubectl rollout pause` 的遗留效应——有时卡住是因为之前有人 pause 了。
- 能否给出"紧急修复"操作顺序：区分 roll forward vs rollback vs 手动 scale。

## 回答思路

1. 先讲如何判断"卡住"——rollout status 超时或 conditions 显示 ProgressDeadlineExceeded。
2. 三类原因的定位流程和诊断命令。
3. 恢复操作的四条路径及其适用条件。

## 标准答案

滚动更新卡住的标准信号是 `kubectl rollout status` 超时并显示 `ProgressDeadlineExceeded`。此时 Deployment 的 condition `Progressing: False`、Reason 是某种失败原因。排查从三个方向入手。

方向一：新 Pod 起不来。`kubectl get rs -l app=<name>` 看新 RS 的 READY 为 0——说明新 Pod 创建了但没一个 Ready。取新 RS 下的 Pod 按标准 Pod 排障流程走：ImagePullBackOff（镜像拉不下来或私有仓库鉴权失败）、CrashLoopBackOff（应用启动即崩溃）、Pending（调度失败，资源不足或 nodeSelector 不匹配）。根因解决后滚动自动继续。

方向二：新 Pod Ready 了但不足。API 新 RS 的 READY=2 但 DESIRED=4——创建了 4 个新 Pod 但只有 2 个 readiness 通过。原因：readiness 配置过于严格导致某些 Pod 的 readiness 失败（如外部依赖不稳定）；minReadySeconds 设太大（如 300 秒）导致新 Pod 虽然 Ready 但 Controller 认为还没过 min 等待窗口；或 readiness 失败在边缘情况（如 CPU throttling 导致探针超时）。这类问题的共同特征是 POD STATUS 显示 Running 但 READY 列为 0/1。`kubectl describe pod <new-pod>` 看 readiness 失败的 Events。

方向三：Deployment 自身条件阻止。`kubectl describe deploy <name>` 看 Conditions——如果 `Available: False` 且 Reason 是 `MinimumReplicasUnavailable`——说明 maxUnavailable 太小，旧 Pod 删的比新 Pod Ready 的快，打破了最小可用数限制。如果 `ReplicaFailure: True`——说明 RS Controller 创建 Pod 失败（ResourceQuota、LimitRange、准入 webhook 拒绝）。还有一个容易被忽略的可能：`kubectl rollout pause` 被遗留！检查 `kubectl get deploy <name> -o jsonpath='{.spec.paused}'`，如果为 true，`kubectl rollout resume` 恢复。

恢复路径有四条：(1) 如果新 Pod 的问题是暂时性的（如镜像拉取正在重试），等待即可，可以暂调大 progressDeadlineSeconds 给更多时间。(2) 如果是配置错误且可以继续推进，`kubectl edit deploy` 修复配置后 apply，Controller 重新开始滚动。(3) 如果当前版本问题严重需立刻恢复服务，`kubectl rollout undo deploy/<name>` 回滚到旧版本。`rollout pause` 然后 `resume` 不起作用时也可以用 undo 做"重置"。(4) 如果不确定但需立即止血，`kubectl scale deploy <name> --replicas=<healthy-count>` 确保有一定数量旧 Pod 在跑（前提是旧 Pod 还没被全缩）。

## 简短回答

三类卡住：新 Pod 起不来（ImagePullBackOff/CrashLoopBackOff）→ 按 Pod 排障修复；新 Pod Ready 但不足（readiness 失败/minReadySeconds 太大/探针超时）→ 看 readiness Events；Deployment 自身条件（maxUnavailable 太小/ReplicaFailure/paused）→ describe deploy 看 conditions。恢复：修配置 roll forward、rollout undo 回滚、手动 scale 保持健康副本、rollout resume（如果 paused）。

## 实战场景

发布新版本后 5 分钟，`kubectl rollout status` 超时报 DeadlineExceeded。排查发现新旧 RS 的 Pod 数分别为 2 和 2（replicas=4）。新 RS 的 Pod READY 为 0。`kubectl describe pod` 显示新 Pod 的 readiness 失败——应用在尝试连接新版本的数据库 schema 时失败（数据库迁移还没跑）。修复：先 `kubectl rollout undo` 回滚保持服务，然后跑迁移脚本，确认迁移成功后再重新滚动新版本。教训：迁移和部署的先后顺序必须严格遵守，否则滚动中所有新 Pod 同时 readiness 失败，旧 Pod 又有部分被缩，形成"新旧都不可用"的降级窗口。

## 常见追问

### 追问 1：ProgressDeadlineSeconds 超时后 Deployment 会自己回滚吗？

不会。Deployment 只在超时后标记 condition 为 ProgressDeadlineExceeded，不会主动回滚。主动回滚需要人工执行 `rollout undo`。这是设计上的有意选择——自动回滚可能掩盖间歇性问题或过早回滚合适版本。

### 追问 2：`rollout pause` 后已经开始的 Pod 创建会怎样？

pause 只阻止 Deployment Controller 继续推进新的 RS 副本变化——已经创建的新 Pod 会继续完成启动，已发出的缩旧 Pod 指令也会继续执行。pause 的效果是"不再产生新的副操作"，不是"冻结当前所有 Pod 状态"。

### 追问 3：怎么调整 maxSurge 和 maxUnavailable 让滚动更新更安全？

可用性优先：maxUnavailable=0（确保始终有足够 Pod 处理流量），maxSurge=1 或多一些来加速。资源优先：maxSurge=0（不超额使用资源），maxUnavailable=1 或多一些。生产上通常是资源充足时选高可用配置，资源紧张时反选。也可以两个都设为 1 作为均衡配置。

## 易错点

- 看到 ProgressDeadlineExceeded 直接 scale 0 再 scale up——丢失现场，无法溯源。
- 忘记检查 `rollout pause` 是否被意外触发——paused 状态在 `kubectl get deploy` 中默认不显示。
- 把新 Pod 的 readiness 暂时失败当成永久故障——有时新 Pod 需要多一点时间预热，调整 minReadySeconds 或 initialDelaySeconds 即可。

## 相关命令 / 配置 / 示例

```bash
# 判断滚动是否卡住
kubectl rollout status deploy/<name> -n <ns> --timeout=30s
kubectl get deploy <name> -n <ns> -o jsonpath='{.status.conditions}' | jq '.[] | select(.type=="Progressing")'

# 检查 paused 状态
kubectl get deploy <name> -o jsonpath='{.spec.paused}'
kubectl rollout resume deploy/<name>  # 如果有 paused

# 恢复操作
kubectl rollout undo deploy/<name>      # 回滚
kubectl rollout pause deploy/<name>     # 暂停当前滚动
kubectl scale deploy <name> --replicas=5  # 手动保持健康副本数

# 分析新 RS Pods 状态
new_rs=$(kubectl get rs -l app=<name> --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1].metadata.name}')
kubectl get pods -l pod-template-hash=$new_rs -o wide
```
