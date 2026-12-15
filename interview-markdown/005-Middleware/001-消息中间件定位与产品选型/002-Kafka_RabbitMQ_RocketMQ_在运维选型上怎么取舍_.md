# Kafka、RabbitMQ、RocketMQ 在运维选型上怎么取舍？

# 题目：Kafka、RabbitMQ、RocketMQ 在运维选型上怎么取舍？

## 面试官考察点

- 是否能从业务场景而不是品牌印象做选型。
- 是否覆盖吞吐、延迟、可靠性、路由、顺序、回放和运维复杂度。
- 是否知道不同产品的监控指标和故障边界不同。

## 回答思路

1. 按产品定位说明适用场景。
2. 对比吞吐、路由、回放、延迟、事务和运维成本。
3. 给出生产选型时的风险检查项。

## 标准答案

Kafka 更像分布式事件日志和事件流平台，适合大吞吐日志、埋点、监控指标、CDC、实时计算和需要保留回放的数据管道。它的核心扩展单位是 Partition，优势是吞吐、保留和多消费组独立消费；不足是复杂业务路由、传统任务队列语义和低成本延迟任务不是强项。

RabbitMQ 更偏业务消息代理，Exchange、Queue、Binding 带来灵活路由，ack/nack 语义清楚，适合后台任务、异步通知、工作队列和需要路由规则的业务消息。它不适合把无限日志流长期堆在队列里，堆积会放大内存、磁盘和复制恢复压力。

RocketMQ 更常见于交易型业务消息，适合顺序消息、延迟消息、事务消息和电商类业务链路。运维上要关注 NameServer 路由、Broker 主从或 DLedger、CommitLog 磁盘水位、消费进度、重试和死信 Topic。

选型时应把消息量、顺序要求、保留回放、事务/延迟能力、客户端语言、团队经验、监控体系、跨机房方案和故障恢复时间放在一起评估。版本相关能力，例如 Kafka KRaft、RabbitMQ 仲裁队列、RocketMQ DLedger，必须按实际版本确认。

## 简短回答

Kafka 选高吞吐事件流和可回放数据管道；RabbitMQ 选路由灵活、ack 明确的业务队列；RocketMQ 选交易型业务消息、顺序、延迟和事务场景。SRE 选型还要看监控、容量、堆积恢复、客户端生态和团队运维能力。

## 实战场景

日志平台用 Kafka 承载埋点和 CDC，订单通知用 RocketMQ 处理延迟和重试，后台小任务用 RabbitMQ 走 Exchange 路由。统一接入告警时分别看 Kafka lag、RabbitMQ ready/unacked 和 RocketMQ consumerProgress。

## 常见追问

### 追问 1：Kafka 和 RabbitMQ 最大区别是什么？

Kafka 偏可回放日志和分区并行，RabbitMQ 偏消息代理、路由和明确确认。

### 追问 2：Kafka 和 RocketMQ 怎么选？

日志流、数据管道优先 Kafka；交易业务、顺序、延迟、事务需求明显时评估 RocketMQ。

### 追问 3：选型最容易漏什么？

漏掉堆积恢复时间、死信处理、消息保留、版本兼容和客户端参数。

## 易错点

- 用绝对化结论替代场景分析。
- 只比较功能，不评估运维团队是否能稳定维护。
- 忽略版本差异和部署模式差异。

## 相关命令 / 配置 / 示例

```bash
kafka-topics.sh --bootstrap-server broker1:9092 --list
rabbitmqctl list_exchanges name type durable
mqadmin clusterList -n namesrv1:9876
```
