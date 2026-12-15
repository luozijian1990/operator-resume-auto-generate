# ES Young GC、Old GC 和 Full GC 如何理解并排查？

# 题目：ES Young GC、Old GC 和 Full GC 如何理解并排查？

## 面试官考察点

- 是否能区分年轻代、老年代和 Full GC 的含义及影响。
- 是否能把 GC 问题和 ES heap 消耗根因关联起来。
- 是否能给出排查、止血和长期治理步骤。

## 回答思路

1. 先解释 Young GC、Old GC、Full GC 的区别。
2. 再说明 ES 中常见触发原因。
3. 最后给出诊断命令和处理策略。

## 标准答案

Young GC 主要回收年轻代短生命周期对象，频率可以较高但停顿应较短；Old GC 回收老年代对象，通常停顿更长，频繁发生说明老年代压力大；Full GC 会尝试回收整个堆和相关区域，停顿最重，对 ES 节点尤其危险，可能导致请求超时、节点心跳异常甚至 master 切换。

ES 中 GC 异常通常不是单纯 JVM 参数问题，而是 heap 被持续占用：高基数字段聚合、fielddata、深分页、大 bulk、脚本、查询缓存、segment metadata、小分片过多、动态 Mapping、coordination reduce 大结果集等。日志平台上，Kibana 全量历史聚合、Logstash 突发 bulk 和 Mapping 失控都可能诱发 Old/Full GC。

排查先看 GC 日志、`_nodes/stats/jvm` 的 collectors、heap pool、old collection time，再结合 breaker、fielddata、segments、tasks、hot threads、线程池 rejected 和慢查询。止血是取消重查询、限制 Kibana、降低 bulk、隔离协调节点或迁移热点分片；长期是修 Mapping、控分片、优化 DSL、合理 heap 和升级受支持版本。

## 简短回答

Young GC 回收年轻代，Old GC 回收老年代，Full GC 停顿最重。ES GC 异常多由大查询、fielddata、高基数聚合、大 bulk、小分片和 Mapping 失控导致，要先找 heap 根因。

## 实战场景

Full GC 告警后，发现协调节点在归并一个覆盖 60 天的高基数 terms 聚合。取消任务、限制 Dashboard 时间范围，并拆出专用协调节点后问题缓解。

## 常见追问

### 追问 1：Full GC 时第一反应是什么？

先保稳定：确认节点角色、是否 master，取消异常任务或限流，避免节点反复离线；同时收集 GC 和 stats 证据。

### 追问 2：Young GC 频繁一定有问题吗？

要看停顿时间和吞吐影响。频繁且短暂未必严重，若伴随 old 区上涨和请求超时才需要深入。

### 追问 3：调大 heap 能解决 Full GC 吗？

可能短期缓解，也可能让停顿更长并减少 page cache；必须先找内存消耗根因。

## 易错点

- 把 GC 问题只归因于 JVM 参数。
- Full GC 时反复重启节点，导致分片恢复压力叠加。
- 忽略协调节点大结果归并对 heap 的消耗。

## 相关命令 / 配置 / 示例

```bash
GET /_nodes/stats/jvm?filter_path=nodes.*.jvm.mem,nodes.*.jvm.gc
GET /_nodes/hot_threads
GET /_tasks?detailed=true&actions=*search
GET /_nodes/stats/indices,breaker
```

```bash
# 节点侧结合 GC 日志文件排查，路径按部署方式确认
grep -E "Pause|Full GC|Old" /var/log/elasticsearch/gc.log
```
