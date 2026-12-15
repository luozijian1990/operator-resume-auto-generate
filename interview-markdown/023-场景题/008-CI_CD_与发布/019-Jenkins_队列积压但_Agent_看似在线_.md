# Jenkins 队列积压但 Agent 看似在线？

# 题目：Jenkins 队列积压但 Agent 看似在线？

## 使用说明

40 个动态 Agent、工作日早高峰 300 个 Job 并发触发，队列等待 P95 从 2 分钟升到 45 分钟，控制台却显示多数 Agent Online。回答重点不是罗列 Jenkins 概念，而是结合 label 可用池、executor 占用和动态 Agent 扩容条件建立假设，在"不能盲目提高 Controller executor"的约束下先止损、再定向扩容并验证恢复。

题目中的 Job 数、Agent 数、executor 数和等待时长均为构造条件，不代表固定生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.cicd-release，CI/CD 与发布）
- 技术主题：Jenkins 队列积压与 Agent 容量瓶颈
- 难度：中级
- 高频程度：中
- 适合岗位：DevOps 工程师 / Jenkins 管理员 / 发布工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"label 约束隐藏容量、长任务占用 executor、动态 Agent 扩容条件错误"等多个假设，独立确定证据优先级，并在"不能盲目提高 Controller executor、必须先恢复关键发布队列"的约束下完成在线止损、恢复和验证。

## 面试官考察点

- 是否理解 Agent "Online"与"可用"是两回事：没有目标 label 的 Agent 对对应 Job 来说等于不存在，executor 被占用时容量同样不可用。
- 是否能区分 label 不匹配、长任务占满 executor、动态 Agent 扩容条件错误三类假设，并给出低成本高解释力的取证顺序。
- 是否具备在业务约束下先止损（隔离长任务、暂停非关键 Job）、定向扩容再验证恢复的实践意识。

## 回答思路

1. 先确认影响面：哪些 Job 在排队、等待多久、是否集中在特定 label，关键发布队列受损到什么程度。
2. 建立可证伪假设：目标 label 可用 Agent 太少且 executor 被长任务占满；动态 Agent 扩容条件（云配额、空闲超时、实例上限）出错；Controller 自身 executor 满；观测口径问题。
3. 证据优先级：用队列/节点 API 核对 label 匹配数与 executor 占用，检查动态 Agent 扩缩容日志和最近变更，而不是先怀疑 SCM 或构建脚本。
4. 止损：暂停或降级非关键 Job，隔离长任务，避免继续堆占 executor。
5. 处置：为关键发布队列定向扩容目标 label 的 Agent，长任务移入专用 Agent 池，核对动态扩容条件。
6. 恢复验证：队列等待回落至基线、关键发布在 SLO 内完成、观察一个完整高峰窗口。
7. 根因与防复发：label 使用规范、长任务治理、队列 SLO 与告警、扩容条件复核。

## 标准答案

结论：多数 Agent Online 不代表容量够用。队列等待 P95 从 2 分钟升到 45 分钟而控制台 Agent 大多在线，说明问题大概率不在 Agent 进程存活，而在"可用容量"：Job 按 label 匹配 Agent，只有 8 个 Agent 带目标 label，其中 3 个 executor 被长任务占满，实际可用槽位远小于排队需求；动态 Agent 又没有按预期补足，300 个 Job 就越积越长。

### 1. 原理：Online 不等于可用

- Jenkins 调度器把 Job 放入队列后按 label 匹配 Agent，没有目标 label 的 Agent 对这批 Job 来说等于不存在。这是"看板显示多数 Agent Online，队列却不动"的核心机制。
- executor 是 Agent 上的执行槽位。长任务长时间占住 executor 时，Agent 显示 Online，但可用槽位为 0。
- 动态 Agent 只在满足触发条件时创建实例：label 匹配、空闲阈值、实例上限、云配额。任一条件错误都会导致"缺 Agent 但不扩容"。

