# cgroup、QoS 等级与资源限制底层机制在生产环境中如何落地和排查？

# 题目：cgroup、QoS 等级与资源限制底层机制在生产环境中如何落地和排查？

## 面试官考察点

- 能否利用 cAdvisor 和 Prometheus 指标（container_cpu_cfs_throttled_seconds、container_memory_working_set_bytes、container_oom_events_total）建立资源健康监控面板。
- 是否理解 QoS 如何影响节点 eviction 的驱逐顺序，以及 eviction 和 preemption 的区别。
- 能否讲清"资源超卖"的实现方式（requests 降低 + limits 不变）和风险控制。

## 回答思路

1. 先讲资源健康监控的三个关键指标和告警阈值。
2. 再讲 eviction（kubelet 节点级）和 preemption（scheduler 集群级）的触发条件差异——这是面试中的深度区分点。
3. 最后讲资源超卖的常见策略和"超卖率"的安全边界。

## 标准答案

资源健康监控至少需要三个维度的指标。第一，CPU throttling：`rate(container_cpu_cfs_throttled_seconds_total[5m])`——如果这个值持续 > 0.1（即被 throttle 的时间占比超过 10%），说明 CPU limit 不够，应用在排队等 CPU。第二，内存压力：`container_memory_working_set_bytes / container_spec_memory_limit_bytes`——超过 0.85 就告警，超过 0.95 就紧急，即将 OOM。第三，OOM 事件：`rate(container_oom_events_total[15m])`——非零就查因。这三个指标构成资源健康的三盏灯。

eviction 和 preemption 常被混淆。Eviction 是 kubelet 在节点级别做的事情：监控节点的 memory.available / disk / inode / PID 等资源，达到阈值后按 QoS 优先级驱逐 Pod。被驱逐的 Pod 变成 Failed/Evicted，调度器会重新调度它。Preemption 是 scheduler 在集群级别做的事情：当一个高 Priority Pod 无法找到满足资源要求的节点时，scheduler 的 PostFilter 阶段会尝试驱逐低优先级的 Pod 腾空间——这是"抢占"不是"驱逐"。抢占发生在调度决策时，驱逐发生在节点运行时。抢占被驱逐的 Pod 会有 Preempting 事件，Eviction 被驱逐的 Pod 会有 Evicted 事件。

资源超卖（overcommit）是提升集群利用率的常用手段，但不是免费的。CPU 超卖相对安全：因为 CPU 可压缩，超卖只是多了一些 throttling，不会杀进程。一般可以按 1.3-2x 的 requests 之和超卖 CPU。内存超卖极其危险：因为它不可压缩，超量了就 OOM。只能通过降低 requests（保留 limits 不变）来实现"有限超卖"——requests 低了调度器可以在节点上放更多 Pod，但 limits 不变保证单个容器不会跑飞。安全边界：节点上所有 Guaranteed Pod 的 memory requests 之和 + Burstable Pod 的 memory requests 之和 < 节点 allocatable memory。超过这个边界就进入危险区。

## 简短回答

资源监控三盏灯：CPU throttling 率 > 10% 说明 limit 不够、内存 working_set/limit > 0.85 告警、OOM 事件非零查因。Eviction 是 kubelet 节点级按 QoS 驱逐，Preemption 是 scheduler 集群级按 Priority 抢占。资源超卖：CPU 可以 1.3-2x，内存只能通过降 requests 来实现，且 total requests < allocatable 是安全底线。

## 实战场景

公司要做成本优化，要求运维把集群 CPU 利用率从 25% 提到 50%。方案：分析所有 Deployment 的 CPU requests vs 实际使用，找出 requests 虚高（设了 2 core 但 P99 使用才 0.3 core）的应用，逐步降 requests。每周降 15%，同时监控 throttling 和 P99 延迟——如果 throttling 从 0 涨到 5% 且延迟没变化，继续降；如果 throttling 超过 10% 或 P99 开始恶化，停止。最终 CPU requests 降了 40%，节点密度提升 60%，利用率从 25% 提到 47%，期间没有因超卖产生的生产事故。

## 常见追问

### 追问 1：QoS 驱逐和 PriorityClass 抢占矛盾时谁胜出？

时间维度上 eviction 和 preemption 不会同时发生——eviction 是节点运行时（kubelet 持续监控），preemption 是调度时（scheduler 按需触发）。如果 Pod A（BestEffort + high Priority）和 Pod B（Guaranteed + low Priority）在同一节点，内存压力下 kubelet 先驱逐 A（BestEffort 优先，不看 Priority），B 虽 Guaranteed 但 low Priority 在调度侧可能被抢占——两个维度独立作用，不直接冲突。

### 追问 2：Prometheus 里怎么区分 Evicted 和 OOMKilled？

看 kube_pod_status_reason 或 kube_pod_status_phase 指标，或直接看 `kubectl get pods` 的 STATUS 列。Evicted 显示 `Evicted`，OOMKilled 显示 `OOMKilled`（但 Pod 重启后会恢复到 Running，需要看 `kube_pod_container_status_last_terminated_reason` 指标看上一次退出原因）。

### 追问 3：有没有办法彻底禁止 BestEffort Pod？

用准入控制器（OPA/Kyverno）写规则：`deny[msg] { input.kind == "Pod"; not input.spec.containers[0].resources.requests }`——所有不设 requests 的 Pod 创建请求直接被拒。配合 LimitRange 的 min > 0 也能部分做到（但 LimitRange 只能限制单个容器的值，不能强制所有容器必须写 resources）。

## 易错点

- 监控只看 CPU 使用率不看 throttling 率——使用率 30% 但 throttle 率 80% 是完全可能且常见的。
- 把 preemption（抢占，调度层面）和 eviction（驱逐，运行层面）术语混用——面试里这是基本功区分点。
- 超卖内存时只调低 requests、limits 不变——requests 低让调度器多放 Pod，limits 高让这些 Pod 同时跑飞时总内存远超节点容量。

## 相关命令 / 配置 / 示例

```bash
# 看最近被驱逐的 Pod
kubectl get pods -A --field-selector=status.phase=Failed | grep Evicted

# PromQL：CPU throttling 率
# rate(container_cpu_cfs_throttled_seconds_total{container!=""}[5m])

# PromQL：内存工作集/限制 比值
# container_memory_working_set_bytes / container_spec_memory_limit_bytes

# 看节点 eviction 的实际配置
kubectl proxy & curl -s http://localhost:8001/api/v1/nodes/<node>/proxy/configz | jq .kubeletconfig.evictionHard
```
