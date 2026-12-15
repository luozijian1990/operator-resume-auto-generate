# 每天百 GB 日志量的 ELK 架构如何设计？

# 题目：每天百 GB 日志量的 ELK 架构如何设计？

## 面试官考察点

- 是否能从采集、队列、处理、ES 热温冷分层和 Kibana 查询完整设计。
- 是否能估算索引、分片、副本、保留周期和 ILM 策略。
- 是否能给出监控告警与容量扩展路径。

## 回答思路

1. 先给出端到端架构分层。
2. 再说明 ES 索引生命周期、分片和容量规划。
3. 最后补充高可用、告警、压测和故障预案。

## 标准答案

每天百 GB 日志不能只部署单套 ELK。典型架构是业务节点 Filebeat/Elastic Agent 采集，发送到 Kafka；Logstash 消费 Kafka 做解析、脱敏、字段标准化和路由；Elasticsearch 按 data stream 或 rollover alias 写入热索引；Kibana 用 Data View、Dashboard 和告警做查询分析。Kafka、Logstash、ES master、hot data、coordinating 节点都应多实例部署。

ES 侧先按保留周期和副本计算容量。例如原始日志 100GB/天，解析后加索引膨胀、doc values、副本和预留空间，实际磁盘可能需要数倍容量。索引用 ILM 按 `max_primary_shard_size` 或 `max_age` rollover，热阶段承接最近几天写入和查询，温/冷阶段保存低频数据，delete 阶段自动删除。主分片数量按单分片目标大小和 hot 节点并行度规划，副本通常至少 1，不能为了省空间长期关闭。

运维治理要覆盖字段规范和 Mapping 控制，避免动态字段爆炸；Kafka lag、Logstash pipeline delay、ES write rejected、merge、refresh、JVM、磁盘水位、分片未分配、ILM error step 都要告警。上线前做压测，模拟 ES 滚动重启、Kafka 积压追赶、Logstash 重启和 Kibana 大查询，确认架构有恢复余量。

## 简短回答

百 GB 级日志架构应采用 Agent/Filebeat + Kafka + Logstash + ES data stream/ILM + Kibana，多层高可用；重点是容量估算、分片副本、rollover、保留周期、字段治理和全链路监控。

## 实战场景

业务从 20GB/天增长到 150GB/天时，把 Filebeat 直写 ES 改成 Kafka 缓冲，新增 hot 节点和 Logstash 消费组，按 50GB 主分片 rollover，并用 ILM 保留 30 天，最终写入峰值和查询延迟恢复稳定。

## 常见追问

### 追问 1：如何估算 ES 磁盘容量？

用日写入量乘以保留天数，再乘索引膨胀和副本系数，并预留磁盘水位和恢复空间；最好用真实样本压测得到膨胀率。

### 追问 2：分片怎么定？

以单主分片几十 GB 级别、节点并行度和恢复时间为参考，通过 rollover 控制分片大小，避免每日固定索引导致大小不均。

### 追问 3：Kibana 大查询怎么管控？

限制默认时间范围，规范 Dashboard 聚合字段，必要时使用只读协调节点、异步查询、预聚合或单独分析集群。

## 易错点

- 只估算原始日志容量，不算副本、索引膨胀和磁盘水位。
- 按天建索引但不控制分片大小，导致小分片或超大分片。
- 没有 Kafka lag、ILM error、write rejected 和磁盘水位告警。

## 相关命令 / 配置 / 示例

```bash
GET /_cat/nodes?v&h=name,roles,heap.percent,cpu,disk.used_percent
GET /_cat/indices/logs-*?v&h=index,pri,rep,docs.count,store.size,pri.store.size
GET /logs-*/_ilm/explain
GET /_cat/thread_pool/write,search?v
```
