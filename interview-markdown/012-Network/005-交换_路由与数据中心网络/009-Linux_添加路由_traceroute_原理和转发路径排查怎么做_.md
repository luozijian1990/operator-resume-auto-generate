# Linux 添加路由、traceroute 原理和转发路径排查怎么做？

# 题目：Linux 添加路由、traceroute 原理和转发路径排查怎么做？

## 面试官考察点

- 是否能用 ip route 添加和验证路由。
- 是否理解 traceroute 通过 TTL 递增发现路径。
- 是否能综合考虑延迟、丢包、MTU、防火墙和回程。

## 回答思路

1. 先给出 Linux 路由配置方法。
2. 再解释 traceroute 的 TTL/ICMP 原理。
3. 最后给出路径质量排查。

## 标准答案

Linux 路由可以通过 ip route add 添加，例如给某网段指定下一跳或出接口。路由是否生效要用 ip route get 目标地址验证实际选择，而不是只看配置文件。

traceroute 通过逐步增加 TTL 发送探测包，中间路由器 TTL 归零后返回 ICMP Time Exceeded，客户端据此得到每一跳。不同模式可用 UDP、ICMP 或 TCP，因此防火墙策略会影响结果，星号不一定代表业务流量失败。

转发路径排查除延迟和吞吐外，还要看丢包、抖动、MTU、队列、ACL、安全组、NAT、负载均衡、回程路由和应用端口。路径上的一跳 ICMP 丢包不一定等于转发丢包，要看后续跳和端到端表现。

## 简短回答

Linux 用 ip route 管理路由，用 ip route get 验证实际路径。traceroute 利用 TTL 递增和 ICMP 超时报文发现中间跳，但结果要结合防火墙和回程分析。

## 实战场景

traceroute 中间一跳 80% 丢包但终点无丢包，通常是该路由器限速 ICMP，不代表业务经过它时也丢包。

## 常见追问

### 追问 1：怎么临时添加静态路由？

ip route add 10.20.0.0/16 via 192.168.1.1 dev eth0。
### 追问 2：traceroute 星号说明什么？

可能是中间设备不回 ICMP、限速、过滤，也可能确实丢包，需要结合终点结果。
### 追问 3：路径排查为什么要看回程？

很多网络只保证去程可达，响应可能被错误路由或安全策略拦截。

## 易错点

- 用 route 老命令但不验证实际命中。
- 把 traceroute 星号直接等同故障点。
- 忽略 TCP 模式 traceroute 更贴近业务端口。

## 相关命令 / 配置 / 示例

```bash
ip route add 10.20.0.0/16 via 192.168.1.1 dev eth0
ip route get 10.20.1.10
traceroute 10.20.1.10
traceroute -T -p 443 10.20.1.10
mtr -rw 10.20.1.10
```
