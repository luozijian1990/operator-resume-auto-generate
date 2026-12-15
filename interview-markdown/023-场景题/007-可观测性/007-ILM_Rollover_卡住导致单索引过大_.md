# ILM Rollover 卡住导致单索引过大？

# 题目：ILM Rollover 卡住导致单索引过大？

## 使用说明

日志索引通过 ILM 按大小或时间 rollover，近期修改过 alias；当前写索引已达 1.8TiB、240 个分片，rollover 连续失败两天，ILM explain 显示 alias 不指向当前 write index，新索引模板可正常创建，集群不是 RED、磁盘暂未超过高水位（约 76%）。回答重点不是背诵 ILM 概念，而是先修复 alias/write index 指向、恢复 rollover 避免写索引继续膨胀，再规划分片与旧索引迁移，全程不能停写、也要避免直接重建超大索引造成长时间迁移。

题目中的索引大小、分片数、失败时长和磁盘水位是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.observability，可观测性）
- 技术主题：ILM Rollover 卡住导致单索引过大
- 难度：中级
- 高频程度：中
- 适合岗位：日志平台工程师 / SRE / 运维工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立多个假设（write alias 错误、模板/ILM 关联丢失、rollover 条件与分片规划不合理），独立确定证据优先级，并在"不能停写、需避免直接重建超大索引造成长时间迁移"的约束下完成在线修复、恢复与容量规划。

## 面试官考察点

- 是否理解 ILM rollover 与 alias 的耦合机制：rollover 依赖 alias 的 `is_write_index` 指向，alias 修改错误会让 ILM 找不到当前 write index。
- 是否能按证据修复而不是蛮干：用 ILM explain 和 alias 视图确认失败原因，先恢复 rollover 再治理超大索引，避免直接重建 1.8TiB 索引造成长时间迁移。
- 是否具备分片与索引规模规划意识：240 个分片/1.8TiB 的索引说明 rollover 长期失效，需要评估拆解与迁移路径并验证恢复。

## 回答思路

1. 先确认影响面和紧急程度：写索引 1.8TiB、240 分片的增长速率、磁盘 76% 的剩余余量、rollover 失败 48 小时的时间线，判断还有多少安全时间。
2. 建立多个可证伪假设：alias 修改导致 write index 指向错误、模板与 ILM 策略关联丢失、rollover 条件或分片规划不合理，并保留观测口径错误的可能。
3. 按"低成本且高解释力"的优先级取证：查看 alias 与 `is_write_index` 指向、ILM explain 的当前步骤与失败原因、核对模板和策略配置。
4. 先做可逆止损：确认写入路径仍可用，避免对超大索引做重索引/关闭等长耗时操作，防止在未恢复 rollover 前制造更大的迁移负担。
5. 定向处置：修复 alias/write index 指向，让 rollover 立即生效把写入切到新索引；之后在不停写的前提下规划旧索引的分片治理与迁移。
6. 恢复验证：rollover 按条件正常执行、新索引承担写入、旧索引只读、磁盘水位与增长速率回到基线，并观察至少一个完整 rollover 周期。
7. 防复发：alias 变更护栏、ILM explain 监控、分片与 rollover 条件基线、超大索引预警。

## 标准答案

结论：rollover 连续失败两天的直接原因是 alias 被修改后不再正确指向当前 write index，ILM 无法完成"把写入索引滚到新索引"的动作，导致写索引持续膨胀到 1.8TiB、240 个分片。集群不是 RED、磁盘 76%，说明当前没有立即的数据面崩溃，但 1.8TiB 单索引本身已是高风险结构：恢复的第一优先级是修复 alias/write index 指向让 rollover 恢复，第二优先级才是治理旧索引——不能倒过来先重建大索引。

### 1. 原理：rollover 与 alias 的耦合

ILM 的 rollover 动作把写入从当前写索引滚动到新索引，动作成立的前提是 alias 上正确的 `is_write_index` 指向：rollover 后新索引继承 alias 并成为新的 write index。近期修改 alias 后如果：

- alias 的 `is_write_index` 被移除或指向了别的索引，ILM 找不到当前 write index，rollover 报错；
- 模板与策略的关联丢失，新索引不套用策略，rollover 条件永远不会被评估；
- rollover 条件本身不满足或与分片规模不匹配，也会一直等待。

