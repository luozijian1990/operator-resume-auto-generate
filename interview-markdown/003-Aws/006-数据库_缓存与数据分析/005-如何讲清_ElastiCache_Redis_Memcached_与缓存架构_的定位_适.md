# 如何讲清 ElastiCache、Redis/Memcached 与缓存架构 的定位、适用场景和边界？

# 题目：如何讲清 ElastiCache、Redis/Memcached 与缓存架构 的定位、适用场景和边界？

## 面试官考察点

- 能否从数据结构和持久化需求出发做 Redis（Valkey）vs Memcached 的选型，而非笼统说"Redis 功能多所以选 Redis"。
- 是否理解不同缓存模式（cache-aside、read-through、write-through、write-behind）对性能和数据一致性的影响，并能在具体业务场景下推荐正确的组合。
- 能否说清 ElastiCache 的故障切换机制（自动 failover、DNS 切换、集群模式下的 slot 迁移）以及各自的恢复时间。

## 回答思路

1. 先问自己一个问题：这个缓存是否可以作为数据的唯一权威来源？绝大多数情况答案是否——缓存必须可重建。
2. 然后从两个引擎的本质差异切入：Redis 是单线程事件循环 + 数据结构服务器，Memcached 是多线程 + 纯 key-value。这个差异决定了它们在分片、持久化、集群模式上的不同路径。
3. 最后落地运维：参数组、子网组、安全组、备份窗口、维护窗口怎么配。缓存故障时怎么降级而不打穿数据库。

## 标准答案

选引擎之前先回答三个问题：你需要什么数据结构？需要持久化和高可用吗？团队的缓存运维能力边界在哪？Redis（及 AWS 力推的 Valkey）是单线程事件驱动的数据结构服务器——它不仅存字符串，还能操作 List、Set、Sorted Set、Hash、Stream 等——适合排行榜、限流、分布式锁、会话存储等复杂场景。Memcached 是多线程纯 key-value 模型，数据全在内存、进程退出即全部丢失，在简单缓存横向扩展和多核利用上有天然优势。

缓存模式的选取直接决定架构的一致性保证和故障容错。Cache-aside 是最常见模式：应用先查缓存，miss 则查数据库并把结果写回缓存。优点是对缓存故障天然容忍（miss 时降级走数据库），缺点是需要应用侧管理缓存逻辑、首次访问和缓存过期后的写回可能造成数据库瞬时压力。Read-through/Write-through 由缓存层代理所有读写——应用只与缓存交互——好处是简化应用代码，但缓存层成为关键路径瓶颈。Write-behind（write-back）异步把写操作刷到数据库，写入延迟极低但故障时丢数据的窗口最大。

ElastiCache 把这些开源引擎做了托管，但托管不等于零运维。Redis 集群模式下，数据按 16384 个 hash slot 分布在多个分片中，每个分片内的主-replica 关系独立。主节点故障时 ElastiCache 自动将优先级最高的 replica 提升为主，同时修改 DNS 使得客户端重连后指向新主。这个过程在集群模式下约需 1-3 分钟（包含 DNS 传播），非集群模式的 Multi-AZ failover 通常在 1 分钟内完成。关键细节：自动 failover 过程中客户端通常会经历短暂的连接中断和只读错误，应用必须实现重试和指数退避逻辑。

边界意识的体现是知道什么时候不该用 ElastiCache：极大数据量的持久化存储（大于节点内存的工作集）会导致频繁 eviction 和 SWAP，应该考虑 MemoryDB（兼容 Redis 但存储和数据分离，持久化在分布式存储层而非内存）或用 DynamoDB 做永久存储；需要强事务保证的场景不应该依赖缓存层提供一致性，应该推回到 RDS/DynamoDB 层解决。

## 简短回答

Redis/Valkey 适合需要数据结构、持久化和 HA 的场景；Memcached 适合简单 key-value 多线程横向分片。Cache-aside 最通用且容错好。ElastiCache 的自动 failover 不是瞬时的（1-3 分钟），应用层必须实现重试和降级逻辑。关键面试输出：你能画出缓存故障的降级路径图。

