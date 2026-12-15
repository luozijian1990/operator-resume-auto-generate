# RabbitMQ 消息堆积时如何区分 ready 和 unacked 并恢复？

# 题目：RabbitMQ 消息堆积时如何区分 ready 和 unacked 并恢复？

## 面试官考察点

- 是否能区分 ready、unacked、consumers、publish/ack rate。
- 是否知道 prefetch、manual ack、死信和 requeue 风暴。
- 是否具备 purge、删除队列等高风险操作边界意识。

## 回答思路

1. 先看队列级指标定位堆积类型。
2. 分生产者、消费者、Broker 资源和下游依赖排查。
3. 按原因限流、扩容、调 prefetch、隔离异常消息或清理。

## 标准答案

RabbitMQ 堆积首先看队列指标。`messages_ready` 是还在队列等待投递的消息，`messages_unacknowledged` 是已投递给消费者但未 ack 的消息，`consumers` 是消费者数量。还要看 publish rate、deliver rate、ack rate、redeliver rate、连接、通道、内存水位和磁盘水位。

如果 ready 高，通常说明消费者数量不足、消费速率低于生产速率、没有消费者或队列被限流。如果 unacked 高，说明消息已经到了消费者但处理慢、未 ack、消费者卡住或 prefetch 过大。如果 redeliver 高，常见是异常消息被反复 nack/requeue，形成重投风暴。

恢复时先保护下游和 Broker。生产突增时限流或暂停非核心生产；消费不足时扩容消费者，但要确认下游数据库、缓存和第三方接口能承受；处理慢时优化批处理、线程池和连接池；异常消息进入死信，不要无限 requeue；prefetch 要和处理耗时匹配。purge 队列、删除队列、移动消息都是高风险操作，必须业务确认可丢或已有补偿。

## 简短回答

RabbitMQ 堆积先区分 ready 和 unacked。ready 高偏消费能力不足或没消费者；unacked 高偏消费者处理慢、未 ack 或 prefetch 过大。恢复包括限流、扩消费者、优化下游、调 prefetch、异常消息进死信，高风险清理要业务确认。

## 实战场景

通知队列 ready 上升且 ack rate 低，消费者日志显示短信供应商超时。处理时切备用供应商、限流生产、扩消费者但限制并发保护下游，失败消息进死信等待补偿。

## 常见追问

### 追问 1：ready 和 unacked 最大区别？

ready 未投递，unacked 已投递但未确认。

### 追问 2：prefetch 越大越好吗？

不是，过大会让慢消费者占住大量未确认消息。

### 追问 3：能直接 purge 吗？

只有业务确认可丢并记录影响后才可以。

## 易错点

- 只看总 messages，不区分 ready/unacked。
- 无限 requeue 坏消息。
- 复制队列长期堆积导致恢复时间失控。

## 相关命令 / 配置 / 示例

```bash
rabbitmqctl list_queues name messages_ready messages_unacknowledged messages consumers memory state
rabbitmqctl list_channels connection number consumer_count messages_unacknowledged prefetch_count
rabbitmqctl purge_queue notification.q
```
