# Memcached 适合什么场景，限制在哪里？

# 题目：Memcached 适合什么场景，限制在哪里？

## 面试官考察点

- 是否知道 Memcached 适合纯缓存和热点对象缓存。
- 是否能说明会话、页面片段、数据库查询结果等场景。
- 是否知道它不适合复杂结构、持久化和可靠队列。

## 回答思路

1. 先说明 Memcached 是简单高性能内存缓存。
2. 再列适合场景和访问模式。
3. 最后补充容量、淘汰、分片和数据丢失边界。

## 标准答案

Memcached 适合做简单、可丢失、低延迟的内存缓存，例如页面片段、用户资料快照、数据库查询结果、会话缓存和热点对象缓存。它的模型简单，key-value 存取直接，服务端不承担复杂数据结构和持久化。

Memcached 不适合需要复杂集合操作、排行榜、Stream、可靠队列、分布式锁强语义、持久化恢复和服务端分片管理的场景。分布式通常依赖客户端一致性哈希，节点变动会影响 key 分布，需要配合客户端和容量规划。

生产使用时要关注内存大小、item size、slab 分配、命中率、evictions、连接数和网络。业务必须能接受缓存丢失并有数据库回源保护。

## 简短回答

Memcached 适合简单对象缓存、页面片段、会话和查询结果缓存，前提是数据可丢失。它不适合复杂数据结构、持久化、可靠消息和服务端集群管理。

## 实战场景

一个内容站点把页面片段缓存到 Memcached，缓存丢失后可以回源数据库重建，适合它的纯缓存定位。

## 常见追问

### 追问 1：Memcached 重启后数据还在吗？

通常不在，内存缓存重启即丢失。

### 追问 2：节点扩容会有什么影响？

客户端哈希分布变化，部分 key miss 增加，需要预热和容量评估。

### 追问 3：什么时候不建议用 Memcached？

需要复杂数据结构、持久化、高可用自动切换或强业务语义时不建议。

## 易错点

- 把 Memcached 当持久存储。
- 不考虑节点变更带来的缓存 miss。
- 没有数据库回源限流。

## 相关命令 / 配置 / 示例

```bash
# 查看 Memcached 运行参数：最大内存、线程数、监听地址等
echo "stats settings" | nc <memcached-host> 11211
```
```bash
# 模拟大批量写入，观察各 slab class 的 evictions 变化
for i in $(seq 1 10000); do
  echo -e "set key_${i} 0 300 $((RANDOM % 1024 + 64))\r\n$(head -c $((RANDOM % 1024 + 64)) /dev/urandom | base64)" | nc -q0 <host> 11211 > /dev/null
done
echo "stats" | nc <memcached-host> 11211 | grep -E 'evictions|get_misses|curr_items'
```
```bash
# 查看单个 slab class 的内存利用率（chunk 使用率）
echo "stats slabs" | nc <memcached-host> 11211 | awk '/^STAT 5:/'  # class 5 为例
```
