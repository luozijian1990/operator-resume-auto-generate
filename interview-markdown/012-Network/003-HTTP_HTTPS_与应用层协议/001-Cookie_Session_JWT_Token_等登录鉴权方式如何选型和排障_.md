# Cookie、Session、JWT Token 等登录鉴权方式如何选型和排障？

# 题目：Cookie、Session、JWT Token 等登录鉴权方式如何选型和排障？

## 面试官考察点

- 是否能区分客户端存储、服务端会话和自包含令牌。
- 是否知道 Cookie 安全属性、Session 共享和 Token 失效治理。
- 是否能结合 HTTPS、反向代理和跨域问题排查登录异常。

## 回答思路

1. 先区分 Cookie、Session、Token 的职责。
2. 再比较有状态和无状态鉴权。
3. 最后说明安全和排障点。

## 标准答案

Cookie 是浏览器保存并随请求发送的小段数据，可以只存 session id，也可以存少量偏好。Session 是服务端维护的会话状态，客户端通常只持有 session id。Token，尤其 JWT，常把用户身份、过期时间和签名放在令牌里，服务端可本地验证。

Session 便于服务端主动失效和集中管控，但需要共享存储或会话粘滞；JWT 适合多服务无状态校验，但吊销、续期、密钥轮换和权限变更更复杂。生产上还要考虑 CSRF、XSS、SameSite、Secure、HttpOnly、过期时间和刷新令牌。

排障登录问题要看 Set-Cookie 是否下发、浏览器是否带 Cookie、域名和路径是否匹配、HTTPS 下是否缺 Secure、代理是否改写 Host 或丢 Header、服务端会话存储是否可用。

## 简短回答

Cookie 是客户端携带机制，Session 是服务端状态，Token/JWT 是签名令牌。选型要平衡状态管理、失效、跨服务、安全属性和代理链路。

## 实战场景

用户登录后刷新又变未登录，curl -v 看到 Set-Cookie 域名不匹配或反向代理丢了 Cookie，是典型入口配置问题。

## 常见追问

### 追问 1：JWT 最大风险是什么？

签发后在过期前难主动吊销，需要短期 token、刷新令牌、黑名单或版本号机制。
### 追问 2：Cookie 的 HttpOnly 有什么用？

降低被前端脚本读取的风险，缓解部分 XSS 窃取 Cookie。
### 追问 3：Session 集群怎么共享？

可用 Redis 等集中存储，或 LB 做会话保持，但要评估高可用和容量。

## 易错点

- 把 Cookie、Session、Token 当成同一种东西。
- JWT 过期时间过长且没有吊销方案。
- HTTPS 站点 Cookie 未设置 Secure/SameSite。

## 相关命令 / 配置 / 示例

```bash
curl -vk -c cookie.txt -b cookie.txt https://app.example.com/login
curl -vk -I https://app.example.com/
printf '重点查看 Set-Cookie、Cookie、Authorization、Host、X-Forwarded-Proto\n'
```
