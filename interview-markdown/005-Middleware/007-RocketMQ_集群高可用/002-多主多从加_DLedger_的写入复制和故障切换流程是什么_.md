# 多主多从加 DLedger 的写入复制和故障切换流程是什么？

# 题目：多主多从加 DLedger 的写入复制和故障切换流程是什么？

## 面试官考察点

- 是否理解 DLedger 为 Broker 组提供复制和自动选主。
- 是否能描述 Producer 写 Leader、多数派复制、NameServer 路由刷新。
- 是否知道多数派不可用、跨地域延迟和版本兼容风险。

## 回答思路

1. 说明多个 Broker 组组成多主，每组内部 DLedger 复制。
2. 描述正常写入、复制和多数派确认。
3. 描述 Leader 故障、重新选主和客户端恢复。

## 标准答案

多主多从加 DLedger 可以理解为：集群中有多个 Broker 组，每组内部由 DLedger 管理多个副本，并选出一个 Leader 对外承担 Master 角色。多个 Broker 组的 Leader 共同形成多主写入能力，组内 Follower 通过 DLedger 日志复制保障可靠性。

正常写入流程是：Broker 启动后向 NameServer 注册路由；Producer 从 NameServer 获取 Topic 路由，选择对应 Broker 组 Leader 写入；Leader 追加日志并复制给组内 Follower；达到多数派确认后返回成功；Consumer 根据路由从 Broker 拉取消息。具体读写、确认和配置细节以 RocketMQ 和 DLedger 版本为准。

Leader 故障时，组内剩余副本通过 DLedger 选举新 Leader。新 Leader 更新到 NameServer，Producer/Consumer 在请求失败或定期刷新路由后感知新地址并继续读写。只要多数派副本可用，通常可以自动恢复；如果多数派不可用，该 Broker 组会牺牲可用性以保护一致性。

运维上要确保副本跨物理机或故障域分布，避免同组跨高延迟地域；监控 Leader 分布、选举次数、复制延迟、CommitLog 磁盘、NameServer 路由、发送失败、消费进度、重试和死信。迁移和升级必须做演练。

## 简短回答

DLedger 让每个 Broker 组内部通过多数派复制和选主实现自动故障切换。Producer 写当前 Leader，Leader 复制到多数副本后确认；Leader 挂了后组内重新选主，新 Leader 注册路由，客户端刷新后继续读写。

## 实战场景

某 Broker 组 Leader 宕机，监控显示 DLedger 发生选举，Producer 短暂失败后重试成功。恢复后检查多数派、复制延迟、consumerProgress 和副本故障域，避免多个副本落在同一宿主机。

## 常见追问

### 追问 1：DLedger 和传统主从区别？

传统主从故障切换可能依赖人工或外部机制，DLedger 通过多数派复制和选举自动切换。

### 追问 2：为什么需要多数派？

避免网络分区下双 Leader 写入，保护日志一致性。

### 追问 3：DLedger 能保证绝对不丢吗？

不能脱离配置和故障模型承诺，仍取决于复制、刷盘、客户端确认和业务幂等。

## 易错点

- 把 DLedger 当普通 Slave。
- 只讲自动切换，不讲多数派不可用时会停写。
- 跨地域部署同一 DLedger 组，忽略延迟和网络分区。

## 相关命令 / 配置 / 示例

```bash
mqadmin clusterList -n namesrv1:9876
mqadmin brokerStatus -n namesrv1:9876 -b broker-a:10911
mqadmin consumerProgress -n namesrv1:9876 -g order-consumer
```

```properties
enableDLegerCommitLog=true
dLegerGroup=broker-a
dLegerPeers=n0-192.168.1.10:40911;n1-192.168.1.11:40911;n2-192.168.1.12:40911
dLegerSelfId=n0
```
