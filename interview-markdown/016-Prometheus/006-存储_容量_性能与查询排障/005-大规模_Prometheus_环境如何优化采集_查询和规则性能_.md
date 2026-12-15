# 大规模 Prometheus 环境如何优化采集、查询和规则性能？

# 题目：大规模 Prometheus 环境如何优化采集、查询和规则性能？

## 面试官考察点

- 是否能从样本量、series 数、抓取间隔、分片和规则优化回答。
- 是否知道 recording rule、预聚合、查询限制和 Grafana 优化。
- 是否能说明什么时候引入远程存储或多副本架构。

## 回答思路

1. 先估算样本量和 series。
2. 再分别优化采集、存储、查询和规则。
3. 最后说明横向扩展方案。

## 标准答案

大规模优化先算账：targets 数、每个 target 样本数、scrape interval、series 数、保留时间和查询并发决定资源需求。采集侧关闭无用 collector，合理设置 interval/timeout/sample_limit，用 relabel 控制目标和标签。存储侧控制高基数、合理 retention、监控 WAL/compaction/磁盘。

查询侧用 recording rule 预计算常用聚合，Grafana 面板避免大范围高分辨率查询和无限正则，必要时限制 query concurrency、timeout 和 max samples。规则侧拆分 rule group，避免每 30 秒跑全局重查询。规模继续增长时，按集群、业务、地域分片 Prometheus，使用 Thanos/VM/Mimir 等做全局查询和长期存储。

## 简短回答

大规模调优核心是控制样本量和 series，优化 scrape、标签、retention、recording rule、Grafana 查询和规则组；规模超过单机能力时按业务/集群分片并接远程存储。

## 实战场景

上千台主机接入后，平台把 node_exporter 抓取从 15s 调到 30s，关闭高开销 collector，按 region 分片 Prometheus，并把服务级 QPS 做 recording rule。

## 常见追问

### 追问 1：什么时候该分片 Prometheus？

单实例 CPU/内存/磁盘/查询持续接近瓶颈，且优化指标和查询后仍无法满足增长时，应按集群、业务或地域分片。

### 追问 2：recording rule 优化什么？

把高频复杂查询提前计算成新 series，减少 Grafana 和告警重复扫描原始数据。

### 追问 3：sample_limit 有什么作用？

限制单次 scrape 最大样本数，防止某个 target 指标暴涨拖垮 Prometheus，但也可能丢弃关键样本，需要告警。

## 易错点

- 只靠加机器，不治理指标和查询。
- 所有大盘直接查原始高基数指标。
- 分片后没有全局视图和告警责任规划。

## 相关命令 / 配置 / 示例

```yaml
global:
  scrape_interval: 30s
scrape_configs:
  - job_name: app
    sample_limit: 10000

record: job:http_requests:rate5m
expr: sum by (job) (rate(http_requests_total[5m]))
```
