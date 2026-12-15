# Nagios 如何通过 SNMP 监控网络设备或系统指标？

# 题目：Nagios 如何通过 SNMP 监控网络设备或系统指标？

## 面试官考察点

- 是否知道 SNMP OID、community/user、版本、walk/get 和插件检查。
- 是否能配置 check_snmp 或自定义插件。
- 是否关注 SNMP 安全、超时、阈值和网络设备 MIB。

## 回答思路

1. 先说明 SNMP 监控对象和协议参数。
2. 再讲插件和 service 配置。
3. 最后补充安全和排障。

## 标准答案

Nagios 通过 SNMP 监控交换机、路由器、防火墙、存储或服务器时，通常使用 `check_snmp`、`check_iftraffic` 等插件，对指定 OID 执行 get/walk，并按阈值返回 OK/WARNING/CRITICAL。需要配置 SNMP 版本、community 或 v3 用户、认证加密参数、OID/MIB、超时和重试。

生产建议优先 SNMPv3，限制来源 IP，避免默认 community。排障时先用 `snmpwalk` 或 `snmpget` 确认网络、凭据和 OID，再配置 Nagios service。网络接口类指标要注意 Counter32/Counter64、速率换算、接口索引变化和设备重启导致的计数重置。

## 简短回答

Nagios SNMP 监控通过插件读取设备 OID，按阈值返回状态。要配置 SNMP 版本、凭据、OID/MIB、超时和安全，生产优先 SNMPv3 并先用 snmpwalk 验证。

## 实战场景

监控交换机端口流量时，先用 snmpwalk 找到 ifHCInOctets/ifHCOutOctets 对应接口，再用插件计算速率并设置带宽阈值。

## 常见追问

### 追问 1：SNMPv2c 和 v3 最大差异是什么？

v2c 主要靠 community，安全性弱；v3 支持认证和加密，更适合生产。

### 追问 2：OID 查不到怎么办？

检查网络、防火墙、community/user、MIB、设备型号和 SNMP agent 配置。

### 追问 3：接口流量为什么要用 64 位 Counter？

高速接口上 32 位 Counter 很快回绕，会导致速率计算错误。

## 易错点

- 使用 public community 暴露到大网。
- 不验证 OID 就配置告警。
- 高速端口使用 32 位计数器。

## 相关命令 / 配置 / 示例

```bash
snmpwalk -v2c -c public 10.0.0.1 IF-MIB::ifDescr
/usr/lib/nagios/plugins/check_snmp -H 10.0.0.1 -C public -o IF-MIB::ifOperStatus.1 -r 1
/usr/lib/nagios/plugins/check_snmp -H 10.0.0.1 -l CPU -o 1.3.6.1.x.x -w 80 -c 90
```
