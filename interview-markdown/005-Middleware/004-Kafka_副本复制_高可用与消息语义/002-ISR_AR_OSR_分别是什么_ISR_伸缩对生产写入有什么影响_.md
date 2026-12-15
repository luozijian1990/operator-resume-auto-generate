# ISR、AR、OSR 分别是什么，ISR 伸缩对生产写入有什么影响？

# 题目：ISR、AR、OSR 分别是什么，ISR 伸缩对生产写入有什么影响？

## 面试官考察点

- 是否能定义 AR、ISR、OSR。
- 是否知道 ISR 由 Leader 维护并会随副本同步状态伸缩。
- 是否能说明 ISR 对 `acks=all` 和 Leader 选举的影响。

## 回答思路

1. 先定义 AR、ISR、OSR。
2. 说明 Follower 何时进入或退出 ISR。
3. 结合生产写入失败和选主风险讲运维处理。

## 标准答案

AR 是 Assigned Replicas，表示某个 Partition 配置的全部副本集合。ISR 是 In-Sync Replicas，表示当前与 Leader 同步状态满足要求的副本集合，通常包含 Leader。OSR 可以理解为不在 ISR 中、同步落后的副本集合，因此近似有 AR = ISR + OSR。

ISR 由 Leader 维护。Follower 持续从 Leader 拉取数据，如果长时间没有跟上、复制延迟超过阈值、Broker 卡顿、网络抖动或磁盘变慢，就可能被移出 ISR；追上后又可重新加入。具体判定参数随 Kafka 版本演进，面试时不要死背旧版本的所有参数。

ISR 对生产影响很直接：Producer 使用 `acks=all` 时，Leader 需要 ISR 满足 `min.insync.replicas` 后才返回成功；ISR 缩小到低于要求时，写入会失败。ISR 也影响故障选主，Leader 故障时通常优先从 ISR 中选新 Leader，因为这些副本数据更完整。

## 简短回答

AR 是分区全部副本，ISR 是和 Leader 保持同步的副本，OSR 是落后副本。ISR 伸缩反映副本复制健康，影响 `acks=all` 写入是否成功，也影响故障时能否安全选主。

## 实战场景

Producer 报 NotEnoughReplicas，查看 Topic 发现 ISR 从 3 缩到 1。排查 Broker 磁盘 IO 和网络后恢复异常节点，ISR 回到 3 后写入恢复。这类失败不是单纯故障，而是可靠性保护。

## 常见追问

### 追问 1：ISR 缩小一定影响业务吗？

不一定，只有低于 `min.insync.replicas` 或故障选主时影响更明显。

### 追问 2：能否简单放宽 ISR 判定？

不建议用参数掩盖磁盘、网络或 Broker 性能问题。

### 追问 3：为什么从 ISR 选主？

ISR 副本数据更完整，能降低已确认消息丢失风险。

## 易错点

- 认为副本存在就等于可靠。
- 忽略 ISR 缩小对写入确认的影响。
- 为避免告警盲目降低 `min.insync.replicas`。

## 相关命令 / 配置 / 示例

```bash
kafka-topics.sh --bootstrap-server broker1:9092 --describe --topic payment-events
```
