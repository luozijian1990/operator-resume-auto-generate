# 网站报 502 Bad Gateway 如何排查？

# 题目：网站报 502 Bad Gateway 如何排查？

## 面试官考察点

- 是否能说明 502 是代理无法从 upstream 获得有效响应。
- 是否能区分连接拒绝、连接超时、应用崩溃、响应头过大和协议错误。
- 是否会用 Nginx error_log、upstream_status 和应用日志定位。

## 回答思路

1. 先确认 502 出现在哪一层：CDN、LB、Nginx 还是应用网关。
2. 再根据 error_log 判断 connect refused、timeout、prematurely closed 等原因。
3. 最后检查 upstream 健康、端口、进程、线程池、超时和发布变更。

## 标准答案

502 Bad Gateway 通常表示网关或代理访问上游服务时没有拿到有效响应。常见原因包括 upstream 进程未启动或端口不通、连接被拒绝、应用崩溃或重启、upstream 提前关闭连接、协议配置不匹配、响应头过大、PHP-FPM/Tomcat 进程池满、网络或防火墙问题。

排查先定位 502 是 CDN 返回、SLB 返回还是源站 Nginx 返回。看响应头和各层日志。Nginx 层重点看 access log 的 upstream_status、upstream_addr、upstream_response_time，以及 error_log 中的 `connect() failed`、`upstream timed out`、`upstream prematurely closed connection`、`upstream sent too big header`。然后到应用机器检查进程、端口、日志、线程池、GC、连接池和最近发布。

止血可以摘除异常 upstream、回滚发布、重启故障实例、扩容、调大合理 buffer 或超时，但必须基于 error_log 原因。502 和 504 不同，504 更偏等待上游超时；502 更偏上游不可用或返回无效响应。

## 简短回答

502 是代理拿不到有效 upstream 响应。先看是哪一层返回，再看 Nginx upstream_status 和 error_log，按连接拒绝、超时、提前关闭、响应头过大、应用崩溃或进程池满逐项排查。

## 实战场景

发布后 10% 请求 502，Nginx error_log 显示连接某台 upstream refused。检查发现该实例健康检查路径正常但业务端口没启动完整。立即从 upstream 摘除该节点并回滚。

## 常见追问

### 追问 1：502 和 504 怎么区分？

502 是上游响应无效或连接失败，504 是代理等待上游超时。实际以代理 error_log 为准。

### 追问 2：upstream sent too big header 怎么处理？

先查为什么响应头过大，常见是 Set-Cookie 太多或 header 过长；必要时调整 proxy_buffer_size，但根因通常在应用。

### 追问 3：为什么只有部分请求 502？

可能只有部分 upstream 异常、灰度版本异常、某路径触发应用崩溃、连接池耗尽或负载均衡分配不均。

## 易错点

- 看到 502 就重启全部服务，不看 error_log。
- 把 502 和应用 500 混为一谈。
- 健康检查太浅，端口活着但业务实际不可用。

## 相关命令 / 配置 / 示例

```bash
grep ' 502 ' /var/log/nginx/access.log | tail
grep -E 'upstream|connect\\(\\)|prematurely|too big header|timed out' /var/log/nginx/error.log
curl -I http://10.0.0.11:8080/health
ss -lntp | grep 8080
```
