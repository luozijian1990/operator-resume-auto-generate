# Pushgateway 解决什么问题，为什么不能滥用？

# 题目：Pushgateway 解决什么问题，为什么不能滥用？

## 面试官考察点

- 是否知道 Pushgateway 面向短生命周期批处理任务。
- 是否能说明指标残留、分组键和生命周期管理风险。
- 是否能给出正确的 push/delete 和告警设计方式。

## 回答思路

1. 先说明短任务为什么直接拉取困难。
2. 再讲 Pushgateway 的写入和 Prometheus 拉取关系。
3. 最后强调边界和清理。

## 标准答案

Pushgateway 解决的是 batch job 生命周期短于 Prometheus 抓取周期的问题。例如备份、定时同步、离线计算任务执行完就退出，Prometheus 可能还没来得及抓取。任务可以在结束时把耗时、成功状态、处理数量等指标 push 到 Pushgateway，再由 Prometheus 拉取 Pushgateway。

它的边界非常重要：Pushgateway 不负责判断原始任务是否还活着，也不会自动删除旧分组。长生命周期服务、常驻 Exporter、Kubernetes Pod 不应通过它统一上报，否则实例消失后旧指标仍在，造成假正常或假告警。生产中要设计 grouping key、任务成功/失败指标、完成时间戳和显式 delete 策略。

## 简短回答

Pushgateway 用于短生命周期 batch job 暂存指标，Prometheus 仍然是去拉 Pushgateway。它不适合常驻服务，因为旧指标会残留，必须管理分组键和清理策略。

## 实战场景

数据库备份脚本执行完成后 push `backup_last_success_timestamp_seconds` 和 `backup_duration_seconds`，告警规则检查最后成功时间是否过旧。

## 常见追问

### 追问 1：Pushgateway 中的指标会自动过期吗？

默认不会按原任务生命周期自动过期，需要任务或运维流程显式删除，或用时间戳指标让规则判断过期。

### 追问 2：短任务失败没来得及 push 怎么告警？

不要只靠成功时 push。可以告警 `time() - backup_last_success_timestamp_seconds` 超过阈值，或由调度系统暴露任务状态。

### 追问 3：分组键怎么选？

选择 job、instance、cluster、task 等稳定且必要的维度，避免把 run_id 这类高基数唯一值作为长期标签。

## 易错点

- 把 Pushgateway 当 Prometheus 的写入代理。
- 不清理旧指标，导致任务已消失但指标仍正常。
- 把每次运行 ID 做标签，制造高基数。

## 相关命令 / 配置 / 示例

```bash
echo "backup_last_success_timestamp_seconds $(date +%s)" | curl --data-binary @- http://pushgateway:9091/metrics/job/mysql_backup/instance/db01
curl -X DELETE http://pushgateway:9091/metrics/job/mysql_backup/instance/db01
```
