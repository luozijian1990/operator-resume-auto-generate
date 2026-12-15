# Memcached 的多线程、slab 和 LRU 工作机制怎么讲？

# 题目：Memcached 的多线程、slab 和 LRU 工作机制怎么讲？

## 面试官考察点

- 是否理解 Memcached 多线程事件模型和 slab 内存分配。
- 是否知道 LRU 淘汰、item size、客户端分片和无持久化特点。
- 是否能用 stats 指标排查命中率和淘汰问题。

## 回答思路

1. 先说明 Memcached 是内存 key-value 缓存服务。
2. 再展开多线程、slab、LRU 和客户端路由。
3. 最后说明监控和容量治理。

## 标准答案

Memcached 是简单的内存 key-value 缓存服务，通常采用多线程处理网络请求。内存管理使用 slab allocator，把内存划分为不同大小的 slab class，item 按大小放入合适 class，减少频繁 malloc/free 的开销。

淘汰通常基于 LRU 类策略，当某个 slab class 空间不足时，会淘汰该 class 中较旧的数据。因为 slab class 之间空间不一定能灵活互借，可能出现总体内存还够但某类 item 淘汰明显的情况。Memcached 服务端一般不提供 Redis Cluster 那种 slot 分片，分布式多由客户端一致性哈希实现。

排查时重点看 get_hits/get_misses、evictions、curr_items、bytes、limit_maxbytes、threads、conn_yields 和各 slab class 统计。命中率下降或 evictions 增长，通常要评估容量、item 大小分布、TTL 和热点。

## 简短回答

Memcached 是多线程内存 key-value 缓存，使用 slab 分配内存，按 LRU 类策略淘汰，分布式常靠客户端一致性哈希。重点监控命中率、evictions、slab 和连接。

## 实战场景

某类大对象频繁被淘汰，但总体内存不高，可能是对应 slab class 压力大，需要调整对象大小、拆分缓存或扩容。

## 常见追问

### 追问 1：slab 有什么好处？

减少内存分配碎片和频繁 malloc/free，提高缓存服务稳定性。

### 追问 2：evictions 增长说明什么？

说明缓存空间不足或某 slab class 压力大，旧 item 被淘汰。

### 追问 3：Memcached 服务端负责分片吗？

通常不负责，客户端通过一致性哈希选择节点。

## 易错点

- 只看总内存，不看 slab class。
- 以为 Memcached 有内建持久化。
- 节点变更不考虑客户端哈希影响。

## 相关命令 / 配置 / 示例

```bash
# 查看 Memcached 多线程配置：工作线程数、连接队列、哈希算法
echo "stats settings" | nc <memcached-host> 11211 | grep -E 'num_threads|hash_algorithm|maxconns'
```
```bash
# 分析 slab class 分配不均：某个 class 的 evictions 显著高于其他
echo "stats slabs" | nc <memcached-host> 11211 | grep -E 'chunk_size|total_chunks|used_chunks|evicted'
# 输出示例：class 1 chunk_size=96 used=8192 evicted=0 → 小对象充足
#          class 10 chunk_size=1024 used=512 evicted=15000 → 大对象频繁淘汰！
```
```bash
# 查看 LRU 爬虫状态（Memcached 1.5+ 自带 LRU crawler 做更精确淘汰）
echo "stats lru_crawler" | nc <memcached-host> 11211
```
```bash
# Memcached 启动参数示例：调整 slab 增长因子和工作线程数
# memcached -m 2048 -f 1.25 -t 8 -u nobody -l 10.0.0.1 -p 11211
# -m 2048: 最大内存 2GB  -f 1.25: slab 增长因子  -t 8: 8 个工作线程
```
