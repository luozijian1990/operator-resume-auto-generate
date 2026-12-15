# Kafka 从 Producer 到 Broker 的写入链路如何描述？

# 题目：Kafka 从 Producer 到 Broker 的写入链路如何描述？

## 面试官考察点

- 是否能按元数据获取、分区选择、Leader 写入、Follower 复制、ACK 返回讲清链路。
- 是否知道 ZooKeeper/KRaft 模式下元数据来源有版本差异。
- 是否能关联写入失败、ISR、HW 和生产排障。

## 回答思路

1. 从 Producer 获取元数据和选择分区开始。
2. 说明消息到 Leader 后追加日志、Follower 拉取复制。
3. 按 `acks` 和 ISR 解释确认时机与风险。

## 标准答案

Kafka 写入通常先由 Producer 获取集群元数据，知道目标 Topic 的分区、Leader Broker 和可用地址。旧 ZooKeeper 模式下元数据由 Kafka 通过 ZooKeeper 协调，新 KRaft 模式由 controller quorum 管理；客户端不应被简单描述为直接依赖 ZooKeeper，实际以版本和客户端行为为准。

Producer 根据指定分区、key 分区或分区器选择 Partition，把消息批量发送给该 Partition 的 Leader。Leader 将消息追加到本地日志，Follower 通过复制线程从 Leader 拉取日志并写入本地。Leader 根据 Producer 的 `acks` 配置决定何时返回成功：`acks=1` 通常 Leader 写入后返回，`acks=all` 需要 ISR 满足确认条件。

当 ISR 中副本复制到足够位置后，Kafka 推进高水位 HW，表示消费者可见的已提交位置。生产排障时，写入慢可能来自 Producer 批量参数、网络、Leader Broker 磁盘、ISR 缩小、Follower 复制慢或 `min.insync.replicas` 不满足。

## 简短回答

Producer 获取元数据后选择分区，把消息发给分区 Leader；Leader 追加本地日志，Follower 从 Leader 拉取复制；Leader 按 `acks` 和 ISR 状态返回确认，并推进 HW。生产上要注意版本控制面、ISR 和写入确认配置。

## 实战场景

支付 Topic 突然写入失败，错误为 NotEnoughReplicas。排查发现一个 Follower 磁盘慢导致 ISR 缩小，Topic 配置 `min.insync.replicas=2`，`acks=all` 写入被拒绝，这是保护可靠性的预期行为。

## 常见追问

### 追问 1：Producer 一定先查 ZooKeeper 吗？

不应这么绝对，现代客户端通过 Broker 元数据接口获取信息，控制面模式取决于版本。

### 追问 2：HW 有什么意义？

HW 之前的数据才对消费者可见，用于避免读取未充分复制的数据。

### 追问 3：写入慢先查哪里？

查 Producer 请求延迟、Broker 磁盘/网络、ISR、Leader 分布和副本复制延迟。

## 易错点

- 把旧版 ZooKeeper 流程当成所有版本固定流程。
- 只讲 Leader 写入，不讲 Follower 复制和 ACK。
- 忽略 `acks=all` 写入失败可能是可靠性保护。

## 相关命令 / 配置 / 示例

```bash
kafka-topics.sh --bootstrap-server broker1:9092 --describe --topic payment-events
kafka-configs.sh --bootstrap-server broker1:9092 --describe --entity-type topics --entity-name payment-events
```
