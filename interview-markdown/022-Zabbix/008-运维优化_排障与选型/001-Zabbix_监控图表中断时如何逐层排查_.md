# Zabbix 监控图表中断时如何逐层排查？

# 题目：Zabbix 监控图表中断时如何逐层排查？

## 面试官考察点

- 是否能按 Agent/Proxy/Server/DB/前端链路排查图表断点。
- 是否能区分无采集、无入库、无趋势和展示问题。
- 是否能保留时间窗口并查看队列和日志。

## 回答思路

1. 先确认断点范围和时间窗口。
2. 再查 Latest data、Item 状态、Agent/Proxy、Server queue 和数据库。
3. 最后检查图表、history/trends 和前端展示。

## 标准答案

Zabbix 图表中断要先确定范围：单个 Item、单台主机、一个 Proxy 下所有主机，还是全局断点。然后看 Latest data 是否仍在更新。如果 Latest data 也没有值，优先查采集链路；如果 Latest data 有值但图表断，查图形配置、history/trends、时间范围和前端。

采集链路排查包括 Agent 进程、网络端口、主动/被动模式、Hostname、item unsupported、Proxy last seen、Server queue、poller/trapper busy 和日志。入库链路看 history syncer、数据库连接、慢查询、磁盘空间和表分区。

不要一开始重启 Zabbix。先保留断点时间、相关主机、Item key、错误信息和日志，再按链路定位。

## 简短回答

图表中断先定范围，再看 Latest data。无值查 Agent/Proxy/Server queue/DB；有值但图断查图形配置、history/trends 和前端时间范围。

## 实战场景

某 Proxy 下所有主机图表同时中断，中心 Server 正常，优先查 Proxy 是否离线、本地数据库是否满、Proxy 到 Server 链路是否断。

## 常见追问

### 追问 1：Latest data 有值但图表没数据怎么办？

查图形配置、时间范围、history/trends、前端缓存和数据库查询。

### 追问 2：全局断点最可能是什么？

Server、数据库、history syncer 或中心链路问题。

### 追问 3：单主机断点先看什么？

Agent 状态、item 错误、网络和主机配置。

## 易错点

- 没有判断影响范围。
- 直接重启服务不保留现场。
- 只查 Agent，忽略 Proxy 和数据库。

## 相关命令 / 配置 / 示例

```bash
zabbix_get -s <host> -k agent.ping
zabbix_get -s <server> -k "zabbix[queue]"
tail -f /var/log/zabbix/zabbix_server.log
tail -f /var/log/zabbix/zabbix_proxy.log
```
