# K8s 日志管理、EFK 与日志采集方案在生产环境中如何落地和排查？

# 题目：K8s 日志管理、EFK 与日志采集方案在生产环境中如何落地和排查？

## 面试官考察点

- 能否给出 EFK/ELK 在 K8s 生产落地的具体架构细节：ES StatefulSet 的 node 角色分离（master/data/ingest/coordinating）、JVM heap 参数调校、anti-affinity 规则保证每个节点只跑一个 ES pod、以及 `discovery.seed_hosts` 如何配置。
- 是否掌握日志链路排障的系统方法：从 Fluent Bit DaemonSet 的 metrics（`input_bytes_total`、`output_errors_total`、`output_retries_failed_total`）看采集是否正常，到 Kafka consumer lag 看缓冲是否积压，再到 ES 的 `_cat/indices` 看写入速率和拒绝情况。
- 能否讲清日志规范——结构化日志（JSON）对采集效率的意义、多行日志的合并策略（Java stack trace / Python traceback）、以及日志字段标准化（elk 的 ECS 或 OpenTelemetry log model）如何影响查询效率。

## 回答思路

1. 从"一个正常的日志链路"描述出发，讲清各组件之间怎么确认彼此健康：Fluent Bit → Kafka → Logstash/Fluentd → ES/Loki，每一步都有 metrics 和 health check 端口。
2. 再讲常见生产故障模式：Fluent Bit output 端断开后 buffer 满导致的 OOM、Kafka topic partition 不均衡导致的消费 lag、ES 的 `rejected` 写入（429 状态码）成因——thread_pool write queue 满、shard 分配不均衡、segment merging 资源竞争。
3. 最后给出排查的固定检查单：看 collector metrics → 看 buffer/queue lag → 看 storage cluster health → 看 index rate → 抽样验证日志内容（确认解析规则正确，字段不被截断或错位）。

## 标准答案

EFK（Elasticsearch + Fluentd/Fluent Bit + Kibana）在 K8s 上的生产部署有一套成熟的架构模式。ES 必须跑在 StatefulSet 上做节点角色分离：master 节点（3 个，奇数，通过 `discovery.seed_hosts` 做 quorum 选举）只负责集群管理不存数据、data 节点负责存储和查询（hot/warm/cold 通过 `node.attr.box_type` 标签分 tier）、ingest 节点做 pipeline 预处理（grok、date、geoip 等），而 Fluent Bit 作为 DaemonSet 直接往 ES 或 Kafka 发。Kibana 用 Deployment 跑在 data 节点之后。反亲和 (`podAntiAffinity`) 确保同一个节点上不会跑两个同角色 ES Pod。

生产排查日志链路故障，第一步永远是看 Fluent Bit DaemonSet 自身的 metrics。Fluent Bit 从 1.8 开始内置 HTTP metrics server（默认 2020 端口），暴露的关键指标包括：`fluentbit_input_bytes_total`（每秒采集多少字节，如果为 0 说明采集端卡死）、`fluentbit_output_errors_total`（有多少输出失败，这是最快发现问题的方式）、`fluentbit_output_retries_failed_total`（重试也失败，buffer 即将打满的预警信号）。这些 metrics 应该被 Prometheus 采集并配上告警规则——例如 `rate(fluentbit_output_errors_total[5m]) > 0` 就应该触发 P2 告警。

Kafka 作为缓冲层的健康通过 consumer group lag 衡量。Fluent Bit / Fluentd 作为 Kafka 的 consumers，可以通过 JMX 暴露 consumer lag。lag 持续增长说明下游（ES / Logstash）消费速度跟不上生产速度——要么 ES 写入变慢（thread pool full），要么 Logstash 的 workers 和 batch size 不够。此时不能简单加大 consumer 并发数——Kafka 的 partition 数是并发上限，一个 partition 只能被一个 consumer 消费。如果 topic 只有 3 个 partition 而日志突发增长，加 consumer 实例也没用，只能先扩 partition（需要 broker 在线扩容，不能热改）。

ES 层面最常见的问题是写入被拒绝（HTTP 429）。`GET _cat/thread_pool/write?v` 可以看到 write thread pool 的 queue 和 rejected 数。rejected 的直接原因是 `queue_size`（默认 10000）满了——不是"写入速率超过磁盘 I/O"，而是 thread pool 的排队上限到了。背后的根因往往是：(1) 索引的 shard 数太小——一个 shard 只能在一个节点的一个 CPU 核上执行写入，shard 太少限制了并行写入能力；(2) segment merging 消耗大量 I/O 导致写入变慢——heap 不够、segment 过多；(3) 热点 index 全集中在一个 data node 上——`_cat/shards` 能看到 shard 分布不均。

## 简短回答

生产 EFK 落地的核心：ES StatefulSet 做节点角色分离（master/data/ingest），Kafka 作为缓冲削峰层，Fluent Bit DaemonSet 做 node 采集。排障检查链：Fluent Bit metrics（input/output 字节数和错误率）→ Kafka consumer lag（下游处理能力）→ ES `_cat/thread_pool/write`（写入拒绝原因）→ ES `_cat/indices`（索引速率和 shard 分布）。日志自身要结构化（JSON 格式），多行日志要用 multiline parser 合并而非拆成碎片。

