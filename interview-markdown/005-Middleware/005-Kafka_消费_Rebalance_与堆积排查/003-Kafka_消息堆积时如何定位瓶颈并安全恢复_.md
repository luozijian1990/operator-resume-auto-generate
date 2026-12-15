# Kafka 消息堆积时如何定位瓶颈并安全恢复？

# 题目：Kafka 消息堆积时如何定位瓶颈并安全恢复？

## 面试官考察点

- 是否会用 consumer lag 定位堆积范围和趋势。
- 是否能区分生产突增、消费变慢、分区热点、Broker 和下游瓶颈。
- 是否具备止血、扩容、重放和 offset 操作边界意识。

## 回答思路

1. 先量化 Topic、Group、Partition 级 lag。
2. 分生产侧、Broker、消费者、下游依赖排查。
3. 按原因选择扩容、限流、隔离异常消息、增加分区或谨慎重置 offset。

## 标准答案

Kafka 堆积第一步是量化，用 `kafka-consumer-groups --describe` 查看 CURRENT-OFFSET、LOG-END-OFFSET 和 LAG，判断是哪一个 Topic、Group、Partition 堆积，lag 是持续增长还是回落，是否集中在少数热点分区。

第二步分层排查。生产侧看流量突增、消息体变大、批量任务误发、重试风暴或 key 倾斜；Broker 侧看磁盘、网络、CPU、GC、Leader 倾斜和 under-replicated partitions；消费侧看实例存活、频繁 Rebalance、线程池、异常消息、处理耗时、`max.poll.interval.ms`；下游看数据库、缓存、第三方接口是否变慢。

恢复先止血再追进度。下游扛不住时先限流生产或暂停非核心生产；消费能力不足时扩容消费者，但有效上限受分区数限制；异常消息要隔离到死信或补偿链路；热点分区要评估 key 和分区数；重置 offset 或跳过消息属于高风险操作，必须业务确认、记录原位点并先 dry-run。

## 简短回答

Kafka 堆积先看分区级 lag 和趋势，再查生产突增、Broker 资源、消费者处理和下游依赖。恢复手段包括限流、扩消费者、优化处理、增加分区、隔离异常消息和谨慎重置 offset。验证看消费速率是否大于生产速率。

## 实战场景

实时风控 lag 暴涨，消费者日志显示第三方接口超时导致线程池堵塞并频繁 Rebalance。先切换备用接口和限流生产，再扩容消费者、隔离超时消息，最后观察 lag 下降和业务成功率。

## 常见追问

### 追问 1：扩容消费者没效果为什么？

可能消费者数已超过分区数，或瓶颈在下游，或热点集中在单分区。

### 追问 2：什么时候能重置 offset？

只有业务明确允许跳过、回放或从时间点重处理时。

### 追问 3：堆积会导致丢消息吗？

堆积本身不丢，但超过保留时间或磁盘打满会带来数据不可读风险。

## 易错点

- 只看总 lag，不看分区级热点。
- 一上来 reset offset。
- 只扩消费者，不看下游和分区上限。

## 相关命令 / 配置 / 示例

```bash
kafka-consumer-groups.sh --bootstrap-server broker1:9092 --describe --group risk-consumer
kafka-topics.sh --bootstrap-server broker1:9092 --describe --topic risk-events
kafka-consumer-groups.sh --bootstrap-server broker1:9092 --group risk-consumer \
  --topic risk-events --reset-offsets --to-datetime 2026-06-18T10:00:00.000 --dry-run
```
