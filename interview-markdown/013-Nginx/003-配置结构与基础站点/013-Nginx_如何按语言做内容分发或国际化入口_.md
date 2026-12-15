# Nginx 如何按语言做内容分发或国际化入口？

# 题目：Nginx 如何按语言做内容分发或国际化入口？

## 面试官考察点

- 是否能准确说明“多语言内容与国际化配置”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：按 `/en/`、`/zh/` 前缀分发最清晰，利于缓存和 SEO。
- 是否能说清风险边界和验证方式：缓存时要把语言维度纳入 URL 或 cache key，避免串语言。

## 回答思路

1. 先讲分发方式选择：URI 前缀（最推荐）、域名、Accept-Language、Cookie，各有利弊。
2. 再拆 Nginx 侧配置：map 生成语言变量、try_files 回退默认语言、location 分发不同目录。
3. 最后落到缓存要点：cache key 必须包含语言维度，避免串语言；默认语言回退防 404。

## 标准答案

Nginx 做国际化通常负责入口分发，而不是翻译内容本身。常见方式是按 URI 前缀、域名、Cookie 或 `Accept-Language` 选择不同静态目录或上游。生产中要控制缓存 key、默认语言、SEO URL 和回退规则。

生产环境回答时要把这个问题拆成几个可验证的点：

1. 按 `/en/`、`/zh/` 前缀分发最清晰，利于缓存和 SEO。
2. `map $http_accept_language` 可生成语言变量，但请求头不稳定，适合首次默认跳转。
3. 不同语言静态目录可用 `try_files` 回退到默认语言。
4. 缓存时要把语言维度纳入 URL 或 cache key，避免串语言。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

Nginx 做国际化通常负责入口分发，而不是翻译内容本身。常见方式是按 URI 前缀、域名、Cookie 或 `Accept-Language` 选择不同静态目录或上游。生产中要控制缓存 key、默认语言、SEO URL 和回退规则。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

官网需要中英文静态页面，采用 `/zh/` 和 `/en/` 两套目录，首次访问 `/` 时根据 `Accept-Language` 跳转，但用户选择语言后以 URL 前缀为准。

## 常见追问

### 追问 1：为什么不完全依赖 Accept-Language？

它来自客户端，可能不准确，也不利于用户固定选择和 SEO。

### 追问 2：多语言缓存最怕什么？

缓存 key 没区分语言，导致中文用户拿到英文内容或反过来。

### 追问 3：Nginx 适合做翻译吗？

不适合。Nginx 适合路由和分发，文本翻译应由构建流程或应用完成。

## 易错点

- 把语言维度放进 Header 但缓存 key 不包含 Header。
- 无默认语言回退，导致部分地区访问 404。
- 用复杂 if 判断语言，配置难维护。

## 相关命令 / 配置 / 示例

```nginx
map $http_accept_language $lang {
    default en;
    ~*zh zh;
}

location = / { return 302 /$lang/; }
location /zh/ { root /data/site; try_files $uri /zh/index.html; }
location /en/ { root /data/site; try_files $uri /en/index.html; }
```
