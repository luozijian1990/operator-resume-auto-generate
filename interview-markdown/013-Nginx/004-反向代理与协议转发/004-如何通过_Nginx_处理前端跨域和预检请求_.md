# 如何通过 Nginx 处理前端跨域和预检请求？

# 题目：如何通过 Nginx 处理前端跨域和预检请求？

## 面试官考察点

- 是否能准确说明"通过 Nginx 解决前端跨域"的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：同域代理把 `/api/` 转到后端，浏览器视角没有跨域。
- 是否能说清风险边界和验证方式：OPTIONS 预检应快速返回 204，并与后端鉴权策略一致。

## 回答思路

1. 先从浏览器同源策略出发，说明跨域报错的触发条件，再对比两种解法：同域代理（推荐）和 CORS 响应头。
2. 再讲 OPTIONS 预检请求的处理方式——快速返回 204，避免预检穿透到后端引发鉴权问题。
3. 最后落到安全边界：Origin 白名单不能写 *（尤其带 Cookie 时），add_header 要加 always，CORS 不能替代业务鉴权。

## 标准答案

跨域是浏览器同源策略问题，Nginx 常见解决方式有两种：一是让前端和 API 走同一域名路径，由 Nginx 反向代理到后端；二是在响应中添加 CORS Header，并正确处理 OPTIONS 预检。生产里更推荐同域代理，CORS 要精确限制 Origin。

生产环境回答时要把这个问题拆成几个可验证的点：

1. 同域代理把 `/api/` 转到后端，浏览器视角没有跨域。
2. CORS Header 包括 `Access-Control-Allow-Origin`、Methods、Headers、Credentials。
3. 带 Cookie 时不能使用 `*` 作为 Allow-Origin。
4. OPTIONS 预检应快速返回 204，并与后端鉴权策略一致。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

跨域是浏览器同源策略问题，Nginx 常见解决方式有两种：一是让前端和 API 走同一域名路径，由 Nginx 反向代理到后端；二是在响应中添加 CORS Header，并正确处理 OPTIONS 预检。生产里更推荐同域代理，CORS 要精确限制 Origin。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

前端从 `www.example.com` 调 `api.example.com` 报 CORS，入口层改为 `www.example.com/api/` 代理到 API，减少浏览器跨域和 Cookie SameSite 问题。

## 常见追问

### 追问 1：为什么带 Cookie 不能 Allow-Origin `*`？

浏览器要求携带凭据时必须返回明确 Origin，并配合 Allow-Credentials。

### 追问 2：Nginx 解决跨域会不会绕过后端鉴权？

不应该。Nginx 只处理浏览器策略，业务鉴权仍应在后端或网关明确执行。

### 追问 3：add_header 为什么要加 always？

否则某些非 2xx/3xx 响应不会带 CORS 头，前端只能看到跨域错误而不是真实状态码。

## 易错点

- 所有 Origin 都放开，扩大安全面。
- 只处理 GET/POST，忘记 OPTIONS 预检。
- 把 CORS 当认证机制，误以为能防非浏览器客户端。

## 相关命令 / 配置 / 示例

```nginx
location /api/ {
    if ($request_method = OPTIONS) { return 204; }
    add_header Access-Control-Allow-Origin https://www.example.com always;
    add_header Access-Control-Allow-Methods 'GET,POST,PUT,DELETE,OPTIONS' always;
    add_header Access-Control-Allow-Headers 'Authorization,Content-Type' always;
    proxy_pass http://api_pool/;
}
```
