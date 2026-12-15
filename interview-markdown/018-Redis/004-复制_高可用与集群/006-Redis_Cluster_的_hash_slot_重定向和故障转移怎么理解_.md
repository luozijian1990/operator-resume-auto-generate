# Redis Cluster 的 hash slot、重定向和故障转移怎么理解？

# 题目：Redis Cluster 的 hash slot、重定向和故障转移怎么理解？

## 面试官考察点

- 是否理解 16384 hash slot、slot 到节点映射和客户端重定向。
- 是否能说明 MOVED/ASK、hash tag、槽位迁移和故障转移。
- 是否知道跨 slot 多 key 操作限制和客户端要求。

## 回答思路

1. 先说明 Cluster 用 hash slot 做分片。
2. 再展开客户端路由、MOVED/ASK 和故障转移。
3. 最后补充跨 slot、扩缩容和运维风险。

## 标准答案

Redis Cluster 把 key 空间划分为 16384 个 hash slot，每个主节点负责一部分 slot，从节点复制主节点数据。客户端根据 key 计算 slot 并访问对应节点；如果访问错节点，会收到 MOVED 或 ASK 重定向。

Cluster 的优势是横向扩展容量和吞吐，并提供分片级高可用。节点故障时，如果主节点有可用从库，集群可以选举从库接管 slot。扩缩容通过迁移 slot 完成，迁移期间客户端要正确处理 ASK。多 key 操作要求 key 在同一 slot，可以用 hash tag 控制，例如 user:{1001}:profile 和 user:{1001}:cart。

生产重点是客户端必须支持 Cluster，监控 cluster_state、slot 覆盖、节点故障、复制延迟、重定向、热点 slot 和 reshard 进度。

## 简短回答

Redis Cluster 用 16384 个 hash slot 分片，客户端按 slot 路由，错节点会 MOVED/ASK 重定向。它能横向扩展，但有跨 slot 限制和客户端兼容要求。

## 实战场景

批量 MGET 多个用户 key 报 CROSSSLOT，说明这些 key 不在同一 slot，需要改业务访问方式或用 hash tag。

## 常见追问

### 追问 1：MOVED 和 ASK 区别是什么？

MOVED 表示 slot 归属已变更，客户端应更新路由；ASK 多见于迁移中，临时访问目标节点。

### 追问 2：Cluster 支持多 key 事务吗？

只支持同一 slot 内的多 key 操作，跨 slot 不支持。

### 追问 3：热点 key 在 Cluster 中怎么处理？

热点 key 仍会集中到一个 slot/节点，需要拆分、复制读、本地缓存或业务限流。

## 易错点

- 以为 Cluster 自动解决所有热点。
- 客户端不支持 MOVED/ASK。
- 不了解 hash tag 导致多 key 操作失败。

## 相关命令 / 配置 / 示例

```bash
CLUSTER INFO
CLUSTER NODES
CLUSTER SLOTS
redis-cli --cluster check <host>:<port>
```
