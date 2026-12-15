# Kafka 如何降低消息丢失风险，同时为什么还要处理重复消费？

# 题目：Kafka 如何降低消息丢失风险，同时为什么还要处理重复消费？

## 面试官考察点

- 是否能从 Producer、Broker、Consumer 三端解释可靠性。
- 是否理解 `acks`、ISR、`min.insync.replicas`、offset 提交和幂等。
- 是否知道“不丢”和“不重复”不能简单等同。

## 回答思路

1. Producer 侧讲 ACK、重试和幂等。
2. Broker 侧讲副本、ISR、选主和磁盘。
3. Consumer 侧讲先处理后提交 offset 与幂等消费。

## 标准答案

Kafka 降低消息丢失风险要端到端设计。Producer 侧，关键链路使用 `acks=all`、开启幂等生产者、合理重试和超时，避免网络抖动时静默失败。Broker 侧，关键 Topic 通常使用多副本，配置 `min.insync.replicas`，监控 ISR，并谨慎关闭不干净选举，避免落后副本成为 Leader 导致已确认消息回退。

Consumer 侧，不能先提交 offset 再处理业务。更稳妥的方式是业务处理成功后再提交 offset；批量处理时，提交位点前要确认之前消息都已成功。如果消费者处理完但提交 offset 前宕机，消息会被重新消费；如果先提交再处理，业务失败就可能形成逻辑丢失。

因此生产目标通常是“尽量不丢 + 可接受重复 + 消费端幂等”。重复可能来自 Producer 重试、消费者重启、Rebalance、提交 offset 失败或下游超时。业务要使用消息唯一键、数据库唯一约束、幂等表、状态机版本号或去重缓存兜底。

## 简短回答

Kafka 防丢要看三端：Producer 用 `acks=all`、重试和幂等；Broker 用多副本、ISR、`min.insync.replicas` 和安全选主；Consumer 处理成功后再提交 offset，并做幂等。这样能降低丢失，但重复消费仍必须由业务处理。

## 实战场景

订单状态事件要求不能丢，Topic 配 3 副本和 `min.insync.replicas=2`，Producer 开幂等，Consumer 手动提交 offset，并用订单号加事件版本做幂等。告警覆盖 ISR 缩小、Producer error、lag 和死信。

## 常见追问

### 追问 1：`acks=all` 一定不丢吗？

不是，还取决于 ISR、选主、磁盘、客户端重试和下游处理。

### 追问 2：消费者怎么避免业务丢？

处理成功后提交 offset，失败进入重试或死信，不要提前提交。

### 追问 3：重复消息怎么处理？

用业务唯一键、幂等表、唯一索引或状态机保证重复执行无副作用。

## 易错点

- 只说 `acks=all`，不提 `min.insync.replicas` 和选主。
- 自动提交 offset 导致处理前进度已推进。
- 承诺 MQ 层绝对 exactly-once，不讲外部系统边界。

## 相关命令 / 配置 / 示例

```properties
replication.factor=3
min.insync.replicas=2
unclean.leader.election.enable=false
acks=all
enable.idempotence=true
```
