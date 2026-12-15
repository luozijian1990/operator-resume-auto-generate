# Nginx 502 Bad Gateway 常见原因和排查步骤是什么？

# 题目：Nginx 502 Bad Gateway 常见原因和排查步骤是什么？

## 面试官考察点

- 是否能准确说明“502 Bad Gateway 常见原因”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：先看 error.log 具体错误：connect failed、prematurely closed、invalid header、no live upstreams。
- 是否能说清风险边界和验证方式：如果只有某台后端 502，结合 `$upstream_addr` 定位实例。

## 回答思路

1. 先完整列出 502 的常见原因清单：上游进程未启动/崩溃、端口不通或连接拒绝、上游提前关闭连接、协议不匹配（HTTP vs HTTPS）、响应 Header 过大超出缓冲区、PHP-FPM socket 权限或进程不足、DNS 解析失败、upstream keepalive 复用到已断开的连接。
2. 然后给出标准排查步骤：第一步看 error.log 定位具体错误类型（connect() failed / prematurely closed / upstream sent invalid header / no live upstreams）；第二步用 curl/nc 从 Nginx 节点直接访问上游排除网络和端口问题；第三步检查 upstream 配置的协议、端口、Host 头和 socket 路径。
3. 最后讲如何用 access_log 中的 $upstream_addr 定位到具体故障后端实例、如何在发现单台后端异常后摘除该节点、以及 keepalive 坏连接的预防（proxy_next_upstream、keepalive_timeout 等配置调整）。

## 标准答案

502 表示 Nginx 作为网关从上游拿不到有效响应。常见原因包括上游进程未启动、端口不通、连接被拒绝、上游提前关闭、协议不匹配、Header 过大、PHP-FPM 崩溃、DNS 解析错误或 upstream keepalive 复用坏连接。

生产环境回答时要把这个问题拆成几个可验证的点：

1. 先看 error.log 具体错误：connect failed、prematurely closed、invalid header、no live upstreams。
2. 用 curl/nc 从 Nginx 节点直接访问上游，排除网络和端口问题。
3. 检查 upstream 配置、协议、Host、端口、Unix socket 权限和后端进程日志。
4. 如果只有某台后端 502，结合 `$upstream_addr` 定位实例。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

502 表示 Nginx 作为网关从上游拿不到有效响应。常见原因包括上游进程未启动、端口不通、连接被拒绝、上游提前关闭、协议不匹配、Header 过大、PHP-FPM 崩溃、DNS 解析错误或 upstream keepalive 复用坏连接。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

线上 502 只影响部分请求，日志显示都打到 `10.0.1.12:8080`，直接 curl 该实例发现进程返回空响应，摘除实例后恢复。

## 常见追问

### 追问 1：502 是否一定是后端挂了？

不一定，也可能是协议、Header、socket 权限、DNS 或 Nginx 到上游网络问题。

### 追问 2：怎么快速定位哪台上游？

access log 记录 `$upstream_addr`，按 502 聚合后端地址。

### 追问 3：502 和 no live upstreams 有什么关系？

所有 peer 被认为不可用或配置不可达时，Nginx 可能报 no live upstreams 并返回 502/503。

## 易错点

- 看到 502 直接重启 Nginx，不查上游。
- 没有从 Nginx 节点直接探测上游。
- upstream 日志字段缺失，无法定位具体实例。

## 相关命令 / 配置 / 示例

```bash
tail -f /var/log/nginx/error.log
grep ' 502 ' /var/log/nginx/access.log | tail
curl -v http://10.0.1.12:8080/health
nc -vz 10.0.1.12 8080
systemctl status php-fpm
```
