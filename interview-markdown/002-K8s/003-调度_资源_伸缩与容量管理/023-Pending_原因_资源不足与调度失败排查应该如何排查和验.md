# Pending 原因、资源不足与调度失败排查应该如何排查和验证？

# 题目：Pending 原因、资源不足与调度失败排查应该如何排查和验证？

## 面试官考察点

- 能否建立系统的 Pending 排障决策树：看 Events → 分类原因（资源/约束/存储/Quota/其他）→ 逐类验证 → 修复。
- 是否理解 Pod 的 Conditions（PodScheduled / Initialized / ContainersReady / Ready）和 Phase 的对应关系，能区分"调度未完成"和"调度完成但容器没起来"。
- 能否讲清 `kubectl get events` 的 TTL 限制和数据来源——Events 默认保留 1 小时，老的 Pending 记录可能看不到。

## 回答思路

1. 先给一个 Pending 排障决策树——按概率从高到低排查。
2. 再讲 Pod Conditions 的解读——它比 Phase 更精细，是准确判断"卡在哪"的关键。
3. 最后补充 Events 的局限和日志回退策略。

## 标准答案

Pending 排障决策树按概率从高到低。第一步：`kubectl describe pod <pod>` 看 Events。如果 Events 里有 `FailedScheduling` 且 `0/X nodes are available`，看具体原因。最常见大类：`Insufficient cpu/memory`（节点资源不足）→ `kubectl describe nodes | grep -A5 "Allocated resources"` 看分配率 → 扩容或降 requests；`node(s) had taint` → `kubectl describe node` 看 Taints → 给 Pod 加对应 toleration 或去掉不合理的 taint；`node(s) didn't match node selector/affinity` → 检查节点标签是否与 Pod 的 nodeSelector/affinity 匹配 → 加标签或改 selector。第二步：如果 Events 里没有 FailedScheduling 而是空的，可能是 quota 超限——quota 拒绝在 API Server admission 阶段，不会进 scheduler 队列所以没有 scheduler Events。`kubectl describe quota -n <ns>` 看是否有配额超限。第三步：如果以上都不是，检查 PVC 是否 Pending（Pod 依赖的 PVC 未绑定→Pod 等 PVC），`kubectl get pvc -n <ns>` 看状态。

Pod Conditions 比 Phase 更精细。一个典型的"调度完成但容器出问题"的场景：Phase 是 Pending，Conditions 里 PodScheduled=True（调度成功），但 Initialized=False（init container 卡住）或 ContainersReady=False（容器起不来）。这说明问题不在 scheduler 而在节点上——可能是镜像拉取慢（ErrImagePull）、容器启动失败（CrashLoopBackOff）、或 readiness probe 一直不通过。`kubectl get pod <pod> -o json | jq '.status.conditions'` 直接看每个 Condition 的状态和原因。

Events 的局限要知道。K8s Events 由 API Server 存储在 etcd 里，默认 TTL 是 1 小时（由 `--event-ttl` 控制）。如果一个 Pod 已经 Pending 了 2 小时，最早的 FailedScheduling 事件可能已经过期查不到了。回退手段：看 scheduler 日志（`kubectl logs -n kube-system <scheduler-pod> | grep <pod-name>`）——scheduler 日志保留时间取决于日志方案（journald/fluentd/ELK），通常比 Events 长。或用 `kubectl get pod <pod> -o yaml` 看 Pod status 里有没有最近的调度失败原因——某些版本的 scheduler 会在 status 里写 recommendation。

## 简短回答

Pending 排障三步：`kubectl describe pod` 看 Events → 分类（资源不足加节点、约束不匹配改 selector/taint/quota、PVC 未绑定等存储） → `kubectl describe nodes/quota/pvc` 验证。Pod Conditions 比 Phase 精确——PodScheduled/Initialized/ContainersReady/Ready 各有状态。Events 默认 1h TTL，老记录可查 scheduler 日志回退。

## 实战场景

StatefulSet 扩容时新 Pod 长时间 Pending，Events 显示 `waiting for a volume to be created`。查 PVC 状态也是 Pending。再查 StorageClass 发现其 `volumeBindingMode: WaitForFirstConsumer`——PV 的动态创建被延迟到 Pod 调度后才执行。但调度器又因为 PV 不存在、Pod 的 PVC 不满足拓扑要求（节点不在 PV 的可用 Zone 里），导致 Pod 调不过去。这就是 WaitForFirstConsumer 和单 Zone StorageClass 的死锁。解决：确认 StorageClass 的 allowedTopologies 包含了 Pod 调度 Zone，或改用 Immediate 绑定模式的 StorageClass。

## 常见追问

### 追问 1：怎么快速看集群里有多少 Pod 在 Pending 及它们的原因？

```bash
kubectl get pods -A --field-selector=status.phase=Pending -o custom-columns="NS:.metadata.namespace,NAME:.metadata.name,STATUS:.status.phase,REASON:.status.conditions[?(@.type=='PodScheduled')].reason"
```
然后按数量确定影响面——如果 Pending Pod 数量突然激增（如从 5 到 50），优先查是不是某批节点 cordon 或 not-ready 了。

### 追问 2：Pod 的 nodeName 已经被填了但 Phase 还是 Pending 是怎么回事？

nodeName 被填意味着调度已完成（bind 成功），Phase 仍是 Pending 说明问题在节点上——通常是 `kubectl describe pod` 看的 Conditions：可能是 image pull 失败、init container 卡住、或 readiness probe 不通过。kubelet 负责把 Pending 推进到 Running——它要先拉镜像、启容器、跑探针。

### 追问 3：怎么用程序化方式监控 Pending Pod 数量？

Prometheus 的 `kube_pod_status_phase{phase="Pending"}` 指标 + 告警规则：如果 Pending（且 PodScheduled=False）超过 10 分钟，触发告警。或直接用一个 cron job 定时 `kubectl get pods -A --field-selector=status.phase=Pending` 检查。大规模集群里后者的 API 开销较大，推荐 Prometheus 方案。

## 易错点

- 只看 `kubectl get pods` 的 STATUS 列是 Pending 就直接断定"调度失败"——Pending 可能是等 PVC、等 init container、或 image pull 没完成。
- Events 过期后认为"调度没有问题"——可能只是最早的关键失败事件被淘汰了。
- 排查 Pending 时频繁 `kubectl describe pod` 对 API Server 造成压力——大规模排查时用 `kubectl get events --field-selector reason=FailedScheduling -A` 一次性扫。

## 相关命令 / 配置 / 示例

```bash
# 一站式 Pending 诊断
kubectl describe pod <pod> -n <ns> | grep -E "Status:|Conditions:|Events:" -A 20

# 集群级别 Pending 事件汇总（最近 30 分钟）
kubectl get events -A --field-selector reason=FailedScheduling --sort-by=.lastTimestamp | tail -20

# Pod Conditions 精确查看
kubectl get pod <pod> -o jsonpath='{range .status.conditions[*]}{.type}: {.status} ({.reason}){"\n"}{end}'

# 批量查 PVC 绑定状态（关联 Pod 依赖的 PVC）
kubectl get pvc -A | grep Pending
```
