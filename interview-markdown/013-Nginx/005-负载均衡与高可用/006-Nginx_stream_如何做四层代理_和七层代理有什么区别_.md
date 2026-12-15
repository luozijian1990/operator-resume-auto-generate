# Nginx stream 如何做四层代理，和七层代理有什么区别？

# 题目：Nginx stream 如何做四层代理，和七层代理有什么区别？

## 面试官考察点

- 是否能准确说明"四层 stream 代理与七层/四层边界"的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：stream 配置在顶层 `stream {}`，不是 `http {}` 内部。
- 是否能说清风险边界和验证方式：数据库类协议通过 Nginx 转发时要谨慎评估长连接和故障切换语义。

## 回答思路

1. 先说明 stream 模块的配置层级（顶层 stream{} 而非 http{} 内部）以及其处理 TCP/UDP 流量的工作原理。
2. 再对比四层与七层的能力边界：stream 不能识别 HTTP 路径/Header/状态码，但可以通过 TLS SNI preread 做域名级四层分流。
3. 最后落到适用场景与风险：TCP 代理的 proxy_timeout 配置、连接数管理、源 IP 透传（proxy_protocol），以及数据库类协议转发的稳定性考量。

## 标准答案

`stream` 模块处理 TCP/UDP 四层流量，可以代理 MySQL、Redis、TCP 服务或 TLS 透传。它不理解 HTTP URI、Header、Cookie 和状态码，因此不能使用 location、rewrite、proxy_set_header 这类 HTTP 指令。七层代理看 HTTP 内容，四层代理看连接和字节流。

生产环境回答时要把这个问题拆成几个可验证的点：

1. stream 配置在顶层 `stream {}`，不是 `http {}` 内部。
2. 四层可按端口、SNI preread 等少量信息分流，但不能按 URL 路径分流。
3. TCP 代理要关注连接超时、后端连接数、半开连接和真实源 IP 透传。
4. 数据库类协议通过 Nginx 转发时要谨慎评估长连接和故障切换语义。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

`stream` 模块处理 TCP/UDP 四层流量，可以代理 MySQL、Redis、TCP 服务或 TLS 透传。它不理解 HTTP URI、Header、Cookie 和状态码，因此不能使用 location、rewrite、proxy_set_header 这类 HTTP 指令。七层代理看 HTTP 内容，四层代理看连接和字节流。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

需要把公网 3306 转发到内网 MySQL 只做临时访问，使用 stream TCP 代理，并通过安全组和 allow/deny 严格限制来源。

## 常见追问

### 追问 1：stream 里能写 location 吗？

不能。location 是 HTTP 七层概念，stream 只处理 TCP/UDP。

### 追问 2：四层代理能看到 HTTP 状态码吗？

不能，除非上层另行解析；stream 日志主要记录连接级信息。

### 追问 3：TLS 透传和 TLS 终止区别？

透传不解密，证书在后端；终止由 Nginx 解密，能做 HTTP 七层策略。

## 易错点

- 把 HTTP 指令写进 stream 上下文。
- 以为四层代理可以按 URL 分流。
- 暴露数据库端口时只配代理，不做来源控制和审计。

## 相关命令 / 配置 / 示例

```nginx
stream {
    upstream mysql_pool {
        server 10.0.2.11:3306;
    }
    server {
        listen 3306;
        proxy_connect_timeout 3s;
        proxy_timeout 1h;
        proxy_pass mysql_pool;
    }
}
```
