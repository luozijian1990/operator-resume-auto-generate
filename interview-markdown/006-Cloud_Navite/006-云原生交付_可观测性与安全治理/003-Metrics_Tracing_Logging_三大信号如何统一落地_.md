# Metrics、Tracing、Logging 三大信号如何统一落地？

# 题目：Metrics、Tracing、Logging 三大信号如何统一落地？

## 面试官考察点

- 是否知道 metrics、tracing、logging 各自的职责和采集方式。
- 是否能说明三类信号如何通过标签、trace id 和服务元数据关联。
- 是否关注采样、日志级别、高基数、留存和告警质量。

## 回答思路

1. 先分别说明三类信号解决什么问题。
2. 再描述 Kubernetes 中常见采集链路和统一字段。
3. 最后给出排障闭环：指标触发、trace 定位、日志确认。

## 标准答案

Metrics 用来描述系统在一段时间内的趋势、容量和健康状态，适合告警和 SLO。应用可暴露 `/metrics`，采集请求量、错误率、延迟分位数、资源使用率、队列长度和连接池水位；Kubernetes 还需要 kube-state、cadvisor、节点和控制面指标。指标标签要控制基数，避免把 user_id、order_id 这类无限增长字段放进去。

Tracing 用来描述一次请求跨服务的路径。应用、自动探针、代理或 OpenTelemetry SDK 生成 trace 和 span，记录服务名、操作名、耗时、状态和错误，并通过 HTTP header、gRPC metadata 或消息属性传递上下文。Logging 用来记录具体事件和错误上下文，应输出结构化日志到 stdout，由节点 Agent 或日志采集器送入后端，字段包含时间、级别、服务名、版本、trace_id、error_code 和脱敏业务标识。

三者统一的关键是资源属性和上下文关联。服务名、命名空间、环境、版本和 trace id 要在三类数据中一致。生产排障通常从指标告警开始，例如错误率升高；再跳到 trace 看慢 span 或错误传播；最后用同一 trace id 查日志确认异常堆栈、错误码或业务状态。治理上要控制日志级别、trace 采样、指标标签和数据留存，保证平台可用且成本可控。

## 简短回答

Metrics 管趋势、容量和告警；Tracing 管一次请求跨服务路径和耗时；Logging 管错误上下文和审计。落地时要统一服务名、版本、环境、namespace 和 trace_id。排障流程通常是指标告警发现问题，trace 找慢点或错误传播，日志确认具体原因，同时控制高基数、采样和留存。

## 实战场景

支付接口错误率升高。指标显示 `payment` v2 的 5xx 超阈值；trace 发现错误集中在调用风控服务的 span；日志通过同一 trace_id 查到风控返回限流错误。随后把 v2 流量降为 0，并调整风控调用限流策略。恢复后观察错误率、错误 span 和日志错误码同时回落。

## 常见追问

### 追问 1：三者哪个最重要？

没有绝对。指标适合告警和趋势，trace 适合跨服务定位，日志适合细节确认。缺任何一个都会让排障链路断开。

### 追问 2：如何降低 trace 成本？

普通成功请求低采样，错误、慢请求和核心链路高采样；可以用尾部采样按结果保留，同时控制 span 属性基数和保留时间。

### 追问 3：为什么日志要结构化？

结构化日志可按字段检索、聚合和关联 trace。纯文本日志在高压故障中检索效率低，也不利于自动化分析和告警。

## 易错点

- 在指标标签中放订单号、用户 ID 等高基数字段。
- 日志没有 trace_id，导致无法和链路追踪关联。
- 只采集数据，不设计告警、看板和排障入口。

## 相关命令 / 配置 / 示例

```yaml
telemetry_contract:
  resource_attributes:
    - service.name
    - service.version
    - deployment.environment
    - k8s.namespace.name
  logs:
    required_fields: ["trace_id", "level", "error_code"]
  metrics:
    avoid_labels: ["user_id", "order_id", "request_id"]
  traces:
    sampling: "errors and slow requests preferred"
```
