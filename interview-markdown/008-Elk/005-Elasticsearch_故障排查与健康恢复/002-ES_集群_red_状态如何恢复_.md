# ES 集群 red 状态如何恢复？

# 题目：ES 集群 red 状态如何恢复？

## 面试官考察点

- 是否知道 red 的关键是主分片未分配。
- 是否能按节点、磁盘、规则、损坏、快照逐层恢复。
- 是否能区分无损恢复、快照恢复和接受数据丢失的强制分配。

## 回答思路

1. 先定位 red 索引和 unassigned primary。
2. 再用 allocation explain 判断原因。
3. 最后按无损优先、快照其次、高风险最后处理。

## 标准答案

red 表示至少有一个主分片未分配，恢复必须先定位。查看 `_cluster/health?level=indices` 和 `_cat/shards`，找出 `prirep=p` 且 unassigned 的分片，再用 `_cluster/allocation/explain` 看为什么不能分配。常见原因是原节点离线、磁盘超过水位、allocation filtering 冲突、缺少数据层角色、分片损坏、快照恢复异常或索引元数据问题。

恢复原则是无损优先。如果原数据节点还能恢复，优先修复机器、网络或磁盘并让节点带原 data path 回来；如果磁盘水位阻止分配，扩容或清理空间；如果分配规则错误，修正 tier、awareness 或 exclude；如果数据确实丢失，优先从最近快照恢复。恢复过程中观察 `_cat/recovery` 和集群健康。

只有确认没有可恢复节点、没有可用快照，并且业务接受数据丢失时，才考虑 `allocate_stale_primary` 或 `allocate_empty_primary`。前者用过期副本提升为主，可能丢失最新写入；后者创建空主分片，等于丢弃该分片数据。删除 red 索引同样需要快照、合规和业务确认。

## 简短回答

red 恢复先找 unassigned 主分片，再看 allocation explain。优先恢复原节点、释放磁盘、修正规则或从快照恢复；强制 stale/empty primary 是最后的数据丢失方案。

## 实战场景

某 hot 节点宕机导致一个无副本主分片 red。磁盘仍完好时优先恢复原节点加入集群，主分片恢复后再补副本，而不是直接 allocate_empty_primary。

## 常见追问

### 追问 1：`allocate_stale_primary` 和 `allocate_empty_primary` 区别？

stale 使用过期副本，可能丢最近写入；empty 创建空主分片，原数据基本丢失。

### 追问 2：磁盘水位导致 red 时怎么处理？

扩容或清理空间，必要时短期调整水位，但要防止磁盘写满；随后等待自动分配。

### 追问 3：为什么不建议反复重启全集群？

会增加选主、恢复和 translog recovery 压力，red 的核心是具体主分片无法分配。

## 易错点

- 未确认快照和业务影响就执行高风险 reroute。
- 原节点可恢复时创建空主分片。
- 忽略 allocation filtering 和 tier role 这类配置原因。

## 相关命令 / 配置 / 示例

```bash
GET /_cluster/health?level=indices&pretty
GET /_cat/shards?v&h=index,shard,prirep,state,unassigned.reason,node&s=state,index
GET /_cluster/allocation/explain?pretty
GET /_cat/recovery?v&active_only=true
```

```json
POST /_cluster/reroute
{
  "commands": [
    {
      "allocate_stale_primary": {
        "index": "logs-app-000088",
        "shard": 3,
        "node": "hot-06",
        "accept_data_loss": true
      }
    }
  ]
}
```
