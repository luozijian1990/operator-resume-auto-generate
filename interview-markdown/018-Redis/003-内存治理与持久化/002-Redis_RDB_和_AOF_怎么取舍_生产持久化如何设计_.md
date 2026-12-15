# Redis RDB 和 AOF 怎么取舍，生产持久化如何设计？

# 题目：Redis RDB 和 AOF 怎么取舍，生产持久化如何设计？

## 面试官考察点

- 是否理解 RDB 和 AOF 的机制、优缺点和恢复边界。
- 是否能说明 appendfsync、AOF rewrite、fork 和数据丢失窗口。
- 是否能设计备份、恢复演练和持久化监控。

## 回答思路

1. 先比较 RDB 快照和 AOF 追加日志。
2. 再说明组合使用、刷盘策略和重写风险。
3. 最后结合主从、高可用、备份和恢复验证。

## 标准答案

RDB 是某个时间点的快照，文件紧凑、恢复快，适合备份和灾难恢复，但两次快照之间的数据可能丢失。AOF 记录写命令日志，数据丢失窗口更小，可配置 appendfsync always/everysec/no，生产常见 everysec，但文件更大，恢复较慢，需要 AOF rewrite 压缩。

很多生产环境会组合使用 RDB 和 AOF：RDB 负责定期备份，AOF 降低最近写入丢失窗口。风险点是 fork 带来的延迟抖动、磁盘 I/O、AOF rewrite、no-appendfsync-on-rewrite、磁盘满和文件损坏。主从和 Sentinel/Cluster 并不能替代持久化备份，因为误删或业务写错会同步到副本。

回答时要加恢复验证。持久化配置只是第一步，还要定期校验备份文件、在隔离环境恢复、验证数据完整性和恢复耗时。

## 简短回答

RDB 是快照，恢复快但丢失窗口较大；AOF 是追加日志，丢失窗口小但文件和恢复成本更高。生产常组合使用，并监控 fork、磁盘、rewrite 和恢复演练。

## 实战场景

缓存可以只用 RDB 或关闭持久化，但会话、计数等需要恢复的数据应启用 AOF everysec，并定期做 RDB/AOF 恢复演练。

## 常见追问

### 追问 1：AOF everysec 会不会丢数据？

可能丢最近约 1 秒内数据，具体取决于系统和崩溃时机。

### 追问 2：主从复制能替代备份吗？

不能，误写误删会复制到从库，备份要有历史版本和隔离存储。

### 追问 3：RDB fork 为什么影响性能？

fork 和 copy-on-write 会消耗 CPU、内存和磁盘 I/O，大实例更明显。

## 易错点

- 认为开启主从就不需要备份。
- 只配置持久化不做恢复演练。
- 忽略磁盘满和 AOF rewrite 风险。

## 相关命令 / 配置 / 示例

```bash
CONFIG GET save
CONFIG GET appendonly
CONFIG GET appendfsync
INFO persistence
BGSAVE
BGREWRITEAOF
```
