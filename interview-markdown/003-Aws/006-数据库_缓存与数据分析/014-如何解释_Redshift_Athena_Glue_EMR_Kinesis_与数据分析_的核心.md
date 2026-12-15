# 如何解释 Redshift、Athena、Glue、EMR、Kinesis 与数据分析 的核心机制和生产限制？

# 题目：如何解释 Redshift、Athena、Glue、EMR、Kinesis 与数据分析 的核心机制和生产限制？

## 面试官考察点

- 是否理解 Redshift 的 MPP 架构核心——leader node 做查询计划和结果聚合、compute node 做并行执行——以及 distribution key / sort key / compression encoding 三大设计元素对查询性能的杠杆效应。
- 能否讲清楚 Kinesis shard 的容量模型和 `Enhanced Fan-Out` 的差异（标准消费者每个 shard 最高 2MB/s、Enhanced Fan-Out 每个消费者 2MB/s），以及 Lambda 作为 Kinesis consumer 的并发度控制。
- 是否理解 Glue 作业的 DPU（Data Processing Unit）概念和实际 Spark 资源配置的映射关系——并非 DPU 越多意味着作业越快。

## 回答思路

1. 从 Redshift 的列式存储和压缩讲起，解释为什么分析查询（通常只查少数列、扫大量行）在列存上性能远优于行存（RDS）。
2. 再讲 Kinesis 的 shard 容量限制和消费者模型——这是面试中分析服务最容易考到的硬核技术点。
3. 最后对比 Athena 和 Redshift 的计费模型本质差异（Athena 按扫描、Redshift 按时长）如何影响查询优化策略。

## 标准答案

Redshift 的性能瓶颈极少出现在"查得慢"，绝大多数情况是"数据分布错了导致数据 shuffle 过多"和"VACUUM/ANALYZE 没做导致统计信息过期"。leader node 收到查询后生成执行计划——它根据 distribution key 决定数据已经在哪个 compute node 上、从而决定是 colocate join（数据已在同一节点无需网络传输）还是需要 broadcast/redistribution。分布键选得对，大表 join 可以在本地完成；选错了，每次 join 都要在节点间 shuffle 大量数据——这个网络开销比计算开销大得多。排序键决定每个 slice 内数据的物理存储顺序，对范围查询和 Merge Join 性能影响巨大——最常见优化就是在 `datetime` 列上建 sort key 让时间范围查询只扫相关的 block。VACUUM 清理被标记为删除但未回收的空间（因为 Redshift 的 UPDATE/DELETE 是逻辑操作），ANALYZE 更新统计信息让优化器做出正确的 join 顺序和策略选择。

Kinesis 的 shard 容量是两个门：写门 1MB/s 或 1000 records/s（取先触达的限制），读门标准模式 2MB/s 共 5 次 GetRecords API call/s 共享于所有消费者——所有消费者加起来每秒只能拉 5 次，多消费者时拉取频率会下降。这就是为什么多个应用从同一个 stream 消费时需要用 Enhanced Fan-Out（EFO）——它为每个消费者分配独立的 shard 级别 2MB/s 带宽，不与其他消费者争抢。EFO 的代价是每个消费者每个 shard 有一份独立的消费费用。Lambda 作为 Kinesis consumer 时，每个 shard 对应一个 Lambda 并发实例——shard 数量决定了 Lambda 的最大并发数。如果 Lambda 的处理时间超过 stream 的批处理窗口（`Batch Window`），积压就开始累积，`IteratorAge` 上涨。

Athena vs Redshift 的计费模型差异影响着查询优化方向。Athena 按扫描的数据量计费（每 TB 约 $5），所以优化的核心是"让查询少扫数据"——分区裁剪、列式格式（Parquet/ORC 只读需要的列）、压缩、避免 `SELECT *`。Redshift 按时长收费（集群运行时间 × 单价），所以核心是让查询跑得快从而减少集群运行时间——分布键、排序键、查询重写、物化视图、适当的 WLM 队列配置。在成本优化上，Athena 提效的策略是"压缩 + 分区"，Redshift 的策略是"调优 + Auto Pause（暂停不用的集群）+ RA3 节点的 Managed Storage 降低存储成本"。

