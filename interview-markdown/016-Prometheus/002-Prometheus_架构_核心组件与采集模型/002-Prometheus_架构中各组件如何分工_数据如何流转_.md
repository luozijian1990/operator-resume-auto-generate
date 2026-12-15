# Prometheus 架构中各组件如何分工，数据如何流转？

# 题目：Prometheus 架构中各组件如何分工，数据如何流转？

## 面试官考察点

- 是否能按采集、存储查询、告警、展示说明组件职责。
- 是否能区分 Prometheus Server、Exporter、Pushgateway、Alertmanager、Grafana 的边界。
- 是否知道服务发现、规则文件、远程存储和生态组件的位置。

## 回答思路

1. 先用数据流串起架构。
2. 再逐一说明核心组件职责。
3. 最后补充可选组件和生产扩展。

## 标准答案

典型链路是：应用或 Exporter 暴露 `/metrics`，Prometheus Server 通过静态配置或服务发现拿到 targets，按 `scrape_interval` 拉取样本，解析后写入本地 TSDB。查询时由 PromQL 引擎读取 TSDB；规则评估会生成 recording series 或 alert 状态；alert 发送给 Alertmanager；Grafana 通过 Prometheus API 查询并展示。

组件边界要讲清：Exporter 只是把第三方系统指标转成 Prometheus 格式；Pushgateway 只适合短生命周期任务中转；Alertmanager 不计算告警表达式，只做分组、去重、静默、抑制和通知；Grafana 默认不保存 Prometheus 指标。长期存储、全局查询和多集群视图通常由 remote_write、Thanos、Mimir、Cortex、VictoriaMetrics 等补足。

## 简短回答

Prometheus Server 负责发现、抓取、存储、查询和规则；Exporter 暴露指标，Pushgateway 处理中短任务，Alertmanager 做告警路由降噪，Grafana 做展示，远程存储生态补足长期和全局能力。

## 实战场景

Kubernetes 中 Prometheus Operator 管理 Prometheus、ServiceMonitor、PrometheusRule；Alertmanager 接收告警；Grafana 展示服务、节点和业务指标。

## 常见追问

### 追问 1：Alertmanager 会执行 PromQL 吗？

不会。PromQL 告警表达式在 Prometheus 或 Thanos Ruler 中评估，Alertmanager 接收已触发的 alert 并做通知治理。

### 追问 2：Exporter 和应用埋点有什么区别？

应用埋点由业务服务直接暴露自身指标；Exporter 通常代理操作系统、中间件或第三方系统，把其状态转成 Prometheus 指标。

### 追问 3：Grafana 是否必须存在？

不是。Prometheus 自带查询 UI，但生产一般用 Grafana 做统一大盘和权限协作。

## 易错点

- 只背组件名，不讲数据流。
- 把 Pushgateway 当作所有指标入口。
- 混淆告警计算和告警通知。

## 相关命令 / 配置 / 示例

```yaml
scrape_configs:
  - job_name: node
    static_configs:
      - targets: ["10.0.0.10:9100"]
alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]
```
