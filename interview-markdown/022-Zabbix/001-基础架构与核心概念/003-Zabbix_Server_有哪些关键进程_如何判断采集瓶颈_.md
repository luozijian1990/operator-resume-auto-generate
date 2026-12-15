# Zabbix Server 有哪些关键进程，如何判断采集瓶颈？

# 题目：Zabbix Server 有哪些关键进程，如何判断采集瓶颈？

## 面试官考察点

- 是否知道 Zabbix Server 常见进程及其职责。
- 是否能用 process busy 和 queue 判断瓶颈。
- 是否能针对 poller、trapper、history syncer、alerter 等调整容量。

## 回答思路

1. 先列关键进程和对应工作。
2. 再说明如何用内部监控项判断进程繁忙。
3. 最后结合配置、数据库和采集频率优化。

## 标准答案

Zabbix Server 由多类工作进程协作。poller 负责普通被动采集，unreachable poller 处理不可达主机，trapper 接收主动 Agent、Proxy 或 sender 数据，history syncer 写历史数据，alerter 发送通知，housekeeper 清理历史和趋势，discoverer 做网络发现，escalator 处理升级动作，timer 处理时间相关任务。

判断瓶颈不能只看机器 CPU。Zabbix 自身提供 zabbix[process,<type>,busy]、zabbix[queue]、cache usage 等内部监控项。某类进程 busy 长期接近 100%，或者 queue 持续增长，说明该环节跟不上。

优化要先定位进程类型。poller 忙可能是采集项太多或超时；trapper 忙可能是主动上报或 Proxy 数据集中涌入；history syncer 忙多半和数据库写入有关；alerter 忙要看媒介脚本、Webhook 和外部通知服务延迟。

## 简短回答

Zabbix Server 常见进程有 poller、trapper、history syncer、alerter、housekeeper、discoverer 等。通过 process busy、queue 和 cache usage 判断瓶颈，再针对采集、入库或告警链路优化。

## 实战场景

监控数据延迟但 Agent 正常，发现 poller busy 100%、queue 增长，说明采集调度跟不上，需要减少采集频率、增加 poller 或下沉到 Proxy。

## 常见追问

### 追问 1：poller busy 高一定要加进程吗？

不一定，先看超时 item、无效主机、采集频率和外部脚本耗时。

### 追问 2：history syncer 忙通常说明什么？

数据库写入压力大、慢查询或磁盘 I/O 跟不上。

### 追问 3：housekeeper 会影响性能吗？

会。大表清理可能造成数据库压力，生产常结合分区表和保留策略治理。

## 易错点

- 只加 StartPollers，不查慢 item。
- 忽略数据库导致 history syncer 堵塞。
- 没有监控 Zabbix 自身进程 busy。

## 相关命令 / 配置 / 示例

```bash
zabbix_get -s <server> -k "zabbix[queue]"
zabbix_get -s <server> -k "zabbix[process,poller,avg,busy]"
grep -E "busy|poller|trapper|history" /var/log/zabbix/zabbix_server.log
zabbix_server -R config_cache_reload
```
