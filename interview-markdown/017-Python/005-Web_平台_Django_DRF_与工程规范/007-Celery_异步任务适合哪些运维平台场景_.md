# Celery 异步任务适合哪些运维平台场景？

# 题目：Celery 异步任务适合哪些运维平台场景？

## 面试官考察点

- 是否理解 Celery 由 broker、worker、task、result backend 组成。
- 是否能说明异步任务、定时任务和耗时操作场景。
- 是否知道重试、幂等、可观测性和任务堆积风险。

## 回答思路

1. 先说明为什么 Web 请求不能直接执行长任务。
2. 再讲 Celery 的核心组件和调用方式。
3. 最后补充任务状态、重试、幂等和监控。

## 标准答案

Celery 用于把耗时、异步或定时任务从 Web 请求中拆出去。它通过 broker 投递任务，worker 消费执行，result backend 可保存结果。运维平台中常见场景包括批量发布、主机巡检、资产同步、报表生成、告警聚合、定时清理和调用外部系统。

生产使用 Celery 必须设计任务幂等和可观测性。任务可能重复执行、超时、worker 崩溃或 broker 堆积，因此任务参数要有唯一键，状态要落库，重试要区分临时错误和永久错误，worker 队列长度、执行耗时、失败率和死信要监控。

## 简短回答

Celery 适合把耗时、异步和定时任务从 Web 请求中拆出来。生产要关注幂等、重试、任务状态、队列堆积和监控。

## 实战场景

用户在发布平台点击发布后，Web 只创建任务并返回任务 ID，Celery worker 后台执行发布并持续更新状态。

## 常见追问

### 追问 1：Celery broker 常用什么？

常见是 Redis 或 RabbitMQ，选择要看可靠性、运维能力和消息语义需求。

### 追问 2：任务为什么要幂等？

worker 崩溃、超时重试或重复投递都可能让同一任务执行多次。

### 追问 3：怎么排查任务不执行？

看 broker 连接、队列长度、worker 日志、任务路由、序列化和锁。

## 易错点

- Web 请求里直接执行长任务。
- Celery 任务无唯一键，重试导致重复变更。
- 只监控 Web，不监控 worker 和队列。

## 相关命令 / 配置 / 示例

```python
@shared_task(bind=True, autoretry_for=(TimeoutError,), retry_backoff=True, max_retries=3)
                    def sync_assets(self, batch_id):
                        return run_sync(batch_id)
```