Glue 的 DPU 是一个容易误解的概念。1 DPU 对应 4 vCPU + 16GB 内存——这是在 Spark driver 和 executor 之间分配的。默认配置下，一个 Glue job 最少 2 DPU（1 给 driver + 1 给 executor）。如果作业只是小规模 ETL（几十 GB 数据、简单的 filter 和 join），2 DPU 足够。如果数据量上 TB 或者 join 产生大量 shuffle，增加 DPU 可以并行更多 task。但 DPU 增加到一定数量后可能边际效益递减——因为 driver 单点瓶颈（driver 只占用 1 DPU 的资源但负责所有 task 调度）、数据倾斜（某些分区数据量远超其他分区导致个别 task 长时间运行）、以及 S3 的请求限制（太多 task 同时读写 S3 触发 503 SlowDown）。

EMR 的管理模式也需要根据场景选择——长期运行集群 vs 临时集群（transient cluster）。长期集群适合交互式分析（Spark SQL、Hive 即席查询）和需要缓存数据在 HDFS 上的场景。临时集群在作业提交时创建、完成后自动销毁——适合批处理 ETL 和定期训练任务，成本远低于长驻集群。配合 Spot 实例、EMR 的 Instance Fleet 配置和自动伸缩策略，可以在保障可用性的前提下大幅降本。

## 简短回答

Redshift 的核心机制是 MPP 列存 + 分布/排序键驱动的本地化执行。Athena 基于 Presto 按扫描量收费——优化靠分区+列式格式。Glue 的 DPU 对应 4vCPU 16GB，增加 DPU 不总是加速。Kinesis shard 的读写门（1MB/2MB）是最小容量单元，多消费者争抢带宽需用 Enhanced Fan-Out。面试中画出数据在服务间的流动，并说出每个服务的容量/成本限制要素。

## 实战场景

一个数据团队发现 Redshift 集群的每周报表从 8 分钟涨到了 45 分钟。排查过程：① 检查 `STL_ALERT_EVENT_LOG`——发现了大量的"Very selective query"告警，说明统计信息过期导致优化器选择了错误的 join 策略（Nested Loop 而非 Hash Join）；② `SVV_TABLE_INFO` 显示几个事实表的 `unsorted` 比例 > 60%，VACUUM 很久没跑；③ `STL_QUERY` 和 `SVL_QUERY_SUMMARY` 揭示近 40% 的执行时间花在了"broadcast"步骤上——大表被广播到所有节点而非做 redistribution。修复：跑 `ANALYZE` 更新统计信息、跑 `VACUUM FULL` 回收空间、把最大的事实表的 distribution key 改为和 join 键一致（`DISTKEY`），查询时间回到 7 分钟。

## 常见追问

### 追问 1：Redshift RA3 和 DC2 节点类型的选择决策树是什么？

DC2 使用本地 SSD 存储——数据必须装在本地磁盘上，扩缩时都要重分布数据，弹性差，但单节点查询速度更快（本地 NVMe SSD 延迟低）。RA3 使用 Redshift Managed Storage（RMS）——热数据缓存在本地，冷数据自动放到 S3——扩缩时只需调整计算节点数无需大量数据重分布（因为数据在 S3 层是共享的），弹性更好。决策树：① 工作负载波动大、需要频繁扩缩 → RA3；② 数据量大（> 10TB）但工作集只占一部分 → RA3 利用自动缓存管理降低存储成本；③ 数据量 < 1TB、工作负载稳定、不需要弹性 → DC2 性价比更高；④ 需要 `Concurrency Scaling` 在高并发时段自动加临时集群 → 两者都支持但 RA3 扩展更快。

### 追问 2：Athena 的查询超时和 S3 的请求限制如何关联排查？

