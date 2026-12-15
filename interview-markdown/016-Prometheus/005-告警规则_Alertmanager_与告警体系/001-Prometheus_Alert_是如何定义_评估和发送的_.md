# Prometheus Alert 是如何定义、评估和发送的？

# 题目：Prometheus Alert 是如何定义、评估和发送的？

## 面试官考察点

- 是否能说明 alerting rule、expr、for、labels、annotations 的作用。
- 是否区分 Prometheus 规则评估和 Alertmanager 通知治理。
- 是否能给出规则配置、校验、加载和验证流程。

## 回答思路

1. 先定义 Alert 和规则结构。
2. 再讲评估状态 pending/firing/resolved。
3. 最后说明发送到 Alertmanager 和验证方式。

## 标准答案

Prometheus Alert 由 alerting rule 定义，核心字段包括 `alert` 名称、`expr` 表达式、`for` 持续时间、`labels` 路由标签和 `annotations` 展示信息。Prometheus 按 `evaluation_interval` 周期评估表达式，表达式返回的每条时间序列都会生成一个 alert 实例，先进入 pending，持续满足 `for` 后变为 firing。

Prometheus 负责判断是否触发，Alertmanager 负责后续分组、去重、静默、抑制和发送。配置流程是编写规则文件、`promtool check rules` 校验、加载到 Prometheus、在 Rules/Alerts 页面确认状态，再检查 Alertmanager 路由和通知模板。生产规则要保留 service、cluster、severity、team 等标签，并在 annotations 中写清影响和 Runbook。

## 简短回答

Alerting rule 用 PromQL 表达异常，`for` 控制持续时间，labels 用于路由，annotations 用于说明。Prometheus 评估规则并发送 alert，Alertmanager 负责通知治理。

## 实战场景

磁盘空间告警可设置剩余比例小于 10% 且持续 15 分钟，标签带 team 和 severity，annotation 给出实例、挂载点和处理文档。

## 常见追问

### 追问 1：pending 和 firing 有什么区别？

pending 表示表达式已满足但未达到 `for` 持续时间；firing 表示已满足持续时间并会发送给 Alertmanager。

### 追问 2：告警 labels 和 annotations 怎么分工？

labels 参与去重、分组、路由和匹配；annotations 只用于通知展示和说明。

### 追问 3：为什么规则要用 promtool 校验？

语法或表达式错误会导致规则组加载失败，可能让一组告警全部失效。

## 易错点

- 把 Alertmanager 当作 PromQL 执行器。
- labels 写动态值过多，导致告警无法去重。
- 没有 `for` 或窗口过短，告警抖动。

## 相关命令 / 配置 / 示例

```yaml
groups:
- name: node.rules
  rules:
  - alert: NodeFilesystemAlmostFull
    expr: node_filesystem_avail_bytes / node_filesystem_size_bytes < 0.1
    for: 15m
    labels:
      severity: warning
    annotations:
      summary: "filesystem almost full on {{ $labels.instance }}"
```
