# Broker 在 Kafka 集群中承担哪些职责，故障时会影响什么？

# 题目：Broker 在 Kafka 集群中承担哪些职责，故障时会影响什么？

## 面试官考察点

- 是否知道 Broker 是消息存储、读写和复制节点。
- 是否能说明 Broker 与 Topic/Partition/Replica/Controller 的拓扑关系。
- 是否能评估 Broker 故障对 Leader、ISR 和客户端的影响。

## 回答思路

1. 定义 Broker 的核心职责。
2. 说明 Broker 承载多个分区副本和 Leader。
3. 结合故障、扩容和巡检说明运维动作。

## 标准答案

Broker 是运行 Kafka 服务进程的节点，负责接收 Producer 写入、把消息追加到本地 Partition 日志、向 Consumer 提供读取、维护副本复制，并参与集群控制面动作。一个集群通常由多个 Broker 组成，Topic 的多个 Partition 及其 Replica 分散在不同 Broker 上。

如果某个 Broker 上承载了某些 Partition 的 Leader，那么这些分区的读写会先受影响。Controller 会在可用 ISR 中为受影响分区选出新 Leader，客户端刷新元数据后继续读写。如果副本配置不足、ISR 已经缩小或不允许不干净选举，部分分区可能 offline。即使业务恢复，Broker 宕机也会导致副本不足、复制追赶、网络和磁盘压力上升。

运维关注点包括 Broker 存活、端口连通、磁盘水位、日志目录健康、Leader 分布、分区数、网络 IO、JVM、Controller 切换和 ISR 状态。扩容 Broker 后还需要做分区重分配，否则新节点不会自动承载历史负载。

## 简短回答

Broker 是 Kafka 的服务节点，负责消息读写、持久化、分区副本和复制。Broker 故障会触发相关分区 Leader 选举，配置合理时业务短暂重试后恢复；配置不足时会出现离线分区、写入失败或数据可靠性下降。

## 实战场景

一台 Broker 磁盘满导致下线，多个 Topic 出现 under-replicated partitions。处理时先止住磁盘增长，恢复或迁移该 Broker 上的副本，再检查 Leader 是否倾斜和 ISR 是否恢复。

## 常见追问

### 追问 1：Broker 挂了消息一定丢吗？

不一定，取决于副本、ISR、acks、min.insync.replicas 和选主策略。

### 追问 2：新增 Broker 后吞吐会自动提升吗？

不会，需要合理分配新 Topic 或执行分区重分配。

### 追问 3：Broker 和 Controller 是一个概念吗？

不是。Controller 是控制面角色，可由 Broker 进程承担或在 KRaft 中独立角色化。

## 易错点

- 把 Broker 只说成“中转站”，不提存储、复制和 Leader。
- 忽略 Broker 负载倾斜。
- 认为扩容节点后历史分区自动均衡。

## 相关命令 / 配置 / 示例

```bash
kafka-broker-api-versions.sh --bootstrap-server broker1:9092
kafka-topics.sh --bootstrap-server broker1:9092 --describe
```
