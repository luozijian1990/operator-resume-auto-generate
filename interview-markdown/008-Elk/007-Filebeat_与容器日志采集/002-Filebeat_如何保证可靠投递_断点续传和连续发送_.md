# Filebeat 如何保证可靠投递、断点续传和连续发送？

# 题目：Filebeat 如何保证可靠投递、断点续传和连续发送？

## 面试官考察点

- 是否理解 registry offset、内部队列、ACK、重试和 backpressure。
- 是否能说明 Filebeat 是尽量不丢而非严格 exactly-once。
- 是否知道下游阻塞、本地磁盘和日志轮转对可靠性的影响。

## 回答思路

1. 先讲 registry 和 ACK 推进 offset。
2. 再讲输出失败时重试与反压。
3. 最后说明可靠性边界和幂等处理。

## 标准答案

Filebeat 的断点续传依赖 registry。它记录每个文件的读取位置，事件发送到下游并获得 ACK 后，状态会被更新。Filebeat 重启后从 registry 里的 offset 继续读取。输出失败时，Filebeat 会重试并对 harvester 产生 backpressure，避免无限读取把内存打爆。

可靠投递还依赖内部队列和输出配置。内存队列速度快但进程崩溃窗口更大；磁盘队列能提高本地缓冲能力。发送到 Kafka 或 Logstash 后，可靠性继续取决于下游 ACK、Kafka 副本、Logstash persistent queue、ES 写入成功和重试策略。链路越长，每一层都要定义确认语义。

Filebeat 不是严格 exactly-once。崩溃、ACK 丢失、registry 刷盘窗口、文件轮转和下游重试都可能导致重复或少量丢失。生产日志平台通常接受 at-least-once 语义，通过 Kafka offset、Logstash 幂等 `_id`、日志源保留时间和告警来降低风险。

## 简短回答

Filebeat 通过 registry 记录 offset，收到下游 ACK 后推进；输出失败会重试和反压。它是尽量不丢，常见语义更接近 at-least-once，不是严格 exactly-once。

## 实战场景

Logstash 重启 10 分钟，Filebeat 输出失败并重试，本地队列和 registry 保持状态。Logstash 恢复后继续发送，但部分事件因重试可能重复，ES 用稳定 `_id` 去重。

## 常见追问

### 追问 1：Filebeat 断点续传靠什么？

靠 registry 记录文件身份和 offset，结合输出 ACK 更新状态。

### 追问 2：如何减少下游故障时丢日志？

增加本地日志保留、使用磁盘队列、Kafka 缓冲、合理 ACK 和告警，确保故障恢复前源文件不被删除。

### 追问 3：为什么可能重复？

事件已写入下游但 ACK 或 registry 状态未及时持久化时，重启后可能重新发送。

## 易错点

- 承诺 Filebeat exactly-once。
- 下游长期不可用但本地日志很快轮转删除。
- 随意清理 registry 导致重采或漏采。

## 相关命令 / 配置 / 示例

```yaml
queue.mem:
  events: 4096
  flush.min_events: 512

output.kafka:
  hosts: ["kafka01:9092"]
  topic: "app-logs"
  required_acks: 1
```

```bash
filebeat test output
```
