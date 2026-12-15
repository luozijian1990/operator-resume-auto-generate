# Nginx access_log 和 error_log 如何配置才利于排障？

# 题目：Nginx access_log 和 error_log 如何配置才利于排障？

## 面试官考察点

- 是否能准确说明“access_log、error_log 与日志格式配置”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`log_format` 在 http 上下文定义，access_log 可在 http/server/location 使用。
- 是否能说清风险边界和验证方式：敏感 Header、Token、Cookie 不应随意写入日志。

## 回答思路

1. 先说清楚 access_log 和 error_log 分别记录什么信息、两者的区别和互补关系，以及各自在排障中的角色。
2. 然后讲 log_format 自定义字段的关键选择：客户端 IP、Host、URI、状态码、request_time、upstream_addr、upstream_status、upstream_response_time、request_id 等字段各自解决什么问题，以及 error_log 级别的生产推荐值（warn/error）和排障时的临时调整策略（info/debug）。
3. 最后给出日志切割后 reopen/reload 的操作要点、敏感信息脱敏原则（Cookie/Token/Authorization 不应全量写入）、以及上线前用 nginx -t 验证配置的完整流程。

## 标准答案

access_log 记录每个请求的访问结果，error_log 记录运行错误、配置加载、上游异常和调试信息。生产日志格式要包含客户端、Host、URI、状态码、请求耗时、上游地址、上游状态、上游耗时、request_id 等字段，否则 502/504、慢请求和流量倾斜很难复盘。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `log_format` 在 http 上下文定义，access_log 可在 http/server/location 使用。
2. error_log 级别常用 warn/error，排障可临时提升到 info/debug 但要注意日志量。
3. 日志切割后要 reload/reopen，避免写旧文件句柄。
4. 敏感 Header、Token、Cookie 不应随意写入日志。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

access_log 记录每个请求的访问结果，error_log 记录运行错误、配置加载、上游异常和调试信息。生产日志格式要包含客户端、Host、URI、状态码、请求耗时、上游地址、上游状态、上游耗时、request_id 等字段，否则 502/504、慢请求和流量倾斜很难复盘。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

接口慢但默认日志只有状态码，无法判断 Nginx 慢还是上游慢。新增 upstream 日志字段后发现 `$upstream_response_time` 占主要时间。

## 常见追问

### 追问 1：access_log 和 error_log 分别看什么？

access_log 看请求结果和耗时，error_log 看运行错误、上游异常和配置问题。

### 追问 2：为什么要记录 upstream 字段？

能判断请求打到哪台后端、后端返回什么状态和耗时多少。

### 追问 3：日志级别 debug 能长期打开吗？

不建议，日志量和性能开销大，且可能暴露敏感信息。

## 易错点

- 日志格式缺少 request_time 和 upstream_response_time。
- 把 Cookie/Authorization 全量写日志。
- 日志切割后不 reopen。

## 相关命令 / 配置 / 示例

```nginx
log_format main '$remote_addr $host "$request" $status '
                'body=$body_bytes_sent rt=$request_time '
                'ua=$upstream_addr us=$upstream_status urt=$upstream_response_time '
                'rid=$request_id';
access_log /var/log/nginx/access.log main;
error_log /var/log/nginx/error.log warn;
```
