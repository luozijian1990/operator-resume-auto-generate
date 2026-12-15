# Redis 阻塞或卡顿时应该按什么链路排查？

# 题目：Redis 阻塞或卡顿时应该按什么链路排查？

## 面试官考察点

- 是否能分层排查 Redis 卡顿：命令、数据、持久化、复制、网络、客户端和系统资源。
- 是否能使用 SLOWLOG、LATENCY、INFO、bigkeys 等工具。
- 是否知道恢复时要先止血再做结构优化。

## 回答思路

1. 先确认影响范围和延迟时间窗口。
2. 再按慢命令、大 key、持久化、复制、网络、客户端缓冲和系统资源排查。
3. 最后给出止血、修复和长期治理方案。

## 标准答案

Redis 卡顿排查先定范围：是单实例、某个分片、某类命令、某个客户端还是整个集群。然后对齐时间窗口，看 SLOWLOG、LATENCY、INFO commandstats、CPU、内存、网络、复制和持久化。

常见根因包括大 key 全量读取或删除、KEYS/SMEMBERS/LRANGE 大范围命令、复杂 Lua、AOF fsync 抖动、RDB fork、子进程 copy-on-write、客户端输出缓冲堆积、网络抖动、主从同步和系统 swap。Cluster 场景还要看单分片热点和 MOVED/ASK 重定向。

止血可以先禁用危险命令、限流问题客户端、拆分热点、调整超时、暂停低优先级任务或切流；长期要做 key 设计规范、慢命令告警、大 key 巡检、pipeline 批量优化、容量隔离和压测。

## 简短回答

Redis 卡顿按时间窗口查 SLOWLOG、LATENCY、INFO、bigkeys、持久化、复制、网络和客户端。常见原因是慢命令、大 key、Lua、fork、AOF、输出缓冲和系统资源。

## 实战场景

凌晨定时任务执行 KEYS user:* 导致主线程阻塞，业务请求排队。止血先停任务，再改 SCAN 分批，并给危险命令加审计。

## 常见追问

### 追问 1：SLOWLOG 为空就说明 Redis 没问题吗？

不一定。SLOWLOG 不包含排队、网络传输和客户端读取耗时。

### 追问 2：大 key 删除怎么降低影响？

用 UNLINK 异步释放，或分批删除集合成员，避免 DEL 阻塞。

### 追问 3：为什么 fork 会卡顿？

RDB/AOF rewrite fork 子进程时会有内存页表复制和 copy-on-write 压力。

## 易错点

- 没有时间窗口就盲查。
- 只看 SLOWLOG，不看 LATENCY 和系统指标。
- 用 DEL 一次删除超大 key。

## 相关命令 / 配置 / 示例

```bash
SLOWLOG GET 50
LATENCY DOCTOR
INFO commandstats
INFO persistence
redis-cli --bigkeys
```
