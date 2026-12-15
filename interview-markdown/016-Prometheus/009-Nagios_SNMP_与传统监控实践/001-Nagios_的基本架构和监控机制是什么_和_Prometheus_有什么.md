# Nagios 的基本架构和监控机制是什么，和 Prometheus 有什么差异？

# 题目：Nagios 的基本架构和监控机制是什么，和 Prometheus 有什么差异？

## 面试官考察点

- 是否理解 Nagios Core、插件、Agent/NRPE、SNMP、Web 和通知的关系。
- 是否能说明主动检查、被动检查、状态、触发和通知机制。
- 是否能和 Prometheus 的指标拉取模型做对比。

## 回答思路

1. 先按 Nagios 数据流说明架构。
2. 再讲状态检查和通知。
3. 最后与 Prometheus 对比。

## 标准答案

Nagios 以检查为核心。Nagios Core 调度 host/service check，通过插件、NRPE/NCPA、SNMP、脚本或被动结果获取状态，插件以返回码和文本输出表达 OK/WARNING/CRITICAL/UNKNOWN。Nagios 根据重试、SOFT/HARD 状态、依赖和时间段决定是否生成通知，并通过邮件、短信或脚本发送。

它与 Prometheus 的差异在于：Nagios 更偏状态检查和传统主机/网络监控，Prometheus 更偏指标时间序列、PromQL 和标签聚合。Nagios 插件返回一个状态，Prometheus 持续保存数值指标并可做趋势、分位数和复杂聚合。传统环境中两者可并存。

## 简短回答

Nagios 由 Core 调度检查，插件/NRPE/SNMP 返回状态码和输出，触发 HARD 状态后通知。它偏状态检查，Prometheus 偏指标时间序列和 PromQL 聚合。

## 实战场景

网络设备端口状态可由 Nagios SNMP 插件检查并邮件通知；服务 QPS、P99 和错误率更适合 Prometheus 持续采集。

## 常见追问

### 追问 1：Nagios 插件返回码有哪些？

常见是 0 OK、1 WARNING、2 CRITICAL、3 UNKNOWN。

### 追问 2：主动检查和被动检查区别是什么？

主动检查由 Nagios 调度执行；被动检查由外部系统提交结果给 Nagios。

### 追问 3：Nagios 能做趋势图吗？

可通过插件和扩展做，但原生模型不如 Prometheus 适合高维指标趋势和 PromQL 分析。

## 易错点

- 把 Nagios 当成时序数据库。
- 插件只输出文本，不按返回码表达状态。
- 不理解 SOFT/HARD 状态导致通知排查困难。

## 相关命令 / 配置 / 示例

```bash
/usr/lib/nagios/plugins/check_http -H example.com -u /health
echo $?
tail -f /var/log/nagios/nagios.log
```
