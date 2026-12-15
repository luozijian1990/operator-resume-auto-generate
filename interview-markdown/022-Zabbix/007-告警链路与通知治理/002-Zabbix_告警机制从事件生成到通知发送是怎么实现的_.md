# Zabbix 告警机制从事件生成到通知发送是怎么实现的？

# 题目：Zabbix 告警机制从事件生成到通知发送是怎么实现的？

## 面试官考察点

- 是否能讲清事件生命周期、动作条件、操作步骤和升级策略。
- 是否理解维护窗口、依赖关系和恢复通知。
- 是否能排查告警发送失败。

## 回答思路

1. 先说明 Trigger 生成 Problem/Recovery。
2. 再说明 Action 匹配条件和 Operation。
3. 最后补充媒介、升级、抑制和日志排查。

## 标准答案

Zabbix 告警机制从 Trigger 状态变化开始。Item 数据进入后，Server 计算 Trigger 表达式；满足异常条件时生成 Problem 事件，恢复时生成 Recovery 事件。Action 根据事件条件匹配主机组、模板、Trigger 严重级别、标签、维护状态等，再执行通知、升级或远程命令。

通知通过 Media type 和 User media 完成，常见有邮件、短信、Webhook、企业微信、钉钉。Action 可以设置步骤、延迟、升级、恢复通知和更新通知。依赖关系和维护窗口可减少级联告警。

排查告警失败时，看 Problem 是否生成、Action 是否匹配、用户是否在接收时间段、媒介是否启用、脚本/Webhook 是否成功、alerter 日志是否报错。

## 简短回答

Zabbix 告警由 Trigger 生成 Problem/Recovery，Action 按条件匹配并通过 Media type 通知用户。维护窗口、依赖关系、Action 条件和媒介配置都会影响是否发出告警。

## 实战场景

凌晨数据库告警没有发出，发现用户媒介只允许工作时间接收，需要调整用户 media schedule 或 Action 接收人。

## 常见追问

### 追问 1：维护窗口会怎样影响告警？

维护中的主机可抑制或标记问题，具体取决于维护配置。

### 追问 2：告警升级怎么做？

Action operation 可按步骤延迟发送给更高级别人员或群组。

### 追问 3：恢复通知为什么没收到？

可能 Action 未配置 recovery operation，或用户媒介/条件不匹配。

## 易错点

- 只配置 Trigger 不配置 Action。
- 忽略用户媒介时间段。
- 告警脚本失败不看 server 日志。

## 相关命令 / 配置 / 示例

```bash
# Web UI: Configuration -> Actions -> Operations
# Web UI: Administration -> Media types
# Web UI: Reports -> Action log
tail -f /var/log/zabbix/zabbix_server.log
```
