# Nginx 如何配置静态文件缓存和过期策略？

# 题目：Nginx 如何配置静态文件缓存和过期策略？

## 面试官考察点

- 是否能准确说明”静态文件缓存、expires 与 Cache-Control”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`expires 30d` 会生成 Expires 和 Cache-Control max-age。
- 是否能说清风险边界和验证方式：缓存策略变更要用 `curl -I` 验证响应头。

## 回答思路

1. 先说明 expires 指令如何生成 Expires 和 Cache-Control 响应头，区分不同文件类型应采用不同缓存策略的基本原理。
2. 再解释带 hash 的静态资源（JS/CSS/图片/字体）适合长缓存配合 immutable，而入口 HTML、配置 JSON 应短缓存或不缓存，避免发布后用户拿到旧版本。
3. 最后给出验证与运维要点：用 curl -I 检查响应头确认策略生效，发布流程中确保 HTML 与 hash 静态资源同步上线，缓存策略变更要灰度验证。

## 标准答案

静态缓存的目标是让浏览器和中间缓存减少重复请求。Nginx 可按文件类型设置 `expires` 和 `Cache-Control`。策略要和文件命名方式配套：带 hash 的静态资源可以长缓存，不带版本的 HTML 通常短缓存或不缓存。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `expires 30d` 会生成 Expires 和 Cache-Control max-age。
2. 带内容 hash 的 JS/CSS/图片适合 `immutable` 长缓存。
3. `index.html`、配置 JSON 等入口文件应短缓存，避免发布后用户拿旧入口。
4. 缓存策略变更要用 `curl -I` 验证响应头。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

静态缓存的目标是让浏览器和中间缓存减少重复请求。Nginx 可按文件类型设置 `expires` 和 `Cache-Control`。策略要和文件命名方式配套：带 hash 的静态资源可以长缓存，不带版本的 HTML 通常短缓存或不缓存。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

前端发布后用户仍加载旧 JS，原因是入口 HTML 被长缓存。调整为 HTML no-cache、hash 静态资源长缓存后解决。

## 常见追问

### 追问 1：expires 和 Cache-Control 什么关系？

`expires` 会设置过期时间并生成 Cache-Control max-age，也可用 add_header 精细控制。

### 追问 2：为什么 HTML 不建议长缓存？

HTML 常引用新资源，是发布入口；长缓存会让用户卡在旧版本。

### 追问 3：如何验证缓存头？

用 `curl -I` 看 Expires、Cache-Control、ETag、Last-Modified。

## 易错点

- 所有文件统一 30 天缓存。
- 资源文件名不带 hash 却设置 immutable。
- 只看浏览器表现，不验证响应头。

## 相关命令 / 配置 / 示例

```nginx
location ~* \.(js|css|png|jpg|svg|woff2)$ {
    root /data/www;
    expires 30d;
    add_header Cache-Control "public, immutable";
}

location = /index.html {
    add_header Cache-Control "no-cache";
}
```
