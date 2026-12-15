# veth、bridge、iptables 和 namespace 如何实现 Docker 网络？

# 题目：veth、bridge、iptables 和 namespace 如何实现 Docker 网络？

## 面试官考察点

- 是否能把容器网络路径拆成 network namespace、veth pair、Linux bridge 和 NAT 规则。
- 是否理解 Docker 使用 CNM，并由 libnetwork 实现网络控制和驱动管理。
- 是否能用系统命令验证容器网卡、网桥、端口发布和规则链路。

## 回答思路

1. 从容器 network namespace 讲起，说明容器看到自己的网卡、路由表和端口空间。
2. 解释 veth pair 如何连接容器和宿主机 bridge，以及 iptables/nftables 如何做 NAT 与端口发布。
3. 补充 CNM/libnetwork 的位置，并给出从容器到宿主机再到外部的验证命令。

## 标准答案

Docker bridge 网络的底层可以理解成“隔离网络栈 + 虚拟网线 + 软件交换机 + 转发规则”。容器启动后拥有独立 network namespace，里面有自己的 `eth0`、IP、路由表和端口空间。Docker 创建一对 veth，一端放进容器命名空间作为 `eth0`，另一端留在宿主机并接入 `docker0` 或用户自定义 bridge。这个 bridge 像软件交换机，负责同一网络内容器之间的二层转发。

容器访问外网时，数据包从容器 `eth0` 经 veth 到宿主机 bridge，再从宿主机网卡出去；源地址通常由 iptables/nftables 做 MASQUERADE。外部访问容器时，如果配置了 `-p`，Docker 会创建 DNAT/转发规则，把宿主机端口流量转到容器 IP 和容器端口。应用是否监听正确地址仍然是最终能否访问的关键。

从模型上看，Docker 使用 CNM（Container Network Model），实现主要是 libnetwork。CNM 关心 network、endpoint、sandbox 等对象；libnetwork 负责创建网络对象、连接端点、调用 bridge/overlay 等驱动，并提供服务发现、入口负载均衡等能力。排障时既要看 Docker 对象，也要能回到 Linux 视角看 namespace、veth、bridge 和 NAT。

## 简短回答

容器有独立 network namespace；veth pair 像虚拟网线把容器接到宿主机 bridge；bridge 负责同网络转发；iptables/nftables 负责 NAT 和端口发布。Docker 的 CNM/libnetwork 在上层管理这些对象和驱动。

## 实战场景

外部访问 `host:8080` 失败，但容器内服务正常。排障时先看 `docker inspect` 的端口映射，再进容器看 `ip addr` 和 `ss -lntp`，宿主机看 bridge 接口和 NAT 规则，最终发现服务只监听容器 loopback。

## 常见追问

### 追问 1：veth pair 的两端分别在哪里？

一端在容器 network namespace 内，通常叫 `eth0`；另一端在宿主机 namespace 中，连接到 Docker bridge。

### 追问 2：容器访问外网为什么源 IP 会变？

bridge 模式下容器私有地址通常不可在外部网络路由，宿主机会通过 MASQUERADE/SNAT 把源地址转换为宿主机地址。

### 追问 3：CNM 和 CNI 是同一个东西吗？

不是。Docker 传统网络模型是 CNM，libnetwork 是其实现；Kubernetes 更常见的是 CNI 插件模型，两者抽象和配置方式不同。

## 易错点

- 只会 `docker network inspect`，不会从宿主机 bridge 和 NAT 规则交叉验证。
- 误以为 ping 通就代表业务端口一定通。
- 混淆 Docker CNM/libnetwork 和 Kubernetes CNI。

## 相关命令 / 配置 / 示例

```bash
docker run -d --name net-demo -p 8080:80 nginx:1.25
docker exec net-demo ip addr
docker exec net-demo ip route
ip link show type bridge
docker inspect net-demo --format '{{json .NetworkSettings.Networks}}'
iptables -t nat -S | grep DOCKER || true
```