本场景 ILM explain 显示"alias 不指向当前 write index"，直接指向第一种原因；新索引模板可正常创建，说明模板/策略链路本身可用，进一步收敛到 alias 指向问题。

### 2. 实战：取证顺序

- `GET _alias` 查看 alias 的索引成员与 `is_write_index` 标记，确认当前指向；
- `GET <write-index>/_ilm/explain` 查看 ILM 当前步骤、错误信息与等待条件；
- `GET _index_template` 核对模板与 ILM 策略关联是否完好；
- 确认磁盘水位与增长速率，估算 1.8TiB 索引还能撑多久，决定处置窗口。

### 3. 处置：先恢复 rollover，再治理旧索引

- 修复 alias：把 `is_write_index` 指回正确的当前写索引，或按版本对应的 API 调整 alias 成员与标记，让 rollover 可以继续执行；
- 确认 rollover 恢复后，立即让策略滚动出新索引承担写入，旧索引进入后续阶段（如只读）；
- 治理 1.8TiB/240 分片旧索引：这是容量与分片规划问题，不能停写，也不建议直接重建——评估按时间窗口拆分（新索引用合理分片数）、对历史索引做 reindex 或收缩/拆分（split/shrink，需按版本与数据量评估耗时），分批在低峰执行；
- 全程监控磁盘与写入，避免迁移与写入叠加把集群压垮。

### 4. 注意事项与恢复验证

- 恢复验证要覆盖：rollover 按条件成功滚动、新索引承担写入且应用 ILM 策略、旧索引只读、磁盘水位与索引增长速率回落，并观察至少一个完整 rollover 周期确认不再卡住；
- 直接重建 1.8TiB 索引（如 close 后重建）会造成长时间迁移和写入窗口风险，与本场景"不能停写"约束冲突，必须排除在首选方案之外；
- 防复发要建立 alias 变更护栏（修改 alias 必须复核 `is_write_index`）、ILM explain 状态监控、rollover 条件与分片规划基线和超大索引预警。

## 简短回答

先确认影响面：1.8TiB 写索引还在增长、磁盘 76%、rollover 已失败 48 小时，估算安全窗口。取证三件事：看 alias 的 `is_write_index` 指向、ILM explain 的失败步骤与原因、核对模板与策略关联。

处置顺序是先修后理：修复 alias/write index 指向，让 rollover 恢复并把写入切到新索引，旧索引转只读；然后再治理 1.8TiB/240 分片的大索引——按时间窗口拆分、评估 reindex 或 split/shrink 分批做，不能停写，也不直接重建。

恢复验证看 rollover 正常滚动、新索引承担写入、旧索引只读、磁盘与增长率回落，并观察一个完整 rollover 周期。防复发靠 alias 变更护栏、ILM explain 监控、分片规划基线和超大索引预警。

## 实战场景

### 环境

- 日志索引通过 ILM 策略按大小或时间触发 rollover（模拟构造值，界定正常机制）。
- 近期有修改 alias 的变更（模拟构造值，标识变更点与嫌疑入口）。

### 异常现象

- 当前写索引已达 1.8TiB、240 个分片（模拟构造值，衡量索引规模失控与数据风险）。
- rollover 连续失败约 48 小时（模拟构造值，关联失效时间线与增长窗口）。

### 已知条件

- ILM explain 显示 alias 不指向当前 write index（模拟构造值，收敛到 alias 指向问题）。
- 新索引模板可正常创建（模拟构造值，排除模板/策略链路整体失效）。

### 排除条件

- 集群不是 RED（模拟构造值，排除分片丢失类故障，聚焦生命周期管理问题）。
- 磁盘暂未超过高水位，约 76%（模拟构造值，给出处置窗口内的操作余量）。

### 业务约束

- 不能停写（模拟构造值，约束处置：必须在线修复，不允许关闭索引或停采集）。
- 需避免直接重建超大索引造成长时间迁移（模拟构造值，约束方案：先恢复 rollover，再分批治理旧索引）。

### 要求做出的处理判断

