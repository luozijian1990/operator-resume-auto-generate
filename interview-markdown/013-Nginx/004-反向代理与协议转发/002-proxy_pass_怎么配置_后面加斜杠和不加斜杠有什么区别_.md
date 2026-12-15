# proxy_pass 怎么配置，后面加斜杠和不加斜杠有什么区别？

# 题目：proxy_pass 怎么配置，后面加斜杠和不加斜杠有什么区别？

## 面试官考察点

- 是否能准确说明"proxy_pass 与后端转发基础配置"的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：代理基础配置包括 `proxy_pass`、`proxy_set_header`、连接/读写超时、缓冲和错误重试。
- 是否能说清风险边界和验证方式：上游应用依赖 Host、scheme 或真实 IP 时必须显式传递相关 Header。

## 回答思路

1. 先明确 location 匹配前缀与 proxy_pass URI 的拼接规则：带斜杠替换前缀，不带斜杠追加完整 URI。
2. 再拆解两种写法的实际路径转换示例，用 /api/user 演示 404 的根因定位方法。
3. 最后给出上线前用 curl 和 access log 验证实际转发路径的检查步骤，确保前后端路径对应。

## 标准答案

`proxy_pass` 是 Nginx 反向代理的核心指令。最容易踩坑的是 URI 替换规则：在前缀 location 中，`proxy_pass http://upstream/;` 带 URI 部分会用该 URI 替换匹配前缀；`proxy_pass http://upstream;` 不带 URI 部分通常把原始 URI 转给上游。

生产环境回答时要把这个问题拆成几个可验证的点：

1. 代理基础配置包括 `proxy_pass`、`proxy_set_header`、连接/读写超时、缓冲和错误重试。
2. 带斜杠常用于去掉前缀，例如 `/api/users` 转上游 `/users`。
3. 不带斜杠常用于保留完整 URI，例如上游也识别 `/api/users`。
4. 上游应用依赖 Host、scheme 或真实 IP 时必须显式传递相关 Header。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

`proxy_pass` 是 Nginx 反向代理的核心指令。最容易踩坑的是 URI 替换规则：在前缀 location 中，`proxy_pass http://upstream/;` 带 URI 部分会用该 URI 替换匹配前缀；`proxy_pass http://upstream;` 不带 URI 部分通常把原始 URI 转给上游。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

前端 `/api/user` 到后端变成 `/api/user` 还是 `/user`，取决于 `proxy_pass` 是否带尾部 URI。接口 404 时先用 access log 和上游日志对比实际路径。

## 常见追问

### 追问 1：proxy_pass 后是域名时要注意什么？

静态域名在启动或 reload 时解析；变量域名需要 resolver 支持动态解析。

### 追问 2：为什么后端拿不到真实 HTTPS？

Nginx TLS 终止后要传 `X-Forwarded-Proto https` 或标准 Forwarded 头。

### 追问 3：代理 404 一定是后端问题吗？

不一定，可能是 URI 被 Nginx 替换错、location 命中错或 root/try_files 提前处理。

## 易错点

- 不了解 proxy_pass 尾部斜杠导致路径错。
- 没有设置 Host 和真实 IP 头。
- 超时和缓冲全用默认值，慢接口时难以控制故障表现。

## 相关命令 / 配置 / 示例

```nginx
location /api/ {
    proxy_pass http://backend/;   # /api/user -> /user
}

location /keep-api/ {
    proxy_pass http://backend;    # /keep-api/user -> /keep-api/user
}
```
