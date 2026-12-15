# Alertmanager 高可用和告警链路 HA 应该怎么设计？

# 题目：Alertmanager 高可用和告警链路 HA 应该怎么设计？

## 面试官考察点

- 是否知道 Alertmanager 集群通过 mesh/gossip 同步通知状态、silence 和去重信息。
- 是否能说明 Prometheus 多副本都发送告警，由 Alertmanager 去重。
- 是否能覆盖通知渠道、路由配置和告警自身监控。

## 回答思路

1. 先说明 Prometheus 和 Alertmanager 的 HA 边界。
2. 再讲 Alertmanager peer 和去重。
3. 最后补充外部通知渠道和自监控。

## 标准答案

Alertmanager HA 通常部署多个实例组成集群，彼此通过 peer 通信同步 silences、notification log 和告警状态。Prometheus 多副本可以配置相同的 Alertmanager 集群地址，两个 Prometheus 同时评估并发送同一 alert，Alertmanager 基于 labels 去重，避免重复通知。

完整告警链路 HA 不止 Alertmanager。Prometheus 规则评估要有多副本或分片策略；Alertmanager 配置要一致；通知渠道如 Webhook、短信、IM 也要高可用或有备用通道；告警系统自身要被外部或独立规则监控，例如 Alertmanager down、notification failed、queue backlog、Prometheus rule evaluation failure。

## 简短回答

Alertmanager 多实例通过 peer 同步状态，Prometheus 多副本都发送告警，由 Alertmanager 按 labels 去重。告警 HA 还要覆盖规则评估、配置一致性、通知渠道和自监控。

## 实战场景

两个 Prometheus 副本抓同一服务并计算相同规则，Alertmanager 集群收到重复 alert 后只发一条通知；任一 AM 实例宕机不影响整体通知。

## 常见追问

### 追问 1：Prometheus 多副本会不会导致重复告警？

如果 labels 完全一致并进入同一个 Alertmanager 集群，通常会去重；如果外部标签不同，需要在路由或 HA labels 上谨慎设计。

### 追问 2：Alertmanager 集群是否负责 Prometheus 数据 HA？

不负责。它只处理告警通知状态，不存储指标数据。

### 追问 3：告警链路自己挂了怎么发现？

监控 Prometheus rule evaluation、Alertmanager up、notification failures，并保留外部黑盒或独立探测。

## 易错点

- 只部署多个 Alertmanager，但 Prometheus 仍是单点。
- 多副本 Prometheus 外部标签不一致导致无法去重。
- 忽略 IM/Webhook 通知系统的单点。

## 相关命令 / 配置 / 示例

```bash
alertmanager --cluster.listen-address=0.0.0.0:9094 --cluster.peer=am-1:9094 --cluster.peer=am-2:9094
alertmanager_notifications_failed_total
up{job="alertmanager"}
```
