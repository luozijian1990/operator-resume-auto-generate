# 公网地址、DHCP 分配流程和多 DHCP 场景怎么解释？

# 题目：公网地址、DHCP 分配流程和多 DHCP 场景怎么解释？

## 面试官考察点

- 是否能说明公网地址和私有地址的路由边界。
- 是否掌握 DHCP Discover/Offer/Request/Ack 流程。
- 是否知道同一二层域多个 DHCP 服务会导致地址、网关和 DNS 混乱。

## 回答思路

1. 先说明公网 IP 的用途和暴露风险。
2. 再按 DORA 四步描述 DHCP 获取租约。
3. 最后说明多 DHCP 的可用设计和误配置排查。

## 标准答案

公网 IP 是全球可路由地址，适合对外暴露入口、NAT 网关、VPN 网关、权威 DNS、负载均衡公网地址等场景。它带来可达性，也带来攻击面，所以生产上通常只把公网地址放在边界设备或云 LB 上，业务主机保持私网。

DHCP 用广播启动租约流程：客户端发 Discover，服务器回 Offer，客户端选择一个 Offer 后发 Request，服务器 Ack 后下发 IP、掩码、网关、DNS、租期等选项。续租时客户端会在租期中途尝试单播 Request，失败后再进入重新获取流程。

同一广播域可以有两个 DHCP 服务器，但必须有明确设计，例如主备、地址池不重叠、不同 VLAN 使用 relay。未规划的多 DHCP 会造成部分机器拿到错误网关或 DNS，表现为偶发网络不通、跨网段失败或解析异常。

## 简短回答

公网 IP 用于互联网可路由入口；DHCP 通过 Discover、Offer、Request、Ack 下发地址和网络参数。多 DHCP 可以存在，但地址池和策略必须受控。

## 实战场景

办公网一部分机器拿到 192.168.1.1 网关，另一部分拿到测试路由器的 192.168.1.254，通常就是私接 DHCP 或地址池冲突。

## 常见追问

### 追问 1：DHCP relay 的作用是什么？

把客户端广播请求转发到三层外的 DHCP 服务器，常用于多个 VLAN 统一分配地址。
### 追问 2：公网 IP 应该直接绑在业务服务器上吗？

不一定，生产更常见做法是公网在 LB、NAT 或防火墙边界，业务服务器只用私网。
### 追问 3：DHCP 分配了地址但不能上网看哪里？

看租约里的网关、DNS、掩码、路由和是否拿到了错误地址池。

## 易错点

- 认为 DHCP 只分配 IP，不包含网关和 DNS。
- 在同一 VLAN 私自启动 DHCP 服务。
- 公网地址直接暴露管理端口，缺少访问控制。

## 相关命令 / 配置 / 示例

```bash
ip addr
ip route
grep -i dhcp /var/log/system.log 2>/dev/null || journalctl -u NetworkManager --no-pager
sudo tcpdump -ni eth0 'udp port 67 or udp port 68'
```
