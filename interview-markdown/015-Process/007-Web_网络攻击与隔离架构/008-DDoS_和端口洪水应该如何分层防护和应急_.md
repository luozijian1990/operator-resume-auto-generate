# DDoS 和端口洪水应该如何分层防护和应急？

# 题目：DDoS 和端口洪水应该如何分层防护和应急？

## 面试官考察点

- 是否能区分容量型 DDoS、协议型攻击、应用层耗尽和单端口洪水。
- 是否能说明本地限流、CDN/清洗、Anycast、黑洞和业务降级的分层关系。
- 是否能在应急中用指标判断瓶颈位于带宽、连接表、CPU 还是应用线程。

## 回答思路

1. 先按攻击流量形态说明 DDoS 与端口洪水如何让服务不可用。
2. 再从网络入口、负载均衡、主机内核、应用限流和第三方清洗分层防护。
3. 最后给出应急观测项、封禁策略、降级方案和复盘改进。

## 标准答案

DDoS 是分布式流量或请求消耗带宽、连接、CPU、内存、线程池或后端依赖的攻击。端口洪水是向目标端口大量发送连接或包，耗尽网络或服务资源。

防护要分层：运营商/云清洗抗大流量，边缘限速和黑白名单，WAF/四层 LB 过滤异常请求，应用层限流、排队、熔断和缓存保护后端。

Linux 上要关注 SYN backlog、连接状态、socket 队列、CPU softirq、网卡丢包、进程线程和 FD。只扩容应用可能无法解决带宽或内核队列耗尽。

排查和验证要回到运行时证据：入口日志、进程监听端口、出站连接、防火墙策略、异常请求和补丁版本都要能被检查。

来源题覆盖的问法包括：什么是DDoS攻击？如何应对它？；什么是端口洪水？。最终回答要把这些问法合并成一个生产视角，既说明概念，也说明落地、验证和风险控制。

## 简短回答

DDoS 防御的关键在分层——每一层堵不同的攻击。大流量攻击（几百 Gbps）靠云清洗和 Anycast 在运营商层面就洗干净了。SYN flood 这类协议攻击靠 Linux 内核的 syncookies 和增大 backlog 扛。HTTP Slowloris 这类应用层慢速攻击靠反向代理（Nginx）的限流和超时配置。最后一层是业务降级：关闭非核心功能、启静态页、限流放行核心用户。应急时先判断瓶颈在哪——带宽满了看流量监控、连接表满了看 conntrack、CPU 满了看 softirq——不同瓶颈应对手段完全不同，别一上来就加机器。

## 实战场景

公网 API 的 443 端口连接数暴涨时，先确认带宽、SYN 队列和后端线程池，再启用清洗、CDN 缓存、限流和非核心接口降级。

## 常见追问

### 追问 1：SYN flood 攻击下，哪些 Linux 内核参数需要调整，调整的副作用是什么？

net.core.somaxconn 增加 SYN 队列长度会占用更多内存；net.ipv4.tcp_syncookies=1 开启后绕过 SYN 队列，但在高负载下会丢失部分 TCP 选项（如窗口缩放、SACK）；net.ipv4.tcp_synack_retries 减少重试次数能快速释放半连接但可能影响高延迟合法客户端；net.netfilter.nf_conntrack_max 增大连接跟踪表会增加内存和 CPU 开销。调整需要结合监控逐步调优。

### 追问 2：应用层 DDoS（如 HTTP Slowloris）和网络层 DDoS 的检测特征有什么不同？

网络层 DDoS 表现为包量、流量带宽和连接数突增，源 IP 可能分散，可以通过 NetFlow/sFlow 快速发现。应用层 DDoS 连接数和带宽可能都不高，但表现为慢速请求、慢速读取、少量请求消耗大量后端资源（如复杂搜索、大文件导出）。检测要看请求耗时分布、应用线程池饱和度、慢请求比例和错误率变化趋势。

### 追问 3：云清洗和本地抗 D 如何联动，切换过程中如何保证业务不中断？

日常流量通过云清洗服务，利用 BGP 宣告或 DNS 将流量引入清洗中心，过滤后回源。本地保留基础抗 D 能力（如限速、SYN cookie）做兜底。切换前确保真实源站 IP 不暴露且清洗策略与业务配置同步。关键是要定期演练：模拟攻击触发清洗到回源到解封的全流程，确认延时、丢包和业务可用性，验证切换过程不出现大面积中断。

## 易错点

- 只在服务器上加 iptables 限流，忽略链路带宽已经被打满的场景。
- 不区分真实高峰和攻击流量，封禁策略误伤核心客户。
- 没有提前准备清洗服务接入、DNS 切换、降级开关和演练流程。

## 相关命令 / 配置 / 示例

```bash
# Check kernel TCP stats for SYN flood and socket queue overflow indicators
netstat -s | grep -iE 'SYN|flood|overflow|pruned|ListenOverflows|ListenDrops'

# Apply iptables rate-limit on a service port (25 conn/s burst 50, drop excess)
iptables -A INPUT -p tcp --dport 443 -m limit --limit 25/s --limit-burst 50 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j DROP

# Count concurrent half-open connections per source IP (SYN flood indicator)
ss -tan state syn-recv | awk '{print $5}' | cut -d: -f1 | sort | uniq -c | sort -rn | head -20
```