### 2. 实战：取证

- 先量化影响面：排队 Job 数、等待时长分布、涉及哪些 label、关键发布队列是否受损。
- 核对可用池：按 label 列出 Online Agent 数量、总 executor 与空闲 executor——8 个目标 Agent、3 个 executor 被长任务占住，可用槽位立刻可见。
- 检查动态 Agent 扩容日志与云配额：创建请求是否发出、是否被拒绝或撞上限。
- 对齐时间线：队列上涨拐点与长任务开始时间、扩容条件变更、Job 触发量的关系。

### 3. 止损与处置

- 不能盲目提高 Controller executor：它只改变 Controller 侧调度并发，不改变 Agent 侧按 label 的可用容量，还会给单点 Controller 增加内存/CPU 压力。
- 先隔离长任务：暂停或延后非关键 Job，将已知长任务迁到独立 label 的专用 Agent 池，释放通用 executor。
- 定向扩容：为关键发布队列扩容带目标 label 的 Agent（先确认云配额），让排队最快回落。
- 修正动态 Agent 扩容条件：核对实例上限、空闲超时和 label 配置，按队列深度而不是固定实例数扩容。

### 4. 恢复验证与防复发

- 验证：队列等待 P95 回落到 2 分钟基线附近并保持；关键发布队列全部在 SLO 内完成；Agent 空闲率恢复正常；至少观察一个完整早高峰窗口。
- 根因：label 使用不规范导致可用池远小于预期，叠加长任务未隔离、动态 Agent 扩容条件错误。
- 放大因素：早高峰 300 个 Job 并发触发，容量缺口被集中放大。
- 防复发：建立队列等待 SLO 与告警、规划 label 与 Agent 池、隔离长任务、复核扩容条件并演练。

### 5. 注意事项

- 排队 Job 300 个、目标 Agent 8 个、被占 executor 3 个、等待 P95 2→45 分钟均为构造条件；真实处置以实际 Agent 数量、队列基线、插件配置和云配额为准。
- 不同 Agent 插件（Kubernetes、EC2、Docker 等）的扩容条件与参数名不同，落地前核验版本文档。

## 简短回答

Agent 都 Online 不等于容量够。调度器按 label 找 Agent：只有 8 个 Agent 有目标 label，其中 3 个 executor 被长任务占住，可用槽位很少；动态 Agent 又没按预期补上，300 个 Job 排队就越来越长。

先量化影响面，确认关键发布队列受损程度；再用队列/节点 API 核对 label 匹配数和 executor 占用、检查扩容日志。止损先隔离长任务、暂停非关键 Job；然后为关键队列定向扩容目标 label 的 Agent，核对云配额和扩容条件。不能盲目提高 Controller executor，那不解决 Agent 侧容量，反而压 Controller。

恢复标准：等待 P95 回到基线、关键发布在 SLO 内完成、观察一个完整高峰窗口。长期建队列 SLO、规范 label 与长任务隔离。

## 实战场景

### 环境

- Jenkins Controller 管理 40 个动态 Agent（模拟构造值：体现规模与扩容触发关系）。
- 工作日早上并发触发 300 个 Job（排队 Job 300 个，模拟构造值：衡量积压规模）。

### 异常现象

- 队列等待 P95 从 2 分钟升到 45 分钟（模拟构造值：判断紧急程度——远超基线，发布阻塞）。
- 控制台显示多数 Agent Online。

### 已知条件

- 只有 8 个 Agent 有目标 label（目标 Agent 8 个，模拟构造值：定位可用池——决定实际容量）。
- 其中 3 个 executor 被长任务占满（被占 executor 3 个，模拟构造值：解释容量为何不可用）。
- SCM 和制品仓库正常，Job 本身运行时间未明显增长。

### 排除条件

- SCM 和制品仓库正常，排除拉取/上传环节变慢。
- Job 本身运行时间未明显增长，排除构建内容变慢，问题集中在排队环节。

