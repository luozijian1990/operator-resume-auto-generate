# Agent 并行工具调用的成本如何统计，并避免消息重复和缓存误判？

# 题目：Agent 并行工具调用的成本如何统计，并避免消息重复和缓存误判？

## 使用说明

本题考察 Agent 并行工具调用的成本统计与消息治理：以结果消息为计量口径、按消息 ID 去重并行调用、失败也记账、缓存 token 区分 creation 与 read。回答重点是讲清去重与计费口径的关系，以及预算失败、子代理归因等统计陷阱。适合中级岗位，要求候选人能把成本观察变成可告警的治理指标。

## 元信息

- 分类目录：vibe-coding
- 技术主题：Agent 成本计量 / 用量口径与失败归因
- 难度：中级
- 高频程度：中
- 适合岗位：运维 / SRE / DevOps / 平台工程
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要建立可信的成本统计口径，处理"并行工具调用导致消息 ID 重复"这类不完整信号并设计去重规则，同时区分缓存读写 token 与真实新消耗；属于独立设计计量口径与容量边界判断，不涉及跨系统架构决策，定级中级。

## 面试官考察点

- 候选人是否理解成本统计的权威口径——每次 query() 的 ResultMessage 及 total_cost_usd，session 级成本需要自行累计。
- 候选人是否知道并行工具调用会共享 message ID，逐条累加会重复计数，以及如何按 ID 去重。
- 候选人是否能正确处理失败调用的成本（失败前已消耗 token）和缓存 token 的区分（cache_creation / cache_read），避免把缓存命中误判为成本异常。

## 回答思路

1. 先给出明确结论：以 ResultMessage 为计量单元，按 message ID 去重，失败也记账，缓存 token 单独口径。
2. 解释核心原理：query() 与 session 的粒度差异、并行工具调用为何产生同 ID 的多条消息、缓存 token 的含义。
3. 结合生产环境：平台层统一记账、长会话成本累计、预算阈值与告警。
4. 补充边界条件：Python 与 TypeScript 的粒度差异、子代理与多模型的 per-model usage、版本敏感行为以官方文档为准。

## 标准答案

先说结论：Agent 成本的权威口径是每次 query() 调用结束时的 ResultMessage，其中的 total_cost_usd 是这次调用的权威成本。围绕它建四个规则：按 message ID 去重、失败调用也记账、缓存 token 单独统计、session 级成本由平台自行累计。这四条规则直接决定你的成本账单是可信的还是虚高的。

原理层面，有几个粒度概念必须先分清。第一，成本统计单位是 query() 调用，不是整个 session 自动累计——一个会话里调了三次 query()，就需要自己把三个 ResultMessage 的成本加起来。第二，Python 和 TypeScript 暴露的粒度不同：Python 重点看 ResultMessage 的最终累计（total_cost_usd 和 usage），TypeScript 还能在 assistant message 层面看到每一步的 usage。第三，并行工具调用会带来消息重复：多个 assistant message 可能共享同一个 message ID，如果逐条累加 usage，同一个模型的同一批 token 会被统计多次——必须按 message.message.id 去重后再累计。第四，失败调用同样消耗成本：结果是 error 时仍要读 total_cost_usd，因为失败前已经烧掉了 token，而且这类失败成本是成本归因的重要输入（结合 stop_reason 和错误 subtype 判断是截断、拒绝还是执行失败）。

缓存 token 是最容易误判的地方。SDK 会自动使用 prompt caching，usage 里会分别出现 cache_creation_input_tokens 和 cache_read_input_tokens。要区分三种语义：cache_creation 是"这次写入缓存"的新成本，cache_read 是"命中缓存"的折扣成本，两者都不等于重复消费。误判的典型场景是：看到某次调用的输入 token 突增，以为是 Agent 重复读取文件，其实是缓存重建或缓存失效；或者把 cache_read 当作真实新消耗计入成本，高估了边际成本。正确做法是把缓存命中率单独做成监控指标——命中率高说明上下文复用得好，是成本优化信号，不是账单异常。

口径之外还要处理几个易被忽略的坑。第一，去重粒度：按 message.id 去重时，注意并行调用共享的是消息级 ID，而工具调用还有自己的 tool_use_id——拿错 ID 去重会漏掉真正需要合并的对象。第二，usage 出现在哪条消息上：流式过程中同 ID 消息会出现多次，usage 通常挂在完整消息上，去重时如果只保留第一条、丢掉带 usage 的那条，账单会直接缺一块；稳妥做法是对同一 ID 组只计一次、但取组内带 usage 的版本。第三，预算类失败也是成本信号：error_max_budget_usd 这类结果不仅该记账，还应该按会话聚合监控，作为"任务超支"的治理输入。第四，子代理与多模型场景：usage 按模型拆分（per-model usage），子代理的消耗出现在 SubagentStop 相关的数据结构里，做成本归因时必须把这些单独拎出来，否则全部摊到主模型头上。最后，把这些口径做成平台层的统一计费组件，而不是散落在各业务代码里，改口径才改得动。

