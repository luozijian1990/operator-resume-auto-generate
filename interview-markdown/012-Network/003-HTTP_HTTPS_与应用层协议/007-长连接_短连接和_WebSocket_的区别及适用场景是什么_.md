# 长连接、短连接和 WebSocket 的区别及适用场景是什么？

# 题目：长连接、短连接和 WebSocket 的区别及适用场景是什么？

## 面试官考察点

- 是否能区分 TCP 长连接、HTTP keep-alive 和 WebSocket。
- 是否知道连接复用、空闲超时、心跳和代理支持。
- 是否能排查连接被中间设备断开的问题。

## 回答思路

1. 先定义短连接和长连接。
2. 再解释 WebSocket 从 HTTP Upgrade 到双向通信。
3. 最后讲生产参数和排障。

## 标准答案

短连接通常是一次请求响应后关闭 TCP，简单但握手成本高，TIME_WAIT 和端口压力大。长连接复用 TCP 连接承载多个请求，HTTP keep-alive、连接池和数据库连接池都属于这种思路，需要管理空闲超时、最大请求数和健康检查。

WebSocket 先通过 HTTP Upgrade 建立，然后在同一 TCP 连接上进行全双工消息通信，适合实时通知、协同编辑、行情推送和在线状态等场景。它不是普通 HTTP 轮询，也不等同于 TCP 裸连接。

生产中要关注代理和 LB 是否支持 Upgrade、Connection 头，空闲连接是否被防火墙或 LB 提前清理，心跳间隔是否小于 idle timeout，连接数、内存和后端扩容是否匹配。

## 简短回答

短连接简单但成本高，长连接复用连接降低握手开销，WebSocket 基于 HTTP Upgrade 提供全双工通信。生产重点是心跳、超时、代理支持和连接容量。

## 实战场景

WebSocket 60 秒必断，常见根因是 Nginx proxy_read_timeout 或云 LB idle timeout 小于业务心跳间隔。

## 常见追问

### 追问 1：HTTP keep-alive 是 WebSocket 吗？

不是，keep-alive 是复用 HTTP 请求响应连接，WebSocket 是升级后的全双工消息通道。
### 追问 2：长连接越长越好吗？

不一定，要平衡资源占用、负载均衡、故障切换和空闲清理。
### 追问 3：WebSocket 经过代理要配置什么？

要保留 Upgrade 和 Connection 头，并设置合适的读写超时。

## 易错点

- 把长连接等同于永不超时。
- WebSocket 只改应用，不改代理超时。
- 忽略连接数对 fd、内存和扩容的影响。

## 相关命令 / 配置 / 示例

```bash
curl -v --http1.1 -H 'Connection: Upgrade' -H 'Upgrade: websocket' https://ws.example.com/
ss -tan state established '( sport = :443 or dport = :443 )'
sudo tcpdump -ni eth0 'tcp port 443'
```
