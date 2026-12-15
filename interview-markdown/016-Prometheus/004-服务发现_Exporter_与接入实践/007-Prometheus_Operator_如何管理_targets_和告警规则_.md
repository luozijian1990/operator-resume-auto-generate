# Prometheus Operator 如何管理 targets 和告警规则？

# 题目：Prometheus Operator 如何管理 targets 和告警规则？

## 面试官考察点

- 是否理解 Prometheus Operator 用 CRD 声明式管理 Prometheus 生态。
- 是否知道 ServiceMonitor、PodMonitor、PrometheusRule、AlertmanagerConfig、ScrapeConfig 的职责。
- 是否能排查 ServiceMonitor 不生效和规则未加载。

## 回答思路

1. 先说明 Operator 解决的问题。
2. 再列关键 CRD 和数据流。
3. 最后给出接入与排障步骤。

## 标准答案

Prometheus Operator 把 Prometheus、Alertmanager、ServiceMonitor、PodMonitor、PrometheusRule 等变成 Kubernetes 声明式资源。团队不再直接修改 Prometheus 主配置，而是创建 ServiceMonitor/PodMonitor 选择带标签的 Service 或 Pod，Operator 生成实际 scrape config；创建 PrometheusRule 定义 recording/alerting rules，Operator 挂载到 Prometheus。

接入 target 时要检查 Prometheus CR 的 selector、namespaceSelector、Service 标签、Service port 名称、endpoint path、scheme、TLS 和 RBAC。接入告警时要检查 PrometheusRule 是否被 ruleSelector 选中，`promtool` 是否能通过，Prometheus UI Rules 页是否加载，Alertmanager 路由是否匹配。新版本还可用 ScrapeConfig 管理更灵活的抓取场景。

## 简短回答

Operator 用 CRD 管理 Prometheus 抓取和规则：ServiceMonitor/PodMonitor 定义 targets，PrometheusRule 定义规则，AlertmanagerConfig 管理路由片段，ScrapeConfig 处理高级抓取。排障看 selector、namespace、端口、RBAC 和规则加载。

## 实战场景

业务团队发布服务后创建 ServiceMonitor，平台 Prometheus 通过 selector 自动纳入抓取；同目录提交 PrometheusRule，告警触发后进入共享 Alertmanager。

## 常见追问

### 追问 1：ServiceMonitor 创建了但 target 没出现怎么办？

检查 Prometheus 的 serviceMonitorSelector、namespaceSelector、Service 标签、端口名称、Endpoints 是否存在和 RBAC。

### 追问 2：PrometheusRule 没生效怎么查？

看 ruleSelector、namespaceSelector、Operator 日志、Prometheus Rules 页面和 `promtool check rules`。

### 追问 3：ServiceMonitor 和 PodMonitor 怎么选？

有稳定 Service 时优先 ServiceMonitor；需要直接抓 Pod 或无 Service 场景用 PodMonitor。

## 易错点

- 创建了 CRD 就以为一定会被 Prometheus 选择。
- ServiceMonitor endpoint 写端口号但 Service 端口名不匹配。
- 规则 YAML 未校验，导致整组规则加载失败。

## 相关命令 / 配置 / 示例

```bash
kubectl get prometheus,servicemonitor,podmonitor,prometheusrule -A
kubectl describe servicemonitor <name> -n <ns>
promtool check rules rules.yaml
```
