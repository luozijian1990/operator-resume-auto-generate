# 生产中如何配置和观察 TCP 握手、挥手与 TIME_WAIT？

# 题目：生产中如何配置和观察 TCP 握手、挥手与 TIME_WAIT？

## 面试官考察点

- 是否能把协议状态和 Linux 内核参数联系起来。
- 是否知道主动关闭方更容易积累 TIME_WAIT。
- 是否能区分参数优化和应用连接池治理。

## 回答思路

1. 先说明状态观察方法。
2. 再解释 TIME_WAIT、CLOSE_WAIT、FIN_WAIT 的常见含义。
3. 最后给出谨慎调参和架构优化。

## 标准答案

生产先用 ss 观察状态分布。SYN_SENT 多常见于目标不可达或防火墙丢包，SYN_RECV 多可能是服务端半连接压力，ESTAB 多要结合业务，TIME_WAIT 多通常在主动关闭或短连接侧，CLOSE_WAIT 多说明本端应用没有及时 close。

TIME_WAIT 等待 2MSL 是为了让旧报文过期并保证最后 ACK 有机会重传。它不是错误，但短连接高 QPS、客户端主动关闭、NAT 端口耗尽时会造成资源压力。优先使用连接池、HTTP keep-alive、合理超时和负载均衡复用。

内核参数如 somaxconn、tcp_max_syn_backlog、端口范围可以调，但不能替代应用治理。尤其不要随意启用有风险的旧参数或把 TIME_WAIT 粗暴压到极低。

## 简短回答

用 ss 看 TCP 状态分布：TIME_WAIT 常在主动关闭方，CLOSE_WAIT 常是应用未关闭。优化优先做连接复用、超时和队列，再谨慎调内核参数。

## 实战场景

服务端 CLOSE_WAIT 数量持续上升，通常不是网络问题，而是应用收到 FIN 后没有关闭 socket。

## 常见追问

### 追问 1：TIME_WAIT 为什么是 2MSL？

为了让双向路径上的旧报文过期，并允许最后 ACK 丢失时对端重发 FIN。
### 追问 2：CLOSE_WAIT 多怎么处理？

查应用代码、连接池和线程阻塞，确保读到 EOF 后及时 close。
### 追问 3：短连接端口耗尽怎么办？

扩大临时端口范围、复用连接、降低主动关闭压力，并检查 NAT/LB 端口池。

## 易错点

- 把 CLOSE_WAIT 当成内核参数问题。
- 未确认主动关闭方就调 TIME_WAIT。
- 只调 backlog，不看应用 accept 能力。

## 相关命令 / 配置 / 示例

```bash
ss -s
ss -tan state close-wait
ss -tan state time-wait
sysctl net.ipv4.ip_local_port_range net.core.somaxconn net.ipv4.tcp_max_syn_backlog
```
