# Controller Manager Leader Election 反复切换？

# 题目：Controller Manager Leader Election 反复切换？

## 使用说明

控制面三个 kube-controller-manager / kube-scheduler 实例分布在不同节点、均存活无重启；30 分钟内 leader 切换 9 次、Lease 更新 P99 约 6s，两个实例 CPU throttling 约 28% 和 21%、控制循环队列从 0 涨到 14k，而 etcd 与 API Server 正常、实例时钟待核实。回答重点不是背诵 leader election 参数，而是先核对切换时间与各实例 throttling、时钟的关联，再让健康实例稳定持有租约，同时保证队列尽快消化。

题目中的 leader 切换次数、Lease 更新 P99、CPU throttling 比例、队列深度和观察窗口是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：Kubernetes 控制面组件 leader election 抖动与 CPU starvation 排查
- 难度：高级
- 高频程度：中
- 适合岗位：SRE / 云原生运维 / DevOps / 平台工程师
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要在“副本存活、etcd 正常”的表象下，识别 CPU throttling、时钟偏移、续约超时与 leader 切换之间的因果链，区分“提高租约”这类掩盖手段与“保证实例 CPU”这类根因处置，并评估 Endpoint/Node 控制循环停摆对集群的级联影响后再安全止损。

## 面试官考察点

- 是否理解 leader election 基于 Lease 续约的“抢锁”语义，与 etcd Raft 投票选举的区别。
- 是否理解续约超时的两类成因：实例自己来不及续约（CPU starvation、GC、时钟）与请求链路变慢（APIServer、网络、etcd），并知道如何用证据区分。
- 是否理解 CPU throttling 对控制面组件的破坏力：控制循环看似活着，实际续约和 reconcile 都断断续续。
- 是否能解释为什么单纯调大 `--leader-elect-lease-duration` 只是推迟切换，而不是消除根因。
- 是否具备在多个实例同时竞争时，先把一个实例保护为稳定 leader 的处置能力。

## 回答思路

1. 先确认切换模式：9 次/30 分钟的切换是否有规律，新 leader 是否每次都不同，还是集中在两个实例之间反复。
2. 对齐时间线：Lease 更新 P99 6s、实例 CPU throttling 28%、控制循环队列 0→14k 的起止时间关系。
3. 区分“续约慢”的三种可能：实例 CPU 受限、时钟偏移导致租约判断错误、到 API Server 的请求链路变慢。
4. 取证顺序：实例 throttle 指标、Lease 对象事件与 renewTime、节点时钟同步状态、API Server 侧该组件的请求延迟。
5. 止损：给当前 leader 实例保证 CPU（提高 limit / 降低同节点竞争）或摘除异常实例，先稳定单一 leader。
6. 验证：30 分钟窗口内无切换、Lease 更新 P99 回落、控制循环队列清空、Endpoint/Node 更新恢复正常。

## 标准答案

### 1. 先确认影响面和紧急程度

第一步是量化影响：leader 每次切换都会让所有控制器重新选举和重建工作状态，切换窗口内 Deployment、Endpoint、Node 等控制循环全部停摆。9 次/30 分钟的切换意味着集群自愈能力长期处于断续状态，任何新发布、故障恢复都会被拖慢。控制循环队列从 0 涨到 14k 说明 reconcile 已经大量积压，积压本身又会加剧恢复时的 CPU 消耗。

紧急度：高。虽然业务 Pod 可能仍在运行，但控制面的“稳定大脑”已经失效，必须尽快恢复单一稳定 leader。

### 2. 建立多个可证伪假设

**假设 A：实例 CPU starvation。** 实例 CPU throttling 28% 说明该实例被 cgroup 限制频繁打满。续约 goroutine 得不到 CPU 时间，Lease 更新延迟到 P99 6s，超过租约窗口后其他实例抢锁，形成切换。这与“实例存活但时停时走”完全吻合。

**假设 B：时钟问题。** 节点时钟偏移（NTP 失效）会导致租约到期判断错误：实例以为自己还有时间，实际 Lease 已过期；或误判他人过期而提前抢锁。时钟偏移还可能造成多个实例同时认为自己应成为 leader。

**假设 C：续约请求链路变慢。** 虽然 etcd 延迟正常，但 APIServer 到该组件的请求路径（网络、APIServer 前段）可能间歇性变慢，导致续约请求超时。需要 API Server 侧请求延迟和实例网络指标验证。

三者可以叠加：CPU starvation 是主因时，切换后新 leader 同样受限，就会形成“每几分钟换一次”的循环。

### 3. 按风险、概率和验证成本排证据优先级

1. 实例 CPU throttling 指标：成本最低，直接验证假设 A。
2. Lease 对象事件与 renewTime 序列：看续约间隔分布，判断是“续约延迟”还是“请求失败”。
3. 节点时钟同步状态与漂移记录：验证假设 B。
4. API Server 侧该组件的请求 P99 与错误率：验证假设 C。
5. 实例所在节点的 CPU 竞争状况（邻居 Pod、节点超卖）：解释 throttling 的来源。

