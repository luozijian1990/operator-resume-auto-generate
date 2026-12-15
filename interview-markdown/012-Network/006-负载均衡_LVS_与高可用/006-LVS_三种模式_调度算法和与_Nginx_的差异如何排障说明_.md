# LVS 三种模式、调度算法和与 Nginx 的差异如何排障说明？

# 题目：LVS 三种模式、调度算法和与 Nginx 的差异如何排障说明？

## 面试官考察点

- 是否能比较 NAT、DR、TUN 三种 LVS 模式。
- 是否知道调度算法对连接分布的影响。
- 是否能说明 LVS 和 Nginx 的层次差异。

## 回答思路

1. 先比较三种模式的数据路径。
2. 再解释算法指标。
3. 最后对比 LVS 与 Nginx/HAProxy。

## 标准答案

LVS-NAT 修改地址，请求响应都过 Director；LVS-DR 修改二层 MAC，响应直回；LVS-TUN 通过 IPIP 隧道封装把请求送到 Real Server，响应直回，适合跨机房但要求后端支持隧道和 VIP。

调度算法决定新连接如何分配。轮询适合能力相近且连接短的后端，加权轮询适合性能不同，最少连接适合长连接，源地址哈希适合简单会话保持。排障时要看连接数、活跃连接、非活跃连接和后端权重。

LVS 是四层高性能连接调度，Nginx 是七层代理，能看 Host、Path、Header，能做缓存、压缩、TLS 和复杂路由。两者常组合：LVS 做四层入口，Nginx 做七层。

## 简短回答

LVS NAT/DR/TUN 差异在地址转换和回包路径。LVS 是四层连接调度，Nginx 是七层代理，算法选择要匹配连接特征。

## 实战场景

后端连接分布不均，发现业务是长连接而算法用 rr，应考虑 lc/wlc 或按源地址哈希。

## 常见追问

### 追问 1：TUN 模式适合什么？

适合后端跨三层或跨地域，响应直回，但需要 Real Server 支持隧道。
### 追问 2：LVS 能替代 Nginx 吗？

不能完全替代，LVS 不做七层路由、缓存和 HTTP 处理。
### 追问 3：怎么判断后端是否被摘除？

看 ipvsadm 统计、Keepalived 日志、健康检查和后端连接。

## 易错点

- 只比较性能，不比较协议层能力。
- 长连接场景继续用简单轮询。
- 排障不看 active/inactive 连接统计。

## 相关命令 / 配置 / 示例

```bash
ipvsadm -Ln --stats --rate
watch -n1 ipvsadm -Ln --stats
journalctl -u keepalived --since '30 min ago'
curl -I http://<VIP>/
```
