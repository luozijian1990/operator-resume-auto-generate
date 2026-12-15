# 反向代理时如何正确透传客户端信息和自定义 Header？

# 题目：反向代理时如何正确透传客户端信息和自定义 Header？

## 面试官考察点

- 是否能准确说明"反向代理 Header 与客户端信息透传"的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：`Host` 决定后端虚拟主机、回调 URL 和多租户判断。
- 是否能说清风险边界和验证方式：只能信任来自可信 LB/Nginx 的转发头，不能让公网客户端随意伪造。

## 回答思路

1. 先说明 Nginx 默认不传哪些关键头，以及后端会因此看到什么错误信息（Nginx IP 而非客户端 IP）。
2. 再讲透传的四个核心 Header：Host、X-Real-IP、X-Forwarded-For、X-Forwarded-Proto 各自解决什么问题。
3. 最后落到应用侧 trusted proxy 配置和 log 验证，确保整个链路的 IP 和协议信息可信且准确。

## 标准答案

Nginx 位于应用前面时，后端默认看到的客户端可能是 Nginx 的内网 IP。要让后端正确识别原始 Host、客户端 IP、协议和请求链路，需要配置 `proxy_set_header`，并与应用框架的 trusted proxy 设置配套。

生产环境回答时要把这个问题拆成几个可验证的点：

1. `Host` 决定后端虚拟主机、回调 URL 和多租户判断。
2. `X-Real-IP` 通常传当前可信客户端 IP，`X-Forwarded-For` 追加代理链。
3. `X-Forwarded-Proto` 告诉后端原始请求是 HTTP 还是 HTTPS。
4. 只能信任来自可信 LB/Nginx 的转发头，不能让公网客户端随意伪造。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

Nginx 位于应用前面时，后端默认看到的客户端可能是 Nginx 的内网 IP。要让后端正确识别原始 Host、客户端 IP、协议和请求链路，需要配置 `proxy_set_header`，并与应用框架的 trusted proxy 设置配套。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

应用生成回调地址总是 HTTP，原因是 Nginx 终止 HTTPS 后没有传 `X-Forwarded-Proto`，后端框架也没启用 trusted proxy。

## 常见追问

### 追问 1：X-Forwarded-For 能直接相信吗？

不能。必须只信任可信代理写入或追加的部分，否则客户端可伪造 IP。

### 追问 2：Host 不传会怎样？

默认可能变成 upstream 名称，后端按域名路由、签名或生成 URL 时会出错。

### 追问 3：自定义 Header 怎么加？

用 `proxy_set_header X-Trace-ID $request_id;` 等方式传给上游。

## 易错点

- 只配置 proxy_pass，不配置转发头。
- 应用端不配置 trusted proxy，导致拿错 IP 或 scheme。
- 把用户可控 Header 当可信安全依据。

## 相关命令 / 配置 / 示例

```nginx
location / {
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_pass http://app_pool;
}
```
