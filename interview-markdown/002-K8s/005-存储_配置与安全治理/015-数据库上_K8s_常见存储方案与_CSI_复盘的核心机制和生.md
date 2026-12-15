# 数据库上 K8s、常见存储方案与 CSI 复盘的核心机制和生产边界是什么？

# 题目：数据库上 K8s、常见存储方案与 CSI 复盘的核心机制和生产边界是什么？

## 面试官考察点

- 能否给出数据库上 K8s 的可操作判据列表（IOPS、延迟、重调度影响、备份恢复时间），而不是"可以或不可以"的二元结论。
- 是否理解 StatefulSet 为数据库提供的三个关键保障：稳定网络标识、独立持久卷、有序部署和扩缩。
- 能否区分"云托管数据库服务"、"K8s Operator 管理数据库"和"手动在 K8s 上跑数据库"三种模式的适用场景。

## 回答思路

1. 先给数据库上 K8s 的判据清单，每项对应一个具体的技术评估点。
2. 展开 StatefulSet 的三个保障，结合数据库启动和故障恢复流程说明。
3. 对比三种数据库运行模式的 trade-off：云服务（RDS 等）省心但贵、Operator（如 Zalando Postgres Operator）自动化但需运维能力、手动部署极致灵活但风险高。

## 标准答案

数据库能不能上 K8s，不能用一个"能"或"不能"回答。需要从几个维度评估。IOPS 和延迟：你的存储方案（CSI + 底层存储）能不能满足数据库的 IOPS 要求？云厂商的块存储（GP3/io2/Premium SSD）提供了可配置的 IOPS，但峰值仍然受限于卷大小。K8s 上的网络存储（Ceph RBD、Longhorn）还会引入额外的网络延迟——对延迟敏感的 OLTP 数据库（如 MySQL、PostgreSQL），网络存储的额外 1-2ms 延迟在查询放大后会很明显。重调度影响：数据库 Pod 被调度器迁移到另一个节点时，会发生 detach -> attach 的切换，这个过程通常几十秒到几分钟。如果是主库，这可能是业务完全不可用的时间窗口。数据一致性和备份：K8s 能做 VolumeSnapshot，但数据库的快照需要应用层一致性——你必须在打快照前 FLUSH TABLES WITH READ LOCK 或做 checkpoint。Operator 通常内置了这种逻辑。

StatefulSet 为有状态应用提供了三个核心保障。稳定网络标识：每个 Pod 名称是固定的（如 mysql-0、mysql-1），重启后名称不变，DNS 记录（如 mysql-0.mysql-headless.default.svc.cluster.local）固定，这对数据库的主从复制拓扑至关重要。独立持久卷：volumeClaimTemplates 确保每个 Pod 有自己专用的 PVC/PV，Pod-0 的卷不会被 Pod-1 挂载——数据不混淆。有序部署和扩缩：从 mysql-0 开始逐个启动，等前一个 Ready 才启动下一个。这保证了主从复制在集群重建时能从正确的节点恢复。有序缩容则从最后一个副本开始删除。

三种运行模式选型。云托管数据库服务（RDS、Cloud SQL、Azure Database）——最大程度减少运维工作，自动备份、多 AZ、自动 failover，但成本高且有厂商锁定。K8s Operator（Zalando Postgres Operator、Percona Operator for MySQL、StackGres）——在 K8s 上自动化部署、备份、扩容、failover，把数据库当 CR 管理，运维体验好但需要 Operator 本身的运维能力。手动在 K8s 上跑 StatefulSet + PVC——最灵活但所有事都要自己做：备份脚本、监控、扩容、failover、版本升级。绝大多数企业应该在前两种之间选择，极少有场景需要手动部署生产数据库到 K8s 上。

## 简短回答

数据库上 K8s 要评估 IOPS/延迟、重调度影响、备份恢复能力。StatefulSet 提供稳定网络标识、独立卷、有序部署来支撑有状态应用。三种模式：云托管省心但贵、Operator 自动化但需运维能力、手动灵活但风险高。大部分场景选 Operator 或云托管，极少手动。

## 实战场景

某团队在 K8s 上手动跑 PostgreSQL StatefulSet，某天节点宕机后 Pod 自动重调度到新节点，卷重新挂载后数据库启动时报 WAL 日志损坏——因为在宕机瞬间有未刷盘的写入。修复靠 WAL archive 到 S3 后做了 Point-in-Time Recovery。教训：如果你没有自动化 WAL archive、没有验证过 failover 恢复流程，数据库就不该上 K8s。后来团队迁移到了 CloudNativePG Operator，内置了 WAL archive 和自动 failover。

## 常见追问

### 追问 1：StatefulSet 的 Pod 名称固定，但 IP 会变吗？

Pod IP 在重建后会变。但 StatefulSet 通常配合 Headless Service，DNS 记录固定指向当前 Pod IP——比如 mysql-read.mysql-headless 指向所有 ready 的从库。所以应用不要硬编码 Pod IP，用 DNS 名访问。

### 追问 2：用什么 Operator 管理数据库？

PostgreSQL 推荐 CloudNativePG 或 Zalando Postgres Operator；MySQL 推荐 Percona Operator 或 MySQL Operator for K8s；MongoDB 推荐 Percona Server for MongoDB Operator 或 Community Operator。关键评估标准：是否有自动备份和 PITR、是否支持在线扩容、failover 是否自动化且被验证过。

### 追问 3：数据库在 K8s 上用 emptyDir 行不行？

绝对不行。emptyDir 随 Pod 删除就没了。即使你说"这只是测试环境"，但测试环境宕机丢数据会让你排查问题的上下文全丢。至少用 hostPath 或 local PV，最差也要有 PVC——哪怕背后是个慢速的 HDD。

## 易错点

- 数据库 Pod 设了 CPU limit 导致被 throttling，查询延迟剧烈抖动——数据库通常不给 CPU limit，或 limit 设得远大于 request。
- 只用 VolumeSnapshot 做数据库备份，不打 WAL archive——恢复时只能用快照，丢失从快照到故障时刻之间的所有数据。
- 数据库 StatefulSet 的 replicas 从 3 扩到 5，结果发现只有 3 个 PVC——volumeClaimTemplates 不会自动为新 Pod 创建缺失的 PVC。

## 相关命令 / 配置 / 示例

```bash
# 检查 StatefulSet 的 PVC 绑定
kubectl get sts -n prod
kubectl get pvc -n prod -l app=mysql

# 查看 Pod 的稳定 DNS 名
kubectl exec mysql-0 -n prod -- hostname -f

# 检查数据库存储的延迟（在节点上用 fio）
# fio --name=latency --rw=randread --bs=4k --size=1G --iodepth=1 --runtime=60 --direct=1 --filename=/path/to/pv/mount
```