监控指标按这四个口径设计：单任务成本（按 session 聚合）、单模型成本（per-model usage）、缓存命中率（read 与 creation 的比值）、失败成本占比（error 结果的成本占总量比例）。告警阈值不要写死通用值，按各自任务的基线加任务量系数设定，先跑几周基线再定 SLO；阈值本身也要随模型版本与 prompt 模板变更重新校准。

实战中，建议平台层统一处理 ResultMessage 做计费：长会话的成本容易被低估，因为它分散在多次 query() 里，必须按 session 维度累计；子代理和多模型场景要看 per-model usage，才能把成本归因到具体代理与模型；对高成本任务设置预算阈值（如单任务美元上限）并在接近时告警。最后提醒：usage 字段结构、缓存 token 的暴露方式、消息 ID 去重规则都是版本敏感行为，升级 SDK 后要重新校验口径，以官方文档为准。

## 简短回答

成本以每次 query() 的 ResultMessage.total_cost_usd 为权威口径，session 级自己累计。三个关键点：并行工具调用时多个 assistant message 共享同一 message ID，逐条累加会重复计数，必须按 ID 去重；失败调用也要记账，失败前已消耗 token；缓存 token 分 cache_creation 和 cache_read 两类，命中是折扣不是重复消费，单独监控命中率。Python 看最终累计，TypeScript 可看每步 per-model usage，子代理和多模型场景要按模型归因。

## 实战场景

场景：平台的成本看板显示某批巡检任务日成本异常飙升（示意数值：单日成本从约 20 美元涨到约 80 美元），但任务量只增加了约 15%。

- 现象：成本看板显示单日成本从约 20 美元跳到约 80 美元（示意数值），任务量只增加约 15%；账单上输入 token 暴增，运维第一反应是 Agent 在重复读取文件，准备收紧工具权限。
- 如何判断：先审计统计口径，发现 TypeScript 侧对并行工具调用逐条累加 assistant message 的 usage、没有按 message ID 去重，同一批并行调用被重复统计多次；再查 usage 明细，cache_creation_input_tokens 占比显著上升，对应巡检模板调整后缓存频繁重建；同时发现失败任务被排除在账单外，总金额长期对不上。
- 怎么处理：统计逻辑改为按 message.message.id 分组去重、组内取带 usage 的完整消息累计；缓存拆分为 creation/read 两个口径单独入账并上线命中率指标；恢复失败任务的 total_cost_usd 记账；对 error_max_budget_usd 类结果按会话聚合做超支告警。
- 如何验证恢复：重建账单后单日成本回落到约 25 美元（示意），与任务量增幅一致；命中率指标连续观察一周稳定在 70% 以上、与成本趋势负相关；对账脚本随机抽样 50 个任务，result 金额与账单一致；后续成本告警阈值按"基线 + 任务量系数"设定，不再用绝对固定值。

## 常见追问

### 追问 1：为什么并行工具调用会导致消息重复统计？

模型可以在一条 assistant 消息里发起多个工具调用，SDK 流式输出时这些调用可能对应共享同一 message ID 的多个消息对象。如果统计代码"见到一条 assistant message 就累加一次 usage"，同一批 token 就会被计数多次。正确做法是维护已见 message ID 集合，按 ID 去重后再累计每步 usage。具体消息结构是版本敏感行为，以官方文档为准。

### 追问 2：失败的任务要不要计费？怎么归因？

要计费。任务失败前模型已经产生了推理和工具调用，token 已真实消耗，把失败任务排除在成本外会造成账单缺口。归因上，除了记账，还要结合 ResultMessage 的 subtype（如 error_max_turns、error_max_budget_usd、error_during_execution）和 stop_reason 区分失败类型：max_tokens 截断适合自动重试，refusal 是策略问题不是资源问题，执行错误要查工具链路——不同的归因对应不同的治理动作。

### 追问 3：cache_creation 和 cache_read 分别代表什么？命中率高是好事吗？

