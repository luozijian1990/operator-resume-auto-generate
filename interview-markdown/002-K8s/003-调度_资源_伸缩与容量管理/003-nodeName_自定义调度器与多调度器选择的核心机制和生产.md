# nodeName、自定义调度器与多调度器选择的核心机制和生产边界是什么？

# 题目：nodeName、自定义调度器与多调度器选择的核心机制和生产边界是什么？

## 面试官考察点

- 能否区分 nodeName、nodeSelector、nodeAffinity 三种机制的控制粒度和适用场景。
- 是否理解 `spec.schedulerName` 字段的作用：多调度器共存时，每个 Pod 可以指定由哪个调度器处理。
- 能否说清楚 requiredDuringSchedulingIgnoredDuringExecution 和 preferredDuringSchedulingIgnoredDuringExecution 在调度和执行两阶段的行为差异。

## 回答思路

1. 先讲 nodeName 是"最硬的直接指定"——跳过调度器所有逻辑，直接绑定，讲清风险。
2. 再引入 schedulerName，说明多调度器架构：默认 scheduler + 自定义 scheduler 如何共存、如何路由。
3. 最后对比 required 和 preferred 的行为差异，落到 nodeAffinity 的 matchExpressions 语法。

## 标准答案

nodeName 是 Pod spec 里一个字段：填了节点名，调度器就直接跳过这个 Pod（它不参与调度队列），API Server 直接设置 nodeName。这绕过了所有 Filter/Score/Reserve 检查——没有资源校验、没有污点检查、没有亲和性评估。生产里通常只在特殊场景用：调试需要把 Pod 钉在特定节点、或某些无法通过标签表达的特殊硬件绑定。滥用 nodeName 会导致节点热点、忽略污点（Pod 可能被放到 cordoned 或维护中的节点）、绕过资源预留导致节点过载。

自定义调度器靠 `spec.schedulerName` 字段实现。一个集群可以同时运行多个调度器实例（每个有不同的 schedulerName），各自监听 nodeName 为空的 Pod 但只处理 schedulerName 匹配的。默认调度器的名字是 `default-scheduler`。典型的自定义调度器场景：GPU 拓扑感知调度（按 NVLink 拓扑选择 GPU 节点）、基于实时负载的调度（不用 request 而是看节点实际 CPU/内存使用率）、或者多租户场景下不同团队用不同调度策略。K8s 提供了调度框架的 SDK，自定义调度器可以只实现自己关心的扩展点插件，其余沿用默认逻辑。

nodeAffinity 提供了比 nodeSelector 更丰富的节点选择表达能力。nodeSelector 只能做等值匹配（key=value），nodeAffinity 支持 In/NotIn/Exists/DoesNotExist/Gt/Lt 操作符，且区分两种行为：requiredDuringSchedulingIgnoredDuringExecution——调度时必须满足，运行中即使节点标签变了也不驱逐；preferredDuringSchedulingIgnoredDuringExecution——调度时尽量满足（通过 weight 控制偏好强度），但不是硬约束。"IgnoredDuringExecution"的意思很重要：Pod 跑起来后节点标签变化不会触发重新评估（需要 Descheduler 等工具主动处理）。

## 简短回答

nodeName 直接指定节点，跳过全部调度逻辑，生产慎用。schedulerName 让多调度器共存——Pod 通过此字段选择由哪个调度器处理。nodeAffinity 通过 matchExpressions（In/NotIn/Exists/Gt/Lt）选择节点，分 required（硬约束，不满足就 Pending）和 preferred（软偏好，带权重）。两者都 IgnoredDuringExecution——运行中标签变化不触发重调度。

## 实战场景

AI 训练团队的 Pod 需要跑在带有 A100 GPU 且 NVLink 互联的节点上。如果用默认调度器，只能做到"调度到有 GPU 标签的节点"，但没法保证同一 Job 的多个 Pod 被调度到 NVLink 拓扑最优的一组节点上。方案：部署一个 GPU-topology-aware scheduler（基于调度框架自定义 Score 插件），训练 Job 的 Pod 设 `schedulerName: gpu-scheduler`。默认 scheduler 忽略这些 Pod（schedulerName 不匹配），自定义调度器接管，按 GPU 拓扑打分。

## 常见追问

### 追问 1：requiredDuringScheduling 和 preferredDuringScheduling 的 IgnoredDuringExecution 怎么理解？

IgnoredDuringExecution 说的是 Pod 已经 Running 后，如果手动改了节点标签导致规则不再满足，K8s 不会主动驱逐 Pod。required 只约束调度瞬间，运行时不干预。如果要"运行中也强制"，需要用 Node Unschedulable 污点或 Descheduler 工具来补这个缺口。

### 追问 2：nodeName 和 nodeSelector 同时存在时谁生效？

nodeName 直接让调度器跳过该 Pod，所以 nodeSelector 和 nodeAffinity 都不会被评估。但 API Server 层面的校验仍会执行。K8s 1.22+ 可以通过 PriorityLevelConfiguration 和准入控制器限制 nodeName 的使用。

### 追问 3：多调度器的 Pod 怎么知道被哪个调度器处理了？

Pod spec 里的 schedulerName 字段决定。调度器内部通过 field selector `spec.schedulerName=<name>` 来过滤自己该处理的 Pod。如果 Pod 指定的 schedulerName 在集群里没有任何调度器实例在处理，Pod 就会一直 Pending。

## 易错点

- 用 nodeName 给生产服务做静态绑定，节点故障时 Pod 无法被重新调度到其他节点——因为 nodeName 不参与正常的调度重分配。
- 把 preferred 当成 required 用——preferred 只是加分，不保证满足，如果所有候选节点都满足 preferred 条件分不出差异时会随机选。
- schedulerName 写错了（拼写错误或调度器不存在），Pod 永远 Pending 且 Events 不会提示原因——只有 `kubectl get events --field-selector reason=FailedScheduling` 能看到。

## 相关命令 / 配置 / 示例

```bash
# 看 Pod 被哪个调度器调度
kubectl get pod <pod> -o jsonpath='{.spec.schedulerName}'

# 列出所有调度器（看 kube-system 下 scheduler 相关的 Pod）
kubectl get pods -n kube-system -l component=kube-scheduler

# 创建一个用自定义调度器的 Pod 示例
```

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: gpu-training-job
spec:
  schedulerName: gpu-topology-scheduler   # 关键字段
  containers:
  - name: train
    image: pytorch/pytorch:2.0
    resources:
      limits:
        nvidia.com/gpu: 4
```
