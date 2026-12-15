# HTTP 常见状态码如何和网关、应用故障边界对应？

# 题目：HTTP 常见状态码如何和网关、应用故障边界对应？

## 面试官考察点

- 是否能按 1xx、2xx、3xx、4xx、5xx 分类说明状态码。
- 是否能结合 Nginx、CDN、WAF、应用和 upstream 日志判断故障位置。
- 是否能区分 502、503、504 这类网关错误。

## 回答思路

1. 先按状态码大类说明含义。
2. 再列运维高频状态码和常见原因。
3. 最后说明如何结合响应头、日志字段和应用日志定位。

## 标准答案

HTTP 状态码分五类：1xx 表示继续处理，2xx 成功，3xx 重定向或缓存，4xx 请求、鉴权、权限或资源问题，5xx 服务端或网关问题。运维高频关注 200、204、301、302、304、400、401、403、404、405、413、429、499、500、502、503、504。

状态码要和链路边界一起看。403 可能是应用权限，也可能是 WAF、Nginx allow/deny 或目录权限；404 可能是应用路由不存在，也可能请求命中了错误 server_name 或静态文件发布缺失；429 常见于限流；500 多半是应用内部异常；502 常见于代理拿不到有效 upstream 响应；503 可能是无健康后端、服务维护或限流；504 是代理等 upstream 超时。

排障时不能只凭状态码下结论。Nginx access log 中的 status、upstream_status、request_time、upstream_response_time、upstream_addr 能判断请求是否转到应用；error_log 能看到 connect refused、upstream timed out、header too large 等细节；应用日志和 trace id 决定是否进入业务代码。

## 简短回答

状态码按类别记：2xx 成功，3xx 重定向或缓存，4xx 多与请求、鉴权、权限和资源有关，5xx 多与服务端或网关有关。线上重点结合 upstream_status、request_time、error_log 和应用日志判断边界。

## 实战场景

新版本发布后部分接口 404，应用日志没有请求。Nginx access log 显示 upstream_status 为空，server_name 命中了默认站点。修正域名绑定和 location 规则后，请求才进入应用。

## 常见追问

### 追问 1：502、503、504 怎么区分？

502 是代理从 upstream 拿不到有效响应，503 多表示服务不可用、无健康后端或被限流，504 是代理等待 upstream 超时。

### 追问 2：304 是不是异常？

不是。304 表示客户端缓存仍有效，服务端不返回完整响应体；排查缓存问题时看 ETag、Last-Modified 和 Cache-Control。

### 追问 3：Nginx 的 499 是什么？

499 是 Nginx 记录的客户端主动断开连接，常见于用户取消、客户端超时、网络中断，也可能反映后端响应太慢。

## 易错点

- 把所有 4xx 都归因于客户端，不看 WAF、网关鉴权和虚拟主机路由。
- 把 502、503、504 都简单说成“后端挂了”。
- 只看浏览器状态码，不看代理和应用两侧日志。

## 相关命令 / 配置 / 示例

```bash
curl -s -o /dev/null -w "code=%{http_code} time=%{time_total}\n" https://www.example.com/api

# Nginx 日志建议包含
$status $request_time $upstream_status $upstream_response_time $upstream_addr
```
