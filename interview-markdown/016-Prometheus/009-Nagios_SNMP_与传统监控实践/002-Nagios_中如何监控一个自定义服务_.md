# Nagios 中如何监控一个自定义服务？

# 题目：Nagios 中如何监控一个自定义服务？

## 面试官考察点

- 是否能配置 command、service、host/hostgroup、check interval 和 notification。
- 是否知道插件返回码、超时和参数化。
- 是否能验证检查结果和通知条件。

## 回答思路

1. 先写检查命令或选择插件。
2. 再定义 service 并绑定主机。
3. 最后验证状态和通知。

## 标准答案

在 Nagios 中监控自定义服务，一般先确定检查方式：HTTP/TCP/进程/端口/业务脚本。然后在 commands 中定义 `check_command`，把插件路径和参数写清楚；在 service 中绑定 host 或 hostgroup，设置 check_interval、retry_interval、max_check_attempts、notification_options、contacts/contact_groups 等。

检查脚本必须遵守 Nagios 插件规范：返回 0/1/2/3 表示 OK/WARNING/CRITICAL/UNKNOWN，标准输出第一行用于告警文本，可附带性能数据。配置完成后用命令行手动执行插件，再用 Nagios 验证配置并 reload，最后观察 Web UI 状态和日志。

## 简短回答

自定义服务监控要定义检查插件/命令，绑定 service 到 host/hostgroup，设置检查间隔、重试和通知；插件按返回码表达状态，配置后验证并 reload。

## 实战场景

监控内部订单 API，可以用 `check_http` 检查 `/health` 返回码和响应时间，WARNING 2 秒、CRITICAL 5 秒，并通知订单团队。

## 常见追问

### 追问 1：max_check_attempts 有什么作用？

控制从 SOFT 到 HARD 的重试次数，达到 HARD 后通常才通知。

### 追问 2：业务脚本输出要注意什么？

第一行要简洁描述状态，返回码必须正确，性能数据格式要规范。

### 追问 3：配置改完为什么没生效？

可能未验证配置、未 reload、对象模板继承错误或 service 未绑定到正确 host。

## 易错点

- 脚本输出异常但返回码始终 0。
- 只定义 command，不定义 service 绑定。
- 检查间隔和重试设置过短导致噪声。

## 相关命令 / 配置 / 示例

```nagios
define command{
  command_name check_order_api
  command_line /usr/lib/nagios/plugins/check_http -H $HOSTADDRESS$ -u /health -w 2 -c 5
}

define service{
  use generic-service
  host_name order-api-01
  service_description Order API Health
  check_command check_order_api
}
```
