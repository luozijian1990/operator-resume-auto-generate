# Azure Monitor 能提供哪些托管可观测能力，如何接入告警闭环？

# 题目：Azure Monitor 能提供哪些托管可观测能力，如何接入告警闭环？

## 面试官考察点

- 是否理解 Azure Monitor 覆盖指标、日志、Application Insights、告警和自动化动作。
- 是否能说明 Azure 资源、VM、App Service、容器和应用遥测如何统一接入。
- 是否知道告警闭环需要 Action Group、Runbook、工单、降噪和复盘。

## 回答思路

1. 先说明 Azure Monitor 是 Azure 托管监控和可观测平台的入口。
2. 再拆分 Metrics、Logs、Application Insights、Alerts 和 Dashboards 的职责。
3. 最后说明生产闭环：采集、查询、告警、通知、自动化处理和复盘优化。

## 标准答案

Azure Monitor 是 Azure 的托管可观测平台，覆盖资源指标、日志分析、应用性能监控、告警、仪表盘和自动化动作。它可以采集 VM、App Service、AKS、Storage、数据库、网络等 Azure 资源的 Metrics，也能通过 Log Analytics Workspace 汇聚诊断日志、活动日志和代理采集的系统日志。Application Insights 则偏应用层 APM，可查看请求、依赖、异常、可用性测试和分布式追踪。

落地时要先为资源开启诊断设置，把平台日志和指标送到 Log Analytics、Storage 或 Event Hub；应用侧接入 Application Insights 或 OpenTelemetry exporter，统一服务名、环境和版本标签。查询分析主要用 KQL，适合按资源组、订阅、服务、错误码和时间窗口聚合。对关键资源应建立 Dashboard 或 Workbook，把 SLO、错误率、延迟、容量和依赖状态放在一个视图。

告警闭环由 Alert Rule、Action Group 和响应流程组成。指标告警适合快速检测 CPU、可用性、请求失败率等数值异常，日志告警适合复杂 KQL 条件。Action Group 可以通知邮件、短信、Webhook、ITSM 或触发 Automation Runbook、Logic Apps。生产中要设计严重级别、抑制和维护窗口，避免告警风暴；每次故障后根据复盘调整阈值、查询和 Runbook。

## 简短回答

Azure Monitor 提供指标、日志、Application Insights、告警、Workbook 和自动化动作。资源侧通过诊断设置和 Log Analytics 汇聚数据，应用侧用 Application Insights 或 OTel 接入遥测；告警通过 Alert Rule 触发 Action Group，通知值班、工单或 Runbook。闭环重点是能从告警跳到 KQL、看板和处理流程，并在复盘后优化规则。

## 实战场景

App Service 的订单 API 错误率升高。Application Insights 触发失败率告警，Action Group 通知值班并创建工单。值班人员进入 Workbook 查看请求失败、依赖 SQL 延迟和异常日志，用 KQL 确认错误集中在新版本。处理方式是切换部署槽回旧版本，并在复盘中补充 SQL 连接池水位告警。

## 常见追问

### 追问 1：Azure Monitor Metrics 和 Logs 有什么区别？

Metrics 是时间序列数值，延迟低，适合快速告警和趋势；Logs 存在 Log Analytics 中，可用 KQL 做复杂查询、关联和审计，但查询成本和延迟更高。

### 追问 2：Application Insights 主要看什么？

它关注应用请求、依赖调用、异常、性能、可用性测试和分布式追踪，适合定位应用层慢请求、失败依赖和版本影响。

### 追问 3：如何减少 Azure Monitor 告警噪声？

按 SLO 和用户影响设规则，使用动态阈值或多窗口条件，配置严重级别、维护窗口、抑制策略和告警分组，并定期复盘无效告警。

## 易错点

- 只开启资源 Metrics，不收集诊断日志和应用遥测。
- 告警只发邮件，没有值班、工单、Runbook 和恢复验证。
- Log Analytics 表和保留策略随意配置，导致查询困难或成本失控。

## 相关命令 / 配置 / 示例

```bash
az monitor metrics list --resource "$APP_ID" --metric Requests,ResponseTime,Http5xx
az monitor diagnostic-settings list --resource "$APP_ID"
az monitor action-group list --resource-group prod-rg
az monitor scheduled-query list --resource-group prod-rg
```
