# VPN 和 IPSec 如何工作，运维要排查哪些隧道问题？

# 题目：VPN 和 IPSec 如何工作，运维要排查哪些隧道问题？

## 面试官考察点

- 是否理解 VPN 是在不可信网络上构建受保护通道。
- 是否知道 IPSec 的 AH/ESP、传输模式和隧道模式。
- 是否能排查协商、路由、NAT-T、MTU 和策略问题。

## 回答思路

1. 先定义 VPN 的目标。
2. 再解释 IPSec 组件和模式。
3. 最后给出站点到站点排障链路。

## 标准答案

VPN 通过加密、认证和隧道封装，把远程用户或站点接入到私有网络。常见有 IPSec VPN、SSL VPN、WireGuard、OpenVPN 等，核心都是身份认证、密钥协商、加密传输和路由接入。

IPSec 包括 IKE 协商和 ESP/AH 数据保护。AH 提供认证但不加密且 NAT 兼容性差，ESP 更常用，可提供加密和完整性。隧道模式会封装整个原始 IP 包，适合站点到站点；传输模式保护上层载荷，较少用于普通站点互联。

排障 IPSec 要看两阶段协商、预共享密钥或证书、加密套件、感兴趣流、路由、NAT-T UDP 4500、ESP 协议、MTU/MSS、对端公网 IP 和防火墙策略。

## 简短回答

VPN 在公网之上建立认证和加密通道。IPSec 常用 IKE 协商和 ESP 隧道模式，排障重点是协商参数、路由、NAT-T、防火墙和 MTU。

## 实战场景

VPN 能建立但大文件传输失败，小包 ping 通，常见是隧道封装导致 MTU/MSS 问题。

## 常见追问

### 追问 1：IPSec 需要放行哪些流量？

常见 IKE UDP 500、NAT-T UDP 4500，以及 ESP 协议 50，具体看设备模式。
### 追问 2：SSL VPN 和 IPSec VPN 区别？

SSL VPN 常用于远程用户应用接入，IPSec 常用于站点互联和网络层接入。
### 追问 3：感兴趣流是什么？

定义哪些源目网段流量进入 IPSec 隧道的策略。

## 易错点

- VPN 建立成功就认为业务一定通。
- 忘记 NAT-T 和 ESP 被防火墙拦截。
- 隧道 MTU 不调导致大包黑洞。

## 相关命令 / 配置 / 示例

```bash
ip route show
ping -M do -s 1400 <remote-ip>
sudo tcpdump -ni eth0 'udp port 500 or udp port 4500 or proto 50'
traceroute <remote-ip>
```
