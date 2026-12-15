# Cognito、身份联合与应用访问控制 在生产运维中应该怎么设计、配置和排障？

# 题目：Cognito、身份联合与应用访问控制 在生产运维中应该怎么设计、配置和排障？

## 面试官考察点

- 能否分清 User Pool（应用用户认证）与 Identity Pool（换取临时 AWS 凭证）两条职责，并说明何时各用一个、何时组合。
- 能否把 JWT 校验（issuer/audience/exp/kid）和后端鉴权链路讲清，而不是把 access token 当成万能凭证。
- 能否在客户端直接访问 S3/API Gateway 的场景下用 `${cognito-identity.amazonaws.com:sub}` 做对象级隔离并验证。

## 回答思路

1. 先把登录、token、AWS 资源授权三段链路拆开，指出 Cognito 解决前两段，IAM Role 才管第三段。
2. 再说明 Hosted UI / OIDC 回调、App Client、域名、MFA 触发器这些配置项各影响哪一段。
3. 最后给排障顺序：从回调和 token claims 入手，逐步走到 Identity Pool role mapping 和资源策略。

## 标准答案

Amazon Cognito 把"谁是这个应用用户"和"这个用户能动哪些 AWS 资源"分成两个组件。User Pool 是托管用户目录，负责注册、登录、密码策略、MFA、社交/企业 IdP 联合，认证成功后签发 ID token、access token 和 refresh token。Identity Pool（联合身份）不存用户，它把一个已认证身份（来自 User Pool、Google、SAML 等）或访客身份换成一组 STS 临时 AWS 凭证。

设计上要明确：纯做"用户登录、后端自己鉴权"只需 User Pool，后端校验 JWT 即可；只有当客户端要直接调 S3、DynamoDB、AppSync 这类 AWS API 时才需要 Identity Pool。后端校验 token 必须验 issuer 是不是你的 User Pool、audience 是不是你的 App Client、exp 没过期、签名用对应 kid 的公钥，access token 才能用于授权，ID token 只用来取用户属性。

生产落地时，App Client 是否带 secret 要和客户端类型匹配（SPA 用无 secret + PKCE），回调 URL、自定义域名、token 有效期、refresh 轮换要按环境隔离。给客户端的 Identity Pool 角色要用策略变量把权限锁到每个身份自己的前缀，例如只允许写 `s3://app-upload/${cognito-identity.amazonaws.com:sub}/`，避免越权访问别人的对象。

排障按链路收敛：登录失败先看 Hosted UI 回调和 App Client 配置；token 拿到却被后端拒，看 JWKS、issuer/audience；token 有效却访问 S3 403，看 Identity Pool 角色映射、角色策略里的 ARN 与变量、bucket policy 和 CloudTrail 里的 AssumeRoleWithWebIdentity 记录。

## 简短回答

Cognito User Pool 管认证和用户目录、发 JWT；Identity Pool 把身份换成临时 AWS 凭证。后端要校验 JWT 的 issuer/audience/exp/签名，客户端直连 AWS 资源时用 `${cognito-identity.amazonaws.com:sub}` 把权限锁到每个用户自己的前缀，403 时顺着 token、角色映射、资源策略查。

## 实战场景

移动 App 让用户登录后上传头像。用 User Pool 认证，Identity Pool 分配的角色策略只允许 `s3:PutObject` 到 `s3://app-upload/${cognito-identity.amazonaws.com:sub}/*`，长期密钥不进客户端；上传后由后端异步扫描和转码。

## 常见追问

### 追问 1：ID token 和 access token 在鉴权上的分工是什么？

ID token 携带用户身份属性、用于"你是谁"，access token 带 scope、用于"你能调哪些受保护资源"；后端授权应基于 access token 的 scope，不要拿 ID token 当 API 凭证。

### 追问 2：refresh token 泄露或需要强制下线某个用户怎么办？

可在 User Pool 对该用户执行全局登出使现有 refresh token 失效，缩短 access token 有效期降低风险窗口，并配合 App Client 的 token 轮换与吊销机制。

### 追问 3：Hosted UI 登录后浏览器报 redirect_mismatch 怎么定位？

回调 URL 必须与 App Client 里登记的 Callback URLs 完全一致（含协议、端口、路径、尾斜杠），多环境共用一个 App Client 最容易踩这个坑。

## 易错点

- 把 ID token 当 API 授权凭证，或后端只解码不校验 issuer/audience/签名。
- Identity Pool 角色策略写成 `s3:*` + 桶级 ARN，未用身份变量做对象级隔离，导致用户互相可读写。
- 多环境共用同一个 App Client 和回调 URL，登录态和回调互相串。

## 相关命令 / 配置 / 示例

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:PutObject"],
    "Resource": "arn:aws:s3:::app-upload/${cognito-identity.amazonaws.com:sub}/*"
  }]
}
```
