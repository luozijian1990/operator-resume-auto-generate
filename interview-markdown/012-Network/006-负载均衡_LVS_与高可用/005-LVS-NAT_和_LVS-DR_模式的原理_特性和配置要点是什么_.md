# LVS-NAT 和 LVS-DR 模式的原理、特性和配置要点是什么？

# 题目：LVS-NAT 和 LVS-DR 模式的原理、特性和配置要点是什么？

## 面试官考察点

- 是否能区分 NAT 模式和 DR 模式的转发路径。
- 是否理解 DR 模式回包绕过 Director 和 ARP 抑制要求。
- 是否能说明两种模式的优缺点和适用场景。

## 回答思路

1. 先讲 LVS-NAT 请求和响应都过 Director。
2. 再讲 LVS-DR 只改二层 MAC，响应直接回客户端。
3. 最后给出配置和排障关键点。

## 标准答案

LVS-NAT 模式中，Director 对请求做 DNAT 转发给 Real Server，响应再回到 Director 做反向转换后返回客户端。它网络要求简单，Real Server 可在私网，但 Director 同时承载进出流量，容易成为瓶颈。

LVS-DR 模式中，Director 接收访问 VIP 的请求，只修改二层目的 MAC 转给 Real Server，IP 层目的地址仍是 VIP。Real Server 也配置 VIP 在 lo 上并抑制 ARP，对客户端响应直接从后端返回，不经过 Director，性能更好。

DR 模式要求 Director 和 Real Server 在同一二层网络或满足二层可达，且必须处理 ARP 问题，否则 Real Server 可能直接响应 VIP 的 ARP，导致流量绕过 Director。

## 简短回答

LVS-NAT 请求响应都经 Director，简单但入口可能成瓶颈；LVS-DR 请求经 Director，响应由 Real Server 直回，性能高但要求二层和 ARP 配置正确。

## 实战场景

DR 模式上线后流量偶尔绕过 LVS，发现 Real Server 对 VIP ARP 响应，需配置 arp_ignore/arp_announce 并把 VIP 绑到 lo。

## 常见追问

### 追问 1：DR 模式为什么性能高？

响应大流量不经过 Director，Director 只处理入方向调度。
### 追问 2：NAT 模式后端网关怎么配？

Real Server 默认网关通常指向 Director 或保证回包经过 Director。
### 追问 3：DR 模式能跨三层吗？

传统 DR 依赖二层 MAC 改写，通常要求同二层，跨三层要额外设计。

## 易错点

- DR 模式忘记 Real Server 配 VIP。
- Real Server 没做 ARP 抑制。
- NAT 模式回程不经过 Director 导致连接失败。

## 相关命令 / 配置 / 示例

```bash
ipvsadm -A -t <VIP>:80 -s rr
ipvsadm -a -t <VIP>:80 -r <RIP>:80 -g   # DR
ipvsadm -a -t <VIP>:80 -r <RIP>:80 -m   # NAT
sysctl -w net.ipv4.conf.all.arp_ignore=1 net.ipv4.conf.all.arp_announce=2
```
