# Kibana Dashboard 应该如何设计日志图表和可视化？

# 题目：Kibana Dashboard 应该如何设计日志图表和可视化？

## 面试官考察点

- 是否能按日志运营和故障排查目标选择 Lens、柱状图、折线图、表格等图表。
- 是否知道 Dashboard 本质是 ES 查询和聚合，需控制成本。
- 是否能设计错误率、延迟、日志量、TopN 和主机维度看板。

## 回答思路

1. 先从看板目标选择指标。
2. 再映射到图表类型和字段聚合。
3. 最后说明性能、权限和告警联动。

## 标准答案

Kibana Dashboard 不是图表堆砌，要围绕日志运营目标设计。常见图表包括 Lens 折线图展示每分钟日志量和错误数，柱状图按服务或接口统计 5xx，饼图或 treemap 看日志级别占比，数据表列出 Top N 错误接口、主机或异常消息，TSVB/时间序列展示 P95/P99 延迟，Maps 展示 geoip 地理分布。

日志看板的字段要来自稳定 Mapping：`@timestamp` 做时间轴，`service.name`、`host.name`、`kubernetes.namespace`、`level`、`status` 做 terms，`cost_ms` 做 percentiles 或 avg。Dashboard 默认时间范围要克制，例如近 15 分钟、1 小时或 24 小时，不应默认查询 90 天。高基数字段如 request_id 不适合做 TopN 聚合。

生产看板要和告警、排障动作联动。看到错误率突增能下钻到 Discover；看到某主机日志量异常能跳到对应 host；看到延迟 P99 上升能关联 trace_id 或服务。还要控制面板数量、刷新频率、查询权限和空间隔离，避免 Dashboard 本身成为慢查询来源。

## 简短回答

Dashboard 要围绕日志量、错误率、延迟、TopN 服务/接口/主机等目标设计，用 Lens、折线、柱状、表格、TSVB 等图表，并控制时间范围和高基数聚合。

## 实战场景

运维首页显示最近 1 小时日志量、5xx 趋势、Top 错误服务、P95 延迟和异常主机。点击服务名可跳转 Discover 查看原始日志。

## 常见追问

### 追问 1：为什么不建议 Dashboard 默认查很长时间？

每个面板都会发 ES 查询，长时间范围会扫大量索引和分片，容易拖慢集群。

### 追问 2：图表字段怎么选？

优先选低基数、稳定、已映射为 keyword/numeric/date 的字段，避免 text 和高基数字段。

### 追问 3：如何让看板服务排障？

图表要能下钻到 Discover，保留过滤条件和时间范围，让用户从趋势进入原始日志。

## 易错点

- 只列图表名称，不说明日志指标。
- 对 request_id、message.keyword 做大 terms 聚合。
- 面板过多且自动刷新过频，拖慢 ES。

## 相关命令 / 配置 / 示例

```kql
level: "ERROR" and service.environment: "prod"
```

```json
{
  "aggs": {
    "per_minute": {"date_histogram": {"field": "@timestamp", "fixed_interval": "1m"}},
    "by_service": {"terms": {"field": "service.name", "size": 10}}
  }
}
```
