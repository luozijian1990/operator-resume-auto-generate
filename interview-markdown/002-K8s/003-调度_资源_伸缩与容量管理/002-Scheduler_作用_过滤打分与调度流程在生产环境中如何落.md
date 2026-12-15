# Scheduler 作用、过滤打分与调度流程在生产环境中如何落地和排查？

# 题目：Scheduler 作用、过滤打分与调度流程在生产环境中如何落地和排查？

## 面试官考察点

- 能否建立一套从 `kubectl describe pod` Events 到根因的系统化排障路径，而不是凭感觉试。
- 是否理解调度器性能瓶颈在哪里（Filter 阶段大量节点评估、Score 阶段复杂计算），以及如何通过 percentageOfNodesToScore 等参数调优。
- 能否区分"调度慢"和"调度失败"——前者是性能问题（需调优或扩容调度器），后者是约束问题（需改 Pod spec 或节点配置）。

## 回答思路

1. 先给出排障的标准路径：describe Pod → 读 Events → 分类失败原因（资源/约束/污点/存储/其他）。
2. 再讲调度器性能调优：percentageOfNodesToScore、调度器副本数、Profile 分片。
3. 最后结合生产经验说常见陷阱和预防措施。

## 标准答案

生产环境调度排障有固定套路。第一步一定是 `kubectl describe pod <pod>` 看 Events 中 `FailedScheduling` 事件的详细信息。K8s 1.21 后 Events 里的失败原因已经相当详细，常见的几类：`Insufficient cpu/memory`（节点可分配资源少于 Pod 总 requests）、`node(s) had taint`（Pod 缺少对应 toleration）、`node(s) didn't match node selector` 或 `node(s) didn't match pod affinity/anti-affinity rules`（标签或亲和性不匹配）、`node(s) didn't have free ports`（hostPort 冲突）、`node(s) had volume node affinity conflict`（PV 拓扑与节点 Zone 不匹配）、`node(s) were unschedulable`（节点被 cordon）。如果 Events 信息不够（老版本 K8s），直接 `kubectl get nodes -o yaml` 查节点 allocatable、taints、conditions，结合 Pod spec 里的 requests、affinity、tolerations 逐项对比。

调度器性能是另一个维度。大规模集群里（500+ 节点），Filter 阶段遍历所有节点会变成瓶颈。`percentageOfNodesToScore` 参数（默认在节点少于 100 时线性、多于 100 时用公式算，通常 5%-50% 之间）控制 Score 阶段评估的节点比例——调小可以显著降低 CPU 和延迟，代价是可能错过"最优"节点。另一个调优点是 `nodeScorePluginConfig`，可以关掉不需要的 Score 插件。1.24+ 支持多 Profile，不同 workload 走不同调度策略，避免互相影响。

生产预防措施：给关键 workload 设置合理的 PriorityClass（高优先级优先调度、低优在资源紧张时可被抢占）；用 topologySpreadConstraints 取代简单的 podAntiAffinity 实现更好均匀分布；设合理的 Default Quota/LimitRange 防止某个团队无节制申请；监控 scheduler 的调度延迟（`scheduler_scheduling_duration_seconds`）和 Pending Pod 数量。

## 简短回答

排障路径：kubectl describe pod 看 FailedScheduling 事件 → 逐项对比 Pod 的 requests/affinity/tolerations 与节点的 allocatable/labels/taints。分类处理：资源不足→扩容或降 requests、污点→加 toleration、亲和性→节点加标签或放宽约束、存储→PV topology 对齐、端口冲突→改 hostPort 或用 Service 暴露。性能调优靠 percentageOfNodesToScore 和多 Profile。

## 实战场景

某金融平台日切（白天交易→夜间批处理）时，批量 Job Pod 大量 Pending。describe 显示全部是 `Insufficient cpu`。运营团队第一反应是加节点，但检查发现集群里 30% 的节点 CPU 才用了 15%——问题不是总容量不足，而是运维前一天对一批节点做了 `kubectl cordon` 维护，忘了 uncordon。把 cordoned 节点恢复后，所有 Job 立刻调度成功。节点 cordon 导致可调度容量缩小，Events 说 Insufficient cpu 是正确的——只是原因不是真缺资源，而是人为缩减了资源池。

## 常见追问

### 追问 1：percentageOfNodesToScore 设太小会有什么后果？

比如节点总数 1000，设 5% 意味着只随机评估约 50 个节点然后选最优。如果被跳过的 950 个里有配置好、镜像已缓存、资源更充裕的节点，Pod 可能被放到次优节点上。但调度的"够用"通常比"最优"更重要——生产里追求调度速度和吞吐，适度牺牲最优性是合理的。

### 追问 2：同一个 Pod 反复被调度又回退是怎么回事？

看 Events 里是否有 `Scheduled` 之后又 `Failed`。常见场景：调度器选了节点 A，Reserve 阶段成功了，但 Permit 或 PreBind 阶段因存储卷挂载失败导致回退；然后调度器又试节点 B，又失败。这通常跟 CSI 插件、节点磁盘满或网络分区有关，不是调度器逻辑问题。

### 追问 3：如何监控调度器健康状况？

关键指标：`scheduler_pending_pods`（积压量，需设告警）、`scheduler_scheduling_duration_seconds` 的 P99（延迟）、`scheduler_schedule_attempts_total`（失败 vs 成功比例）、`leader_election_master_status`（是否有活跃 leader）。部署 Prometheus + kube-state-metrics 可采集，建议设 Grafana 面板。

## 易错点

- cordon 节点后忘记 uncordon，看到 Pending 就加机器，造成资源浪费。
- 调度器配置改太激进（percentageOfNodesToScore 调极小 + 关太多 Score 插件），导致 Pod 分布严重不均衡。
- 把 Pod 启动慢归咎于调度慢——镜像拉取和应用启动在绑定之后由 kubelet 负责，不关 scheduler 的事。

## 相关命令 / 配置 / 示例

```bash
# 快速排查 Pending 的一站式命令
kubectl describe pod <pod> -n <ns> | sed -n '/Events:/,/^$/p'

# 批量看哪些节点被 cordon
kubectl get nodes -o json | jq '.items[] | select(.spec.unschedulable==true) | .metadata.name'

# 调度器指标（需 metrics-server + kube-state-metrics 或直接 scrape scheduler）
kubectl get --raw /metrics | grep scheduler_scheduling_duration

# percentageOfNodesToScore 调整示例（KubeSchedulerConfiguration）
# apiVersion: kubescheduler.config.k8s.io/v1
# kind: KubeSchedulerConfiguration
# percentageOfNodesToScore: 20
```
