# Nginx FastCGI 参数如何优化，PHP-FPM 场景要看什么？

# 题目：Nginx FastCGI 参数如何优化，PHP-FPM 场景要看什么？

## 面试官考察点

- 是否能准确说明”FastCGI 参数优化”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`fastcgi_param SCRIPT_FILENAME` 必须正确拼接真实脚本路径。
- 是否能说清风险边界和验证方式：PHP-FPM 的 pm.max_children、slowlog、request_terminate_timeout 与 Nginx 超时要配套。

## 回答思路

1. 先说明 Nginx 与 PHP-FPM 的协作关系：Nginx 通过 FastCGI 协议将 PHP 请求转发给 PHP-FPM，关键配置包括 SCRIPT_FILENAME 正确拼接脚本路径、try_files $uri =404 防止不存在的脚本传入 FPM、fastcgi_read_timeout 控制等待 FPM 响应的超时。
2. 再分析 502/504 故障定位方法：PHP 502 常见原因是 FPM 进程满、崩溃或超时，应先查 PHP-FPM 的 slowlog 找慢脚本、pm.max_children 是否被打满、request_terminate_timeout 是否合理，而非只调 Nginx 超时。
3. 最后给出配置配合原则：Nginx 的 fastcgi_read_timeout 应与 FPM 的 request_terminate_timeout 协调明确谁先超时，fastcgi_buffers 和 fastcgi_buffer_size 影响响应头与响应体的缓冲行为，容量问题要同步看 FPM 进程池 pm.max_children 和 pm.max_requests。

## 标准答案

FastCGI 常见于 Nginx + PHP-FPM。优化点包括连接超时、读写超时、缓冲区、SCRIPT_FILENAME、PATH_INFO、PHP-FPM 进程池和慢日志。Nginx 只负责转发和缓冲，PHP 执行慢要看 FPM、代码、数据库和外部依赖。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `fastcgi_param SCRIPT_FILENAME` 必须正确拼接真实脚本路径。
2. `fastcgi_buffers`、`fastcgi_buffer_size` 影响响应头和响应体缓冲。
3. `fastcgi_read_timeout` 控制等待 PHP-FPM 响应。
4. PHP-FPM 的 pm.max_children、slowlog、request_terminate_timeout 与 Nginx 超时要配套。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

FastCGI 常见于 Nginx + PHP-FPM。优化点包括连接超时、读写超时、缓冲区、SCRIPT_FILENAME、PATH_INFO、PHP-FPM 进程池和慢日志。Nginx 只负责转发和缓冲，PHP 执行慢要看 FPM、代码、数据库和外部依赖。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

PHP 页面偶发 502，error.log 显示 upstream prematurely closed connection，同时 FPM 日志显示 max_children 打满。最终扩容 FPM 并优化慢 SQL。

## 常见追问

### 追问 1：PHP 502 一定是 Nginx 问题吗？

不一定，常见是 PHP-FPM 进程满、崩溃、超时或脚本路径错误。

### 追问 2：为什么要 `try_files $uri =404`？

防止不存在的 PHP 路径被转给 FPM，降低安全风险。

### 追问 3：Nginx 超时和 FPM 超时怎么配？

要明确谁先超时，并让错误表现可控，避免一边还在跑一边已返回错误。

## 易错点

- SCRIPT_FILENAME 配错导致 File not found。
- 不存在脚本也转给 PHP-FPM。
- 只调 fastcgi_read_timeout，不查 FPM 进程池和慢日志。

## 相关命令 / 配置 / 示例

```nginx
location ~ \.php$ {
    try_files $uri =404;
    include fastcgi_params;
    fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
    fastcgi_read_timeout 60s;
    fastcgi_pass unix:/run/php/php-fpm.sock;
}
```