### 4. 获取能区分假设的证据

- 如果 throttle 28% 与切换时间点强相关，且 Lease renewTime 在切换前出现超过租约窗口的间隔 → 支持假设 A。
- 如果节点时钟漂移超过租约窗口的显著比例，或 NTP 日志显示长期失步 → 支持假设 B。
- 如果 API Server 侧请求延迟正常、无 5xx，且实例网络指标无丢包 → 排除假设 C。
- 如果三个实例的 throttle 水平不同，而切换总是发生在 throttle 最高的实例持有租约期间 → 进一步支持 A。
- 如果切换与业务发布（新控制器加载大量对象）同步，说明是瞬时 CPU 尖峰触发的续约失败。

### 5. 在业务约束内止损与恢复

约束是“不能只提高租约掩盖问题”。正确顺序：

- 先稳定单一 leader：临时给当前 leader 实例提高 CPU limit（或将其迁移到负载更低的节点），消除 throttling；如果提高资源不可行，先摘除一个行为异常的实例，让剩余实例稳定竞争出唯一 leader。
- 冻结新的控制器或大规模对象变更，避免瞬时 CPU 尖峰再次打断续约。
- 检查所有实例的资源 request/limit 是否低于控制面规模要求，评估同节点竞争 Pod 的迁移。
- 只有在确认资源与时钟都恢复后，才讨论是否微调租约参数，且调整前要理解：更长租约意味着真故障时接管更慢。

### 6. 验证服务、数据和依赖恢复

- 30 分钟观察窗口内 leader 切换为 0。
- Lease 更新 P99 回落到租约窗口的安全余量内（远低于租约时长）。
- 控制循环队列从 14k 持续下降直至清空，Endpoint/Node 更新恢复正常节奏。
- 业务层面验证：新建 Deployment、Service 变更、节点状态刷新均能按时生效。

### 7. 区分直接原因、根因和放大因素

- 直接原因：leader 无法在租约窗口内完成 Lease 续约，其他实例抢锁导致切换。
- 根因：实例 CPU limit 过低 / 节点超卖导致持续 throttling（若证据支持假设 A）。
- 放大因素：控制循环队列积压 14k 让每次切换后的恢复成本更高；切换本身产生的 reconcile 突发又进一步消耗 CPU，形成恶性循环。

### 8. 防复发

- 为控制面组件建立资源基线：按集群规模设定 request/limit，并监控 throttling 指标告警。
- 控制面组件与高波动业务 Pod 分节点部署，避免同节点 CPU 竞争。
- 把 leader 切换次数、Lease 更新 P99、reconcile 队列深度纳入统一监控。
- 节点时钟同步纳入巡检，定期验证 NTP 状态。
- 任何租约参数调整都必须配套故障接管演练，验证真故障下的切换时间。

## 简短回答

我不会调大租约了事，那只是把切换周期拉长，CPU 受限时照样会切换。先看三个证据：实例 throttle 28%、Lease 更新 P99 6s、切换时间点是否对齐；再排除时钟偏移和请求链路问题。

如果 throttle 是主因，先给当前 leader 提高 CPU limit 或迁移到空闲节点，稳住单一 leader；冻结大变更防止 CPU 尖峰；等切换归零、队列清空后，再做资源基线治理。租约参数只在资源恢复后按接管演练结果微调。

## 实战场景

### 环境

- Kubernetes 集群控制面运行多副本 kube-controller-manager 与 kube-scheduler，通过 Lease 做 leader election。
- 三个控制器实例部署在不同控制面节点上，均存活、无重启。
- 集群规模中等，控制器管理 Endpoint、Node 等核心对象。

### 异常现象

- 30 分钟内 leader 切换 9 次，Endpoints / Node 控制循环时停时走。
- Lease 更新 P99 延迟约 6s，接近租约窗口。
- 其中两个实例 CPU throttling 分别约 28% 和 21%。
- 控制循环队列深度从 0 涨到 14k，reconcile 大量积压。

### 已知条件

- etcd 集群延迟正常，无 leader 切换、无 NOSPACE。
- API Server 侧对控制器组件的请求 P99 正常，无 5xx。
- 三个实例所在节点的时钟同步状态待核实。
- 近期没有控制面版本升级，但业务 Pod 调度密度上升。

### 排除条件

- 副本均存活，排除“实例死亡导致切换”的简单假设，但不排除“存活但无法及时续约”。
- etcd 与 API Server 指标正常，降低请求链路变慢的权重，但不能完全排除网络间歇性抖动。
- 时钟同步状态未核实前，不能排除时钟假设。

### 业务约束

- 不能只通过调大 `--leader-elect-lease-duration` 掩盖问题。
- 不能同时摘除多个实例，任何时刻要保证至少一个实例可以稳定持有租约。
- 控制循环积压不能通过清空队列来“解决”，必须让 reconcile 自然收敛。

