# Redis Cluster 不可用时如何定位槽位、节点和客户端问题？

# 题目：Redis Cluster 不可用时如何定位槽位、节点和客户端问题？

## 面试官考察点

- 是否能从 cluster_state、slot 覆盖、节点状态、复制和网络定位不可用。
- 是否知道修复 Cluster 操作有数据风险。
- 是否能结合客户端重定向和连接池排查。

## 回答思路

1. 先确认 cluster_state 和不可用范围。
2. 再检查 slot 是否完整、节点是否 fail、从库是否可提升、cluster bus 是否通。
3. 最后谨慎执行 meet、failover、reshard 或 fix。

## 标准答案

Redis Cluster 不可用先看 cluster_state:fail 的原因。常见问题包括部分 slot 未覆盖、主节点故障且无可用从库、节点间 cluster bus 不通、网络分区、复制延迟过高、磁盘或内存耗尽、客户端不处理重定向、认证或 TLS 配置不一致。

排查顺序是 CLUSTER INFO、CLUSTER NODES、CLUSTER SLOTS，再看每个节点 INFO replication、日志和网络连通性。slot 未覆盖会导致相关 key 不可用；多个主节点失联可能导致集群进入 fail。客户端侧要看 MOVED/ASK、连接池和 DNS/服务发现是否更新。

修复要保守。redis-cli --cluster fix、reshard、forget、meet、failover 都可能改变拓扑或 slot 归属，执行前必须备份、确认多数节点状态和业务影响。

## 简短回答

Cluster 不可用先看 cluster_state、slot 覆盖、节点 fail、从库提升、cluster bus 和客户端重定向。修复 slot 和拓扑前要备份并确认数据风险。

## 实战场景

集群部分 key 访问失败，CLUSTER INFO 显示 fail，CLUSTER NODES 发现某主节点宕机且无从库接管，对应 slot 不可用，需要恢复节点或从备份处理。

## 常见追问

### 追问 1：cluster_state:fail 一定是所有节点都坏了吗？

不一定，可能是部分 slot 未覆盖或关键主节点不可用。

### 追问 2：为什么客户端也会导致“集群不可用”？

客户端不支持重定向、连接池路由缓存错误或没有刷新 slot 映射时，会持续访问错误节点。

### 追问 3：修复 slot 前为什么要备份？

错误的 slot 修复或 reshard 可能造成数据覆盖、丢失或路由混乱。

## 易错点

- 直接执行 --cluster fix 不评估风险。
- 只看一个节点状态，不看全局 slot。
- 忽略客户端 MOVED/ASK 处理。

## 相关命令 / 配置 / 示例

```bash
CLUSTER INFO
CLUSTER NODES
CLUSTER SLOTS
redis-cli --cluster check <host>:<port>
redis-cli --cluster fix <host>:<port>
```
