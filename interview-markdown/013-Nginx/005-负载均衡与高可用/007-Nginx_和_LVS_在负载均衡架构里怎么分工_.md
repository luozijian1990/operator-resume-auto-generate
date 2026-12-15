# Nginx 和 LVS 在负载均衡架构里怎么分工？

# 题目：Nginx 和 LVS 在负载均衡架构里怎么分工？

## 面试官考察点

- 是否能准确说明"Nginx 与 LVS 的负载均衡差异"的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：LVS 工作在四层，按 IP/端口转发，不理解 HTTP Host、URI、Header。
- 是否能说清风险边界和验证方式：高可用架构常用 LVS/云 LB 承担 Nginx 节点前的 VIP 和故障摘除。

## 回答思路

1. 先区分 LVS 和 Nginx 的工作层级：LVS 是四层内核级转发，Nginx 主要是七层应用代理，各自擅长不同的流量规模和处理粒度。
2. 再讲典型的分层架构：云 SLB/LVS 在前承担入口 VIP 和四层分发，Nginx 集群在后负责域名路由、TLS、限流、缓存等七层策略。
3. 最后落到选型依据：大流量纯 TCP/UDP 分发用 LVS，需要 HTTP 层路由策略和可观测性的场景必须用 Nginx，常见是组合使用。

## 标准答案

LVS 是 Linux 内核层四层负载均衡，性能高、转发路径短，适合大流量 TCP/UDP 分发；Nginx 主要是七层 HTTP/HTTPS 入口，也能用 stream 做四层。两者常组合为 LVS/SLB 在前做四层 VIP，Nginx 集群在后做七层路由和策略。

生产环境回答时要把这个问题拆成几个可验证的点：

1. LVS 工作在四层，按 IP/端口转发，不理解 HTTP Host、URI、Header。
2. Nginx 七层能力强，可做域名、路径、Header、Cookie、缓存、限流和日志。
3. LVS 性能和吞吐强，但应用层可观测性和路由策略不如 Nginx。
4. 高可用架构常用 LVS/云 LB 承担 Nginx 节点前的 VIP 和故障摘除。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

LVS 是 Linux 内核层四层负载均衡，性能高、转发路径短，适合大流量 TCP/UDP 分发；Nginx 主要是七层 HTTP/HTTPS 入口，也能用 stream 做四层。两者常组合为 LVS/SLB 在前做四层 VIP，Nginx 集群在后做七层路由和策略。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

公网流量先到云 SLB，再分到多台 Nginx，Nginx 再按域名和路径转应用 upstream。SLB 解决入口 VIP HA，Nginx 解决七层策略。

## 常见追问

### 追问 1：LVS 能按 URL 转发吗？

不能。LVS 是四层负载均衡，不解析 HTTP URL。

### 追问 2：Nginx stream 能替代 LVS 吗？

小中规模可用，但超大流量和内核转发性能场景 LVS 更合适。

### 追问 3：为什么常把 Nginx 放 LVS 后面？

用 LVS/SLB 做入口高可用和四层分发，Nginx 专注七层策略。

## 易错点

- 把 LVS 和 Nginx 都说成同一层能力。
- 让 Nginx 单点承载所有入口，没有前置 HA。
- 在 LVS 层期待 Host/URI 级路由。

## 相关命令 / 配置 / 示例

```text
Client -> LVS/SLB(VIP:443) -> Nginx Nodes -> App upstream
```

```bash
ipvsadm -Ln        # LVS 环境查看规则
nginx -T | grep upstream -n
```
