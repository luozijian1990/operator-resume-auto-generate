# 如何讲清 KMS、ACM、CloudHSM 与密钥证书管理 的定位、适用场景和边界？

# 题目：如何讲清 KMS、ACM、CloudHSM 与密钥证书管理 的定位、适用场景和边界？

## 面试官考察点

- 能否讲清 S3 服务端加密三种模式 SSE-S3、SSE-KMS、SSE-C 的密钥归属和审计差异。
- 能否说明 SSE-C 必须用 HTTPS、且每个请求都要在头里带密钥的硬性要求。
- 能否解释 ALB/NLB 监听器支持多证书（SNI）这类 TLS 终结侧的事实。

## 回答思路

1. 先把"谁管密钥"作为主线，区分 SSE-S3、SSE-KMS、SSE-C。
2. 重点讲 SSE-C 的两个硬约束：HTTPS、每请求带密钥头。
3. 落到 TLS 终结，把 ACM 证书绑定到 ALB/NLB 多监听器/SNI 多证书讲清。

## 标准答案

S3 服务端加密按"谁管密钥"分三种。SSE-S3：密钥由 S3 用 AWS 托管密钥完全管理，最省事、无 KMS 调用、无细粒度审计。SSE-KMS：用 KMS 密钥（AWS 托管或客户管理 CMK）加密，每次读写产生可审计的 KMS API 调用，能做密钥轮换、跨账号授权和按密钥的访问控制，代价是受 KMS 请求配额影响、有 KMS 成本。SSE-C：密钥由客户自己保管、随每个请求提供，AWS 用它加解密但不存储。

SSE-C 有两条硬约束常被考：第一，必须使用 HTTPS——因为密钥要随请求传给 S3，明文 HTTP 会泄露密钥，所以非 HTTPS 请求被直接拒绝；第二，每一个上传/下载/拷贝请求都必须在头里带上加密密钥（和 MD5），S3 用完即弃、不会替你保存，密钥丢了对象就解不出来，密钥管理责任完全在客户。

TLS 终结侧由 ACM 管证书。ALB 和 NLB 的监听器都支持配置多个证书，借助 SNI 让一个监听器服务多个域名、各用各的证书；HTTPS/TLS 监听器从 ACM 选证书，CloudFront 用的 ACM 证书必须在 us-east-1。证书到期前 ACM 对其签发且 DNS 验证仍有效的证书自动续期。

落到生产：常规对象加密用 SSE-KMS（要审计和密钥管控）或 SSE-S3（要省事），仅在监管要求客户独管密钥时用 SSE-C 并务必强制 HTTPS；TLS 入口用 ACM 证书 + SNI 多域名，证书走 DNS 验证以便自动续期。

## 简短回答

S3 加密按密钥归属分三种：SSE-S3 由 S3 托管最省事、SSE-KMS 用 KMS 密钥可审计可管控、SSE-C 由客户每请求自带密钥且必须用 HTTPS、密钥丢了就解不出。TLS 侧用 ACM 证书绑到 ALB/NLB 监听器，靠 SNI 支持多证书多域名，CloudFront 证书须在 us-east-1。

## 实战场景

一个合规要求"密钥不得由云厂商保管"的数据集，用 SSE-C 上传：客户端每次 PutObject/GetObject 都在头里带自管密钥、全程 HTTPS，AWS 不留密钥。同时网站入口用一个 ALB HTTPS 监听器 + SNI 绑两张 ACM 证书服务两个品牌域名。

## 常见追问

### 追问 1：SSE-KMS 比 SSE-S3 多了什么能力，代价是什么？

多了用客户管理密钥、可审计每次 KMS 调用、做密钥轮换与跨账号授权、按密钥控访问；代价是受 KMS 请求配额限制、可能触发限流，并产生 KMS 调用费用。

### 追问 2：用 SSE-C 时为什么强制 HTTPS？

因为加密密钥要随每个请求传给 S3，若走明文 HTTP 密钥会在链路上泄露，所以 S3 对 SSE-C 请求强制 HTTPS，否则直接拒绝。

### 追问 3：一个 ALB 监听器能服务多个域名各自的证书吗？

能，借助 SNI，单个 HTTPS 监听器可绑定多张 ACM 证书，按客户端请求的域名选用对应证书，从而用一个监听器服务多个站点。

## 易错点

- 把 SSE-S3 当成可审计、可跨账号授权，混淆了它和 SSE-KMS 的能力边界。
- 用 SSE-C 却走 HTTP，或忘了每个请求都要带密钥头，导致请求被拒或对象无法解密。
- 给 CloudFront 在非 us-east-1 申请 ACM 证书，前端选不到证书。

## 相关命令 / 配置 / 示例

```bash
# SSE-KMS 上传
aws s3 cp report.csv s3://data-bucket/ \
  --sse aws:kms --sse-kms-key-id alias/prod-data
# 查看 ALB 监听器绑定的证书（SNI 多证书）
aws elbv2 describe-listener-certificates --listener-arn <listener-arn>
```
