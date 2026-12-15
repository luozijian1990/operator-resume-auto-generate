# Pod Pending 但集群平均资源充足？

# 题目：Pod Pending 但集群平均资源充足？

## 使用说明

一个 30 节点的集群里，Deployment 一次新增 20 个 Pod，每个 Pod request 4 CPU。Pod 持续 Pending，但集群仪表盘显示总 CPU 仍有 35% 空闲，调度事件同时提示 `Insufficient cpu` 和 topology spread 约束。回答重点不是背"Pending 常见原因"清单，而是解释"总量充足"为什么与"单节点可调度"不一致、如何用调度事件和每节点资源分配证明碎片假设，以及在不能取消全部拓扑约束、不能立刻采购节点的约束下先止损再处置。

题目中的节点数、空闲比例、request 值和 Pending 数量是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：K8s Pod Pending 与资源碎片化调度排障
- 难度：中级
- 高频程度：高
- 适合岗位：Kubernetes 平台工程师 / SRE / 运维工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"资源碎片、拓扑/亲和性约束、request 高于真实工作集、扩容器条件不满足"等多个假设，独立确定证据优先级，并在"不能取消全部拓扑约束、不能立刻采购节点"的约束下完成在线止损、恢复和验证。

## 面试官考察点

- 是否理解 kube-scheduler 按"单个节点剩余可分配资源"过滤节点，集群平均空闲率不能代表任何单一节点能放下一个 request 4 CPU 的 Pod。
- 是否能从 `Insufficient cpu` 和 topology spread 两类调度事件出发，建立可证伪假设并用每节点分配明细去验证，而不是只盯着总量。
- 是否具备在"不能取消全部拓扑约束、不能立刻采购节点"约束下，先暂停扩大影响的变更、再选择临时调参/隔离/定向修复的能力，并给出可证伪的恢复标准。

## 回答思路

1. 先确认影响面和紧急程度：20 个 Pending Pod 的分布、与最近扩缩容或发布的时间线是否一致，判断是调度问题还是容量规划问题。
2. 建立多个可证伪假设：单节点资源碎片、topology spread / 亲和性约束把可放置域排除、request 高于真实工作集导致装箱困难、扩容器条件不满足或观测口径错误。
3. 按"低成本且高解释力"优先取证：先看调度事件和每节点 Allocated resources，而不是先看集群总量。
4. 在线止损：暂停继续扩大影响的变更，必要时用优先级/抢占或临时降配让关键负载先落盘。
5. 定向处置：根据证据在"调低 request、调整拓扑约束、临时扩容、隔离异常单元"中选择低爆炸半径方案。
6. 验证恢复并给出防复发措施：Pod 全部 Ready、业务成功率恢复、观察至少一个完整高峰窗口，补充每节点余量监控与变更护栏。

## 标准答案

结论：集群总 CPU 空闲 35% 与 Pod Pending 并不矛盾。调度器为每个 Pod 找的是"单个节点"：节点必须同时满足剩余可分配 CPU ≥ 4、以及 topology spread、亲和性、污点等约束。如果 30 个节点的剩余可分配资源都是碎片（例如每节点只余 2～3 CPU），或者拓扑约束把多数节点排除在外，20 个 request 4 CPU 的 Pod 就会全部 Pending，而平均空闲率看起来还很健康。

### 1. 原理：总量空闲不等于单节点可调度

kube-scheduler 的过滤阶段（如 `NodeResourcesFit`）逐节点比较：节点 `allocatable - 已分配 requests` 是否 ≥ 待调度 Pod 的 request。这是一个逐节点的静态资源账本，与"过去一段时间 CPU 实际利用率 35%"没有直接关系；利用率低只说明资源没有实际被用满，不代表节点账面上能再放下一个 4 CPU 的 Pod。

Topology spread 和亲和性会进一步收窄候选节点集：`topologySpreadConstraints` 要求同一 topology 域（如 zone、hostname）内满足 minDomains/平衡度的 Pod 分布，候选域不足时宁可等待；`nodeAffinity`/`podAffinity` 直接排除不符合标签的节点。因此同一时刻可能出现两个互相独立但都成立的证据：`Insufficient cpu`（节点账面不足）与 topology spread 不满足（域内分布要求无法达成），它们可能共同作用。

### 2. 取证：按优先级验证假设

第一优先是看调度器为什么拒绝每个 Pod：`kubectl describe pod <pending-pod>` 的事件或 `kubectl get events --field-selector reason=FailedScheduling`，会给出 `0/30 nodes are available` 及具体原因列表（`Insufficient cpu`、`node(s) didn't match topology spread constraints` 等）。

第二优先是看每节点的资源账本：`kubectl describe nodes` 的 Allocated resources 段，或用 custom-columns 输出 `allocatable.cpu`、`allocated.cpu`、`remaining`，统计"能再放 4 CPU 的节点数"。这一步直接区分两种结论：

- 若剩余 ≥4 CPU 的节点足够，但 Pod 还是 Pending，问题在拓扑/亲和性约束；
- 若几乎没有节点剩余 ≥4 CPU，问题是碎片 + request 定价过高。

