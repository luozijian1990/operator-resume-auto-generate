# Windows 主机如何接入 Zabbix 并验证监控数据？

# 题目：Windows 主机如何接入 Zabbix 并验证监控数据？

## 面试官考察点

- 是否知道 Windows Agent 安装、服务配置和模板链接流程。
- 是否能处理防火墙、服务权限、性能计数器和日志采集。
- 是否能验证 Windows 指标是否正常入库。

## 回答思路

1. 先安装 Windows Agent 并配置 Server/ServerActive/Hostname。
2. 再在 Zabbix 前端创建 Host 并链接 Windows 模板。
3. 最后验证服务、端口、Latest data 和日志。

## 标准答案

Windows 主机接入流程与 Linux 类似，但要关注服务、路径和防火墙。先安装 Zabbix Agent/Agent2 MSI，配置 zabbix_agent2.conf 中的 Server、ServerActive、Hostname，启动 Zabbix Agent 服务，并放通 10050 或使用主动模式。

前端创建 Host，配置 Agent 接口，加入 Windows 分组，链接 Windows OS 模板。Windows 监控通常包括 CPU、内存、磁盘、网卡、服务状态、事件日志和性能计数器。部分指标需要确认服务权限、性能计数器可用性和日志访问权限。

验证时看 Latest data、Agent 日志、Windows 服务状态、防火墙规则和 Server/Proxy 到 Agent 的连通性。生产中建议通过 GPO、SCCM、Ansible Windows 或脚本批量安装。

## 简短回答

Windows 接入要安装 Agent/Agent2，配置 Server/ServerActive/Hostname，启动服务，前端创建 Host 并链接 Windows 模板，最后验证 Latest data、服务状态、防火墙和 Agent 日志。

## 实战场景

Windows 服务器 CPU 有数据但事件日志无数据，可能是 Agent 权限或 eventlog key 配置问题，需要查 Agent 日志和服务账号权限。

## 常见追问

### 追问 1：Windows 主机不想开放 10050 怎么办？

使用主动模式，让 Agent 主动连接 Server/Proxy。

### 追问 2：Windows 监控常见指标有哪些？

CPU、内存、磁盘、网卡、服务状态、事件日志和性能计数器。

### 追问 3：批量安装怎么做？

可用 GPO、SCCM、PowerShell、Ansible Windows 或镜像初始化。

## 易错点

- 只安装服务不放通防火墙。
- Hostname 和前端不匹配。
- 忽略事件日志和性能计数器权限。

## 相关命令 / 配置 / 示例

```bash
Get-Service "Zabbix Agent*"
Get-NetFirewallRule | findstr Zabbix
type "C:\Program Files\Zabbix Agent 2\zabbix_agent2.log"
# zabbix_get -s <windows-host> -k agent.ping
```
