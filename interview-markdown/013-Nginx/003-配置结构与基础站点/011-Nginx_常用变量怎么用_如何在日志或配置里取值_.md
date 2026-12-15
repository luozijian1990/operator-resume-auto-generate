# Nginx 常用变量怎么用，如何在日志或配置里取值？

# 题目：Nginx 常用变量怎么用，如何在日志或配置里取值？

## 面试官考察点

- 是否能准确说明“Nginx 变量、当前时间与配置取值”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`$uri` 是规范化后的 URI，`$request_uri` 保留原始 URI 和 query string。
- 是否能说清风险边界和验证方式：真实客户端 IP 需要 realip 模块和可信代理链，否则 `$remote_addr` 可能是 LB 地址。

## 回答思路

1. 先按来源分类：连接级（$remote_addr）、请求级（$uri/$request_uri）、上游级（$upstream_status）、时间级（$time_local）。
2. 再讲典型用途：日志扩展排查字段、proxy header 传递真实 IP、map 生成新变量。
3. 最后给排障案例：$uri vs $request_uri 的区别、realip 模块的必要性、location 中 if 的坑。

## 标准答案

Nginx 变量来自核心模块、HTTP 请求、连接、上游和配置运算。常见变量有 `$remote_addr`、`$host`、`$uri`、`$request_uri`、`$time_local`、`$request_time`、`$upstream_addr`、`$upstream_status`。变量常用于日志、proxy header、rewrite、map 和条件控制。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `$uri` 是规范化后的 URI，`$request_uri` 保留原始 URI 和 query string。
2. `$time_local`、`$msec` 可用于日志时间，不能当通用编程变量随意计算。
3. `map` 可以基于变量生成新变量，适合 CORS、灰度和 Header 处理。
4. 真实客户端 IP 需要 realip 模块和可信代理链，否则 `$remote_addr` 可能是 LB 地址。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

Nginx 变量来自核心模块、HTTP 请求、连接、上游和配置运算。常见变量有 `$remote_addr`、`$host`、`$uri`、`$request_uri`、`$time_local`、`$request_time`、`$upstream_addr`、`$upstream_status`。变量常用于日志、proxy header、rewrite、map 和条件控制。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

排查 504 时默认日志没有上游耗时，于是扩展 log_format 记录 `$request_time`、`$upstream_response_time`、`$upstream_status` 和 `$upstream_addr`。

## 常见追问

### 追问 1：`$uri` 和 `$request_uri` 有什么区别？

`$uri` 可能被规范化和 rewrite 改变，`$request_uri` 更接近客户端原始请求。

### 追问 2：为什么日志里的客户端 IP 是 LB？

没有正确配置 `real_ip_header` 和可信 `set_real_ip_from`。

### 追问 3：map 比 if 好在哪里？

map 在请求处理前生成变量，配置更清晰，避免 location 中 `if` 的副作用。

## 易错点

- 混用 `$uri` 和 `$request_uri` 导致跳转参数丢失。
- 信任任意 X-Forwarded-For，造成伪造客户端 IP。
- 在 location 中滥用 if 做复杂逻辑。

## 相关命令 / 配置 / 示例

```nginx
log_format upstream '$remote_addr $host "$request" $status '
                    'rt=$request_time urt=$upstream_response_time '
                    'ua=$upstream_addr us=$upstream_status time=$time_local';
access_log /var/log/nginx/access.log upstream;
```
