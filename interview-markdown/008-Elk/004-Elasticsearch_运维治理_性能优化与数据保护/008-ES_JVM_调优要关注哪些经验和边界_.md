# ES JVM 调优要关注哪些经验和边界？

# 题目：ES JVM 调优要关注哪些经验和边界？

## 面试官考察点

- 是否能说明 heap、GC、压缩指针和 OS page cache 的平衡。
- 是否知道 ES heap 常见消耗来源。
- 是否能把 JVM 调优和查询、分片、Mapping 根因联系起来。

## 回答思路

1. 先说明 heap 不是越大越好。
2. 再讲 GC、fielddata、breaker、分片和查询消耗。
3. 最后给出调优和验证方法。

## 标准答案

ES JVM 调优首先是合理设置 heap。常见原则是 Xms=Xmx，避免运行时扩缩容；heap 不应占满机器内存，要给 Lucene 文件和 OS page cache 留空间；过大的 heap 会增加 GC 停顿，并可能失去 compressed oops 优势。较新版本有自动 heap 配置，但生产仍要结合节点角色、内存、容器限制和负载核对。

heap 高不一定靠调大解决。常见消耗包括 fielddata、request/query cache、聚合、深分页、大 bulk、segment metadata、大量小分片、动态 Mapping、script、breaker 和 pending tasks。日志平台里最常见的是高基数字段聚合、text fielddata、小分片过多和 Kibana 大范围查询。GC 频繁时要结合 GC 日志、`_nodes/stats/jvm`、breaker、fielddata、segments 和 hot threads 看根因。

调优动作包括规范 Mapping、禁止 text fielddata、控制分片数、限制 Kibana 查询范围、优化 bulk、隔离 master/coordinating/data 角色、升级到受支持版本和合适 GC。改 heap、GC 参数和容器内存前要有压测和回滚，避免把 page cache 压小后查询更慢。

## 简短回答

ES JVM 调优核心是合理 heap 与 OS cache 平衡，Xms=Xmx，排查 fielddata、聚合、大 bulk、小分片和 GC 根因。不能只靠调大 heap。

## 实战场景

节点 heap 长期 85%，old GC 频繁。排查发现有人对 `message` text 字段做 terms 聚合加载 fielddata；改用 keyword 字段并禁用 fielddata 后恢复。

## 常见追问

### 追问 1：heap 为什么不能给太大？

大 heap 会增加 GC 停顿并挤压 OS page cache，ES 查询依赖文件系统缓存。

### 追问 2：fielddata 为什么危险？

它会把 text 字段数据加载到 heap 做排序聚合，高基数字段可能迅速打满内存。

### 追问 3：JVM 调优和分片有什么关系？

每个分片和 segment 都有元数据开销，小分片过多会持续消耗 heap 和集群状态资源。

## 易错点

- 看到 heap 高就直接加大 Xmx。
- 忽略 OS page cache，把机器内存几乎都给 JVM。
- 不查查询和 Mapping 根因，只改 GC 参数。

## 相关命令 / 配置 / 示例

```bash
GET /_nodes/stats/jvm,indices,breaker
GET /_cat/fielddata?v
GET /_cat/segments?v
GET /_nodes/hot_threads
```

```yaml
-Xms16g
-Xmx16g
```