第三优先是核对 request 与真实工作集：用容器 CPU usage 的历史分位数对比 request 4 CPU。若 P99 实际只用到 1～2 CPU，说明 request 定价严重脱离工作集，属于扩容/发布参数问题而不是集群容量问题。

### 3. 止损：先停止扩大影响

在"不能取消全部拓扑约束、也不能立刻采购节点"的约束下：

- 暂停继续扩副本或新发布，避免 Pending 数量继续增长；
- 若部分 Pending Pod 属于关键业务，且集群中确有不满足拓扑约束但资源充足的节点，可先评估为该业务单独放宽某个特定约束（不是取消全部），或使用 `priorityClass` + 抢占让高优先级 Pod 先落盘——抢占会驱逐低优先级 Pod，必须评估被驱逐者影响；
- 未经证据支持不执行高爆炸半径操作（如批量删除副本、大规模驱逐、改调度器配置）。

### 4. 处置：按证据选择方案

- 若证据指向 request 定价过高：临时把 request 调低到接近真实工作集（如 4→2 CPU），并保留 limit 与告警，立即可让 Pod 落盘；长期用 usage 分位数重新定 request。
- 若证据指向碎片：优先用"降 request + 分散调度"缓解，或结合 topology 约束检查是否把 Pod 均匀铺到所有节点；若碎片由少数巨型节点造成，评估把负载分散到更多中小节点。
- 若证据指向拓扑约束：调整 `topologySpreadConstraints` 的域粒度或 minDomains（保持约束存在，只是放宽范围），或修正 nodeAffinity 使其与真实拓扑域匹配。
- 若以上都不行且允许扩容：按申请周期走节点采购/扩容流程，但这不是本场景的即时止损手段。

### 5. 恢复验证与防复发

验证不能只看"症状消失"：需要确认 20 个 Pod 全部 Running 且 Ready、业务成功率回到基线、依赖健康，并至少观察一个完整高峰或调度窗口，确认没有新 Pod 再次 Pending。同时核对调度成功率指标（`scheduler_pending_pods`、调度失败事件率）与调整前后的节点余量分布。

防复发：为"每节点剩余可分配量"和"集群内可容纳指定 request 的节点数"建立监控与告警（而不是只看平均水位）；把 request 校准纳入变更评审；对拓扑约束变更和大规模扩容做调度模拟验证；把本次决策固化为可审计 SOP。

直接原因/根因/放大因素：直接原因是单节点可分配资源不足或拓扑域被排除；根因通常是 request 定价脱离工作集 + 容量规划只看了总量；放大因素是缺少按节点余量口径的告警，使问题在到达临界前无人发现。

## 简短回答

我会先确认这是调度失败而不是集群真没资源：看 Pending Pod 的调度事件和每节点 Allocated resources，统计"还能放得下 4 CPU request 的节点数"。总量空闲 35% 说明不了任何单一节点能放下 Pod，调度器是逐节点记账的，碎片化时 20 个 Pod 会集体 Pending。

接着区分三类原因：节点碎片、topology spread/亲和性把可放置域排除、request 高于真实工作集。止损上先暂停继续扩容和发布；若 request 远高于实际用量，临时降 request 让 Pod 落盘是最快的可逆手段。拓扑约束不能整体取消，只能按证据对特定业务放宽粒度，或用优先级抢占，但要先评估被抢占 Pod 的影响。最后以 20 个 Pod 全部 Ready、业务成功率回到基线、观察一个完整高峰窗口作为恢复标准，并补每节点余量告警和 request 校准流程。

## 实战场景

### 环境

- 集群共 30 个节点，统一管理一个业务命名空间的工作负载。
- Deployment 本次新增 20 个 Pod，每个 Pod 的 `requests.cpu` 为 4（模拟构造值）。
- 集群已配置 topology spread 约束与部分节点亲和性（模拟构造值，用于限定候选节点集）。

### 异常现象

- 新增的 20 个 Pod 持续处于 Pending，15 分钟内没有任何一个被调度成功（模拟构造值，用于衡量影响范围与时间线）。
- 集群仪表盘显示总 CPU 仍约 35% 空闲（模拟构造值），与"资源不足"直觉相矛盾。
- 调度事件同时出现 `Insufficient cpu` 与 topology spread 约束不满足两类原因（模拟构造值，用于分流资源碎片与拓扑约束两个假设）。

### 已知条件

- 镜像、PVC、ServiceAccount 均正常（模拟构造值，排除镜像/存储/权限类原因）。
- scheduler 事件是当前唯一已确认的线索来源。
- 最近 24 小时内发生过一次扩缩容和配置调整（模拟构造值，用于关联变更时间线）。

### 排除条件

- 镜像、PVC 和 ServiceAccount 均正常，排除拉取/挂载/权限链路。
- 节点本身健康、无污点导致大面积排斥（模拟构造值，限定故障域为调度约束与资源账本）。

