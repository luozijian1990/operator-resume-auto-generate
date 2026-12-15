# Zabbix 自动发现、自动注册和 LLD 分别适合什么场景？

# 题目：Zabbix 自动发现、自动注册和 LLD 分别适合什么场景？

## 面试官考察点

- 是否能区分网络自动发现、Agent 自动注册和低级别发现 LLD。
- 是否能说明自动链接模板、分组和 HostMetadata。
- 是否能处理规模化接入中的重复主机和误匹配。

## 回答思路

1. 先区分三种发现机制。
2. 再说明 Action 如何自动创建主机、分组和链接模板。
3. 最后补充命名规范、元数据和验证。

## 标准答案

Zabbix 里“发现”至少有三层含义。网络自动发现会按 IP 范围、SNMP、Agent、ICMP 等规则扫描网络并触发 Discovery action；自动注册是 Agent 主动连接 Server/Proxy 并携带 HostMetadata，由 Autoregistration action 自动创建主机、分组和链接模板；低级别发现 LLD 是在已监控主机内部发现磁盘、网卡、文件系统、数据库实例等动态资源。

生产规模化接入常用主动 Agent + HostMetadata + 自动注册。比如 HostMetadata=linux,nginx,prod，Action 根据条件加入 prod/linux/nginx 分组并链接对应模板。网络设备或未知资产可用网络发现，但要控制扫描范围和频率。

风险是重复主机、元数据不规范、模板误挂和发现风暴。自动化必须有命名规范、动作条件、审核或灰度，并通过 Latest data 验证真实数据。

## 简短回答

网络发现扫描资产，自动注册让 Agent 主动上报并自动建主机，LLD 发现主机内部动态资源。大规模接入常用 HostMetadata + 自动注册动作。

## 实战场景

新机器启动后 Agent 主动连接 Proxy，携带 HostMetadata=prod,linux,mysql，Zabbix 自动加入 MySQL 分组并链接 Linux/MySQL 模板。

## 常见追问

### 追问 1：自动发现和自动注册区别是什么？

自动发现通常由 Server/Proxy 扫描目标，自动注册由 Agent 主动上报。

### 追问 2：LLD 发现什么？

发现磁盘、网卡、文件系统、端口、实例等动态对象。

### 追问 3：如何避免重复主机？

统一 Hostname、HostMetadata 和动作条件，清理旧主机并控制命名规则。

## 易错点

- 把网络发现、自动注册和 LLD 混为一谈。
- HostMetadata 无规范。
- 自动动作条件过宽导致误接入。

## 相关命令 / 配置 / 示例

```bash
grep -E "Hostname=|HostMetadata=|ServerActive=" /etc/zabbix/zabbix_agent2.conf
# Web UI: Configuration -> Actions -> Autoregistration
# Web UI: Configuration -> Discovery
```