### 要求做出的处理判断

请说明：如何区分 CPU starvation、时钟偏移和请求链路变慢三类假设；先保护哪个实例成为稳定 leader；如何验证切换停止与队列清空；长期如何防复发。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| leader 切换 9 次 / 30 分钟 | 构造条件 | 量化控制面不稳定程度，并用于与续约异常时间点对齐。 |
| Lease 更新 P99 6s | 构造条件 | 与租约窗口比较，判断续约是否在危险区间，是核心证据。 |
| 实例 CPU throttling 28% | 构造条件 | 直接支撑 CPU starvation 假设，与切换时间相关性是关键。 |
| 控制循环队列 0 → 14k | 构造条件 | 量化切换造成的 reconcile 积压与恢复成本，是放大因素。 |
| etcd / API Server 正常 + 实例均存活 | 构造条件 | 排除存储与请求链路主假设，把嫌疑集中到实例自身。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的配置、版本、监控口径、历史基线和业务 SLO 为准，不能把题中的数值当成通用生产阈值。

## 常见追问

### 追问 1：把 `--leader-elect-lease-duration` 从 15s 调到 60s 有什么问题？

它让续约窗口更宽，CPU 抖动时更不容易误切换，但代价是：真故障（实例挂死、节点失联）发生时，其他实例要等更久才能接管，控制面停摆时间被拉长。它没有消除 throttling 根因，只是把“频繁小切换”换成“偶尔长停摆”。只有资源治理完成后，才按故障接管演练的实测结果微调该参数。

### 追问 2：CPU throttling 28% 是怎么影响 Lease 续约的？

throttling 说明实例被 cgroup 的 CPU 配额反复限速。续约 goroutine 到点要发起请求时拿不到 CPU，续约时间被拖长；当某次续约间隔超过租约窗口，其他实例就认为 leader 失联并抢锁。控制循环队列 14k 积压会进一步消耗 CPU，加剧 throttle，形成“越忙越抢不到 CPU”的恶性循环。

### 追问 3：时钟偏移为什么会导致反复切换？

leader election 依赖时间判断租约是否过期。如果持有租约的节点时钟比真实时间慢，它可能超时了才续约；如果其他节点时钟快，可能提前认为租约过期而抢锁。多个节点时钟不一致时，会出现“大家都觉得别人过期”的抢锁循环。所以要核查 NTP 状态，而不是默认时钟正确。

### 追问 4：能不能直接把控制循环队列清空？

不能。队列里是待 reconcile 的对象 key，清空意味着这些对象的状态漂移不会被纠正，Endpoint/Node 更新会永久丢失，属于“把症状删掉”。正确做法是恢复 leader 稳定后让 reconcile 自然收敛，必要时临时提高 worker 并行度，但必须确认 CPU 余量足够，否则又会触发 throttle。

## 易错点

- 看到实例都存活就认为 leader election 没问题，忽略“存活不等于能按时续约”。
- 一上来调大租约参数，把根因掩盖成更长的切换周期。
- 只查 etcd 和 API Server，不查实例自身的 CPU throttle 与节点时钟。
- 同时摘除多个实例或重启全部控制面组件，制造更长的无主窗口。
- 把队列积压当成独立故障去清空，而不是当作切换的结果去收敛。
- 恢复后不验证 Endpoint/Node 控制循环的实际更新效果，只看切换次数归零。

## 相关命令 / 配置 / 示例

```bash
# 查看 leader election Lease 与续约时间
kubectl get lease -n kube-system

# 查看 Lease 详情，观察 renewTime 推进间隔
kubectl describe lease <controller-lease-name> -n kube-system

# 观察控制器实例的 CPU 受限情况（Prometheus 查询示例，按实际监控系统调整）
# container_cpu_cfs_throttled_seconds_total{namespace="kube-system", container="controller-manager"}

# 查看控制面组件日志中的 leader election 记录
kubectl logs -n kube-system <controller-manager-pod> | grep -iE "leader|lease|renew" | tail -n 30

# 核查节点时钟同步状态
timedatectl status
chronyc tracking
```

```text
# leader election 参数示例（默认值随版本变化，调整前必须验证并配套接管演练）
# --leader-elect=true
# --leader-elect-lease-duration=15s
# --leader-elect-renew-deadline=10s
# --leader-elect-retry-period=2s
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 协议交互 / 故障恢复
- 动画说明：可以展示“leader 实例 CPU throttle → 续约间隔超过租约窗口 → 其他实例抢锁成功 → 控制器停摆、队列积压 → 新 leader 同样受限 → 循环切换”的恶性循环，以及“提高 CPU limit / 迁移实例后单 leader 稳定、队列清空”的恢复路径。

## Desktop 复用说明

Desktop 可以把元信息、考察点、标准答案八步推理链、简短回答、实战场景六要素、数据与阈值说明表、常见追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
