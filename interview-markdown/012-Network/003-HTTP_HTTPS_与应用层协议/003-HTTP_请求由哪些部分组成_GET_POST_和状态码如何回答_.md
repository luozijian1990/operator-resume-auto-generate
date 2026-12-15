# HTTP 请求由哪些部分组成，GET/POST 和状态码如何回答？

# 题目：HTTP 请求由哪些部分组成，GET/POST 和状态码如何回答？

## 面试官考察点

- 是否能说清请求行、请求头、空行和请求体。
- 是否能区分方法语义而不是只看是否带 body。
- 是否掌握常见 2xx、3xx、4xx、5xx 状态码。

## 回答思路

1. 先拆 HTTP 报文结构。
2. 再讲 GET、POST、PUT、DELETE 等方法语义。
3. 最后按状态码族解释排障方向。

## 标准答案

HTTP/1.x 请求由请求行、请求头、空行和可选请求体组成。请求行包含方法、路径和版本；请求头包含 Host、User-Agent、Content-Type、Accept、Cookie、Authorization 等；请求体常见格式包括 JSON、表单、multipart 和二进制。

GET 语义上用于获取资源，应尽量安全和幂等，参数常在 URL；POST 通常用于提交或创建，不要求幂等，请求体承载数据。但实际系统还要看 API 设计，不能简单说 GET 没有 body、POST 一定安全。

状态码按族理解：2xx 成功，3xx 重定向，4xx 客户端请求问题，5xx 服务端或上游问题。常见如 200、201、301、302、304、400、401、403、404、409、429、500、502、503、504。

## 简短回答

HTTP 请求包含请求行、Header、空行和 Body。方法体现资源操作语义，状态码按 2xx/3xx/4xx/5xx 判断成功、重定向、客户端错误和服务端错误。

## 实战场景

用户报告接口 403，说明请求已到应用或网关但权限被拒，排查方向和网络不通完全不同。

## 常见追问

### 追问 1：502 和 504 区别是什么？

502 多是网关收到无效上游响应，504 是网关等待上游超时。
### 追问 2：401 和 403 区别是什么？

401 通常是未认证，403 是已识别但无权限。
### 追问 3：GET 一定不能有 body 吗？

规范没有绝对禁止，但兼容性差，生产 API 不建议依赖 GET body。

## 易错点

- 只背状态码，不说排障方向。
- 把 4xx 都归因于服务端异常。
- 忽略 Content-Type 和 body 解析方式。

## 相关命令 / 配置 / 示例

```bash
curl -v -H 'Content-Type: application/json' -d '{"name":"test"}' https://api.example.com/items
curl -I https://api.example.com/items
printf 'GET / HTTP/1.1
Host: example.com

' | nc example.com 80
```
