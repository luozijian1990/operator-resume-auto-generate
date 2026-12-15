# root 和 alias 有什么区别，静态资源如何正确配置？

# 题目：root 和 alias 有什么区别，静态资源如何正确配置？

## 面试官考察点

- 是否能准确说明“root、alias 与静态资源访问”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`location /img/ { root /data/www; }` 会找 `/data/www/img/a.png`。
- 是否能说清风险边界和验证方式：静态访问 403/404 要同时查文件路径、权限、SELinux/AppArmor 和 `index`。

## 回答思路

1. 先用一个具体路径例子对比 root 和 alias 的路径拼接结果。
2. 再讲两者最常见坑：alias 尾部斜杠、正则 location 中 alias 的行为。
3. 最后给静态资源排障 checklist：路径拼接、文件权限、SELinux、index、MIME。

## 标准答案

`root` 是把 URI 追加到指定根目录后面，`alias` 是把 location 前缀替换成指定目录。两者最容易出错的是路径拼接和尾部斜杠。静态资源配置还要考虑索引文件、缓存头、权限、目录遍历和 MIME 类型。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `location /img/ { root /data/www; }` 会找 `/data/www/img/a.png`。
2. `location /img/ { alias /data/static/; }` 会找 `/data/static/a.png`。
3. alias 用在前缀 location 时通常目录和 location 都保留尾部 `/`。
4. 静态访问 403/404 要同时查文件路径、权限、SELinux/AppArmor 和 `index`。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

`root` 是把 URI 追加到指定根目录后面，`alias` 是把 location 前缀替换成指定目录。两者最容易出错的是路径拼接和尾部斜杠。静态资源配置还要考虑索引文件、缓存头、权限、目录遍历和 MIME 类型。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

线上图片 404，配置写的是 `location /upload/ { alias /data/upload; }`，少了尾部斜杠导致路径拼接异常。修正后用 `curl -I` 验证状态码和缓存头。

## 常见追问

### 追问 1：alias 为什么容易配错？

它替换的是 location 匹配前缀，不是简单追加 URI，尾部斜杠尤其关键。

### 追问 2：静态文件 403 常见原因？

目录执行权限不足、文件读权限不足、没有 index 且禁止目录列表、访问控制命中。

### 追问 3：什么时候用 root 更合适？

URI 路径和磁盘目录结构一致时用 root 更直观。

## 易错点

- 把 root 和 alias 的路径拼接方式混为一谈。
- alias 前缀 location 缺尾部斜杠。
- 只查 Nginx 配置，不查文件系统权限链。

## 相关命令 / 配置 / 示例

```nginx
location /assets/ {
    alias /data/www/assets/;
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

```bash
namei -l /data/www/assets/logo.png
curl -I http://example.com/assets/logo.png
```
