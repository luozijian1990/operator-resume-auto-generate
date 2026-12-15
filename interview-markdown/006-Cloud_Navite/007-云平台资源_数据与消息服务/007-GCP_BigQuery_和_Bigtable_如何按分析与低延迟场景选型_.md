# GCP BigQuery 和 Bigtable 如何按分析与低延迟场景选型？

# 题目：GCP BigQuery 和 Bigtable 如何按分析与低延迟场景选型？

## 面试官考察点

- 是否理解 BigQuery 是分析型数据仓库，Bigtable 是低延迟宽列 NoSQL。
- 是否能按查询模式、延迟、数据模型、成本和运维方式做选型。
- 是否知道 Bigtable 行键设计和 BigQuery 扫描/分区/聚簇对性能成本的影响。

## 回答思路

1. 先分别定位 BigQuery 和 Bigtable 的核心场景。
2. 再按访问模式对比：SQL 分析 vs 行键读写和范围扫描。
3. 最后补充数据管道组合：Dataflow/Pub/Sub 写入，Bigtable 服务在线，BigQuery 做离线分析。

## 标准答案

BigQuery 是全托管分析型数据仓库，适合大规模 SQL 分析、报表、临时查询、数据湖分析和机器学习特征探索。它把存储和计算托管化，用户主要关心表设计、分区、聚簇、权限、查询成本和数据治理。它适合秒级到分钟级分析，不适合承担每次用户请求都要低毫秒返回的在线查询。

Bigtable 是托管宽列 NoSQL，适合海量高吞吐、低延迟的点查和按 row key 范围扫描，例如 IoT 时序数据、广告点击、监控指标、用户行为轨迹和高频事件存储。它的数据按行键范围分片，支持稀疏列和多版本时间戳。性能高度依赖 row key 设计，如果时间戳递增直接放前缀，容易写热点；复杂二级索引和 ad-hoc SQL 分析不是它的强项。

选型要看访问问题。需要 SQL 聚合、join、全表扫描、BI 报表和离线分析，选 BigQuery；需要在线服务按 key 低延迟读写、海量时间序列和高吞吐范围扫描，选 Bigtable。很多架构会组合使用：Pub/Sub 接事件，Dataflow 清洗后写 Bigtable 支撑在线查询，同时落 BigQuery 做统计分析。运维上 BigQuery 关注扫描量、分区裁剪和查询成本，Bigtable 关注节点容量、热点行键、读写延迟和存储增长。

## 简短回答

BigQuery 面向分析，强在 SQL、报表、聚合和大规模扫描；Bigtable 面向在线低延迟宽列存储，强在按 row key 点查和范围扫描。分析和 BI 选 BigQuery，实时高吞吐读写和时序/行为轨迹选 Bigtable。生产常用 Dataflow 同时写两边：Bigtable 服务在线，BigQuery 做离线分析。

## 实战场景

广告点击系统每秒写入大量事件。实时竞价需要按用户或广告位快速读取最近行为，写入 Bigtable；运营每天按地区、渠道、活动统计 ROI，事件同时进入 BigQuery。Bigtable row key 设计为打散前缀加业务键和反向时间，BigQuery 表按日期分区并按 campaign 聚簇。

## 常见追问

### 追问 1：Bigtable 为什么强调 row key 设计？

数据按 row key 范围分布，row key 决定读写分布和扫描效率。低基数或递增前缀会造成热点，查询模式不匹配会导致大量无效扫描。

### 追问 2：BigQuery 查询成本怎么控制？

使用分区和聚簇减少扫描量，避免 `SELECT *`，限制时间范围，查看执行计划，给重复报表使用物化视图或预聚合。

### 追问 3：Bigtable 能替代 BigQuery 做报表吗？

通常不适合。Bigtable 不擅长复杂 SQL、join 和任意维度聚合，报表分析应同步到 BigQuery 或其他分析系统。

## 易错点

- 用 BigQuery 承载在线毫秒级用户请求。
- Bigtable row key 使用递增时间戳前缀，造成写热点。
- 认为托管服务不需要容量和成本治理，忽略扫描量、节点数和数据保留。

## 相关命令 / 配置 / 示例

```bash
bq query --use_legacy_sql=false 'SELECT campaign, COUNT(*) FROM dataset.clicks WHERE event_date = CURRENT_DATE() GROUP BY campaign'
gcloud bigtable instances describe ads-online
gcloud bigtable clusters list --instances=ads-online
```