cache_creation_input_tokens 是本次调用中首次写入缓存的输入 token（按新输入计费），cache_read_input_tokens 是命中已有缓存读回的 token（成本远低于新输入）。命中率高通常是好事，说明系统提示词和长文档被有效复用，边际成本低；但要结合两个异常场景看：缓存频繁失效会导致 creation 反复出现、成本上升；命中率异常高但任务质量下降，则可能是上下文被过度复用（该刷新的没刷新）。所以缓存指标要当"优化信号"看，而不是简单当成本异常处理。

### 追问 4：长会话的成本为什么容易被低估？

因为成本口径在 query() 粒度，一次长会话里往往有多次 query() 调用，成本分散在各次 ResultMessage 中；如果平台只按"最近一次调用"展示，或者只统计成功调用，长会话的真实总成本就被低估了。正确做法是平台层按 session ID 关联所有 query() 的 ResultMessage 做累计，并且把子代理、多模型的 usage 一并归入 session 维度。

### 追问 5：按 message.id 去重时，同 ID 的多条消息里 usage 在哪条上？去重顺序不对会丢账单吗？

流式过程中同 ID 消息会出现多次，usage 通常挂在完整消息上；如果去重实现是"见第一条就记、后续同 ID 全跳过"，恰好第一条没有 usage 字段，这条消息的成本就被静默丢掉，账单系统性偏低。稳妥做法两条：要么对同 ID 只累计一次、但取该组里带 usage 的那条；要么先按 ID 分组、再从组内提取 usage 汇总。排查口径问题时，建议用"去重前后对比单任务账单"的方式验证差异。消息结构细节是版本敏感行为，以官方文档为准。

## 易错点

- 对并行工具调用逐条累加 usage：共享 message ID 导致重复计数，账单虚高；必须先按 ID 去重。
- 把失败调用排除在成本外：失败前已消耗 token，排除会造成账单缺口和归因失真。
- 把 cache_read 当成新增成本或把缓存突增当成重复读取：缓存命中是折扣口径，应单独监控命中率。
- 认为成本会自动按 session 累计：SDK 只保证 query() 粒度，session 级累计是平台层的责任。
- 去重保留第一条消息却丢弃带 usage 的完整消息：账单缺块，且偏差是系统性的。
- 预算超限类失败（error_max_budget_usd）不记账也不监控：任务超支趋势看不见，容量治理缺输入。

## 相关命令 / 配置 / 示例

```python
# 概念示意：以 ResultMessage 为权威口径，失败也记账
total_cost = 0.0
async for message in query(prompt=task_prompt):
    if isinstance(message, ResultMessage):
        cost = message.total_cost_usd or 0
        total_cost += cost
        # 无论 subtype 是 success 还是 error_* 都应累计
```

```typescript
// 概念示意：TypeScript 侧按 message.id 去重，避免并行调用重复统计
const seen = new Set<string>();
for await (const message of query({ prompt: task })) {
  if (message.type === "assistant" && message.message.id) {
    if (seen.has(message.message.id)) continue;
    seen.add(message.message.id);
    // 再累计该条消息的 usage
  }
}
```

```python
# 概念示意：缓存 token 单独口径，监控命中率
# cache_creation_input_tokens：新写入缓存
# cache_read_input_tokens：命中缓存读回（折扣口径）
# 命中率 = read / (creation + read)，作为成本优化指标单独监控
```

```python
# 概念示意：session 级累计与预算告警，失败调用同样记账
session_cost = {}
...
if isinstance(message, ResultMessage):
    session_cost[session_id] += message.total_cost_usd or 0
    if session_cost[session_id] > alert_threshold_usd:
        send_alert(session_id, session_cost[session_id])
# error_max_budget_usd 类失败同样累计，作为任务超支的治理信号
```

```yaml
# 概念示意：平台计费口径配置（阈值结合基线设定，示意值非通用值）
billing:
  dedup_key: message.id
  cache_split: [cache_creation, cache_read]
  budget_alert:
    per_session_usd: 5.0
    failure_cost_ratio_warn: 0.2
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程
- 动画说明：适合动画的知识点是并行工具调用的消息流——一条 assistant 消息派生多个工具调用、多条消息共享同一 message ID，动画展示"未去重累加"与"按 ID 去重"的计数差异；以及缓存 token 的两个流向（creation 写入、read 命中读回）与对应计费折扣，直观区分新增成本与复用成本。

## Desktop 复用说明

P2 desktop 可以把元信息、标准答案、简短回答、实战场景、常见追问、易错点、命令示例、动画讲解预留映射成编辑表单、draft inbox 或预览样式。P1a/P1b 不新增前端，也不新增结构化字段。
