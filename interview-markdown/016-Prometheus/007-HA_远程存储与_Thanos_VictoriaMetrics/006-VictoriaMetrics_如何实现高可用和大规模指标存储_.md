# VictoriaMetrics 如何实现高可用和大规模指标存储？

# 题目：VictoriaMetrics 如何实现高可用和大规模指标存储？

## 面试官考察点

- 是否知道 VictoriaMetrics 单机和集群形态。
- 是否能说明 vmagent、vminsert、vmstorage、vmselect 的职责。
- 是否理解 replication、dedup、remote_write 和查询 HA 的取舍。

## 回答思路

1. 先区分单机和集群。
2. 再讲写入、存储、查询组件。
3. 最后说明副本、去重和容量。

## 标准答案

VictoriaMetrics 单机版适合中小规模，集群版把写入、存储和查询拆成 vminsert、vmstorage、vmselect。Prometheus 或 vmagent 通过 remote_write 把样本写入 vminsert，vminsert 分发到 vmstorage；查询由 vmselect 聚合多个 vmstorage 返回结果。vmagent 可做抓取、重标记、缓冲、限流和多目标 remote_write。

HA 通常通过多个 Prometheus/vmagent 双写、VictoriaMetrics 集群多副本、`replicationFactor` 和查询侧 dedup 实现。它的优势是部署和查询性能相对直接、压缩率高、兼容 Prometheus remote_write/PromQL/MetricsQL；需要关注的是集群容量、数据副本成本、vmstorage 磁盘、写入队列、租户隔离和故障恢复。

## 简短回答

VictoriaMetrics 单机适合简单场景，集群版由 vminsert 写入、vmstorage 存储、vmselect 查询，vmagent 负责采集/转发。HA 依赖多副本写入、replicationFactor 和查询去重。

## 实战场景

多集群 Prometheus remote_write 到 VictoriaMetrics 集群，Grafana 查询 vmselect；核心链路用两个 vmagent 副本写入并开启 dedup。

## 常见追问

### 追问 1：vmagent 和 Prometheus 是什么关系？

vmagent 可作为轻量采集和 remote_write agent，也能接收 Prometheus remote_write 后转发；Prometheus 仍可用于本地规则。

### 追问 2：VictoriaMetrics dedup 解决什么？

解决多副本写入同一时间序列导致的重复样本展示和统计问题。

### 追问 3：集群版最该监控什么？

vminsert 写入失败、vmstorage 磁盘和资源、vmselect 查询延迟、队列、复制和高基数。

## 易错点

- 以为 remote_write 到 VM 后 Prometheus 本地告警就不需要了。
- 多副本写入不配置去重。
- 只扩 vminsert，不看 vmstorage 磁盘和查询压力。

## 相关命令 / 配置 / 示例

```yaml
remote_write:
  - url: http://vminsert:8480/insert/0/prometheus/api/v1/write

vmselect -storageNode=vmstorage-0:8401 -storageNode=vmstorage-1:8401
vmagent_remotewrite_pending_data_bytes
```
