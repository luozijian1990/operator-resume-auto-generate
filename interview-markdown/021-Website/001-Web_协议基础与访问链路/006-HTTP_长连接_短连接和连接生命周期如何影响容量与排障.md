# HTTP 长连接、短连接和连接生命周期如何影响容量与排障？

# 题目：HTTP 长连接、短连接和连接生命周期如何影响容量与排障？

## 面试官考察点

- 是否理解短连接、长连接、Keep-Alive 和连接复用的区别。
- 是否能结合 Nginx、upstream、Tomcat 线程池、TIME_WAIT 和超时参数说明影响。
- 是否知道长连接不是越长越好，要结合容量、空闲连接和故障切换设置。

## 回答思路

1. 先解释短连接和长连接的生命周期差异。
2. 再说明客户端到网关、网关到 upstream 两段连接复用。
3. 最后结合超时、TIME_WAIT、线程池和发布摘流说明生产注意点。

## 标准答案

短连接是一次请求或少量请求后关闭连接，每次都要经历 TCP 握手，HTTPS 还会增加 TLS 成本；长连接通过 Keep-Alive 在同一 TCP 连接上复用多个请求，减少握手和端口消耗，提高高频请求效率。HTTP/1.1 默认支持长连接，HTTP/2/3 又进一步强化了多路复用能力。

站点链路里至少要分两段看：用户到 CDN/Nginx 的连接，以及 Nginx 到 upstream 应用的连接。客户端长连接能减少浏览器加载资源的连接成本；Nginx upstream keepalive 能减少到 Tomcat、Node、Go 服务的频繁建连。两段连接的超时、最大请求数和空闲连接池都要独立配置。

容量排障时，连接生命周期会影响 fd 数、worker_connections、源端口、TIME_WAIT、Tomcat maxConnections、线程池和负载均衡摘流。Keep-Alive 太短会增加握手和 CPU，太长会占用连接资源；发布或下线实例时，如果负载均衡没有连接 draining，已有长连接可能继续打到旧实例。

## 简短回答

短连接每次请求都建连，长连接用 Keep-Alive 复用连接，减少握手成本。生产要分别看客户端到 Nginx 和 Nginx 到 upstream，两段超时、连接池和摘流策略都会影响容量与故障恢复。

## 实战场景

活动期间源站 CPU 和 TIME_WAIT 飙升，接口本身耗时不高。检查 Nginx 到 upstream 没开 keepalive，每个请求都重新连接 Tomcat。开启 upstream keepalive 并调好 Tomcat maxConnections 后，建连成本明显下降。

## 常见追问

### 追问 1：长连接是不是越久越好？

不是。过长的空闲连接会占用 fd、内存和 upstream 连接槽，需要结合流量、超时、负载均衡和应用容量设置。

### 追问 2：TIME_WAIT 多一定是故障吗？

不一定。TIME_WAIT 是 TCP 正常状态，但如果数量异常高并伴随端口耗尽、连接失败或 CPU 高，就要检查短连接、keepalive 和连接复用。

### 追问 3：发布时长连接会带来什么问题？

实例摘流后旧连接可能继续存在，必须配置健康检查、优雅停机、连接 draining 和足够的 preStop 或停止等待时间。

## 易错点

- 只讲浏览器 Keep-Alive，忽略 Nginx 到 upstream 的连接池。
- 看到连接数高就盲目调大 worker_connections，不看应用 maxConnections 和线程池。
- 发布时直接 kill 进程，导致已有长连接请求中断。

## 相关命令 / 配置 / 示例

```nginx
upstream app_pool {
    server 10.0.0.11:8080;
    server 10.0.0.12:8080;
    keepalive 128;
}

location /api/ {
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_pass http://app_pool;
}
```
