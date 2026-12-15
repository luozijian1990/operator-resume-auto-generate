# CI/CD 和 SRE 中应该如何设计监控、追踪和反馈闭环？

# 题目：CI/CD 和 SRE 中应该如何设计监控、追踪和反馈闭环？

## 面试官考察点

- 围绕"监控、分布式追踪与 CI/CD 反馈闭环"，是否能把发布结果和 SLO、错误预算、MTTR、监控、追踪、复盘联系起来。
- 是否知道用户影响指标比单纯进程存活更重要。
- 能否把 Toil、混沌工程和复盘行动项转化为自动化改进。

## 回答思路

1. 按三层信号设计监控体系：RED（Rate/Errors/Duration）覆盖服务层、USE（Utilization/Saturation/Errors）覆盖资源层、业务指标覆盖用户结果——每一层用不同的采集工具和告警策略。
2. 建立发布反馈闭环：CI/CD 在部署时注入 version/commit/image-digest 标签到所有可观测数据 -> Argo Rollouts Analysis 自动查询 Prometheus -> 异常自动 abort -> 回滚后复盘更新 Runbook 和测试用例。
3. 说明 metrics/logs/traces 三者的分工和关联：metrics 发现异常（聚合告警）-> traces 定位服务环节（单请求链路）-> logs 看根因上下文（具体错误信息），三者通过 trace_id 关联形成闭环。

## 标准答案

CI/CD 要监控流水线和线上结果。流水线看排队、执行时长、失败率、失败阶段、部署频率和回滚次数；线上看 RED/USE、错误率、延迟、流量、饱和度、业务成功率和依赖状态。分布式追踪用于定位跨服务调用链上的耗时和错误。

发布时要把 version、commit SHA、image digest 注入指标、日志和 trace，才能把指标异常关联到具体变更。灰度发布应自动查询 Prometheus/APM，不满足阈值就暂停或回滚。

## 简短回答

监控体系分三层：流水线指标看 CI/CD 本身的健康度（排队时长、失败率、部署频率），服务指标看 RED（请求量、错误率、延迟），资源指标看 USE（利用率、饱和度、错误数）。关键是发布时要注入版本标签——每次部署把 git commit SHA、image digest 打到 metrics、logs、traces 里。这样当你看到错误率上升时，按 version 标签一过滤就知道是哪个发布导致的。分布式追踪负责定位"哪个服务、哪个函数"慢，和 metrics 互补——metrics 告诉你"有问题"，traces 告诉你"在哪"。形成闭环就是：发布 -> 自动验收 -> 异常回滚 -> 复盘修测试。

## 实战场景

一次发布后错误率升高，监控标签显示问题集中在新 image digest。团队先回滚止血，再在复盘中把缺失的发布前校验补进流水线。

## 常见追问

### 追问 1：如何把发布版本号注入 metrics 和 trace，实现"哪个版本导致的异常"秒级定位？

关键是把 git commit SHA、image digest 或 release version 作为标签注入到所有 observability 数据中：Prometheus metrics 通过 kube-state-metrics 的 annotation 映射，trace 通过 OpenTelemetry 的 resource attributes，日志通过结构化字段。发布时在 Deployment annotation 中标记版本号，确保关联链不断。

### 追问 2：metrics、logs、traces 三类信号在排障中分别解决什么问题？为什么不能只靠日志？

三者定位不同：metrics 是聚合数值，回答"有没有问题、影响多大"，适合告警和趋势；traces 是单次请求的跨服务调用链，回答"慢/错在哪个服务哪一跳"；logs 是某点的详细上下文，回答"具体为什么错"。只靠日志的问题是无法快速量化整体影响、也难以在微服务间串联因果，海量日志里捞针成本极高。三者要靠统一的 trace_id/标签关联，从 metrics 发现异常 -> trace 定位环节 -> log 看根因，形成闭环。

### 追问 3：发布反馈闭环里，从指标异常到自动回滚之间，应该全自动还是留人工确认？

分级处理。明确且高危的信号（错误率/5xx 飙升、健康检查失败）适合自动回滚，越快止血越好，靠人反而慢；模糊或低置信度的信号（延迟轻微上升、单指标抖动）适合先告警+暂停放量，留人工判断，避免误回滚反而引入抖动。设计原则是"自动止血 + 人工决策升级"：自动化处理确定性故障，把判断空间大的情况交给人，并且无论自动还是人工，回滚动作都要回写 Git 保持事实来源一致。

## 易错点

- 回答"监控、分布式追踪与 CI/CD 反馈闭环"时只背定义，没有落到生产约束。
- 只看机器存活，不看用户成功率。
- 追求 100% 可用性但不考虑成本。

## 相关命令 / 配置 / 示例

```yaml
# OpenTelemetry 配置：注入 deployment.version 到所有 trace 和 metrics
apiVersion: opentelemetry.io/v1alpha1
kind: Instrumentation
metadata:
  name: web-instrumentation
spec:
  exporter:
    endpoint: http://jaeger-collector:4317
  resource:
    addK8sUIDAttributes: true
  env:
    - name: OTEL_RESOURCE_ATTRIBUTES
      value: >
        service.name=web,
        deployment.version=$(GIT_COMMIT),
        deployment.environment=prod
```
```promql
# 按版本标签对比新旧版本的错误率——秒级定位问题发布
sum(rate(http_requests_total{version="v2.0.1",status=~"5.."}[5m]))
  /
sum(rate(http_requests_total{version="v2.0.1"}[5m]))
```
```bash
# 从 Jaeger 查询特定版本的所有 trace 的错误率
curl -s "http://jaeger:16686/api/traces?service=web&tags=%7B%22deployment.version%22%3A%22v2.0.1%22%7D&lookback=15m" \
  | jq '.data | length'
```
