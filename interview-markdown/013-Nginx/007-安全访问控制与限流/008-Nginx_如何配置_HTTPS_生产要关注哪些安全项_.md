# Nginx 如何配置 HTTPS，生产要关注哪些安全项？

# 题目：Nginx 如何配置 HTTPS，生产要关注哪些安全项？

## 面试官考察点

- 是否能准确说明”HTTPS 证书与安全请求配置”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：证书文件应包含完整链，私钥权限要严格限制。
- 是否能说清风险边界和验证方式：证书续期要自动化，并在过期前告警。

## 回答思路

1. 先说明 HTTPS 配置的基本要素：listen 443 ssl 加载证书（ssl_certificate 用 fullchain.pem 确保完整链）和私钥（ssl_certificate_key 权限 600），独立 80 server 做 301 跳转到 HTTPS，设置 TLS 协议版本（TLSv1.2/TLSv1.3）和加密套件基线。
2. 再列出生产安全关键项：证书链不完整会导致部分客户端 TLS 握手失败，私钥权限过宽或纳入代码仓库是严重安全隐患，HSTS 开启前必须确认所有子域 HTTPS 就绪否则用户无法访问，禁用过旧 TLS 版本和弱加密套件。
3. 最后给出运维保障：证书续期要自动化（如 certbot/acme.sh）并在过期前多级告警，变更后用 openssl s_client 验证证书链和协议协商，后端应用通过 X-Forwarded-Proto 感知原始协议。

## 标准答案

Nginx 配置 HTTPS 包括监听 443、加载证书和私钥、设置 TLS 协议版本、加密套件、会话复用、HSTS 和 HTTP 到 HTTPS 跳转。生产重点是证书链正确、自动续期、私钥权限、协议基线和灰度验证。

生产环境回答时要把这个问题拆成几个可验证的点：

1. 证书文件应包含完整链，私钥权限要严格限制。
2. 禁用过旧 TLS 版本，按公司基线配置 TLSv1.2/TLSv1.3。
3. HTTP 跳 HTTPS 用独立 80 server `return 301 https://$host$request_uri;`。
4. 证书续期要自动化，并在过期前告警。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

Nginx 配置 HTTPS 包括监听 443、加载证书和私钥、设置 TLS 协议版本、加密套件、会话复用、HSTS 和 HTTP 到 HTTPS 跳转。生产重点是证书链正确、自动续期、私钥权限、协议基线和灰度验证。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

证书更新后部分 Android 客户端报错，排查发现 fullchain 配错只发了站点证书，没有中间证书。替换完整链后恢复。

## 常见追问

### 追问 1：证书链不完整会怎样？

部分客户端无法构建信任链，表现为 TLS 握手失败或证书不受信。

### 追问 2：HSTS 为什么要谨慎？

浏览器会强制后续使用 HTTPS，配置错或证书失效时用户难以绕过。

### 追问 3：HTTPS 后后端怎么知道原始协议？

Nginx 要传 `X-Forwarded-Proto https`，应用信任代理后使用。

## 易错点

- 只配置站点证书，不配置完整链。
- 私钥权限过宽或纳入代码仓库。
- 证书续期没有监控，临期才发现。

## 相关命令 / 配置 / 示例

```nginx
server {
    listen 443 ssl http2;
    server_name www.example.com;
    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    add_header Strict-Transport-Security "max-age=15552000" always;
}
```

```bash
openssl s_client -connect www.example.com:443 -servername www.example.com </dev/null
```
