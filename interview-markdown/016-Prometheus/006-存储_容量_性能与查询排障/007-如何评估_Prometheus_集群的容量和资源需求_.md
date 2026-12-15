# 如何评估 Prometheus 集群的容量和资源需求？

# 题目：如何评估 Prometheus 集群的容量和资源需求？

## 面试官考察点

- 是否能从 targets、samples、series、interval、retention 估算。
- 是否知道内存、磁盘、CPU、网络和 remote_write 队列都要评估。
- 是否能制定增长、水位和扩容策略。

## 回答思路

1. 先估算采集样本量。
2. 再估算 series、磁盘和内存。
3. 最后补充查询、规则和增长冗余。

## 标准答案

容量评估从采集侧开始：target 数量 × 每 target 样本数 ÷ scrape interval 得到每秒样本写入量；series 数由指标名和标签组合决定；保留时间决定磁盘规模。磁盘还要考虑压缩率、WAL、block、增长冗余和故障恢复空间。内存主要看 head series、活跃 chunks、查询并发和规则计算。

生产评估要采集实际样本而不是只套公式。上线前压测典型 Exporter，观察 `scrape_samples_scraped`、`prometheus_tsdb_head_series`、CPU、内存、磁盘写入、查询延迟和 remote_write 队列。容量策略包括水位告警、按业务/集群分片、retention 调整、recording rule、指标准入和增长预算。

## 简短回答

容量评估看 target 数、每次样本数、scrape interval、series 数、retention、查询和规则并发。用实际 Prometheus 自身指标校准，再规划磁盘、内存、CPU、分片和增长冗余。

## 实战场景

接入 1000 台机器前，先抽样 node_exporter 样本数，估算每秒写入和 15 天磁盘，再在测试 Prometheus 中压测 Grafana 大盘和告警规则。

## 常见追问

### 追问 1：磁盘怎么粗估？

用实际环境每秒样本数和保留时间估算，再结合历史压缩率、WAL、block、冗余空间校准。不要只用理论值。

### 追问 2：内存和 series 有什么关系？

活跃 series、chunks、索引和查询都会占内存，series 数越高内存压力越大。

### 追问 3：容量告警应该监控什么？

磁盘剩余、head series 增长、样本写入速率、WAL、compaction、查询延迟、remote_write backlog 和进程内存。

## 易错点

- 只按主机数量估算，不看每个 target 样本数。
- 忽略查询和规则带来的 CPU/内存峰值。
- 没有增长冗余和容量水位告警。

## 相关命令 / 配置 / 示例

```promql
sum(scrape_samples_scraped)
sum(rate(prometheus_tsdb_head_samples_appended_total[5m]))
prometheus_tsdb_head_series
prometheus_tsdb_storage_blocks_bytes
```
