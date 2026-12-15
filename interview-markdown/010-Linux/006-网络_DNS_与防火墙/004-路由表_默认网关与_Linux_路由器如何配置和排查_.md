# 路由表、默认网关与 Linux 路由器如何配置和排查？

# 题目：路由表、默认网关与 Linux 路由器如何配置和排查？

## 面试官考察点

- 是否理解路由表决定报文下一跳、出口接口和源地址选择。
- 是否能解释默认网关、metric、多出口、策略路由和回程路由。
- 是否知道 Linux 做路由器时需要 IP forwarding、FORWARD 链和 NAT/路由同时成立。

## 回答思路

1. 先用 `ip route show` 和 `ip route get` 解释当前主机如何选路。
2. 再说明跨网段访问必须正向路径、策略放行、服务监听和回程路径都成立。
3. 最后说明 Linux 网关需要开启转发、配置路由、防火墙和 NAT，并谨慎变更。

## 标准答案

路由表是内核用于决定报文发往哪里的表。`ip route show` 中常见字段包括目标网段、`via` 下一跳、`dev` 出口接口、`src` 首选源地址和 `metric` 优先级。`default via 192.168.1.1 dev eth0` 表示没有更精确路由时走默认网关。Linux 按最长前缀匹配优先，再看 metric；所以一条 `10.0.0.0/24` 路由会优先于 default route。`ip route get <dst>` 是排查选路最直接的命令，它能显示到目标地址会走哪个网关、接口和源地址。

系统技术上可以有多个默认网关，但生产中要谨慎。多出口机器如果只堆多个 default route，容易出现请求从 A 口出去、响应从 B 口回来，连接状态、防火墙和上游设备都可能不匹配。更稳妥的是用 metric 做主备，或用 `ip rule` 加多路由表实现源地址、业务网段、标记流量的策略路由。跨网段访问时，不仅 A 到 B 的路由要通，B 到 A 的回程路由也要通；如果中间做了 SNAT，回程会回到 NAT 网关，否则对端可能把响应发到错误网关。

把 Linux 服务器变成路由器至少要满足四件事：接口分别接入不同网段；开启内核转发 `net.ipv4.ip_forward=1`；有到各网段的路由；防火墙允许 FORWARD 流量。如果内网主机要通过它访问外网，还需要在出口做 SNAT/MASQUERADE。iptables 环境常见规则是 `iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE`，但这只是 NAT，仍要看 filter 表 FORWARD 链、回程路由和 conntrack 状态。

网络访问题不能只看 ping。一个完整路径要确认 DNS 解析、A 侧路由、中间防火墙/安全组/ACL、B 侧监听地址和端口、B 侧主机防火墙、回程路由、NAT 状态。实际排查用 `nc -vz <ip> <port>` 验证 TCP 端口，用 `ss -lntp` 看服务端监听，用 `tcpdump` 在 A、网关、B 同时抓包判断包在哪段消失。

## 简短回答

路由表决定目标网段走哪个下一跳和接口，默认网关是兜底路由。跨网段访问要同时保证正向路由、策略放行、服务监听和回程路由。Linux 做路由器要开启 `ip_forward`，配置路由，放行 FORWARD，必要时做 SNAT/DNAT。

## 实战场景

用户 A 访问用户 B 的 8443 端口失败。A 侧 `ip route get <B_IP>` 走正确网关，B 侧 `ss -lntp` 显示服务监听 `0.0.0.0:8443`，但网关抓包看到请求进来后没有转发。检查 `iptables -S FORWARD` 发现默认 DROP 且无放行规则，补齐策略并确认 B 的回程路由后恢复。

## 常见追问

### 追问 1：为什么跨网段一定要看回程路由？

TCP 连接需要双向报文。请求能到达服务端只证明正向路径存在，响应如果走错网关、源地址未被 SNAT 或被防火墙拦截，客户端仍会超时。

### 追问 2：多个默认网关什么时候合理？

主备出口可用不同 metric；多运营商、多源地址或多业务出口更适合策略路由。多个等价默认网关需要明确 ECMP、会话保持和防火墙状态影响。

### 追问 3：Linux 网关只加 NAT 规则为什么仍然不通？

可能没开启 `ip_forward`，FORWARD 链被 DROP，内网主机默认网关不是这台 Linux，目标服务未监听，或回程路径绕开 NAT 网关。

## 易错点

- 把默认网关写错到非同网段地址。
- 只关注 A 到 B，不检查 B 到 A 的响应路径。
- 在线修改默认路由前没有保留旧路由和控制台入口。

## 相关命令 / 配置 / 示例

```bash
ip route show
ip route get <DST_IP>
ip rule show
sysctl net.ipv4.ip_forward
iptables -S FORWARD
iptables -t nat -S
firewall-cmd --list-all
nc -vz <DST_IP> <PORT>
ss -lntp
tcpdump -i any -nn host <DST_IP>
tracepath <DST_IP>
```
