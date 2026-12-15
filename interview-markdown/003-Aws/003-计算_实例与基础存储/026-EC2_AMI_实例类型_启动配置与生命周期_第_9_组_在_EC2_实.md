# EC2、AMI、实例类型、启动配置与生命周期（第 9 组）在 EC2 实例生命周期场景下怎么串成生产级答案？

# 题目：EC2、AMI、实例类型、启动配置与生命周期（第 9 组）在 EC2 实例生命周期场景下怎么串成生产级答案？

## 面试官考察点

- 能否说清用什么手段查「EC2 实例为何被终止」（CloudTrail）。
- 是否理解 SQS 的消费者不只能是 EC2（破除误区）。
- 能否设计一个 SQS + EC2 + S3 的解耦架构/工作流。

## 回答思路

1. 讲用 CloudTrail 审计事件定位终止原因和发起者。
2. 纠正「消费者只能是 EC2」的误区，列出其他消费方。
3. 给出 SQS 解耦生产者与消费者、S3 存载荷的典型工作流。

## 标准答案

要查清某些 EC2 实例为什么被终止，主要看 CloudTrail——它记录所有 API 调用，TerminateInstances 事件里能看到是谁（IAM 主体）、何时、从哪发起的终止，是人工、是 ASG 缩容、还是自动化脚本一目了然。配合 EC2 控制台/CLI 看实例的 StateReason/StateTransitionReason（如 "Client.UserInitiatedShutdown" 或 "Server.SpotInstanceTermination"），以及 ASG 活动历史，就能区分是被人删、被 ASG 缩容、还是 Spot 被回收。

「SQS 的消费者只能是 EC2」是错的。SQS 是消息队列，任何能调用其 API 拉取消息的计算都能当消费者：EC2、Lambda（可由 SQS 事件源直接触发）、ECS/EKS 容器、Fargate、甚至本地服务。把消费者限定为 EC2 是过时认知。

一个典型的 SQS + EC2 + S3 解耦工作流：用户上传文件，前端把原始文件存进 S3，再往 SQS 发一条「待处理任务」消息（含 S3 对象键），消息进队列把生产和消费解耦；一组 EC2（或 ASG 按队列深度扩缩）从 SQS 拉消息，按键从 S3 取文件做处理（转码、缩略图、解析），结果写回 S3，处理成功后删除该 SQS 消息（失败则可见性超时后重投、多次失败进死信队列）。这套架构的价值在于削峰填谷、失败可重试、消费者可弹性伸缩。

## 简短回答

查 EC2 为何被终止看 CloudTrail 的 TerminateInstances 事件（谁发起的）和实例的 StateReason，配合 ASG 活动历史区分人删/缩容/Spot 回收。SQS 消费者不止 EC2，Lambda、ECS、Fargate 都行。典型解耦流：文件存 S3、任务发 SQS、EC2/ASG 按队列深度拉取处理、结果回写 S3、成功删消息、失败进死信队列。

## 实战场景

凌晨几台生产实例无故消失。查 CloudTrail 发现 TerminateInstances 由某个 ASG 触发、时间正好是缩容告警生效时，再看 ASG 活动历史确认是 CPU 跌破阈值触发缩容策略——并非误删，而是缩容指标设得太敏感，随后调整告警阈值。

## 常见追问

### 追问 1：怎么查某些 EC2 实例为什么被终止？

看 CloudTrail 的 TerminateInstances 事件确认发起者和时间，结合实例的 StateReason/StateTransitionReason 和 ASG 活动历史，区分人工删除、ASG 缩容还是 Spot 回收。

### 追问 2：SQS 的消费者只能是 EC2 吗？

不是，任何能调用 SQS API 的计算都能消费，包括 Lambda（可被 SQS 直接触发）、ECS/EKS 容器、Fargate 乃至本地服务。

### 追问 3：举一个 SQS + EC2 + S3 的工作流例子。

文件存 S3、任务消息发 SQS，EC2（或按队列深度扩缩的 ASG）拉消息后从 S3 取文件处理、结果写回 S3，成功删消息、多次失败进死信队列。

## 易错点

- 实例消失就怀疑被黑，没先查 CloudTrail 区分人为、ASG 缩容和 Spot 回收。
- 以为 SQS 必须配 EC2 消费者，错过 Lambda 触发这种更省运维的方案。
- 消费者处理成功后忘删 SQS 消息，可见性超时后被重复消费。

## 相关命令 / 配置 / 示例

```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=TerminateInstances --max-results 10
aws ec2 describe-instances --instance-id i-0abc --query 'Reservations[].Instances[].StateReason'
aws sqs receive-message --queue-url https://sqs.us-east-1.amazonaws.com/111/jobs --max-number-of-messages 5
```