## 实战场景

一个电商秒杀活动，库存扣减需要原子性且不能超卖。纯 Redis 的 `DECR` 可以实现原子减库存，缓存更新 `product:123:stock` 可能和数据库里的库存表不一致。采用 write-through pattern：扣减时先写 Redis（lua 脚本做库存预扣减和防超卖检查），Redis 写成功后再用 SQS 异步写数据库做持久化记录。缓存故障时降到 SQS 直接写数据库，缺少了 Redis 的快速扣减闸门，库存扣减变慢但不会超卖。活动结束重建 Redis 缓存时从数据库中加载最终库存。

## 常见追问

### 追问 1：Redis Cluster 模式下客户端重定向（MOVED/ASK）对应用有什么影响？

MOVED 是硬重定向，告知客户端当前所连节点不持有该 key 的 slot，客户端应更新本地 slot 路由表后重连到正确节点。ASK 是临时重定向，出现在 slot 迁移过程中（slot 正在从节点 A 迁移到节点 B），客户端不应更新路由表、只需对该单次请求重定向到目标节点。如果客户端没有实现 MOVED/ASK 重定向（如用了老版本的 redis-cli），访问 slot 迁移中的 key 会直接报错。生产环境建议使用原生支持集群模式的客户端（如 JedisCluster、lettuce、redis-py-cluster）。

### 追问 2：Valkey 和 Redis OSS 在生产上目前差距在哪里，迁移风险大吗？

Valkey 是 Redis 7.2 的 fork（在 Redis 变更 License 后由 Linux 基金会主持维护），API 完全兼容 Redis OSS 7.2。ElastiCache 已正式支持 Valkey 引擎，迁移路径是从 Redis OSS 创建快照恢复为 Valkey 集群。短期风险：部分 Redis 第三方模块（RedisBloom、RedisGraph、RediSearch）在 Valkey 上的支持进度滞后，如果你的业务依赖这些模块，需要逐个确认；长期趋势：AWS 正在将新功能开发重点转向 Valkey，建议新项目直接用 Valkey。

### 追问 3：缓存和数据库双写不一致时，Cache-Aside 和 Write-Through 哪种更容易在生产上出问题？

两种模式的不一致窗口不同，没有绝对好坏。Cache-Aside 下，更新数据库 + 删除缓存（而非更新缓存）是不一致窗口最小的做法——如果先删缓存再更新数据库，可能在删缓存后更新数据库前的窗口内，读请求把旧数据写回缓存导致脏读。Write-Through 下缓存和数据库在同一个事务边界内更新，一致性更好但延迟更高，因为每次写操作都要等缓存和数据库都确认。生产经验：Cache-Aside + 先更新数据库再删缓存 + TTL 做最终兜底，是容忍度最好的组合。

## 易错点

- 不设 maxmemory-policy（默认 noeviction），内存满时 Redis 拒绝所有写入，缓存变成只读炸弹。
- 缓存 key 缺少 TTL 导致内存永远增长。
- Redis 开启 AOF 持久化但不监控 fork 引发的内存翻倍（写时复制），在 80% 内存使用率时触发 BGSAVE/AOF rewrite 导致 OOM。

## 相关命令 / 配置 / 示例

```bash
# 查看 ElastiCache 集群节点信息和端点
aws elasticache describe-cache-clusters --show-cache-node-info \
  --cache-cluster-id prod-redis-001 \
  --query 'CacheClusters[0].{Endpoint:CacheNodes[0].Endpoint,ParamGroup:CacheParameterGroup}'

# 启用自动 failover
aws elasticache modify-replication-group \
  --replication-group-id prod-redis-rg \
  --automatic-failover-enabled \
  --apply-immediately

# 查看 Redis 内部复制延迟
redis-cli -h <primary-endpoint> --tls -a <auth-token> INFO replication | grep master_repl_offset

# 修改参数组中的 maxmemory-policy
aws elasticache modify-cache-parameter-group \
  --cache-parameter-group-name prod-redis-params \
  --parameter-name-values ParameterName=maxmemory-policy,ParameterValue=volatile-lru
```
