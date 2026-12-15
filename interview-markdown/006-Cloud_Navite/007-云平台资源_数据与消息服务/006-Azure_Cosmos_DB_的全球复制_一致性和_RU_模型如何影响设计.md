# Azure Cosmos DB 的全球复制、一致性和 RU 模型如何影响设计？

# 题目：Azure Cosmos DB 的全球复制、一致性和 RU 模型如何影响设计？

## 面试官考察点

- 是否理解 Cosmos DB 的全球分布、多模型 API、一致性级别和 RU 计费。
- 是否能说明分区键、吞吐、索引、延迟和成本之间的关系。
- 是否知道多区域写入、冲突处理、备份和限流排障。

## 回答思路

1. 先说明 Cosmos DB 适合全球低延迟、弹性扩展的 NoSQL 场景。
2. 再展开一致性、分区键和 RU/s 对读写延迟、成本和可用性的影响。
3. 最后补充生产治理：热点分区、429、索引、备份和多区域故障。

## 标准答案

Azure Cosmos DB 是全球分布式的托管 NoSQL 数据库，支持多种 API 模型，例如 Core SQL、MongoDB、Cassandra、Gremlin 和 Table。它的关键设计点包括多区域复制、可配置一致性、按 Request Units 计费和基于分区键的水平扩展。适合需要全球低延迟、弹性吞吐和灵活 schema 的用户画像、IoT、事件、配置、购物车等场景。

一致性级别会直接影响延迟、可用性和读写语义。Strong 一致性语义强但延迟和区域限制更大；Bounded Staleness 控制最大滞后；Session 常用于用户读自己写；Consistent Prefix 和 Eventual 延迟更低但读到旧数据的概率更高。多区域写入时还要考虑冲突解决策略，不能只打开复制就认为业务天然正确。

RU 模型要求把容量、查询和数据模型一起设计。点读通常便宜，跨分区查询、复杂排序、未命中索引和大文档会消耗更多 RU。分区键决定数据分布和吞吐上限，热点分区会导致局部 429 限流，即使整体 RU 看起来足够。生产中要监控 RU 消耗、429、P99 延迟、分区热点、索引策略和数据增长，按场景选择自动扩缩 RU 或预置吞吐，并做备份恢复和区域故障演练。

## 简短回答

Cosmos DB 的设计核心是区域、一致性、分区键和 RU。全球复制带来低延迟和高可用，但要选择一致性级别和冲突策略；分区键决定扩展和热点；RU 决定吞吐成本，跨分区查询和大文档会很贵。生产要监控 429、RU、水位、P99、热点分区、索引和备份恢复。

## 实战场景

全球购物车服务使用 Cosmos DB。用户读自己写要求强，选择 Session 一致性；分区键使用 `userId`，避免按地区造成热点；开启多区域读副本降低访问延迟。上线后发现促销期间部分大客户 429，排查发现少数 `userId` 写入过热，随后调整业务拆分和限流策略。

## 常见追问

### 追问 1：RU/s 是什么？

RU 是 Cosmos DB 对读写查询成本的抽象单位。点读、小文档、命中分区和合适索引消耗低；跨分区、复杂查询、大文档和高一致性通常消耗更高。

### 追问 2：分区键选错有什么后果？

会导致热点分区、跨分区查询增多、吞吐无法水平扩展和成本上升。分区键应兼顾访问模式、基数、数据分布和事务边界。

### 追问 3：多区域复制是否等于没有数据一致性问题？

不是。多区域提升可用性和就近访问，但一致性级别、写冲突、故障切换和业务幂等仍需要设计。

## 易错点

- 只按总 RU 看容量，忽略单分区热点。
- 默认索引策略不调整，复杂查询成本失控。
- 为所有场景选择 Strong 一致性，导致延迟和可用性不符合业务需求。

## 相关命令 / 配置 / 示例

```bash
az cosmosdb show --resource-group prod-rg --name user-profile-cosmos
az cosmosdb sql container throughput show --resource-group prod-rg --account-name user-profile-cosmos --database-name app --name profiles
az cosmosdb sql container show --resource-group prod-rg --account-name user-profile-cosmos --database-name app --name profiles
```
