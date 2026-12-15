# Redis 内存淘汰策略怎么选，如何保护容量边界？

# 题目：Redis 内存淘汰策略怎么选，如何保护容量边界？

## 面试官考察点

- 是否理解 maxmemory 和淘汰策略的触发条件。
- 是否能区分 volatile/allkeys 与 LRU/LFU/random/ttl/noeviction。
- 是否能结合业务数据重要性选择策略并监控 evicted_keys。

## 回答思路

1. 先说明 Redis 到达 maxmemory 后才会按策略淘汰。
2. 再解释不同策略适用场景。
3. 最后补充容量、TTL、告警和业务影响。

## 标准答案

Redis 内存淘汰由 maxmemory 和 maxmemory-policy 控制。达到 maxmemory 后，Redis 根据策略淘汰 key 或拒绝写入。volatile-* 只在设置了过期时间的 key 中淘汰，allkeys-* 在所有 key 中淘汰；LRU 近似淘汰最近最少使用，LFU 淘汰低频访问，random 随机，ttl 优先淘汰快过期的 key，noeviction 会拒绝会增加内存的写命令。

策略选择要看业务语义。纯缓存场景常用 allkeys-lru 或 allkeys-lfu；只有带 TTL 的缓存可以考虑 volatile-lru/ttl；强依赖数据不能被淘汰的场景应考虑 noeviction 并通过容量告警提前处理。

生产上不能等 OOM 才处理。要监控 used_memory、maxmemory、mem_fragmentation_ratio、evicted_keys、expired_keys、keyspace_hits/misses 和热点 key。容量保护还包括合理 TTL、拆分实例、限制大 key 和写入速率。

## 简短回答

Redis 到达 maxmemory 后按 maxmemory-policy 淘汰。纯缓存常用 allkeys-lru/lfu，强依赖数据可用 noeviction 并提前告警。重点监控内存水位、淘汰数和命中率。

## 实战场景

缓存实例 evicted_keys 持续增长且命中率下降，说明容量不足或 TTL/key 设计不合理，需要扩容、拆分或调整策略。

## 常见追问

### 追问 1：volatile-lru 和 allkeys-lru 区别是什么？

volatile 只淘汰设置 TTL 的 key，allkeys 在所有 key 中淘汰。

### 追问 2：noeviction 会发生什么？

内存达到上限后，写入类命令会报错，读命令仍可执行。

### 追问 3：淘汰策略能代替容量规划吗？

不能。淘汰是保护机制，不是容量治理本身。

## 易错点

- 不设置 maxmemory。
- 业务关键数据和缓存混在同一淘汰实例。
- 只看 used_memory，不看 evicted_keys 和命中率。

## 相关命令 / 配置 / 示例

```bash
CONFIG GET maxmemory
CONFIG GET maxmemory-policy
INFO memory
INFO stats | grep evicted_keys
```