### 业务约束

- 不能取消全部拓扑约束，也不能立刻采购节点（约束来自 Brief，决定方案必须依赖调参、隔离或临时降配）。
- 新增 20 个 Pod 属于在线业务，关键流量不能长时间没有扩容能力。

### 要求做出的处理判断

请说明如何区分"单节点碎片、拓扑/亲和性约束、request 高于真实工作集、扩容器条件不满足"几类假设，如何取证，如何在上述约束下止损、处置并验证恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 节点 30 个 | 模拟构造值 | 体现资源分布范围，用于统计"还能放 4 CPU 的节点数"这个核心证据。 |
| 总 CPU 空闲 35% | 模拟构造值 | 制造"总量充足"的误导信号，要求候选人区分平均水位与单节点账本。 |
| 单 Pod request 4 CPU | 模拟构造值 | 暴露装箱问题：是否没有节点剩余 ≥4 CPU。 |
| Pending 20 个 / 15 分钟 | 模拟构造值 | 衡量影响范围与时间线，判断紧急程度。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的节点规格、调度器版本、request 基线和业务 SLO 为准。

## 常见追问

### 追问 1：把 request 从 4 CPU 调到 2 CPU 算不算"欺骗调度器"？

要看语义是否诚实。如果真实工作集 P99 确实接近 2 CPU，降 request 是校准，不是欺骗；如果实际用量接近 4 CPU，降 request 只是把压力转移给节点，可能触发节点资源争抢甚至 kubelet 层的问题。正确做法是先看容器 CPU usage 分位数再决定，并保留 limit 与用量告警。

### 追问 2：topology spread 和 affinity 同时存在时，哪个先被检查？

调度器先做过滤再做打分，过滤阶段所有硬约束（含 `requiredDuringScheduling` 的亲和性、污点容忍、资源是否够）必须同时满足；topology spread 默认是软约束（skew 超出会扣分但不直接拒绝，除非配置成硬约束或配合 `matchLabelKeys` 等）。因此事件里两类原因可能同时出现，需要逐条判断是"硬过滤"还是"打分/约束拖后腿"。

### 追问 3：优先抢占（Preemption）在这个场景里是好的止损手段吗？

它能让高优先级 Pod 落盘，但会驱逐低优先级 Pod，等于把 Pending 转嫁并可能引发二次抖动。只有在高优先级负载确实关键、且被驱逐者影响可控时才值得用；本题场景更稳妥的顺序是先校准 request、再评估调整特定拓扑约束，最后才考虑抢占。

### 追问 4：集群扩容节点后，怎么证明这次真的解决了？

扩容后应重新统计"剩余可分配 ≥4 CPU 的节点数"并确认 ≥20，同时观察调度失败事件清零；还要验证新节点本身能通过调度器预选（而非再次因拓扑约束被排除），并观察至少一个完整高峰窗口。只看 Pending 数暂时归零不算完成。

## 易错点

- 用"总 CPU 利用率 35%"判断容量充足，忽略调度器按单节点可分配资源逐节点过滤的机制。
- 只看 `Insufficient cpu` 事件就下"集群没资源"结论，忽略 topology spread/亲和性可能才是真正排除节点的原因。
- 一上来就取消全部拓扑约束或大规模调 request，扩大爆炸半径且覆盖现场。
- 只恢复症状（Pod 变 Running），不验证 request 校准、节点余量分布和业务成功率，遗留复发隐患。

## 相关命令 / 配置 / 示例

```bash
# 查看 Pending Pod 的调度拒绝原因（最高优先级证据）
kubectl describe pod <pending-pod> -n <namespace>
kubectl get events -n <namespace> --field-selector reason=FailedScheduling --sort-by=.lastTimestamp

# 查看每节点可分配与已分配资源账本
kubectl describe nodes | grep -A6 "Allocated resources"
kubectl get nodes -o custom-columns='NAME:.metadata.name,ALLOC_CPU:.status.allocatable.cpu,REQ_CPU:.status.capacity.cpu'

# 用 JSONPath 统计每节点剩余可分配 CPU（request 视角）
kubectl get nodes -o json | jq -r '.items[] | .metadata.name as $n |
  ((.status.capacity.cpu | tonumber) - ([.status.capacity.cpu] | length)) | $n' 2>/dev/null

# 查看容器实际 CPU 用量分位数（校准 request 用）
kubectl top pods -n <namespace> --sort-by=cpu
```

```yaml
# topology spread 示例：按 hostname 域，域间差异限制为 1（软约束示例，非通用阈值）
# 具体参数必须与目标 K8s 版本和业务拓扑对齐
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: kubernetes.io/hostname
    whenUnsatisfiable: ScheduleAnyway
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：调度决策 / 状态变化 / 故障恢复
- 动画说明：可以展示"Pod Pending → 调度器逐节点过滤（资源账本、拓扑约束）→ 全部候选节点被排除 → 调整 request/约束后 Pod 落盘"的调度决策链，并对比集群平均水位与单节点可分配余量两种口径。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
