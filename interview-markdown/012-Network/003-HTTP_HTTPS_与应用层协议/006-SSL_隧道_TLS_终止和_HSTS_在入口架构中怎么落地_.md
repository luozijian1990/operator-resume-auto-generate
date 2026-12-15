# SSL 隧道、TLS 终止和 HSTS 在入口架构中怎么落地？

# 题目：SSL 隧道、TLS 终止和 HSTS 在入口架构中怎么落地？

## 面试官考察点

- 是否能说明 CONNECT/SSL 隧道和反向代理 TLS 终止的差异。
- 是否知道 HSTS 强制浏览器使用 HTTPS 的作用和风险。
- 是否能处理混合内容、回源协议和证书迁移问题。

## 回答思路

1. 先区分端到端隧道和入口终止。
2. 再解释 HSTS 响应头。
3. 最后给出上线和回滚注意事项。

## 标准答案

SSL 隧道常指代理不解密 TLS，只建立一条 TCP 隧道让客户端和目标服务端端到端握手，例如 HTTP CONNECT。反向代理 TLS 终止则是在 LB/Nginx/CDN 上解密，再用 HTTP 或 HTTPS 回源到后端。

HSTS 通过 Strict-Transport-Security 响应头告诉浏览器后续必须用 HTTPS 访问该域名，可减少降级攻击和用户误输 http 的风险。includeSubDomains 和 preload 很强，一旦配置错误，会影响所有子域名并且回滚困难。

生产落地要先确保证书、HTTPS、跳转、子域名和回源都稳定，再逐步加 HSTS max-age。TLS 终止后要传递 X-Forwarded-Proto，否则应用可能生成 http 链接或错误判断安全上下文。

## 简短回答

SSL 隧道是不解密转发，TLS 终止是在入口解密。HSTS 强制浏览器后续使用 HTTPS，配置前必须确认所有子域和回源链路都支持 HTTPS。

## 实战场景

开启 includeSubDomains 后测试子域只有 HTTP，浏览器会强制 HTTPS 导致不可访问，这是 HSTS 上线前没盘点子域的典型事故。

## 常见追问

### 追问 1：TLS 终止后后端还安全吗？

入口到后端若是内网也要评估合规和威胁模型，必要时回源也使用 HTTPS。
### 追问 2：HSTS 能防首次访问被劫持吗？

普通 HSTS 不能保护首次访问，preload 可改善但上线要求更严格。
### 追问 3：CONNECT 代理能看到 HTTP 内容吗？

如果不做中间人解密，只能看到目标地址和连接元信息，看不到 TLS 内的 HTTP 内容。

## 易错点

- 随意开启 HSTS preload。
- TLS 终止后应用不知道原始协议。
- 把 SSL 隧道和反向代理解密混为一谈。

## 相关命令 / 配置 / 示例

```bash
curl -vkI https://example.com/ | grep -i strict-transport-security
curl -vk --proxy http://proxy:8080 https://example.com/
openssl s_client -connect origin.example.com:443 -servername origin.example.com
```
