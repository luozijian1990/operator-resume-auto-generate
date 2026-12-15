# DynamoDB 表、PITR、全局表与 DAX 在生产运维中应该怎么设计、配置和排障？

# 题目：DynamoDB 表、PITR、全局表与 DAX 在生产运维中应该怎么设计、配置和排障？

## 面试官考察点

- 能否从访问模式倒推出分区键设计，而不是先定义表结构再考虑查询——这是 DynamoDB 建模与关系型数据库的根本分界线。
- 是否理解 DynamoDB 的预置容量模式下分区行为：每分区最多 3000 RCU / 1000 WCU，表数据量和预置容量的双重因素驱动分区分裂，以及热分区如何被 Contributor Insights 暴露。
- 能否区分 PITR（按秒级恢复到最近 35 天）、按需备份、Global Tables（多 region 多主复制）和 DAX（微秒级读缓存）各自在高可用和灾备架构中的位置。

## 回答思路

1. 从一个具体的业务需求出发（如"用户订单表：按 user_id 查自己订单、按 order_id 查订单详情、按 created_at 查时间范围"），展示如何用分区键 + 排序键 + GSI/LSI 覆盖所有访问路径。
2. 然后讲容量：按需 vs 预置的切换决策点，如何用 CloudWatch 的 `ConsumedReadCapacityUnits` 和 `ConsumedWriteCapacityUnits` 回测。
3. 最后讲多区域：Global Tables 的 conflict resolution 是 last-writer-wins，跨区域写了同一个 item 不同属性会怎样？DAX 的写穿透策略和缓存失效逻辑。

## 标准答案

DynamoDB 建模的正确起点不是"我有哪些字段"，而是"我有哪些查询模式"。DynamoDB 对非主键查询只能走 Scan（全表扫描）或建 GSI/LSI——Scan 不仅慢、消耗 RCU 多（按扫描数据量计非返回数据量计），而且在生产环境大量 Scan 几乎是故障的前兆。正确的设计顺序：枚举所有业务查询 → 确定分区键（高基数、均匀分布）→ 确定排序键（实现范围查询和排序）→ 对主键无法覆盖的查询创建 GSI → 评估是否需要 LSI 支持强一致读的辅助排序。

容量模型的选择是一个典型的成本与弹性权衡。按需模式无需容量规划，应对未知或突发流量时首选，但单次请求单价约为预置模式的 1.3-1.5 倍。预置模式在可预测负载下成本更低，但需要持续监控 `ConsumedCapacity` 是否接近预置值；低于 30% 预置量可考虑缩减，持续限流（`ThrottledRequests` > 0）则需要扩容或切换到按需。Auto Scaling 可基于目标利用率自动调整预置容量，但它的响应延迟为数分钟，秒级突发仍然会触发限流——DynamoDB 对此提供 Burst Capacity（预置 RCU/WCU 的 5 分钟内突发额度），但一旦 Burst 耗尽，后续请求直接返回 `ProvisionedThroughputExceededException`。

PITR 和按需备份是两层恢复机制。PITR 持续记录每秒的表状态，恢复到最近 35 天内的任意秒，恢复目标是一个新表（不会覆盖原表）。按需备份是用户触发的完整快照，可以跨区域复制、保留期限不受 35 天限制。Global Tables 解决的是另一个维度的问题——多 region 就近读写。它是多主复制模型，每个 region 都可以读写，底层用 DynamoDB Streams 做跨区域变更传播。冲突解决采用 last-writer-wins，时间戳精确到毫秒，两个 region 在同一毫秒更新同一个 item 的不同属性时，取 lexicographically larger region 的版本为胜。

DAX 作为 DynamoDB 的 in-memory read-through/write-through 缓存，核心价值是降低读取延迟（从个位数毫秒到微秒级）。但 DAX 有两个硬限制：① 缓存写穿透——对同一 item 的写操作会同时写 DynamoDB 表和所有 DAX 节点缓存，且是同步等待的，写入延迟等于 max(DynamoDB写入, DAX写入)；② 不能用于要求强一致读的查询（`ConsistentRead=true` 绕过 DAX 直接查表）。DAX 节点按集群管理，目前最多 10 个节点，节点故障时自动替换但有一段时间的缓存不可用窗口。

## 简短回答

