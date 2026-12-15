# Topic、Partition、Replica 三者关系如何影响吞吐、顺序和容灾？

# 题目：Topic、Partition、Replica 三者关系如何影响吞吐、顺序和容灾？

## 面试官考察点

- 是否理解 Topic 是逻辑分类，Partition 是并行和顺序单位。
- 是否知道 Replica、Leader/Follower、ISR 与容灾关系。
- 是否能说明分区数和副本因子的成本边界。

## 回答思路

1. 分别定义三者。
2. 说明读写路径和顺序性边界。
3. 结合分区数、副本数、机架感知和扩容风险讲生产实践。

## 标准答案

Topic 是 Kafka 中消息的逻辑主题，例如 `order-events`。一个 Topic 拆成多个 Partition，Partition 是物理日志分片，也是 Kafka 扩展吞吐和消费并行的基本单位。每个 Partition 内消息按 offset 追加写入，因此 Kafka 天然保证单分区内有序，但不保证跨分区全局有序。

Replica 是 Partition 的副本。一个 Partition 通常有一个 Leader 和多个 Follower，读写一般走 Leader，Follower 复制 Leader 日志。Leader 故障后，Kafka 优先从 ISR 中选择新 Leader，从而提高可用性并降低数据丢失风险。

生产配置中，分区数决定单 Topic 的并行上限，也限制同一消费组能有效工作的消费者数量；副本因子决定容灾能力和存储/网络成本。关键 Topic 常见 3 副本并配合 `min.insync.replicas=2`。分区不是越多越好，过多会增加文件句柄、Controller 元数据、恢复耗时和客户端元数据压力。

## 简短回答

Topic 是逻辑主题，Partition 是 Topic 的分片和有序日志，Replica 是 Partition 的副本。Partition 提供并行和单分区顺序，Replica 提供高可用；读写通常走 Leader，Follower 复制并参与故障恢复。

## 实战场景

订单 Topic 只有 4 个分区却部署 12 个消费者，实际最多 4 个消费者工作。扩容前要评估 key 分布和顺序要求，因为增加分区可能改变 key 到分区的映射。

## 常见追问

### 追问 1：为什么跨分区不保证顺序？

每个 Partition 独立追加和消费，offset 只在分区内有意义。

### 追问 2：副本越多越好吗？

不是，副本增加会提升容灾余量，也增加存储、网络复制和延迟。

### 追问 3：分区能随便增加吗？

增加通常可行但有顺序和 key 映射风险，减少分区限制更多。

## 易错点

- 认为 Topic 内所有消息全局有序。
- 消费者数量超过分区数后仍期待吞吐线性提升。
- 只配副本因子，不配可靠写入和 ISR 告警。

## 相关命令 / 配置 / 示例

```bash
kafka-topics.sh --bootstrap-server broker1:9092 --create \
  --topic order-events --partitions 12 --replication-factor 3
kafka-topics.sh --bootstrap-server broker1:9092 --describe --topic order-events
```
