# Nginx 支持哪些协议，HTTP/2 如何与代理协同？

# 题目：Nginx 支持哪些协议，HTTP/2 如何与代理协同？

## 面试官考察点

- 是否能准确说明"协议支持、HTTP/2 与代理协同"的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：HTTP/2 一般配在 `listen 443 ssl http2;`，浏览器通过 ALPN 协商。
- 是否能说清风险边界和验证方式：gRPC 场景要用 `grpc_pass`，不能简单当普通 HTTP/1.1 代理。

## 回答思路

1. 先说明 Nginx 支持的协议全景：HTTP/1.x、HTTP/2、stream TCP/UDP、mail，以及各协议的 listen 配置入口。
2. 再讲 HTTP/2 在客户端到 Nginx 段的作用：多路复用、头部压缩，以及为何到后端仍以 HTTP/1.1 为常态。
3. 最后落到 gRPC 场景的特殊处理：需要 grpc_pass 而非 proxy_pass，并注意 HTTP/2 不等于后端性能自动提升。

## 标准答案

Nginx 常见协议能力包括 HTTP/1.0/1.1、HTTPS、HTTP/2、stream TCP/UDP、mail 代理等。HTTP/2 通常在客户端到 Nginx 这一段启用，Nginx 到后端多数仍使用 HTTP/1.1 代理。配置时要关注 TLS、ALPN、Header、连接复用和后端协议支持。

生产环境回答时要把这个问题拆成几个可验证的点：

1. HTTP/2 一般配在 `listen 443 ssl http2;`，浏览器通过 ALPN 协商。
2. HTTP/2 多路复用改善前端连接效率，但不会自动提升后端慢接口性能。
3. Nginx 代理到普通 upstream 多数仍是 HTTP/1.1，WebSocket 也依赖 HTTP/1.1 Upgrade。
4. gRPC 场景要用 `grpc_pass`，不能简单当普通 HTTP/1.1 代理。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

Nginx 常见协议能力包括 HTTP/1.0/1.1、HTTPS、HTTP/2、stream TCP/UDP、mail 代理等。HTTP/2 通常在客户端到 Nginx 这一段启用，Nginx 到后端多数仍使用 HTTP/1.1 代理。配置时要关注 TLS、ALPN、Header、连接复用和后端协议支持。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

开启 HTTP/2 后首页静态资源加载连接数下降，但 API P99 没改善，说明瓶颈在后端处理时间而不是浏览器到 Nginx 的连接复用。

## 常见追问

### 追问 1：HTTP/2 必须 HTTPS 吗？

浏览器场景基本要求 TLS + ALPN；明文 h2c 支持有限，生产入口通常用 HTTPS。

### 追问 2：HTTP/2 到 Nginx 后端也是 HTTP/2 吗？

普通 proxy_pass 通常不是，后端协议要单独确认，gRPC 用 grpc 模块。

### 追问 3：开启 HTTP/2 后还需要 gzip 吗？

需要。HTTP/2 优化连接和多路复用，内容压缩仍由 gzip/brotli 等处理。

## 易错点

- 认为开启 HTTP/2 能解决所有接口慢。
- 把 gRPC 当普通 proxy_pass 处理。
- 忽略 TLS/ALPN 和证书链验证。

## 相关命令 / 配置 / 示例

```nginx
server {
    listen 443 ssl http2;
    server_name www.example.com;
    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    location / { proxy_http_version 1.1; proxy_pass http://app_pool; }
}
```