请说明如何确认 rollover 卡住的直接原因；先做什么止损；如何在不停写的前提下修复 alias 并恢复 rollover；以及如何规划 1.8TiB/240 分片旧索引的治理并验证恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 索引大小 1.8TiB | 模拟构造值 | 衡量数据风险与迁移成本，决定不能直接重建。 |
| 分片 240 个 | 模拟构造值 | 判断分片规划失控，支撑治理方案与容量评估。 |
| 失败时长 48 小时 | 模拟构造值 | 关联失效时间线，估算索引膨胀窗口。 |
| 磁盘约 76% | 模拟构造值 | 给出操作余量：尚有安全窗口，但处置不能拖延。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的 Elasticsearch 版本、alias 与 ILM 行为（rollover/shrink/split 的具体约束按版本核实）、磁盘水位配置、监控口径和业务 SLO 为准，不能把上述数值当作通用生产阈值。

## 常见追问

### 追问 1：修改 alias 为什么会直接让 rollover 失败？

rollover 的动作依赖 alias 上的 `is_write_index` 标记来识别当前写索引：它决定"从哪个索引滚动、新索引是否接管写指向"。alias 修改如果移除了该标记或指向错误索引，ILM 无法定位写索引，rollover 会持续报错等待，写索引继续膨胀。所以 alias 类变更必须复核 `is_write_index`。

### 追问 2：240 个分片对 1.8TiB 的索引意味着什么？

分片过多说明 rollover 长期失效期间索引不断按模板新建分片（或模板分片数配置不合理），每个分片都有自己的 segment 合并、refresh 和副本复制开销，分片越多整体协调成本越高，查询与写入都会劣化；分片过少则单分片过大，迁移和恢复都慢。正常规划应让单分片大小落在合理范围（以官方建议与业务查询为参照，不适用固定数值）。

### 追问 3：为什么不能直接 close 或重建这个 1.8TiB 的索引？

close 会让该索引在集群中不可用，违反"不能停写"的约束；重建（新索引 + reindex 全量数据）在 1.8TiB 规模上意味着长时间迁移，期间占用大量 IO 与磁盘空间，且与写入叠加可能把集群压到水位之上。正确做法是先恢复 rollover 把新写入导向新索引，再在低峰分批治理历史数据。

### 追问 4：恢复 rollover 后怎么确认策略真的在正常工作？

要验证三层：rollover 条件被满足时成功创建新索引并接管写入、新索引的 ILM 阶段按策略推进（explain 显示正确的 phase/action/step）、旧索引按策略进入下一阶段（如只读/删除）。只看到"新索引创建"还不够，必须观察一个完整 rollover 周期确认没有再次卡住。

## 易错点

- 看到大索引就规划重建/关闭，忽略"不能停写"约束，先制造更大风险。
- 只修 alias 不验证 rollover 是否真的恢复，错过策略未生效的剩余问题。
- 把 240 个分片当成单纯的"分片太多"，不结合 rollover 失效时间线分析根因。
- 恢复后不观察完整 rollover 周期，验证不充分，几天后又卡住。
- 对磁盘 76% 的余量误判，在迁移与写入叠加时不设监控，把集群推过水位。

## 相关命令 / 配置 / 示例

```bash
# 查看 alias 成员与 is_write_index 指向（确认直接原因）
curl -s 'localhost:9200/_alias?pretty'

# 查看 ILM 当前阶段与失败原因
curl -s 'localhost:9200/<write-index>/_ilm/explain?pretty'

# 核对模板与 ILM 策略关联
curl -s 'localhost:9200/_index_template/<template-name>?pretty'
curl -s 'localhost:9200/_ilm/policy/<policy-name>?pretty'

# 手动触发 rollover（在 alias 指向修复后验证）
curl -s -XPOST 'localhost:9200/logs-write/_rollover' \
  -H 'Content-Type: application/json' \
  -d '{"conditions": {"max_size": "50gb"}}'

# 查看磁盘与索引规模
curl -s 'localhost:9200/_cat/allocation?v&h=node,disk.percent,disk.avail'
curl -s 'localhost:9200/_cat/indices?v&h=index,pri,rep,docs.count,store.size&s=store.size:desc'
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程 / 故障恢复
- 动画说明：可以展示"alias 修改 → is_write_index 指向丢失 → rollover 连续失败 → 写索引膨胀到 1.8TiB/240 分片 → 修复 alias 指向 → rollover 恢复 → 新索引接管写入 → 旧索引分批治理"的状态链。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
