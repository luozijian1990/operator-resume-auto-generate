# 如何设计 SQS、SNS、SWF、队列语义与事件解耦 的权限、安全和访问边界？

# 题目：如何设计 SQS、SNS、SWF、队列语义与事件解耦 的权限、安全和访问边界？

## 面试官考察点

- 能不能区分基于身份的 IAM 策略和基于资源的队列/主题策略，知道扇出和跨账号时该用哪个。
- 能不能讲清 SNS→SQS 扇出里"谁授权谁"——队列必须用 queue policy 允许 SNS Topic 投递。
- 能不能把加密、最小权限、跨账号访问、防数据外泄这些安全要点落到具体配置。

## 回答思路

1. 先区分两类策略：identity-based（贴在用户/角色上）和 resource-based（贴在队列/主题上），各管什么。
2. 用扇出场景讲清资源策略的必要性：SNS 给 SQS 投递必须有 queue policy 放行。
3. 展开跨账号访问、最小权限和 Condition 限制的具体做法。
4. 收到加密与密钥权限，说明 KMS 在跨服务投递里的坑。

## 标准答案

队列和主题的访问控制有两条线，必须分清。一条是基于身份的 IAM 策略，贴在用户、角色上，规定"这个身份能对哪些队列做 SendMessage/ReceiveMessage/DeleteMessage"——消费者 Lambda 的执行角色就该用它，且只授该队列的最小动作，绝不给 `sqs:*` 或 AdministratorAccess。另一条是基于资源的策略（queue policy / topic policy），贴在队列或主题本身，规定"哪些外部主体能访问我"。扇出、跨账号、让 AWS 服务投递这类场景，必须用资源策略。

扇出里最经典的授权点：SNS Topic 要往 SQS 队列投消息，靠的不是 Topic 的权限，而是队列的 queue policy 必须显式允许该 Topic（Principal 为 SNS 服务、用 `aws:SourceArn` 条件限定具体 Topic ARN）投递。很多人配了订阅却收不到消息，根因就是漏了这条 queue policy。EventBridge 把事件发到 SQS/SNS 同理，目标资源要有资源策略放行 events.amazonaws.com。

跨账号访问全靠资源策略加 Condition 收口。比如 A 账号的生产者要往 B 账号的队列发消息，B 队列的 policy 里把 Principal 设成 A 账号（或 A 的具体角色 ARN），并用 `aws:SourceAccount`/`aws:SourceArn` 限定来源，避免"混淆代理人"（confused deputy）问题。最小权限原则要贯穿始终：发布者只给 Publish/SendMessage，订阅者只给 Receive/Delete，管理操作单独隔离。

加密这条线和权限纠缠在一起，是高频坑。队列/主题开 SSE-KMS 后，不仅访问者要有队列权限，还要在 KMS 密钥策略里授权相关主体 `kms:Decrypt`/`kms:GenerateDataKey`。最典型的坑是 SNS→SQS 扇出时队列用了 KMS 加密，但密钥策略没允许 SNS 服务（`Service: sns.amazonaws.com`）调用 KMS，结果 SNS 推送时加不了密、消息进不去，且报错隐蔽。所以用 KMS 加密的跨服务投递，一定要同步改密钥策略。SWF 这类编排服务的安全同样遵循 IAM 最小权限——给工作流执行角色只授它真正要调用的下游服务权限。

## 简短回答

权限分两条线：IAM 身份策略管"这个角色能动哪些队列"（消费者最小权限，绝不给 sqs:*），资源策略（queue/topic policy）管"谁能访问我"，扇出和跨账号必须用它。SNS→SQS 投递要靠队列的 queue policy 放行 SNS Topic（用 SourceArn 限定）。跨账号用资源策略 + SourceAccount 防混淆代理人。开 KMS 加密时别忘了在密钥策略里给 SNS/EventBridge 等服务授权解密。

## 实战场景

一个跨账号告警系统：生产账号的多个服务把事件发到中心账号的 SNS Topic，再扇出到中心账号几个 SQS 队列由不同团队消费。落地时配了三层：中心 Topic 的 topic policy 用 SourceAccount 限定只接受指定生产账号发布；每个 SQS 队列的 queue policy 放行该 Topic 投递并用 SourceArn 锁死；队列开 SSE-KMS 后在密钥策略里补上 `sns.amazonaws.com` 的解密授权。上线时一个队列收不到消息，正是漏了 KMS 密钥策略对 SNS 的授权，补上即恢复。

## 常见追问

### 追问 1：配了 SNS 订阅 SQS，订阅状态正常但队列收不到消息，先查什么？

先查目标队列的 queue policy 是否允许该 SNS Topic 投递（Principal 是 SNS、SourceArn 是该 Topic）。这是最常见原因。如果队列开了 KMS 加密，再查密钥策略是否授权了 `sns.amazonaws.com` 解密，否则 SNS 加密失败投不进去。

### 追问 2：跨账号让别的账号往我的队列发消息，怎么配最安全？

在队列的 resource policy 里把 Principal 限定为对方账号或具体角色 ARN，再加 `aws:SourceAccount`/`aws:SourceArn` 条件锁定来源，只授 `sqs:SendMessage` 一个动作。这样既允许跨账号写入，又避免混淆代理人和越权读取。

### 追问 3：消费者 Lambda 的执行角色该给哪些队列权限？

只给它消费的那个队列、只给 `sqs:ReceiveMessage`/`sqs:DeleteMessage`/`sqs:GetQueueAttributes` 这几个必需动作，资源 ARN 精确到该队列。如果队列加密还要给对应 KMS 密钥的 `kms:Decrypt`。绝不用 `sqs:*` 或通配资源。

## 易错点

- 给消费者角色配 `sqs:*` 或 AdministratorAccess，违反最小权限、放大泄露面。
- 配了 SNS 订阅却忘了给目标队列加 queue policy 放行 Topic，消息静默收不到。
- 队列开 KMS 加密但密钥策略没授权 SNS/EventBridge 解密，跨服务投递失败且报错隐蔽。

## 相关命令 / 配置 / 示例

```bash
aws sqs set-queue-attributes --queue-url <url> --attributes '{
  "Policy": "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Principal\":{\"Service\":\"sns.amazonaws.com\"},\"Action\":\"sqs:SendMessage\",\"Resource\":\"<queue-arn>\",\"Condition\":{\"ArnEquals\":{\"aws:SourceArn\":\"<topic-arn>\"}}}]}"
}'
aws sns set-topic-attributes --topic-arn <topic-arn> --attribute-name Policy \
  --attribute-value file://topic-policy-with-sourceaccount.json
aws kms put-key-policy --key-id <key-id> --policy-name default --policy file://key-policy-allow-sns.json
```