## 实战场景

Fluent Bit DaemonSet 每隔约 40 分钟发生一次 OOMKilled。检查 Fluent Bit metrics 发现 `output_retries_failed_total` 在 OOM 前 5 分钟飙升。问题链：ES 集群的热节点正在做 segment force merge（一个 200GB 的 index 的 merge 操作），写入性能降到几乎为 0 → Fluent Bit 输出被 ES 持续拒绝 → Fluent Bit 启用重试逻辑（exponential backoff retry）→ 重试期间所有后续日志在内存 buffer 中堆积 → mem_buf_limit 被击穿 → OOMKilled。修复：(1) ES 配 `forcemerge` 在 warm phase 的低峰时段做，不占用 hot node 资源；(2) Fluent Bit 用 `storage.type filesystem` 把未发送的 chunk 落到磁盘而非内存；(3) Kafka 加缓冲吸收 ES 短暂不可用的窗口期。

## 常见追问

### 追问 1：K8s 的多行日志（如 Java 异常栈）怎么处理才能不拆成碎片？

容器运行时写日志是按 `\n` 换行的，每条 log 一行 JSON。Java 异常栈就变成了几十条独立的 JSON 行——如果 no agent 做合并，到了 ES/Loki 里就是几十条碎片，无法关联。处理方式：Fluent Bit 用 `multiline` filter，指定第一行的正则匹配（如以时间戳或异常类名开头），后续行在遇到下一个匹配前都归入当前条目。配置要点是 `multiline.parser` 必须准确——如果第一行正则写得不严谨，整个解析链就乱了。另一个思路是把应用日志包装成 JSON——每次异常打一行 `{"msg": "full stack\nwith\nnewlines", "level": "ERROR"}`，newline 被 JSON 转义，变成一行纯 JSON，采集端零配置。

### 追问 2：EFK 里 ES 的 index 每天按日期创建（`index-%{+YYYY.MM.dd}`），出了问题怎么管理？

ILM（Index Lifecycle Management）是应对这个的标准方案。不用每天手动建 index，而是定义一个 index template 与 ILM policy 绑定：(1) hot phase：新建 index 在 hot data node 上，达到 50GB 或 1 天 rollover；(2) warm phase：3 天后 shrink 到 1 shard、force merge 到 1 segment（降查询延迟）；(3) cold phase：14 天后 searchable snapshot 到 S3，ES 节点不再 lock 住磁盘；(4) delete：30 天后删除。ILM 让 index 总量可控，避免 ES 有几百个 index 每个只有几 MB 的情况——那种碎片化对集群元数据管理是灾难。

### 追问 3：Fluent Bit 和 fluentd 都部署在 K8s 上，有没有可能互相替代？

常规做法就是二者分工：Fluent Bit 做 node agent（DaemonSet），Fluentd 做 cluster-level aggregator（Deployment）。Fluent Bit 在节点上只做采集、解析、缓冲，不处理复杂的业务逻辑（路由、富化、脱敏、条件转发），这些交给中心化 Fluentd 集中处理。这样 DaemonSet 的 Fluent Bit 配置标准化且轻量（一个集群一份 configmap），业务差异都在 aggregator Fluentd 上做，解耦了 agent 升级和业务配置变更。如果你的日志量不大且不需要复杂处理，Fluent Bit 直出也完全可以——省去了 Fluentd 这一层。

## 易错点

- ES node 角色不分离，所有节点同时做 master + data + ingest，一次 JVM GC 就可能导致脑裂或写入拒绝。
- 不在 Fluent Bit 和 ES 之间放缓冲层（Kafka），ES 短暂不可用就丢日志。
- 多行日志没做合并，导致 ES/Loki 里一个异常栈被拆成几十条独立日志，查询时无法还原完整错误链。

## 相关命令 / 配置 / 示例

```bash
# Fluent Bit metrics (/metrics 端点)
curl -s http://<fluent-bit-pod-ip>:2020/api/v1/metrics | jq '.output | to_entries[] | {name: .key, errors: .value.errors}'

# ES 集群健康检查
curl -s "http://es-data:9200/_cluster/health?pretty"
curl -s "http://es-data:9200/_cat/thread_pool/write?v&h=host,name,active,queue,rejected"
curl -s "http://es-data:9200/_cat/indices?v&h=index,store.size,docs.count&s=store.size:desc" | head -20

# Kafka consumer lag
kafka-consumer-groups --bootstrap-server kafka:9092 --group fluent-bit --describe

# 检查 Fluent Bit DaemonSet 日志
kubectl logs -n logging ds/fluent-bit --tail=50 | grep -E "error|fail|retry|exception"
```

```yaml
# Fluent Bit multiline parser (Java 异常栈)
# 放入 [MULTILINE_PARSER] section of fluent-bit.conf
multiline.parser:
  - name: java
    type: regex
    flush_timeout: 2000
    rule: "start_state"  "/(\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2})/"  "cont"
    rule: "cont"         "/^(?!(\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}))/" "cont"
```
