# PromQL 常用函数有哪些，生产查询时怎么分类使用？

# 题目：PromQL 常用函数有哪些，生产查询时怎么分类使用？

## 面试官考察点

- 是否熟悉 rate、increase、irate、histogram_quantile、avg_over_time 等高频函数。
- 是否能说明范围向量、瞬时向量和聚合操作的组合。
- 是否知道函数选择会影响告警稳定性和查询成本。

## 回答思路

1. 先按 Counter、Gauge、Histogram、标签处理、时间窗口分类。
2. 再说明常见函数适用场景。
3. 最后补充告警和大盘的窗口选择。

## 标准答案

PromQL 函数可按使用场景记忆。Counter 常用 `rate` 看每秒速率、`increase` 看窗口总量、`irate` 看短时瞬时变化；Gauge 常用 `avg_over_time`、`max_over_time`、`min_over_time`、`quantile_over_time`；Histogram 常用 `histogram_quantile` 配合 bucket rate；标签处理常用 `label_replace`、`label_join`；缺失和异常可用 `absent`、`changes`、`resets`、`predict_linear`。

生产中大盘查询通常用较平滑的窗口，例如 `[5m]` 或 `[10m]`；告警要避免过短窗口导致抖动；容量预测和磁盘耗尽可用 `predict_linear`，但要验证趋势稳定。函数只是第一步，还要配合 `sum by`、`max by`、`on/ignoring`、recording rule 控制成本和语义。

## 简短回答

常用函数包括 `rate/increase/irate` 处理 Counter，`avg_over_time/max_over_time` 处理窗口统计，`histogram_quantile` 处理 Histogram，`label_replace` 处理标签，`absent` 处理缺失。

## 实战场景

错误率告警用 5 分钟 `rate` 更稳定；排查突刺可以临时看 `irate`；日报统计请求量用 `increase(...[1d])`。

## 常见追问

### 追问 1：rate 和 irate 怎么选？

`rate` 适合告警和趋势，较平滑；`irate` 只看最近两个样本，适合观察瞬时尖峰，不适合大多数告警。

### 追问 2：increase 和 rate 是什么关系？

`increase(v[window])` 近似等于 `rate(v[window]) * window_seconds`，适合问窗口内总量。

### 追问 3：函数能替代 recording rule 吗？

不能。复杂高频查询应沉淀成 recording rule，减少 Grafana 和告警规则重复计算成本。

## 易错点

- 用 `irate` 做稳定性告警。
- 对 Gauge 使用 `rate`。
- 复杂表达式到处复制，不做 recording rule。

## 相关命令 / 配置 / 示例

```promql
rate(node_cpu_seconds_total{mode!="idle"}[5m])
increase(http_requests_total[1h])
avg_over_time(node_load1[15m])
absent(up{job="api"})
```
