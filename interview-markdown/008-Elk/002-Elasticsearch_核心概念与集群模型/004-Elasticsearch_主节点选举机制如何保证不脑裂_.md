# Elasticsearch 主节点选举机制如何保证不脑裂？

# 题目：Elasticsearch 主节点选举机制如何保证不脑裂？

## 面试官考察点

- 是否理解 master-eligible 节点、投票配置和多数派。
- 是否能区分旧版 minimum_master_nodes 与新协调机制。
- 是否能给出生产 master 节点部署建议。

## 回答思路

1. 先说明主节点负责集群状态而不是数据读写中心。
2. 再讲投票、多数派和网络分区。
3. 最后讲生产部署、首次引导和故障排查。

## 标准答案

ES 主节点由 master-eligible 节点选举产生，负责维护和发布集群状态，包括节点成员、索引元数据、Mapping、分片路由和分配决策。选举的核心目标是同一时间只有一个被多数派认可的主节点，避免网络分区时两个分区同时修改集群状态。

现代 ES 使用基于投票配置的集群协调机制。候选节点在新的 term 中发起选举，获得 voting configuration 中多数投票后成为主节点；集群状态发布也需要被确认。生产通常部署 3 个专用 master-eligible 节点，可以容忍 1 台故障。2 台 master 节点并不理想，因为故障 1 台就无法获得多数派。voting-only 节点可以参与投票但不会成为主节点。

首次创建集群时使用 `cluster.initial_master_nodes` 引导初始投票配置，集群形成后应移除。旧版通过 `discovery.zen.minimum_master_nodes` 防脑裂，配置错误风险较高；回答时要说明版本差异，不要把旧参数当成所有版本通用方案。

## 简短回答

ES 通过 master-eligible 节点投票和多数派选出主节点，主节点发布集群状态。生产常用 3 个专用 master 节点，首次引导后移除 `cluster.initial_master_nodes`，避免脑裂和误引导。

## 实战场景

三 master 集群中当前 master 宕机，剩余两台形成多数派并选出新 master；被网络隔离的一台拿不到多数投票，不能独立形成有效集群，从机制上避免脑裂。

## 常见追问

### 追问 1：为什么不建议两个 master 节点？

两个投票节点的多数派是 2，任意一台故障后剩下 1 台无法选主，容错反而差。

### 追问 2：`cluster.initial_master_nodes` 能一直留着吗？

不建议。它只用于首次引导，长期保留可能在数据目录异常或误操作时引导出新集群。

### 追问 3：主节点切换时业务读写会怎样？

可能短暂受影响，集群状态发布暂停；数据节点不需要重启，恢复后读写继续，但要观察分片分配和客户端重试。

## 易错点

- 把主节点选举和主分片提升混淆。
- 认为 master 节点越多越好，不考虑投票和状态发布成本。
- 把旧版 `minimum_master_nodes` 当成新版配置。

## 相关命令 / 配置 / 示例

```bash
GET /_cat/master?v
GET /_cat/nodes?v&h=name,ip,roles,master
GET /_cluster/state?filter_path=cluster_uuid,master_node,version
```

```yaml
cluster.initial_master_nodes:
  - master-01
  - master-02
  - master-03
node.roles: [ master ]
```
