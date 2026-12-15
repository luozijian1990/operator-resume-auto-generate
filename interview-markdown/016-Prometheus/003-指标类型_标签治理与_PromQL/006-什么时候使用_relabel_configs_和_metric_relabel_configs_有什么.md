# 什么时候使用 relabel_configs，和 metric_relabel_configs 有什么区别？

# 题目：什么时候使用 relabel_configs，和 metric_relabel_configs 有什么区别？

## 面试官考察点

- 是否知道 relabel_configs 发生在抓取前，主要处理 target 标签。
- 是否知道 metric_relabel_configs 发生在样本写入前，处理指标标签。
- 是否能用 keep/drop/replace/labelmap 控制目标接入和标签治理。

## 回答思路

1. 先区分两个 relabel 阶段。
2. 再说明典型动作和使用场景。
3. 最后强调误删目标、破坏标签和成本风险。

## 标准答案

`relabel_configs` 在 target 被抓取前执行，常用于服务发现后过滤目标、改写 `__address__`、设置 `job`、补充 `cluster/env/service`、把 Kubernetes meta label 映射成普通标签。它影响的是是否抓取这个 target 以及 target 最终携带哪些标签。

`metric_relabel_configs` 在抓取完成、样本写入 TSDB 前执行，常用于丢弃高成本指标、删除无用标签、规范指标标签。它已经发生在抓取之后，所以不能节省网络抓取成本，但可以降低存储和查询成本。生产上要用 `promtool` 和 Targets 页面验证，避免 keep/drop 写错导致目标消失，或删除告警路由必需标签。

## 简短回答

`relabel_configs` 处理抓取前 target 标签和目标过滤，`metric_relabel_configs` 处理写入前的指标标签和样本丢弃。前者决定抓不抓，后者决定存不存。

## 实战场景

Kubernetes SD 会产生大量 `__meta_kubernetes_*` 标签，可用 relabel 选出带注解的 Pod，并把 namespace、pod、service 写成普通标签。

## 常见追问

### 追问 1：relabel 能不能降低 exporter 暴露指标的开销？

`metric_relabel_configs` 不能降低 exporter 生成和网络传输开销，只能减少 Prometheus 写入；要降低源头开销需改 exporter 或 scrape 配置。

### 追问 2：keep 和 drop 哪个更安全？

取决于场景。批量接入时常用 keep 精确保留带注解或标签的目标，避免意外抓取全部对象。

### 追问 3：为什么 `__meta_*` 标签查询不到？

双下划线内部标签只在 relabel 阶段存在，最终不会自动写入样本，除非用 relabel 映射成普通标签。

## 易错点

- 混淆 target relabel 和 metric relabel。
- 删除 service、cluster、severity 等告警路由标签。
- 用 metric relabel 解决 exporter 端高开销问题。

## 相关命令 / 配置 / 示例

```yaml
relabel_configs:
  - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
    action: keep
    regex: "true"
  - source_labels: [__meta_kubernetes_namespace]
    target_label: namespace
metric_relabel_configs:
  - source_labels: [__name__]
    regex: "go_memstats_.*"
    action: drop
```
