# Linux 服务器网络不通、丢包和网络慢应该如何分层排查？

# 题目：Linux 服务器网络不通、丢包和网络慢应该如何分层排查？

## 面试官考察点

- 是否能建立从本机到对端的分层排查路径。
- 是否能区分不通、丢包、慢请求三类现象。
- 是否能用 mtr、tcpdump、ss、curl 定位瓶颈。

## 回答思路

1. 先确认问题范围和复现目标。
2. 再按本机、网关、DNS、路由、端口、应用逐层排查。
3. 最后针对丢包和慢请求补充指标。

## 标准答案

网络不通先明确是单目标、单端口、单网段、单机还是全局。然后看本机链路、IP、路由、DNS、网关 ARP、防火墙、安全组、目标监听和回程路径。每一步都要记录目标 IP 和命令结果。

丢包要区分 ICMP 探测丢包和真实业务丢包，用 mtr 看趋势，用 tcpdump 看重传和缺口，用 ip -s link 看网卡错误，用 ethtool 看物理层和驱动。网络慢要拆 DNS、建连、TLS、TTFB、下载时间，再看 RTT、重传、窗口和服务端处理。

生产排查要两端同时观察，客户端看到超时不代表服务端没收到。必要时在客户端、服务端和中间 LB 同时抓包，对比 SYN、SYN-ACK、ACK 和应用响应。

## 简短回答

Linux 网络问题按链路、地址、路由、DNS、端口、防火墙、应用和回程分层排查。丢包看 mtr/tcpdump/网卡错误，慢请求拆 DNS、连接、TLS、TTFB。

## 实战场景

客户端 curl 超时，服务端 tcpdump 能看到请求但没有响应包，说明问题可能在应用处理或本机回包路径，而不是入口网络。

## 常见追问

### 追问 1：丢包只用 ping 判断够吗？

不够，ICMP 可能被限速，要结合 mtr、业务端口抓包和 TCP 重传。
### 追问 2：网络慢怎么拆时间？

用 curl -w 拆 DNS、connect、TLS、TTFB、total。
### 追问 3：为什么要两端抓包？

能判断包是否到达、是否返回、在哪一段丢失。

## 易错点

- 没有明确目标 IP 和端口就泛泛排查。
- 只在客户端看现象，不看服务端。
- 把应用慢当网络慢，或反过来。

## 相关命令 / 配置 / 示例

```bash
ip addr; ip route
mtr -rw <target>
nc -vz <target> 443
curl -w 'dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}
' -o /dev/null -s https://<target>/
sudo tcpdump -ni eth0 'host <target> and (tcp or icmp)'
```
