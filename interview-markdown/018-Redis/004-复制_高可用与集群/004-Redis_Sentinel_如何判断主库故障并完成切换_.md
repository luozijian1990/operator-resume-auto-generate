# Redis Sentinel 如何判断主库故障并完成切换？

# 题目：Redis Sentinel 如何判断主库故障并完成切换？

## 面试官考察点

- 是否理解 Sentinel 的监控、主观下线、客观下线、quorum 和故障转移。
- 是否能说明切换期间的数据丢失窗口和客户端发现。
- 是否知道 Sentinel 自身也要多节点部署。

## 回答思路

1. 先说明 Sentinel 负责监控和自动故障转移。
2. 再展开 sdown、odown、quorum、leader 选举和 promote。
3. 最后补充客户端、数据一致性和运维验证。

## 标准答案

Sentinel 是 Redis 主从架构的高可用组件，负责监控 master/replica、通知、自动故障转移和配置发现。Sentinel 通过 PING 等方式判断实例是否主观下线；达到 quorum 后形成客观下线，再在 Sentinel 之间选出 leader 执行故障转移，选择合适从库提升为新主，并让其他从库改为复制新主。

切换不是零风险。Redis 主从是异步复制，原主故障前未复制到从库的数据可能丢失；切换期间客户端可能短暂写失败或读到旧主。Sentinel 自身也要部署多个节点，避免单点和误判。

生产上要配置合理的 down-after-milliseconds、failover-timeout、parallel-syncs、认证和通知脚本，并定期演练主库故障、网络隔离和客户端重连。

## 简短回答

Sentinel 监控主从，经过主观下线、客观下线、quorum 和 leader 选举后提升从库为新主。它解决自动切换，但异步复制仍有数据丢失窗口。

## 实战场景

主库宕机后，Sentinel 选出延迟较低的从库提升为主，应用通过 Sentinel 感知新主地址并重连。期间需要观察写失败、复制状态和业务错误率。

## 常见追问

### 追问 1：quorum 是什么？

判定 master 客观下线所需的 Sentinel 同意数量，不等同于 Sentinel 总数。

### 追问 2：Sentinel 能保证不丢数据吗？

不能。Redis 异步复制下，故障切换可能丢最近未复制的数据。

### 追问 3：为什么 Sentinel 要部署多个？

避免单点和误判，提高故障判断可靠性。

## 易错点

- 以为 Sentinel 等于强一致。
- 只部署一个 Sentinel。
- 客户端不支持 Sentinel 发现，切换后仍连旧主。

## 相关命令 / 配置 / 示例

```bash
redis-cli -p 26379 SENTINEL masters
redis-cli -p 26379 SENTINEL slaves <master-name>
redis-cli -p 26379 SENTINEL get-master-addr-by-name <master-name>
INFO replication
```
