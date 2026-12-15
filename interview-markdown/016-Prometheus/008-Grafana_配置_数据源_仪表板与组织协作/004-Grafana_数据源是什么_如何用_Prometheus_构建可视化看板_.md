# Grafana 数据源是什么，如何用 Prometheus 构建可视化看板？

# 题目：Grafana 数据源是什么，如何用 Prometheus 构建可视化看板？

## 面试官考察点

- 是否理解数据源是 Grafana 查询后端的连接配置和插件模型。
- 是否能说明 Prometheus 数据源 URL、认证、访问模式和查询。
- 是否能设计变量、面板、单位、阈值和下钻链接。

## 回答思路

1. 先定义数据源。
2. 再讲 Prometheus 数据源配置。
3. 最后讲 dashboard 设计和排障入口。

## 标准答案

Grafana 数据源是连接后端可观测性系统的配置和插件实例，包含类型、URL、认证、TLS、查询能力和权限。Prometheus 数据源配置后，Grafana 通过 Prometheus HTTP API 执行 PromQL，返回时间序列后由面板渲染为折线、表格、Stat、Heatmap 等。

构建 Prometheus 看板时，应先确定用户场景：服务大盘看 QPS、错误率、延迟、饱和度；资源大盘看 CPU、内存、磁盘、网络；容量大盘看趋势和预测。变量要按 cluster、namespace、service 等低基数维度设计，面板单位和 legend 要清晰，复杂查询沉淀 recording rule，必要时链接到日志、Trace、Runbook 和告警。

## 简短回答

Grafana 数据源是对 Prometheus 等后端的连接配置。用 Prometheus 可视化时，Grafana 执行 PromQL，面板展示 RED/USE/SLO 指标，并用变量、单位、阈值和下钻链接组织排障。

## 实战场景

服务大盘顶部展示请求量、错误率、P95/P99 和饱和度，下方按实例、版本和依赖下钻，并链接到 Loki 日志和 Tempo Trace。

## 常见追问

### 追问 1：Grafana 访问 Prometheus 是前端直连还是后端代理？

现代 Grafana 通常由后端代理访问数据源，具体取决于数据源配置和版本能力。

### 追问 2：为什么同一个 PromQL 在 Grafana 和 Prometheus UI 结果不同？

可能是时间范围、step、变量、数据源、时区、瞬时/范围查询或 max data points 不同。

### 追问 3：变量怎么避免性能问题？

用 match 条件限制范围，避免高基数标签，必要时用 recording/meta 指标。

## 易错点

- 把数据源当成数据副本。
- 面板查询直接扫高基数原始指标。
- 变量过多且无约束，打开大盘很慢。

## 相关命令 / 配置 / 示例

```text
Data source URL: http://prometheus:9090
Query: sum by (service) (rate(http_requests_total[5m]))
Variable: label_values(up{cluster="$cluster"}, service)
```
