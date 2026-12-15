# Elasticsearch 的基础术语和数据模型如何串起来讲？

# 题目：Elasticsearch 的基础术语和数据模型如何串起来讲？

## 面试官考察点

- 是否能说明 cluster、node、index、document、field、shard、replica 的关系。
- 是否理解分片副本是 ES 扩展和高可用的核心单位。
- 是否能把这些概念落到日志索引设计上。

## 回答思路

1. 先从集群和节点讲到索引与文档。
2. 再说明主分片、副本分片和 Mapping。
3. 最后结合日志 data stream、ILM 和查询说明生产意义。

## 标准答案

Elasticsearch 集群由多个 node 组成，cluster 保存节点成员、索引元数据、Mapping 和分片路由等状态。index 是一类文档的逻辑集合，日志场景通常表现为 data stream 或 `logs-app-000001` 这类滚动索引。document 是一条 JSON 日志，field 是日志里的字段，例如 `@timestamp`、`service.name`、`message`、`status`。

Index 会被拆成 primary shard，主分片数量决定数据路由空间；replica shard 是主分片的副本，用于高可用和部分查询分担读。每个 shard 底层是 Lucene index，包含倒排索引、doc values、segment 等结构。Mapping 决定字段类型和搜索能力，例如 `message` 用 text，`service.name` 和 `trace_id` 用 keyword，耗时用 long，时间用 date。

面试里要把概念和运维联系起来：分片太多会增加 cluster state 和查询 fan-out，副本太少会降低容灾，Mapping 错会导致查询和聚合异常，ILM/rollover 用来让日志索引按大小和时间滚动，避免单个索引过大或历史索引无限堆积。

## 简短回答

ES 的数据模型是集群里有节点，索引里有文档和字段，索引拆成主分片和副本分片。日志平台要用 Mapping、分片、副本和 ILM 把这些概念落到可运维的索引设计上。

## 实战场景

一次日志查询慢，排查发现 `logs-*` 下有几千个小分片。理解 index、shard、replica 后，才能通过 rollover、shrink 或重建索引治理分片规模。

## 常见追问

### 追问 1：Type 现在还重要吗？

旧版本有 type 概念，现代 ES 已基本移除多 type 设计，生产回答应以 index、document、field 和 Mapping 为主。

### 追问 2：主分片和副本分片有什么区别？

写入先到主分片，再复制到副本；副本可承担读请求并在主分片节点故障时提升。

### 追问 3：为什么日志索引常用 data stream？

data stream 更适合时间序列数据，能和模板、ILM、rollover 结合，减少手工管理写入索引和历史索引。

## 易错点

- 把 index 当成数据库实例，把 shard 当成普通备份文件。
- 忽略 Mapping 和字段类型，只讲存 JSON。
- 认为副本越多越好，不考虑写入和磁盘成本。

## 相关命令 / 配置 / 示例

```bash
GET /_cluster/health?pretty
GET /_cat/nodes?v
GET /_cat/indices/logs-*?v
GET /_cat/shards/logs-*?v
GET /logs-app-*/_mapping
```
