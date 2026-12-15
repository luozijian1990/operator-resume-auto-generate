# Zabbix 分布式监控架构如何设计和落地？

# 题目：Zabbix 分布式监控架构如何设计和落地？

## 面试官考察点

- 是否能说明 Server + Proxy + Database 的分布式架构。
- 是否知道 Proxy 适合跨机房、弱网络和大规模采集。
- 是否能说明数据回传、缓存和故障边界。

## 回答思路

1. 先说明中心 Server 和多个 Proxy 的拓扑。
2. 再说明 Agent/SNMP 到 Proxy，Proxy 到 Server 的数据路径。
3. 最后补充数据库、网络和 Proxy 状态监控。

## 标准答案

Zabbix 分布式架构通常是中心 Server + 独立数据库 + 多个 Proxy。远端机房、云区域或网络隔离区部署 Proxy，Proxy 负责本地采集 Agent/SNMP/JMX/HTTP 等数据，缓存后回传中心 Server，Server 统一入库、计算触发器和发送告警。

这种架构减少中心 Server 跨网络直接采集的连接压力，也能在链路中断时短期缓存数据。Proxy 可以主动或被动连接 Server，实际选择取决于网络方向和安全策略。

生产设计要关注 Proxy 容量、离线缓存时间、本地数据库、Proxy last seen、中心 Server trapper/history syncer 压力和数据库写入能力。分布式不等于无限扩展，中心数据库仍可能成为瓶颈。

## 简短回答

Zabbix 分布式通常是中心 Server + DB + 多 Proxy。Proxy 在远端负责采集和缓存，回传 Server 统一入库、触发和告警，适合跨机房和大规模场景。

## 实战场景

三个分支机房各部署 Proxy，本地 Agent 指向本地 Proxy，中心 Server 只接收 Proxy 回传，降低跨机房访问复杂度。

## 常见追问

### 追问 1：分布式后告警在哪里计算？

通常仍在中心 Server 计算。

### 追问 2：Proxy 断线期间能采集吗？

可以继续本地采集并缓存，取决于缓存配置和容量。

### 追问 3：中心瓶颈会消失吗？

不会，数据库和 Server 接收处理仍需容量规划。

## 易错点

- 以为加 Proxy 就不用优化数据库。
- 不监控 Proxy 离线缓存。
- 跨网络采集路径设计不清。

## 相关命令 / 配置 / 示例

```bash
systemctl status zabbix-proxy
tail -f /var/log/zabbix/zabbix_proxy.log
# Web UI: Administration -> Proxies
zabbix_get -s <server> -k "zabbix[process,trapper,avg,busy]"
```
