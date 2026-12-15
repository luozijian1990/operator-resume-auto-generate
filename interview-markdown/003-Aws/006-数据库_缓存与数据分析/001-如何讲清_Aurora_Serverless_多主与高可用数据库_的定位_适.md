# 如何讲清 Aurora、Serverless、多主与高可用数据库 的定位、适用场景和边界？

# 题目：如何讲清 Aurora、Serverless、多主与高可用数据库 的定位、适用场景和边界？

## 面试官考察点

- 能否区分 Aurora 预置集群、Aurora Serverless v2 和多主集群三者各自的演进逻辑，而非把它们堆在一起当"高级 RDS"。
- 能否从故障域角度说清：集群卷跨 3 个 AZ 写 6 份副本、读写端点分离、Backtrack 窗口、快速 failover 与 RDS Multi-AZ 的本质差异。
- 能否结合具体的业务曲线（日间峰谷、月底结算批处理、全球多活）映射到正确的 Aurora 形态，并说明选错会有什么后果。

## 回答思路

1. 不要一上来就列功能清单。先说 Aurora 要解决 RDS 的什么瓶颈：存储与计算耦合导致副本延迟大、故障恢复慢。
2. 然后逐层拆：存储层（分布式、自修复、按 10GB 粒度自动扩展）、计算层（读写端点、副本提升 ≤30s）、Serverless 层（ACU 伸缩、v2 的秒级扩缩能力）、多主（冲突处理、适用窗口）。
3. 每条能力后面紧跟一个边界条件——什么情况下这能力会失效或反噬。

## 标准答案

Aurora 诞生的背景是传统 RDS 主备模式下存储和计算绑定在一起，主库出现故障时备库需要重放日志，恢复时间不固定，且只读副本同源复制延迟很难压到秒级以下。Aurora 的解法是把存储层下沉到一套跨 3 个 AZ 的分布式存储系统，写节点只需把 redo log 发到存储层，由存储层完成持久化和副本修复——这就是"日志即数据库"的核心。

在选型面上，首先要打破一个惯性思维：Aurora 预置、Serverless、多主不是"同一服务调几个参数"，而是三种不同的设计目标。预置模式适合稳定可预测的 OLTP 负载，Writer Endpoint 指向主实例，Reader Endpoint 在副本间做 DNS 轮询但不保证强一致。Serverless v2 可以在秒级窗口内从 0.5 ACU 扩到数百 ACU，适用间歇负载或多租户 SaaS，但冷启动仍然存在（从 0 ACU 唤醒需要若干秒），不适合对延迟抖动零容忍的核心交易链路。多主集群允许多个节点同时写入，底层用存储层的冲突检测来处理写冲突，仅适用于写入天然分片（如按租户、按地域分库）的场景，全局自增主键和唯一约束是它的噩梦。

高可用方面，Aurora 存储层默认跨 3 个 AZ 维护 6 份数据副本，任何一个 AZ 完全故障不影响读写——前提是 cluster 中有至少一个读实例在健康 AZ 中运行。写节点故障时，Aurora 会优先将同一个 AZ 的读实例提升为写节点（如果存在），其次才是跨 AZ 提升。cluster 中没有任何读实例时 failover 时间会显著延长，因为需要从存储层启动一个新实例。Global Database 用物理复制将主区域日志推送到最多 5 个次要区域，延迟通常在亚秒到数秒，可用于跨区域灾备和就近读。

生产运维要关注 AuroraReplicaLag（假设单位是毫秒，实际超过数十秒就要排查）、VolumeBytesUsed（注意增长趋势）、BufferCacheHitRatio（低命中率可能意味着工作集超过内存）、Deadlocks 和 LockWait 等 Performance Insights 指标。变更前用 `aws rds describe-db-clusters` 检查当前拓扑，变更后用 CloudWatch 告警确认延迟和错误率回到基线。

## 简短回答

Aurora 不是"高性能版 RDS"，而是通过存算分离实现了更快的故障恢复、更低的只读副本延迟和自动存储扩展。预置模式扛稳态 OLTP，Serverless v2 适合间歇负载（注意冷启动），多主只适合写入天然分片的场景。面试中关键是说出每种形态的能力边界和你在生产上踩过的坑。

## 实战场景

一个跨境电商平台，白天高峰期 QPS 2 万，夜间几乎为零。白天用预置 Aurora 的 r6g.4xlarge 扛交易流量，夜间如果为省成本关掉再重开会造成配置丢失和 DNS 变更。改用 Aurora Serverless v2：将最小 ACU 设为 2（保证内存缓存不全部清空），最大 ACU 设为 16，高峰时 ACU 自动拉高，夜间缩到 2 ACU 维持连接和缓冲池预热，比预留峰值容量节省约 40% 成本。

## 常见追问

### 追问 1：Aurora Global Database 和 Multi-Region Read Replica 在恢复时间目标上的差距有多大？

Global Database 跨区域复制的是存储层日志，延迟通常 < 1 秒，次要区域可独立提升为主区域（托管式切换）。普通跨区域只读副本走的是引擎层异步复制，主区域故障时副本需要手动提升，且提升后是一个独立集群，与原主区域集群不再关联。在 RTO 目标 < 2 分钟的灾备场景中，Global Database 是强依赖。

### 追问 2：Aurora Serverless v2 和 v1 在连接模型上有哪些不兼容变化需要应用层改造？

v1 依赖 Data API 或代理层来降低连接管理复杂性，v2 回归了与预置 Aurora 一致的 VPC 原生连接模型——好处是应用几乎零改造，但代价是连接数不再由代理缓冲，连接池配置、空闲超时和最大连接数要重新评估。同时 v2 不像 v1 那样支持按需暂停到 0 ACU，最小容量必须 ≥ 0.5 ACU，对"几乎不用"的库仍然有基础费用。

### 追问 3：Aurora 多主集群在生产上最容易被低估的坑是什么？

DDL 操作不是多主安全的，有些 DDL（如 ALTER TABLE）会在执行节点上短暂锁定——但其他节点看不见这个锁，可能在同时写入同一表时产生不可预期的冲突。实际生产中对多主集群做 schema 变更的推荐做法是先切回单主模式、执行 DDL、再打开多主。

## 易错点

- 把 Aurora Serverless v2 当"无限弹性"，不设最大 ACU 上限导致成本失控。
- 在多主集群中使用 AUTO_INCREMENT 主键却期望全局有序。
- 忘了 cluster 中至少保留一个读实例才能享受快速 failover。

## 相关命令 / 配置 / 示例

```bash
# 查看 Aurora 集群完整拓扑（端点、成员、Multi-AZ 状态）
aws rds describe-db-clusters --db-cluster-identifier prod-aurora-cluster \
  --query 'DBClusters[0].{Endpoints:Endpoint,Members:DBClusterMembers,MultiAZ:MultiAZ}'

# 手动触发 failover，指定目标副本
aws rds failover-db-cluster \
  --db-cluster-identifier prod-aurora-cluster \
  --target-db-instance-identifier prod-aurora-ro-1

# 调整 Serverless v2 容量范围
aws rds modify-db-cluster \
  --db-cluster-identifier dev-aurora-sls \
  --serverless-v2-scaling-configuration MinCapacity=2,MaxCapacity=16

# 检查 Global Database 成员和延迟
aws rds describe-global-clusters --global-cluster-identifier prod-global \
  --query 'GlobalClusters[0].GlobalClusterMembers[*].{Region:DBClusterArn, Lag:GlobalWriteForwardingStatus}'
```