DynamoDB 建模从查询模式出发定主键/GSI；容量按需 vs 预置看负载可预测性；PITR 保秒级恢复（≤35天），按需备份保长期留存和跨区域副本；Global Tables 做多区域多主读写；DAX 做微秒级读缓存但不能和强一致读混用。面试里必须说清单表设计如何覆盖复合查询访问路径。

## 实战场景

一个社交应用的 Feed 流，需要按 `user_id` 查用户帖子且按 `created_at` 倒序分页。主键设计为 `PK: user_id, SK: created_at`，自动获得按时间排序和分页能力。但还有一个需求：按 `topic` 标签查最新帖子。此时增加 GSI：`PK: topic, SK: created_at`，并在写入帖子时把 topic 作为属性写入。同事提出还要全球用户都能低延迟刷 Feed——在这种场景下启用 Global Tables，但要接受一个事实：同一用户在不同 region 同时发帖的排序可能不是精确的全局时序。

## 常见追问

### 追问 1：DynamoDB 的按需模式和预置模式在成本上的分水岭大概在哪？

经验上的决策点：如果你的表一个月内有超过 60% 的时间负载在预置容量的 10% 到 80% 之间波动，预置模式通常更省；如果表的使用模式是"工作时间打满、夜间几乎为零"或者"不可预测的事件驱动型流量"，按需模式的总成本更低，因为预置模式按预置量计费，空转也收费。建议用 Cost Explorer 拉一个月账单对比 `OnDemandCapacity` 和 `ProvisionedCapacity` 的成本，再做决策。

### 追问 2：Global Tables 的冲突解决机制是 last-writer-wins，它会丢数据吗？

不会"丢"数据——冲突时两边写入都有时间戳，系统会根据 last-writer-wins 规则保留时间戳更新的版本。但如果你在两个 region 分别更新了同一个 item 的属性 A 和属性 B、且时间戳相同（精确到毫秒级碰撞），其中一个 region 的整个 item 版本会胜出，另一个 region 的写入在该 item 的视角下被覆盖——这是语义层面的"覆盖"而非"丢失"。规避方式：避免两个 region 同时写同一个 item；如果业务确实需要，用 version 字段做条件写（ConditionExpression），冲突时由应用层决定合并策略。

### 追问 3：DynamoDB Streams 和 Kinesis Data Streams for DynamoDB 应该怎么选？

DynamoDB Streams 是 DynamoDB 原生集成，记录变更前/后 image（根据 StreamViewType 设置），适合触发 Lambda、跨 region Global Table 复制、审计日志等场景。保留期最多 24 小时。Kinesis Data Streams for DynamoDB 是 KDS 上的事项变更流，保留期可达 365 天、支持 Kinesis Data Analytics 和 Firehose 的下游消费，适合需要长时间保留或与其他 AWS 分析服务集成的场景。选择关键在保留时长和下游消费生态——超过 24 小时的 CDC 消费必须走 KDS。

## 易错点

- 分区键选择低基数属性（如 `status` 只有 3 个取值），所有数据落到同一个分区，变成热分区，永远达不到预置的 RCU/WCU 上限。
- 在业务流量稳定后没从按需切换到预置，多付了 30%+ 成本。
- 开启 Global Tables 前未评估网络延迟和复制延迟对最终用户体验的影响——两个 region 间隔 > 100ms 延迟的业务逻辑可能失效。

## 相关命令 / 配置 / 示例

```bash
# 开启 PITR
aws dynamodb update-continuous-backups \
  --table-name orders \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true

# 查看表的容量模式和 throttle 情况
aws dynamodb describe-table --table-name orders \
  --query 'Table.{BillingMode:BillingModeSummary,TableSizeBytes:TableSizeBytes,ItemCount:ItemCount}'

aws cloudwatch get-metric-statistics \
  --namespace AWS/DynamoDB --metric-name ThrottledRequests \
  --dimensions Name=TableName,Value=orders \
  --start-time 2026-06-23T00:00:00Z --end-time 2026-06-24T00:00:00Z --period 300 \
  --statistics Sum

# 查看 Contributor Insights（识别热分区 key）
aws dynamodb describe-contributor-insights --table-name orders

# 创建全局表（需在源表所在 region 执行）
aws dynamodb create-global-table \
  --global-table-name prod-orders \
  --replication-group RegionName=us-east-1 RegionName=ap-southeast-1
```
