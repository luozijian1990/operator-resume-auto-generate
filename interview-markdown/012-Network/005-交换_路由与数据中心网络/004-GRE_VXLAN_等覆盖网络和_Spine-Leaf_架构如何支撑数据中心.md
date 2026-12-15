# GRE、VXLAN 等覆盖网络和 Spine-Leaf 架构如何支撑数据中心网络？

# 题目：GRE、VXLAN 等覆盖网络和 Spine-Leaf 架构如何支撑数据中心网络？

## 面试官考察点

- 是否理解 Overlay 在 Underlay 之上封装租户网络。
- 是否能区分 GRE 和 VXLAN 的封装特点。
- 是否知道 Spine-Leaf 提供可扩展的东西向带宽。

## 回答思路

1. 先说明 Underlay 和 Overlay。
2. 再对比 GRE、VXLAN 和隧道开销。
3. 最后讲 Spine-Leaf 的路径和运维关注点。

## 标准答案

覆盖网络是在已有三层 Underlay 上再封装一层逻辑网络，让不同租户、VPC 或容器网络可以拥有独立地址空间。GRE 是通用三层隧道封装，简单但租户标识能力有限；VXLAN 在 UDP 上封装二层帧，通过 VNI 提供大规模二层逻辑网络。

Overlay 会增加头部开销，因此 MTU、MSS、ECMP 哈希、隧道端点 VTEP 和安全策略都要一起规划。VXLAN 常用于云网络和 Kubernetes CNI，数据平面可能由 OVS、内核或硬件卸载承担。

Spine-Leaf 是数据中心常见 Clos 架构，Leaf 接服务器，Spine 连接所有 Leaf，任意 Leaf 间等价多路径，适合东西向流量和横向扩展。排障要同时看 Underlay 路由和 Overlay 隧道。

## 简短回答

Overlay 用 GRE/VXLAN 等隧道在 Underlay 上构建逻辑网络。Spine-Leaf 通过 Leaf 到 Spine 的 ECMP 提供可扩展东西向带宽。

## 实战场景

容器跨节点不通但节点互 ping 正常，可能是 VXLAN 端口、防火墙、VTEP 或 MTU 问题，而不是 Underlay 完全断。

## 常见追问

### 追问 1：VXLAN 默认使用什么端口？

常见 UDP 4789，但不同实现可配置。
### 追问 2：Overlay 会影响 MTU 吗？

会，封装头会减少有效载荷，需要增大 Underlay MTU 或做 MSS 调整。
### 追问 3：Spine-Leaf 为什么适合数据中心？

路径规则、可横向扩展、ECMP 友好，能承载大量东西向流量。

## 易错点

- 只排 Overlay，不看 Underlay 路由。
- 隧道上线忘记 MTU 和防火墙 UDP 端口。
- 认为 Spine 之间必须互联，破坏标准 Clos 模型。

## 相关命令 / 配置 / 示例

```bash
ip link show type vxlan
bridge fdb show | grep dst
ip route show
sudo tcpdump -ni eth0 'udp port 4789 or proto gre'
tracepath 10.244.1.10
```
