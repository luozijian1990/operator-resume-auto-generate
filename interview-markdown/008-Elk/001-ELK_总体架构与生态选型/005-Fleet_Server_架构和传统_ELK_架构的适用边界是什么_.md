# Fleet Server 架构和传统 ELK 架构的适用边界是什么？

# 题目：Fleet Server 架构和传统 ELK 架构的适用边界是什么？

## 面试官考察点

- 是否理解 Fleet Server 是 Elastic Agent 管理控制面，不是日志存储或消息队列。
- 是否能比较 Fleet、Filebeat、Logstash、Ingest Pipeline 的边界。
- 是否能说明高可用、证书、版本兼容和大规模 Agent 管理问题。

## 回答思路

1. 先说明 Fleet Server、Kibana、Elastic Agent、ES 的控制流。
2. 再对比传统 Filebeat + Logstash 管道。
3. 最后给出混合架构和迁移策略。

## 标准答案

Fleet Server 是 Elastic Agent 的集中管理入口。Kibana 里配置 Agent policy 和 integrations，Fleet Server 负责 Agent 注册、策略下发、状态上报和升级管理，Elastic Agent 在主机或容器上执行具体采集，数据通常写入 Elasticsearch，也可以输出到 Logstash。它解决的是采集端配置和集成治理问题，不是替代 Elasticsearch 存储，也不是 Kafka 缓冲队列。

传统 ELK 架构更强调日志处理管道：Filebeat 采集，Kafka/Redis 缓冲，Logstash 复杂解析、脱敏和路由，ES 建索引，Kibana 查询展示。它适合已有大量自定义 pipeline、日志格式复杂、跨团队多输出、需要严格变更控制的场景。Fleet 更适合大规模主机、容器、云服务、安全、指标和日志统一纳管，减少逐台维护 Beat 配置。

生产上经常混用。Elastic Agent 负责标准化采集和统一策略，复杂解析仍走 Logstash 或 Ingest Pipeline；关键是评估版本兼容、证书 token、Fleet Server HA、Agent 升级节奏、策略灰度和网络连通性。迁移时不要一次性替换所有 Beats，应先选低风险日志源灰度。

## 简短回答

Fleet Server 是 Elastic Agent 的集中管理控制面，适合大规模统一纳管；传统 ELK 管道适合复杂解析和自定义处理。两者可以混用，Agent 采集后仍可写 Logstash 或 ES。

## 实战场景

几千台主机的 Filebeat 配置散落在各业务组，改成 Fleet 后通过 Kibana 策略统一下发 system、nginx、container 集成；复杂业务日志继续输出到 Logstash 复用原 pipeline。

## 常见追问

### 追问 1：Fleet Server 断开会不会导致日志立刻丢失？

通常不会立刻影响已有策略下的采集，主要影响策略下发和状态上报；是否丢日志取决于 Agent 输出、队列和下游 ES/Logstash 状态。

### 追问 2：Fleet 能替代 Logstash 吗？

不能简单替代。Fleet 管 Agent，Logstash 做复杂处理和多输出；简单解析可用 Ingest Pipeline，复杂清洗仍适合 Logstash。

### 追问 3：Fleet Server 怎么做高可用？

部署多个 Fleet Server，前面接负载均衡，使用 TLS 和 token，后端 ES/Kibana 也要高可用，并按 Agent 数量评估容量。

## 易错点

- 把 Fleet Server 当成日志队列或存储。
- 忽略 Elastic Agent、Kibana、ES、Fleet Server 的版本兼容。
- 无灰度迁移，直接替换复杂 Logstash 管道。

## 相关命令 / 配置 / 示例

```bash
elastic-agent status
elastic-agent enroll --url=https://fleet.example.com:8220 --enrollment-token=TOKEN
GET /.fleet-agents/_search
GET /_ingest/pipeline
```
