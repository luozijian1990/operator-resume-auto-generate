# VIP、bonding、bridge 与 Keepalived 如何保障高可用网络？

# 题目：VIP、bonding、bridge 与 Keepalived 如何保障高可用网络？

## 面试官考察点

- 是否理解 VIP、VRRP、ARP 更新、Keepalived 主备切换和脑裂风险。
- 是否能区分 bonding 的主备冗余、链路聚合和交换机配合要求。
- 是否知道 bridge 工作在二层，常用于虚拟化、容器和网络转接。

## 回答思路

1. 先解释 VIP/Keepalived 解决入口高可用，bonding 解决链路冗余或带宽聚合，bridge 解决二层连接。
2. 再说明各自的关键状态和命令：VIP 绑定、VRRP 包、bond 模式、bridge 端口。
3. 最后结合脑裂、ARP 缓存、交换机 LACP、防火墙和云网络限制说明风险。

## 标准答案

VIP 是可以在多台机器之间漂移的服务入口地址，常用于主备高可用、负载均衡入口或服务迁移。Keepalived 常通过 VRRP 管理 VIP：MASTER 绑定 VIP 并周期性发送 VRRP advertisement，BACKUP 收不到通告后按优先级选主并接管 VIP。切换后还要通过 gratuitous ARP 通知网关和客户端更新 MAC 映射，否则流量可能继续打到旧主。

Keepalived 的关键配置包括 `virtual_router_id`、priority、advert interval、interface、VIP、认证、抢占策略和健康检查脚本。脑裂是多台机器同时认为自己是 MASTER 并持有 VIP，常见原因是 VRRP 组播/单播被防火墙、安全组、交换机策略拦截，主备配置不一致，心跳单向不通，健康检查脚本误判，或云网络不支持二层漂移。排查要看两端 `ip addr` 是否同时有 VIP，`journalctl -u keepalived` 状态变化，`tcpdump 'proto 112'` 是否能看到 VRRP 包，以及 ARP/邻居表是否更新。

bonding 是把多块网卡聚合为一个逻辑接口。`active-backup` 常用于主备冗余，不要求交换机做链路聚合；`802.3ad`/LACP 用于链路聚合，需要交换机端配置聚合组；`balance-rr`、`balance-xor`、`balance-tlb`、`balance-alb` 等模式对交换机、流量顺序和场景有不同要求。生产中要查看 `/proc/net/bonding/bond0`、链路状态、主备切换和交换机 LACP 状态，避免一端配置聚合、一端未配置导致丢包。

bridge 是二层转发设备，Linux bridge 可把多个接口接到同一广播域，常用于 KVM、容器 veth、虚拟机网卡接入。现代系统可用 `ip link add br0 type bridge`、`ip link set eth0 master br0` 管理，也可能由 NetworkManager 或容器运行时创建。bridge 排查要看端口是否加入、STP、MAC 学习、VLAN 过滤和防火墙是否影响桥上流量。

## 简短回答

VIP/Keepalived 解决入口地址漂移，bonding 解决链路冗余或聚合，bridge 解决二层连接。Keepalived 依赖 VRRP 和 ARP 更新，脑裂要查 VRRP 报文和配置；bond 模式要匹配交换机；bridge 要看端口、MAC 学习和 VLAN。

## 实战场景

两台 Nginx 网关同时绑定同一个 VIP，用户访问时断时续。`ip addr` 在两台机器都看到 VIP，备机抓不到主机 VRRP 包，安全组未放行协议 112。应急先移除一侧 VIP 或摘除流量，随后改为 unicast VRRP 并补充脑裂告警。

## 常见追问

### 追问 1：VIP 漂移后客户端仍访问旧主怎么办？

看 gratuitous ARP 是否发出，网关或客户端 ARP 缓存是否更新，交换机/云网络是否允许 VIP 漂移。用 `ip neigh` 和抓包确认同一 VIP 对应的 MAC。

### 追问 2：`active-backup` 和 `802.3ad` 选哪个？

只要求链路冗余且交换机配置简单时选 active-backup；需要带宽聚合并且交换机支持 LACP 时选 802.3ad。两端配置必须一致。

### 追问 3：云环境为什么 Keepalived 容易失效？

很多云网络不支持组播 VRRP、自由 ARP 或二层漂移。云上常需要 unicast VRRP、云厂商 HA VIP、弹性 IP 绑定或负载均衡服务。

## 易错点

- 只看 keepalived 进程存活，不看 VIP、VRRP 包和 ARP 更新。
- bond 模式和交换机配置不匹配，造成链路抖动或乱序。
- 把 bridge 当三层路由器，忽略它主要做二层转发。

## 相关命令 / 配置 / 示例

```bash
ip addr show
ip route show
ip neigh show
systemctl status keepalived --no-pager
journalctl -u keepalived -n 200 --no-pager
tcpdump -nn -i <nic> 'proto 112'
grep -R 'vrrp_instance\|virtual_router_id\|priority\|track_script' /etc/keepalived/
modprobe bonding
cat /proc/net/bonding/bond0
ip link add bond0 type bond
ip link set eth0 master bond0
ip link add br0 type bridge
ip link set eth1 master br0
bridge link
bridge fdb show
```
