# Nginx gzip 如何启用，哪些参数最关键？

# 题目：Nginx gzip 如何启用，哪些参数最关键？

## 面试官考察点

- 是否能准确说明”gzip 与压缩功能配置”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`gzip_types` 必须包含需要压缩的 MIME 类型，默认可能只压 text/html。
- 是否能说清风险边界和验证方式：`gzip_vary on` 帮助缓存按 Accept-Encoding 区分内容。

## 回答思路

1. 先说明 gzip 的工作原理——用 CPU 换带宽，适合文本类 MIME（HTML/CSS/JS/JSON/XML），对已压缩的图片和视频几乎没有收益。
2. 再拆解关键参数：gzip_types 必须显式指定要压缩的 MIME 类型（默认只压 text/html），gzip_min_length 避免压缩小响应反而增加开销，gzip_comp_level 常用 4-6 平衡 CPU 与压缩率，gzip_vary 让缓存正确区分压缩与非压缩响应。
3. 最后给出验证方式：检查响应头 Content-Encoding: gzip 确认压缩生效，对比压缩前后传输大小评估收益，监控 CPU 使用率确保压缩级别没有过度消耗资源。

## 标准答案

gzip 用 CPU 换带宽，适合文本类响应，如 HTML、CSS、JS、JSON、XML。图片、视频、zip 等已压缩内容通常收益低。关键参数包括 `gzip on`、`gzip_types`、`gzip_min_length`、`gzip_comp_level`、`gzip_vary`。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `gzip_types` 必须包含需要压缩的 MIME 类型，默认可能只压 text/html。
2. `gzip_comp_level` 不是越高越好，常用 4-6 平衡 CPU 和压缩率。
3. `gzip_min_length` 避免小响应压缩开销大于收益。
4. `gzip_vary on` 帮助缓存按 Accept-Encoding 区分内容。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

gzip 用 CPU 换带宽，适合文本类响应，如 HTML、CSS、JS、JSON、XML。图片、视频、zip 等已压缩内容通常收益低。关键参数包括 `gzip on`、`gzip_types`、`gzip_min_length`、`gzip_comp_level`、`gzip_vary`。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

API JSON 响应很大，公网带宽紧张。启用 gzip 并只压文本类 MIME，观察 CPU 上升可接受、出口流量下降。

## 常见追问

### 追问 1：gzip_comp_level 设 9 好不好？

通常不好，CPU 开销明显增加，压缩率提升有限。

### 追问 2：图片需要 gzip 吗？

JPEG/PNG/WebP 通常已经压缩，gzip 收益很低。

### 追问 3：如何确认响应被压缩？

看 `Content-Encoding: gzip`，也可以比较传输大小。

## 易错点

- 只开 gzip on，不配置 gzip_types。
- 把压缩级别拉满导致 CPU 飙升。
- 对已压缩大文件继续 gzip。

## 相关命令 / 配置 / 示例

```nginx
gzip on;
gzip_min_length 1024;
gzip_comp_level 5;
gzip_vary on;
gzip_types text/plain text/css application/json application/javascript application/xml;
```

```bash
curl -H 'Accept-Encoding: gzip' -I https://api.example.com/data
```
