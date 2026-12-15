# CORS 跨域报错如何定位原因并治理？

# 题目：CORS 跨域报错如何定位原因并治理？

## 面试官考察点

- 是否理解浏览器同源策略、CORS 和预检请求。
- 是否能区分 Nginx、网关和后端应用分别配置 CORS 的边界。
- 是否知道带凭证跨域、通配符、OPTIONS、缓存和安全风险。

## 回答思路

1. 先说明 CORS 是浏览器安全策略，不是服务端之间不能访问。
2. 再说明简单请求、预检请求和关键响应头。
3. 最后给出 Nginx 或后端统一治理方式，以及安全边界。

## 标准答案

CORS 报错本质是浏览器同源策略拦截了前端读取响应。浏览器向不同协议、域名或端口的接口发请求时，会根据请求方法和头判断是否需要预检 OPTIONS；服务端必须返回允许的 Origin、Method、Header，必要时允许 Credentials。服务端返回 200 但缺少 CORS 头，浏览器仍会拦截前端代码读取响应。

关键头包括 `Access-Control-Allow-Origin`、`Access-Control-Allow-Methods`、`Access-Control-Allow-Headers`、`Access-Control-Allow-Credentials`、`Access-Control-Max-Age`。如果请求带 Cookie 或 Authorization，`Allow-Origin` 不能使用 `*`，必须返回明确 Origin，并设置 `Allow-Credentials: true`。OPTIONS 预检要被网关或后端正确处理，不能被鉴权中间件直接 401/403。

生产治理最好在 API 网关、Nginx 或后端统一配置，不要每个接口随意加。允许来源要白名单化，区分测试域名、正式域名和管理后台域名；同时配合 CSRF、防盗链和鉴权策略。排障时看浏览器 Console、Network 里的 OPTIONS 和实际请求响应头，再看 Nginx access log 是否有 OPTIONS、状态码和 upstream。

## 简短回答

CORS 是浏览器同源策略导致的跨域读取限制。服务端或网关需要正确返回 Allow-Origin、Allow-Methods、Allow-Headers，带 Cookie 时不能用通配符，并确保 OPTIONS 预检不会被鉴权或 Nginx 拦掉。

## 实战场景

前端发布到 `https://www.example.com` 后调用 `https://api.example.com` 报跨域。Network 显示 OPTIONS 返回 401，原因是网关鉴权要求所有请求带 token，但预检不带业务凭证。调整网关对 OPTIONS 放行并返回 CORS 头后恢复。

## 常见追问

### 追问 1：为什么 curl 正常，浏览器报跨域？

curl 不执行浏览器同源策略。CORS 是浏览器限制前端脚本读取跨域响应，不代表服务端接口不可达。

### 追问 2：带 Cookie 的跨域要注意什么？

前端要设置 credentials，服务端 Allow-Origin 必须是明确域名，Allow-Credentials 为 true，Cookie 还要满足 SameSite=None 和 Secure。

### 追问 3：CORS 能不能直接全部放开？

不建议。全部放开会扩大数据暴露风险，尤其是带凭证接口，应按业务域名白名单控制，并配合鉴权和 CSRF 防护。

## 易错点

- 只给实际接口加 CORS 头，忘记 OPTIONS 预检。
- 带凭证跨域时使用 `Access-Control-Allow-Origin: *`。
- 在 Nginx 和后端重复配置，导致响应头冲突或缺少 always。

## 相关命令 / 配置 / 示例

```nginx
location /api/ {
    if ($request_method = OPTIONS) {
        add_header Access-Control-Allow-Origin "https://www.example.com" always;
        add_header Access-Control-Allow-Methods "GET,POST,PUT,DELETE,OPTIONS" always;
        add_header Access-Control-Allow-Headers "Authorization,Content-Type" always;
        add_header Access-Control-Max-Age 86400 always;
        return 204;
    }
    add_header Access-Control-Allow-Origin "https://www.example.com" always;
    add_header Access-Control-Allow-Credentials "true" always;
    proxy_pass http://api_pool;
}
```
