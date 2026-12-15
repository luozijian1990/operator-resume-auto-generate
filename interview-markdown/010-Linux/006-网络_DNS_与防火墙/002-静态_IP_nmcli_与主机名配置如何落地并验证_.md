# 静态 IP、nmcli 与主机名配置如何落地并验证？

# 题目：静态 IP、nmcli 与主机名配置如何落地并验证？

## 面试官考察点

- 是否能说清静态 IP 需要同时配置地址、前缀、默认网关、DNS 和连接管理工具。
- 是否知道 NetworkManager、network-scripts、netplan、`/etc/resolv.conf` 之间的边界。
- 是否能在远程主机上低风险修改网络配置，并用路由、DNS 和端口连通性验证结果。

## 回答思路

1. 先识别当前网络后端和连接名：`ip addr`、`ip route`、`nmcli con show`、`resolvectl status`。
2. 再配置 IP、网关、DNS、自动连接和主机名，避免混用多套网络管理工具。
3. 最后验证本机地址、默认路由、DNS 解析、目标端口和回滚路径。

## 标准答案

静态 IP 是给某个网络接口固定 IPv4/IPv6 地址、子网前缀、默认网关和 DNS，而不是依赖 DHCP 动态分配。生产服务器常用静态地址，因为监控、访问控制、DNS 记录、负载均衡后端和故障定位都依赖稳定 IP。配置前必须先确认接口名和当前管理组件：`ip addr show` 看接口和地址，`ip route show` 看默认路由，`nmcli device status` 和 `nmcli con show` 看 NetworkManager 连接，Ubuntu 还可能由 netplan 生成配置，老 RHEL/CentOS 可能使用 `/etc/sysconfig/network-scripts/ifcfg-*`。

在 NetworkManager 环境中，典型流程是找到连接名后修改连接属性。比如连接名是 `System ens5`，可以设置 `ipv4.addresses 192.168.1.100/24`、`ipv4.gateway 192.168.1.1`、`ipv4.dns "8.8.8.8 1.1.1.1"`、`ipv4.method manual`，再 `nmcli con up "System ens5"` 生效。DNS 修改后不要只看 `/etc/resolv.conf`，因为它可能由 NetworkManager 或 systemd-resolved 生成；还要用 `nmcli -f ipv4.dns con show`、`resolvectl status`、`dig` 和 `getent hosts` 验证系统解析链路。

主机名和 IP 配置是两件事。永久主机名可用 `hostnamectl set-hostname app01` 或检查 `/etc/hostname`；本机名称解析可能还涉及 `/etc/hosts`。如果应用配置里使用主机名访问本机服务，要确认 `getent hosts $(hostname)` 返回的地址符合预期，避免把主机名解析到 `127.0.1.1` 或旧 IP。

远程修改网络配置风险很高。变更前要保存当前 `ip addr`、`ip route`、`nmcli con show`、DNS 配置和控制台入口；确认新 IP 不冲突、前缀和网关同网段、默认路由 metric 合理、DNS 可达。变更后用 `ip route get <gateway_or_target>` 看选路，用 `ping` 或 `nc -vz` 验证网关和业务端口，用 `dig` 验证 DNS。不要在同一台远程机器上同时删除旧连接、改默认路由和重启网络服务，除非有控制台或自动回滚。

## 简短回答

静态 IP 要同时配置地址、前缀、网关、DNS 和连接自动启用。NetworkManager 环境优先用 `nmcli con mod`，Ubuntu/netplan 和老 network-scripts 要按各自工具配置。改完用 `ip addr`、`ip route`、`resolvectl status`、`dig`、`nc -vz` 验证，不要只看配置文件。

## 实战场景

一台新服务器从 DHCP 切静态 IP 后无法访问外网。`ip addr` 显示地址正确，但 `ip route` 没有 default route，`dig` 也失败。补齐 `ipv4.gateway` 和 `ipv4.dns` 后重新激活连接，`ip route get 8.8.8.8` 命中正确网关，`dig example.com` 和 `nc -vz gateway 22` 正常。

## 常见追问

### 追问 1：为什么手工改 `/etc/resolv.conf` 后很快又被覆盖？

很多系统的 `/etc/resolv.conf` 由 NetworkManager、systemd-resolved、dhclient 或容器运行时生成。应修改对应管理组件，例如 `nmcli con mod ... ipv4.dns` 或 resolved/netplan 配置。

### 追问 2：多个默认网关会有什么问题？

Linux 可以有多个 default route，但要靠 metric 或策略路由控制优先级。随意配置多个等价默认路由可能造成出入口不一致、回程异常和连接时好时坏。

### 追问 3：远程改 IP 前最重要的保护动作是什么？

确认带外控制台或自动回滚可用，保留当前会话，记录旧配置，并尽量用新增或修改连接后短暂激活验证，而不是先删除原连接。

## 易错点

- 混用 netplan、NetworkManager 和 network-scripts，导致配置互相覆盖。
- 只配置 IP 地址，忘记默认网关、DNS、route metric 或 `ipv4.method manual`。
- 远程重启网络服务前没有控制台和回滚，导致机器失联。

## 相关命令 / 配置 / 示例

```bash
ip addr show
ip route show
ip route get 8.8.8.8
nmcli device status
nmcli con show
nmcli con mod "System ens5" ipv4.addresses 192.168.1.100/24
nmcli con mod "System ens5" ipv4.gateway 192.168.1.1
nmcli con mod "System ens5" ipv4.dns "8.8.8.8 1.1.1.1"
nmcli con mod "System ens5" ipv4.method manual
nmcli -f ipv4.dns con show "System ens5"
resolvectl status
dig example.com
hostnamectl
cat /etc/hostname
```
