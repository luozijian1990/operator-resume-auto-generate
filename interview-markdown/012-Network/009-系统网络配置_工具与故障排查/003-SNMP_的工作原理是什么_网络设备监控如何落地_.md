# SNMP 的工作原理是什么，网络设备监控如何落地？

# 题目：SNMP 的工作原理是什么，网络设备监控如何落地？

## 面试官考察点

- 是否理解 SNMP Manager、Agent、MIB、OID 的关系。
- 是否知道 v1/v2c/v3 的安全差异。
- 是否能说明轮询、Trap、指标和告警设计。

## 回答思路

1. 先定义 SNMP 组件。
2. 再说明轮询和 Trap。
3. 最后讲安全和监控指标。

## 标准答案

SNMP 用于网络设备和服务器的管理监控。Manager 向设备上的 Agent 查询 OID，OID 由 MIB 定义含义，例如接口流量、错误包、CPU、内存、电源、温度等。

SNMP 有轮询和 Trap/Inform 两类常见模式。轮询适合周期采集指标，Trap 是设备主动上报告警事件。v1/v2c 使用 community 字符串，安全性弱；v3 支持认证和加密，更适合生产。

落地时要规划只读权限、访问源限制、采集频率、接口索引变化、64 位计数器、链路利用率、错误包、丢包、设备温度和电源风扇告警。SNMP 指标最好进入 Prometheus/Zabbix 等系统统一告警。

## 简短回答

SNMP 由 Manager 查询 Agent 的 OID/MIB 获取设备指标，也可接收 Trap。生产优先 SNMPv3，限制来源和权限，重点监控接口流量、错误包和设备健康。

## 实战场景

端口流量图突然归零但业务正常，可能是设备重启导致 ifIndex 变化，监控项绑定错接口。

## 常见追问

### 追问 1：SNMPv2c 最大问题是什么？

community 类似明文口令，缺少强认证和加密。
### 追问 2：Counter32 为什么会有问题？

高速接口上 32 位计数器回绕很快，应使用 64 位计数器。
### 追问 3：Trap 能替代轮询吗？

不能完全替代，Trap 可能丢失，关键指标仍需轮询。

## 易错点

- 生产使用默认 public community。
- 不限制 SNMP 访问源。
- 接口索引变化后不校验监控项。

## 相关命令 / 配置 / 示例

```bash
snmpwalk -v2c -c public <device-ip> 1.3.6.1.2.1.1
snmpwalk -v2c -c public <device-ip> IF-MIB::ifTable
snmpget -v2c -c public <device-ip> IF-MIB::ifInOctets.1
```
