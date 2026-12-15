# Kafka 核心组件和常用术语如何串成一条完整数据链路？

# 题目：Kafka 核心组件和常用术语如何串成一条完整数据链路？

## 面试官考察点

- 是否掌握 Producer、Broker、Topic、Partition、Replica、Consumer Group 等基础对象。
- 是否理解 Leader/Follower、ISR、Controller 和元数据层的关系。
- 是否能把术语和运维指标关联起来。

## 回答思路

1. 先按数据流讲 Producer、Broker、Consumer。
2. 再按存储和高可用讲 Topic、Partition、Replica、Leader/Follower、ISR。
3. 最后补充 Controller、ZooKeeper/KRaft 和监控指标。

## 标准答案

Kafka 的数据链路可以从 Producer 开始：Producer 负责把带 key/value/timestamp 的 Record 序列化后写入 Topic，并按 key、分区器或指定分区选择 Partition。Topic 是业务逻辑主题，Partition 是物理日志分片和并行单位，单个 Partition 内按 offset 顺序追加。

Broker 是 Kafka 服务节点，多个 Broker 组成集群。每个 Partition 可以有多个 Replica，其中一个是 Leader，其他是 Follower。客户端通常对 Leader 读写，Follower 从 Leader 复制数据。ISR 表示跟 Leader 保持同步的副本集合，影响 `acks=all` 写入确认和故障选主。

Consumer 从 Topic 拉取消息，多个 Consumer 可以组成 Consumer Group。同一消费组内，一个 Partition 同一时刻通常只分配给一个消费者实例；不同消费组可以互不影响地重复消费同一 Topic。Controller 负责分区 Leader 选举、Broker 上下线和元数据变更。早期集群使用 ZooKeeper 做协调，新集群可能使用 KRaft controller quorum，回答时要带版本前提。

运维上，这些术语会落到指标：Broker 存活、Controller 切换、Partition Leader 分布、Under Replicated Partitions、Offline Partitions、ISR Shrink/Expand、consumer lag、磁盘和网络 IO。

## 简短回答

Kafka 的核心对象包括 Producer、Broker、Topic、Partition、Replica、Consumer、Consumer Group、Controller 和元数据层。Topic 是逻辑主题，Partition 是顺序和并行单位，Replica 提供高可用，Leader 负责读写，Follower 复制，ISR 决定可靠写入和选主候选。

## 实战场景

某 Topic 写入延迟上升时，先看 Broker 资源，再看分区 Leader 是否倾斜、是否存在 under-replicated partitions，最后结合 Producer 错误率和 Consumer lag 判断是写入、复制还是消费侧问题。

## 常见追问

### 追问 1：Partition 和 Consumer Group 的关系？

同组内 Partition 是最小分配单位，消费者数超过分区数会有实例空闲。

### 追问 2：Controller 做什么？

处理 Broker 状态变化、分区 Leader 选举和元数据更新。

### 追问 3：ZooKeeper 和 KRaft 怎么区分？

看集群版本和配置，ZooKeeper 模式依赖 `zookeeper.connect`，KRaft 使用 controller quorum。

## 易错点

- 把 Topic 当物理队列，忽略 Partition 才是顺序和并行关键。
- 以为所有副本都能对外读写。
- 排障只看客户端，不看 Controller 和元数据层。

## 相关命令 / 配置 / 示例

```bash
kafka-topics.sh --bootstrap-server broker1:9092 --describe --topic order-events
kafka-consumer-groups.sh --bootstrap-server broker1:9092 --describe --group order-consumer
kafka-metadata-quorum.sh --bootstrap-server broker1:9092 describe --status
```
