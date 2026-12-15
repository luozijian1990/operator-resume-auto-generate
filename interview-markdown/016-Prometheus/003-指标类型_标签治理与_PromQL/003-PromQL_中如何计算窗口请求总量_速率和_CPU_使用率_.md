# PromQL 中如何计算窗口请求总量、速率和 CPU 使用率？

# 题目：PromQL 中如何计算窗口请求总量、速率和 CPU 使用率？

## 面试官考察点

- 是否能正确使用 rate、increase 处理 Counter。
- 是否知道 CPU seconds 是累计秒数，需要按核数和模式聚合。
- 是否能解释窗口长度、step 和 Counter reset 的影响。

## 回答思路

1. 先区分窗口总量和每秒速率。
2. 再给出请求和 CPU 示例。
3. 最后说明多核、模式过滤和聚合维度。

## 标准答案

窗口总请求量通常用 `increase(http_requests_total[5m])`，表示过去 5 分钟 Counter 增量；请求速率用 `rate(http_requests_total[5m])`，表示平均每秒请求数。Counter 可能因进程重启归零，`rate` 和 `increase` 会根据范围向量处理 reset，因此不要直接用当前值相减。

CPU 指标如 `node_cpu_seconds_total` 或 `container_cpu_usage_seconds_total` 本质是累计 CPU 秒。主机 CPU 使用率常用 `1 - avg by(instance)(rate(node_cpu_seconds_total{mode="idle"}[5m]))`；容器 CPU 核数用 `rate(container_cpu_usage_seconds_total[5m])`，若要百分比可除以 limit 或 request。窗口太短会抖，太长会掩盖尖峰，需要按告警和大盘目的选择。

## 简短回答

窗口总量用 `increase`，速率用 `rate`。CPU seconds 是累计 Counter，主机使用率可用 `1 - idle rate`，容器 CPU 用 usage seconds 的 rate，再按核数、request 或 limit 换算。

## 实战场景

面试官问 5 分钟内请求数，回答 `sum(increase(http_requests_total[5m]))`；问 QPS，回答 `sum(rate(http_requests_total[5m]))`。

## 常见追问

### 追问 1：为什么不能直接查 Counter 当前值？

Counter 当前值是进程启动以来累计值，不能代表某个时间窗口内的请求数或速率。

### 追问 2：CPU 使用率为什么可能超过 100%？

容器或进程使用多核时，`rate(cpu_seconds)` 表示核数，2.5 代表约 2.5 核；按单核百分比看就是 250%。

### 追问 3：窗口长度怎么选？

告警通常 5m 到 10m 更稳，突刺排查可短一些，容量趋势可长一些。

## 易错点

- 把 Counter 当前值当 QPS。
- CPU seconds 不除以时间就当百分比。
- 没有按 mode、instance、container 维度正确聚合。

## 相关命令 / 配置 / 示例

```promql
sum(increase(http_requests_total[5m])) by (service)
sum(rate(http_requests_total[5m])) by (service)
100 * (1 - avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))
sum by(pod) (rate(container_cpu_usage_seconds_total{container!=""}[5m]))
```
