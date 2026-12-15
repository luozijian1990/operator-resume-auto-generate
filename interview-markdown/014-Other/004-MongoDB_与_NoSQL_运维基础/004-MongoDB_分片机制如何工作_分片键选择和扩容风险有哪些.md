# MongoDB 分片机制如何工作，分片键选择和扩容风险有哪些？

# 题目：MongoDB 分片机制如何工作，分片键选择和扩容风险有哪些？

## 面试官考察点

- 是否理解 shard、mongos、config server、chunk 和 balancer。
- 是否能说明分片键选择影响数据分布和查询路由。
- 是否关注迁移、热点、容量、备份和运维复杂度。

## 回答思路

1. 先说明分片用于水平拆分数据和吞吐。
2. 再介绍核心组件和 chunk 迁移机制。
3. 最后重点讲分片键选择、热点和扩容治理。

## 标准答案

MongoDB 分片通过把集合数据按分片键划分到多个 shard，实现容量和吞吐的水平扩展。客户端通常连接 mongos，mongos 根据 config server 中的元数据把请求路由到对应 shard。数据以 chunk 为单位分布，balancer 负责在 shard 间迁移 chunk，保持相对均衡。

分片键是核心设计。好的分片键应有高基数、分布均匀、符合主要查询条件，并避免单调递增导致写入热点。如果查询不带分片键，mongos 可能广播到所有 shard，性能和资源消耗都会变差。范围分片适合范围查询但可能热点，哈希分片分布均匀但范围查询不友好。

分片不是免费扩容按钮。它引入 config server、mongos、balancer、chunk 迁移、跨 shard 查询、备份恢复和故障处理复杂度。实施前要做容量评估、查询画像、分片键压测和回滚预案；扩容期间监控迁移流量、复制延迟、慢查询和磁盘水位。

## 简短回答

MongoDB 分片由 shard、mongos、config server 和 chunk 组成。分片键决定数据分布和查询效率，选择不好会产生热点、广播查询和迁移压力。

## 实战场景

订单集合按自增订单号范围分片，所有新订单写入同一 shard 形成热点。改造时评估按用户 ID 哈希或复合键分片，并配合查询模式调整索引。

## 常见追问

### 追问 1：查询不带分片键会怎样？

可能 scatter-gather 到多个 shard，延迟和资源消耗增加。

### 追问 2：哈希分片有什么缺点？

写入分布均匀，但范围查询和按自然顺序扫描不友好。

### 追问 3：分片集群备份要注意什么？

要保证 config server 和各 shard 数据的一致性，使用支持分片的备份方案。

## 易错点

- 业务上线后才随意选择分片键。
- 认为分片一定能提升所有查询性能。
- 忽略 balancer 迁移对业务和复制延迟的影响。

## 相关命令 / 配置 / 示例

```javascript
sh.status()
sh.enableSharding("app")
sh.shardCollection("app.orders", {user_id: "hashed"})
db.orders.getShardDistribution()
db.orders.find({user_id: "u1"}).explain("executionStats")
```
