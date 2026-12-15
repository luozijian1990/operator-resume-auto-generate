# OpenTelemetry 的架构是什么，如何设计接入和采样策略？

# 题目：OpenTelemetry 的架构是什么，如何设计接入和采样策略？

## 面试官考察点

- 是否理解 OpenTelemetry 是标准、SDK 和采集链路，不是存储后端。
- 是否能说明 SDK、Instrumentation、Collector、Processor、Exporter 和 OTLP 的关系。
- 是否知道采样、资源属性、上下文传播和 Collector 高可用的生产设计。

## 回答思路

1. 先定义 OTel 的角色：统一生成、采集、处理和导出遥测数据。
2. 再画出应用到 Collector 再到后端的架构链路。
3. 最后说明接入优先级、采样策略、脱敏和容量保护。

## 标准答案

OpenTelemetry 是一套开放标准、API、SDK、语义约定和工具链，用于统一生成、采集、处理和导出可观测性数据，包括 traces、metrics 和 logs。它的核心价值是把应用埋点与后端系统解耦，避免从 Jaeger 换到 Tempo、Prometheus 或商业 APM 时重写业务埋点。

典型架构是应用通过 OTel SDK、自动探针或框架集成生成 telemetry，并带上 `service.name`、`service.version`、`deployment.environment` 等资源属性；数据通过 OTLP 发送到 OpenTelemetry Collector；Collector 作为接收和治理层，负责批处理、内存限制、重试、属性清洗、脱敏、采样和多后端导出；后端负责存储、查询和展示。不同语言 SDK 和日志能力成熟度会随版本变化，生产接入前要核对具体支持情况。

接入策略应从核心服务开始，先保证 trace 上下文跨 HTTP、gRPC、消息队列和异步线程传播。采样上，入口可以用 head sampling 控制基础成本，Collector 可用 tail sampling 优先保留错误、慢请求和核心交易链路；普通成功请求低采样。Collector 应高可用部署，配置 memory_limiter、batch 和队列，避免后端异常时反压应用。敏感字段要在应用或 Collector 阶段脱敏，不应把 token、密码或完整用户身份写入 span 属性。

## 简短回答

OpenTelemetry 负责统一埋点和采集，不负责长期存储。应用用 SDK 或自动探针生成 traces、metrics、logs，通过 OTLP 发给 Collector；Collector 做采样、批处理、脱敏和导出；Jaeger、Tempo、Prometheus、Loki 等后端负责查询展示。生产要统一资源属性、保证上下文传播、优先保留错误和慢请求，并让 Collector 高可用。

## 实战场景

公司 Java 服务接商业 APM，Go 服务接 Jaeger，服务名不统一。改造时先定义 `service.name`、`service.version`、`deployment.environment`，两类服务都通过 OTLP 发到 Collector，Collector 将 traces 导出到 Tempo、metrics remote write 到 Prometheus。故障时能跨语言按同一 trace 查询。

## 常见追问

### 追问 1：OpenTelemetry 是链路追踪 UI 吗？

不是。OTel 是标准、SDK、协议和 Collector，负责数据生成与导出；UI 和存储由 Jaeger、Tempo、SkyWalking、Prometheus 等后端提供。

### 追问 2：自动埋点能替代手动埋点吗？

不能完全替代。自动埋点覆盖 HTTP、数据库、消息等通用调用，业务阶段、脱敏订单标识、风控结果等关键上下文通常需要手动补充。

### 追问 3：为什么要用 Collector？

Collector 可以集中做采样、过滤、脱敏、批处理和多后端导出，让应用不直接依赖后端地址和复杂策略，也便于统一治理。

## 易错点

- 把 OTel 当成存储后端或可视化平台。
- 不统一资源属性，导致不同语言和环境的数据无法聚合。
- 让应用直接写后端，缺少采样、脱敏和后端故障隔离。

## 相关命令 / 配置 / 示例

```yaml
receivers:
  otlp:
    protocols:
      grpc: {}
      http: {}
processors:
  memory_limiter: {}
  batch: {}
  tail_sampling:
    policies:
      - name: keep-errors
        type: status_code
        status_code:
          status_codes: [ERROR]
exporters:
  otlp/tempo:
    endpoint: tempo:4317
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch, tail_sampling]
      exporters: [otlp/tempo]
```
