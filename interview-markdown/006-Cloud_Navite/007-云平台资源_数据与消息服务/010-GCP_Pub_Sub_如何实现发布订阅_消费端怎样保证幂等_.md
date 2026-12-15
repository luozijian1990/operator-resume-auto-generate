# GCP Pub/Sub 如何实现发布订阅，消费端怎样保证幂等？

# 题目：GCP Pub/Sub 如何实现发布订阅，消费端怎样保证幂等？

## 面试官考察点

- 是否理解 Topic、Subscription、Publisher、Subscriber、Pull/Push 和 ACK 模型。
- 是否知道 Pub/Sub 默认至少一次投递，消费端必须处理重复消息。
- 是否能说明 ack deadline、死信队列、重试、过滤、顺序键和监控指标。

## 回答思路

1. 先说明发布订阅模型和 Topic/Subscription 的关系。
2. 再解释 ACK、ack deadline、重复投递和至少一次语义。
3. 最后给出幂等设计、死信处理和生产监控。

## 标准答案

GCP Pub/Sub 是托管异步消息服务，用 Topic 和 Subscription 解耦生产者与消费者。Publisher 把消息写入 Topic，消息可以带 attributes；一个 Topic 可以绑定多个 Subscription，让不同系统独立消费同一事件流。消费模式有 Pull 和 Push：Pull 由消费者主动拉取并 ACK，Push 由 Pub/Sub 调用 HTTPS 端点。

Pub/Sub 的核心语义通常是至少一次投递。消费者处理成功后必须 ACK；如果 ack deadline 到期未确认，消息会重新投递。网络抖动、消费者崩溃、处理超时或 ACK 丢失都可能导致重复，因此业务必须幂等。常见做法是使用 message id、业务事件 id 或订单号作为幂等键，在数据库、缓存或去重表中记录处理状态；写入下游时使用 upsert、唯一约束或事务保护。

生产治理还包括重试和死信。对可恢复错误让消息重试，对持续失败的消息配置 Dead Letter Topic，避免阻塞正常消费；对耗时任务要延长 ack deadline 或拆分任务；需要同一 key 内顺序时使用 ordering key，但要接受吞吐和故障隔离上的影响。监控应覆盖 oldest unacked message age、num undelivered messages、ack latency、push error、DLQ 数量和消费者错误率。

## 简短回答

Pub/Sub 中生产者发消息到 Topic，订阅者通过 Subscription Pull 或 Push 消费。消息处理成功后 ACK，否则超时会重投，所以默认要按至少一次投递设计。消费端必须幂等，用业务事件 ID、message id、唯一约束或去重表避免重复写；失败消息要有重试、ack deadline 和死信队列，监控积压、未 ACK 年龄和 DLQ。

## 实战场景

用户注册后发布 `user.created` 事件，邮件、积分和推荐系统各自订阅。邮件消费者使用 `event_id` 做唯一键，发送前先写处理记录；如果发送成功再 ACK。连续失败的消息进入 Dead Letter Topic，由值班人员查看错误原因，修复后重新投递。

## 常见追问

### 追问 1：ACK 早一点还是晚一点好？

通常业务处理成功后再 ACK，避免消息丢失。若先 ACK 后处理，消费者崩溃会丢事件；若处理太久不 ACK，要延长 deadline 或拆分任务。

### 追问 2：如何处理重复消息？

使用业务幂等键、去重表、唯一索引、状态机或 upsert。不要依赖“消息只会来一次”的假设。

### 追问 3：Push 和 Pull 如何选择？

Pull 适合消费者自己控制并发、流控和运行环境；Push 简化消费者逻辑，适合 HTTPS 服务，但要处理端点认证、重试和流量突增。

## 易错点

- 认为 Pub/Sub 是 exactly-once，消费逻辑不做幂等。
- ACK deadline 太短，长任务反复重投。
- 没有 DLQ，坏消息持续重试拖慢正常消费。

## 相关命令 / 配置 / 示例

```bash
gcloud pubsub topics create user-events
gcloud pubsub subscriptions create mailer-sub --topic=user-events --dead-letter-topic=user-events-dlq --max-delivery-attempts=5
gcloud pubsub subscriptions pull mailer-sub --limit=10 --auto-ack
gcloud pubsub topics publish user-events --message='{"event_id":"evt-123","type":"user.created"}'
```
