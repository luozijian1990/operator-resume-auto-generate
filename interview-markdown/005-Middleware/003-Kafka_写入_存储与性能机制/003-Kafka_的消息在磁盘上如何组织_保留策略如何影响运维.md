# Kafka 的消息在磁盘上如何组织，保留策略如何影响运维？

# 题目：Kafka 的消息在磁盘上如何组织，保留策略如何影响运维？

## 面试官考察点

- 是否理解 Partition 是磁盘日志组织单位。
- 是否知道 segment、offset、索引和保留策略。
- 是否能说明磁盘水位、清理和 offset out of range 风险。

## 回答思路

1. 讲 Topic/Partition 到日志目录的映射。
2. 讲 segment、offset、index/timeindex。
3. 讲 delete/compact、磁盘容量和恢复窗口。

## 标准答案

Kafka 以 Partition 为单位存储消息。每个 Partition 在 Broker 磁盘上对应日志目录，消息按 offset 顺序追加写入，日志再切分为多个 segment。每个 segment 通常有数据文件和 offset/time 索引文件，索引用于快速定位读取位置。

Kafka 消费后不会立即删除消息，而是按保留策略清理。常见策略是按时间 `retention.ms`、按大小 `retention.bytes` 删除旧日志，也可以使用 `cleanup.policy=compact` 按 key 保留较新的状态记录。delete 适合事件流，compact 适合状态变更日志，两者语义不同。

运维重点是磁盘水位、Topic 保留时间、消息体大小、日志清理是否滞后、单 Broker 分区数量和消费者最大恢复窗口。如果消费者 lag 超过保留时间，旧 offset 可能被清理，导致 offset out of range。Kafka 通常依赖 Page Cache、顺序写和副本机制提供吞吐与可靠性，而不是每条消息强制 fsync。

## 简短回答

Kafka 按 Partition 存成顺序追加日志，日志分 segment 并配套 offset/time 索引。消息按时间、大小或 compact 策略清理，不会因为消费成功立即删除。运维上要盯磁盘、水位、保留时间和消费者最大落后时间。

## 实战场景

Broker 磁盘持续上涨，发现某审计 Topic 配置长期保留且无人消费。处理时先确认业务，再调整 retention、迁移分区或扩容磁盘，并观察日志清理和磁盘下降趋势。

## 常见追问

### 追问 1：消费者落后太久会怎样？

待读 offset 可能已被删除，需要按策略重置 offset 或补数据。

### 追问 2：delete 和 compact 区别？

delete 删除过期日志，compact 按 key 保留最新状态。

### 追问 3：为什么不每条消息 fsync？

吞吐成本太高，Kafka 更依赖顺序写、Page Cache 和副本确认。

## 易错点

- 认为 Kafka 消费后立即删除消息。
- 把 offset 当全局编号。
- 保留时间小于业务最大恢复窗口。

## 相关命令 / 配置 / 示例

```bash
kafka-configs.sh --bootstrap-server broker1:9092 --describe --entity-type topics --entity-name audit-log
```

```properties
retention.ms=604800000
retention.bytes=107374182400
cleanup.policy=delete
```
