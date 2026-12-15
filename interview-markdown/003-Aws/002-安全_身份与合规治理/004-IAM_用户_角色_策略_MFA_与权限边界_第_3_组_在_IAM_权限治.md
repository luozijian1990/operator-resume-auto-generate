# IAM 用户、角色、策略、MFA 与权限边界（第 3 组）在 IAM 权限治理场景下怎么串成生产级答案？

# 题目：IAM 用户、角色、策略、MFA 与权限边界（第 3 组）在 IAM 权限治理场景下怎么串成生产级答案？

## 面试官考察点

- 能否讲清"角色 = 可被扮演的临时身份"，以及它由谁、何时、通过 STS 扮演。
- 能否拆解一条策略语句的组成：Effect、Action、Resource、Principal、Condition，以及哪些字段在身份策略里不出现。
- 能否当场读懂一段 JSON 策略并说出它实际允许/拒绝了什么。

## 回答思路

1. 先定义角色与信任策略（谁能 assume）、权限策略（assume 后能做什么）两张策略的分工。
2. 再逐字段拆解策略语句结构，强调 Principal 只在资源/信任策略出现。
3. 落到"读策略"能力：拿一段 JSON 演示如何判断其真实效果。

## 标准答案

角色是一种没有长期凭证、可被临时扮演的 IAM 身份。谁能扮演它由信任策略（trust policy / `AssumeRolePolicyDocument`）决定，扮演后能做什么由附加的权限策略决定。扮演动作通过 STS（`AssumeRole`、`AssumeRoleWithWebIdentity`、`AssumeRoleWithSAML`）完成，返回有有效期的临时凭证。EC2、Lambda 等服务、跨账号用户、联合身份都可以是被信任的扮演者。

策略由一条或多条 Statement 组成，每条语句的字段：`Effect`（Allow/Deny）、`Action`（操作，如 `s3:GetObject`）、`Resource`（作用的资源 ARN）、`Condition`（生效条件，如来源 IP、是否 MFA、tag），资源策略和信任策略还有 `Principal`（指明被授权/被信任的主体）。身份策略不写 Principal，因为主体就是被附加策略的那个身份；可选还有 `Sid` 和 `NotAction`/`NotResource`。

读策略时按"Effect 对哪些 Action、哪些 Resource、在什么 Condition 下生效"逐字段过。比如一段 `Allow s3:GetObject on arn:aws:s3:::reports/* when aws:SourceIp in 10.0.0.0/8`，含义是只允许从内网读 reports 桶里的对象、不允许写、不允许其他桶；若另有一条针对同资源的显式 Deny，则无论这条怎么写都被拒。

落到生产：服务间访问用角色 + 收紧的信任策略，权限策略锁到具体 ARN 和条件；评审策略时先看有没有 `*` 和宽 Resource，再看 Condition 是否真的收敛了来源、tag 或 MFA。

## 简短回答

角色是可被临时扮演的身份，信任策略管"谁能 assume"、权限策略管"assume 后能干什么"，扮演走 STS 返回短期凭证。策略语句字段是 Effect、Action、Resource、Condition，资源/信任策略还有 Principal。读策略就是逐字段判断它在什么条件下允许或拒绝了哪些操作。

## 实战场景

要让 CI 流水线（在另一个账号）部署到生产桶：在生产账号建角色，信任策略只信任 CI 账号的特定角色并要求 `sts:ExternalId`，权限策略仅允许 `s3:PutObject` 到 `deploy/*`，CI 通过 `AssumeRole` 拿临时凭证发布。

## 常见追问

### 追问 1：信任策略和权限策略分别决定什么？

信任策略（含 Principal）决定哪些主体能扮演这个角色，权限策略决定扮演成功后这组临时凭证能执行哪些操作，二者缺一不可。

### 追问 2：为什么身份策略里没有 Principal 字段？

身份策略附加在某个用户/组/角色上，主体已隐含为该身份本身，所以不写 Principal；只有资源策略和信任策略才需要显式指明主体。

### 追问 3：一段策略里 NotAction 和 Deny 同时出现怎么理解？

`NotAction` 表示"除这些之外的动作"，配合 Allow 是放宽、配合 Deny 是收紧；而显式 Deny 永远压过任何 Allow，评估时先把 Deny 命中的排除掉。

## 易错点

- 只配权限策略忘了信任策略，导致角色无人能扮演或被错误主体扮演。
- 在身份策略里硬塞 Principal 字段，或在需要 Principal 的资源策略里漏掉它。
- 读策略时只看 Action 不看 Resource 和 Condition，误判实际授权范围。

## 相关命令 / 配置 / 示例

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::reports/*",
    "Condition": {"IpAddress": {"aws:SourceIp": "10.0.0.0/8"}}
  }]
}
```
