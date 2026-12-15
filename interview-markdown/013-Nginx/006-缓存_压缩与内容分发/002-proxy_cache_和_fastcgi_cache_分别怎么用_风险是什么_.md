# proxy_cache 和 fastcgi_cache 分别怎么用，风险是什么？

# 题目：proxy_cache 和 fastcgi_cache 分别怎么用，风险是什么？

## 面试官考察点

- 是否能准确说明”proxy_cache 与 fastcgi_cache”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：cache key 通常包含 scheme、host、uri、query，必要时包含语言或设备维度。
- 是否能说清风险边界和验证方式：日志记录 `$upstream_cache_status` 判断 HIT/MISS/BYPASS。

## 回答思路

1. 先区分 proxy_cache（缓存反向代理上游 HTTP 响应）和 fastcgi_cache（缓存 FastCGI/PHP-FPM 响应）的适用场景与核心指令差异。
2. 再说明 cache key 设计原则：必须包含 scheme、host、uri、query 等维度，用 proxy_cache_bypass 按 Authorization/Cookie 绕过登录态和个性化内容的缓存，防止私有数据泄漏。
3. 最后给出风险控制和验证：通过 $upstream_cache_status 日志监控命中率，设置 max_size 和 inactive 防磁盘打满，配置 proxy_cache_use_stale 在上游故障时兜底返回旧缓存。

## 标准答案

`proxy_cache` 缓存反向代理上游响应，`fastcgi_cache` 常缓存 PHP-FPM/FastCGI 响应。它们能显著降低后端压力，但必须设计 cache key、过期时间、绕过条件、清理策略和命中日志，否则容易缓存私有数据或返回脏数据。

生产环境回答时要把这个问题拆成几个可验证的点：

1. cache key 通常包含 scheme、host、uri、query，必要时包含语言或设备维度。
2. 登录态、Authorization、Set-Cookie、个性化页面通常不应缓存或要严格 bypass。
3. `proxy_cache_valid` 控制不同状态码缓存时间，`proxy_cache_use_stale` 可在上游故障时兜底。
4. 日志记录 `$upstream_cache_status` 判断 HIT/MISS/BYPASS。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

`proxy_cache` 缓存反向代理上游响应，`fastcgi_cache` 常缓存 PHP-FPM/FastCGI 响应。它们能显著降低后端压力，但必须设计 cache key、过期时间、绕过条件、清理策略和命中日志，否则容易缓存私有数据或返回脏数据。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

商品详情页读库压力高，把匿名 GET 响应放入 proxy_cache，登录用户和带 Authorization 的请求 bypass，缓存命中率上来后数据库 QPS 明显下降。

## 常见追问

### 追问 1：怎么防止缓存用户私有数据？

对 Cookie、Authorization、Set-Cookie、用户维度响应做 bypass/no-cache，并设计 cache key。

### 追问 2：HIT/MISS 怎么看？

通过 `$upstream_cache_status` 写日志或响应头。

### 追问 3：stale 缓存有什么价值？

上游异常时短暂返回旧缓存，提升可用性，但要控制数据陈旧风险。

## 易错点

- 缓存 key 没包含必要维度，导致串数据。
- 把登录用户页面缓存给所有人。
- 不限制 cache max_size，磁盘被打满。

## 相关命令 / 配置 / 示例

```nginx
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=api_cache:100m inactive=30m max_size=5g;

location /product/ {
    proxy_cache api_cache;
    proxy_cache_key "$scheme$host$request_uri";
    proxy_cache_valid 200 10m;
    proxy_cache_bypass $http_authorization $cookie_session;
    add_header X-Cache $upstream_cache_status always;
    proxy_pass http://api_pool;
}
```