### 业务约束

- 不能盲目提高 Controller executor。
- 必须先恢复关键发布队列（决定止损与处置顺序）。

### 要求做出的处理判断

请说明如何判断可用容量瓶颈，如何隔离长任务、定向扩容目标 label 的 Agent，如何验证恢复，以及如何建立队列 SLO 防复发。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 排队 Job 300 个 | 模拟构造值 | 衡量积压规模，决定止损必须从调度侧开始。 |
| 目标 Agent 8 个 | 模拟构造值 | 定位可用池：40 个 Agent 中只有 8 个对这批 Job 可用。 |
| 被占 executor 3 个 | 模拟构造值 | 解释容量缺口：Online 但无可用槽位。 |
| 等待 P95 2→45 分钟 | 模拟构造值 | 判断紧急程度并衡量恢复效果。 |

这些数据只定义本题的诊断条件。真实处置必须以实际 Agent 配置、插件版本、云配额、队列基线和 SLO 为准。

## 常见追问

### 追问 1：为什么不能靠提高 Controller executor 解决？

Controller executor 决定 Controller 本身能同时调度多少个执行单元，不改变 Agent 侧按 label 匹配的可用容量。队列里的 Job 需要带目标 label 的 Agent，提高 Controller 并发不会让没有 label 的 Agent 变得可用，反而加剧 Controller 内存/CPU 压力，放大单点风险。

### 追问 2：动态 Agent 为什么没有自动扩容？

可能原因：扩容条件错误（label 不匹配、实例上限打满、空闲超时配置导致实例被缩掉）、云配额不足、插件触发逻辑故障、监控口径错误。需要查云插件日志里是否发出创建请求、是否被拒绝，以及实例数上限与当前存活数。

### 追问 3：长任务应该怎么隔离？

给长任务单独定义 label 和专用 Agent 池，不让它们占用通用 executor，同时设置超时保护。隔离前先确认长任务的运行时间分布和业务允许的等待时间，不能一刀切全部踢出。

### 追问 4：队列 SLO 怎么建？

以历史队列等待基线定义目标（如 P95 等待时长），配套告警、看板和对账：Job 排队超过阈值即告警；告警触发后先核对可用 executor、label 覆盖和动态扩容状态，再决定是否扩容。SLO 必须覆盖完整高峰窗口。

## 易错点

- 看到多数 Agent Online 就断定容量充足，忽略 label 不匹配导致可用池只有 8 个。
- 一遇到排队就直接提高 Controller executor，既不解决 Agent 容量，还增加 Controller 压力。
- 只盯总排队数，不看哪些 label 在排队、哪些 Job 是关键发布。
- 忽略长任务占 executor 的机制，扩容后发现新 Agent 也没有空槽。
- 不检查动态 Agent 扩容条件和云配额，以为"自动扩容会自己好"。

## 相关命令 / 配置 / 示例

```bash
# 查看排队 Job 及等待原因
curl -s 'http://<jenkins-host>/queue/api/json' | jq '.items[].why'

# 查看节点 label、总/空闲 executor
curl -s 'http://<jenkins-host>/computer/api/json' | jq '.computer[] | {displayName, offline, numExecutors, idle}'
```

```groovy
// Script Console：按 label 统计 Agent 数与空闲 executor 数
Jenkins.instance.nodes.each { n ->
  def labels = n.getAssignedLabels().collect { it.getName() }
  def idle = n.getExecutorCount() - n.getExecutors().count { it.isBusy() }
  println "${n.getDisplayName()} labels=${labels} idleExecutors=${idle}"
}
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：调度决策 / 状态变化
- 动画说明：可以演示队列中 Job 按 label 匹配 Agent 的过程：8 个目标 Agent 中 3 个 executor 被长任务占满、可用槽位为 0、Job 持续排队；定向扩容后新 Agent 上线、队列回落的状态链。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
