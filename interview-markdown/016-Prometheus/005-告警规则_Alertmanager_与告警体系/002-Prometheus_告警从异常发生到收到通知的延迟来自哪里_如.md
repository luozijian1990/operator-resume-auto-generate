# Prometheus 告警从异常发生到收到通知的延迟来自哪里，如何缩短？

# 题目：Prometheus 告警从异常发生到收到通知的延迟来自哪里，如何缩短？

## 面试官考察点

- 是否能拆解 scrape_interval、evaluation_interval、for、group_wait、通知渠道延迟。
- 是否知道缩短延迟会增加采集压力和误报风险。
- 是否能按业务严重度设计不同告警时效。

## 回答思路

1. 先画出异常到通知的链路。
2. 再逐项说明延迟来源。
3. 最后给出分级优化策略。

## 标准答案

告警延迟由多段组成：异常发生后要等下一次 scrape 才采到；Prometheus 下一次 evaluation 才评估规则；如果规则设置了 `for`，还要持续满足；发送到 Alertmanager 后可能等待 `group_wait` 聚合；之后还有通知渠道、Webhook、IM 或邮件系统延迟。Grafana 告警也有自己的 evaluation interval 和通知策略。

缩短策略不是简单把所有间隔调到 5 秒。高危症状告警可以缩短 scrape/evaluation、减少 `for`、调整 Alertmanager `group_wait`，同时用更稳的表达式和多窗口规则降低误报。普通容量类告警更适合较长窗口，避免抖动。采集间隔越短，样本量、TSDB 写入、Exporter 压力和网络成本都会上升。

## 简短回答

延迟来自 scrape、rule evaluation、`for`、Alertmanager group_wait 和通知渠道。高危告警可缩短关键间隔和分组等待，容量类告警保持平滑，不能无脑缩短所有周期。

## 实战场景

服务 5xx 爆发告警要求 1 分钟内通知，可用 30s scrape、30s evaluation、`for: 1m` 和较短 group_wait；磁盘容量告警则可持续 15 分钟。

## 常见追问

### 追问 1：for 能不能去掉？

可以但要谨慎。去掉会更快但更容易因瞬时抖动误报，通常只用于明确的硬故障或多条件稳定表达式。

### 追问 2：scrape_interval 调小有什么代价？

样本量和写入压力增加，Exporter 被抓取更频繁，网络和存储成本上升。

### 追问 3：Alertmanager group_wait 的作用是什么？

等待同一组相关告警一起到达，减少分散通知；但会增加首次通知延迟。

## 易错点

- 只调 Alertmanager，不看 Prometheus scrape/evaluation。
- 所有告警都用同一个持续时间。
- 为追求秒级告警导致系统采集压力过大。

## 相关命令 / 配置 / 示例

```yaml
global:
  scrape_interval: 30s
  evaluation_interval: 30s
route:
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
```