Athena 查询底层是对 S3 上文件的并行读取。如果一个表由数万个小文件（< 10MB）组成，Athena 的查询会发起大量 S3 GET 请求——触及 S3 的前缀请求限制（同一前缀每秒 3500 PUT/COPY/POST/DELETE 和 5500 GET/HEAD）。表象是 Athena 查询进行了几分钟后开始极慢然后超时，但实际是 S3 返回了 503 SlowDown。排查方法：CloudWatch Athena 指标 `TotalExecutionTime` 增长；同时 S3 的 `503Errors`（如果开启了 S3 请求日志）有大量错误。修复：用 Glue ETL 或 EMR 将小文件合并为大文件（推荐 128-512MB 的 Parquet 文件）、或启用 S3 的自动前缀重分布（S3 会自动调整分区以提升吞吐但需要时间冷却）。

### 追问 3：Glue 作业的 DPU 和实际 Spark executor 资源是怎么映射的，为什么 2 DPU 的作业可能比 6 DPU 的还快？

Glue 的标准 Spark 配置下：driver 固定分配 1 DPU。剩余 DPU 分配给 executor。2 DPU = 1 driver + 1 executor（4vCPU 16GB）；6 DPU = 1 driver + 5 executor（每个也是 4vCPU 16GB，或者通过参数调整为不同比例）。2 DPU 可能更快的原因：① 数据量小（几个 GB），executor 多了以后 task 分配过于碎片化、调度开销占比放大；② 产生了更多的 shuffle——多了 executor 意味着更多并行 task 同时读写 shuffle 文件，网络和磁盘 I/O 成为瓶颈；③ 某个 key 的数据倾斜在有更多 executor 时变得更严重——因为少数几个 task 处理了超过 80% 的数据，其他 task 空转。解决方案：检查 Glue job 的 Spark UI（CloudWatch logs 中的 Spark History Server 链接），看 task 的时间分布和 shuffle read/write 大小——判断是否需要倾斜处理（salting key）或调整 DPU。

## 易错点

- Redshift 不做 VACUUM 也不启用 Auto Vacuum——表膨胀数倍后扫描开销越来越大。
- Kinesis 的 Lambda consumer 并发数打到上限（等于 shard 数）后处理变慢，但没监控 `IteratorAge` 导致数据积压到被 trim。
- 把所有大小文件（包括日志流的小文件）直接供 Athena 查询——数万个 < 1MB 的文件导致查询极慢和 S3 限流。

## 相关命令 / 配置 / 示例

```bash
# Redshift 检查表统计信息和碎片率
# SELECT "table", size, tbl_rows, unsorted, stats_off FROM SVV_TABLE_INFO WHERE "schema"='public' ORDER BY size DESC;

# 运行 Redshift VACUUM 和 ANALYZE
# VACUUM FULL fact_orders;
# ANALYZE fact_orders;

# 查看 Kinesis iterator age（消费延迟）
aws cloudwatch get-metric-statistics \
  --namespace AWS/Kinesis --metric-name GetRecords.IteratorAgeMilliseconds \
  --dimensions Name=StreamName,Value=clickstream \
  --start-time 2026-06-23T00:00:00Z --end-time 2026-06-24T00:00:00Z --period 300 \
  --statistics Maximum

# Glue job 查看 Spark UI（从日志中找 Spark History Server URL）
aws logs filter-log-events \
  --log-group-name /aws-glue/jobs/output \
  --filter-pattern "SparkContext: Starting" --limit 5

# 查看 Glue 作业的 DPU 使用情况（从 metrics）
aws cloudwatch get-metric-statistics \
  --namespace Glue --metric-name glue.driver.ExecutorAllocating \
  --dimensions Name=JobName,Value=prod-etl-job Name=JobRunId,Value=jr_xxxx \
  --start-time 2026-06-23T00:00:00Z --end-time 2026-06-24T00:00:00Z --period 60 \
  --statistics Average
```
