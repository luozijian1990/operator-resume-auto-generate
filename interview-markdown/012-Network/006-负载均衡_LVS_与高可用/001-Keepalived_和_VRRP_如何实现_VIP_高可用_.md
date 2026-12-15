# Keepalived 和 VRRP 如何实现 VIP 高可用？

# 题目：Keepalived 和 VRRP 如何实现 VIP 高可用？

## 面试官考察点

- 是否理解 VRRP 通过虚拟 IP 和优先级实现主备。
- 是否知道 Keepalived 既能做 VRRP 也能管理 LVS 健康检查。
- 是否能说明故障切换时 ARP 通告和抢占策略。

## 回答思路

1. 先说明 VIP 漂移。
2. 再解释 VRRP 主备选举。
3. 最后讲 Keepalived 的脚本检查和通知。

## 标准答案

Keepalived 常用于为 LVS、Nginx、HAProxy 等入口提供 VIP 高可用。VRRP 让多台设备组成一个虚拟路由器，对外提供同一个 VIP，当前 Master 持有 VIP 并响应 ARP，Backup 监听 VRRP 通告。

VRRP 通过 priority、advert interval、抢占模式等决定主备。Master 故障或健康检查降低优先级后，Backup 超时未收到通告就切为 Master，绑定 VIP 并发送 gratuitous ARP，刷新交换机和主机的 ARP 缓存。

Keepalived 可以通过 track_script 检查本机服务、网卡、LVS 后端等状态，并在状态变化时执行 notify 脚本。生产要把 VRRP 运行状态和真实业务健康绑定，否则 VIP 在但服务不可用。

## 简短回答

Keepalived 使用 VRRP 在多台机器间漂移 VIP，Master 持有 VIP，Backup 监听通告并在故障时接管。健康检查要和真实业务状态绑定。

## 实战场景

LVS 进程挂了但 Keepalived 仍是 Master，VIP 不漂移，说明只检查了主机存活，没检查负载均衡服务健康。

## 常见追问

### 追问 1：VRRP 使用什么协议？

VRRP 使用 IP 协议号 112，不是 TCP 或 UDP 端口。
### 追问 2：gratuitous ARP 有什么用？

通知网络中 VIP 对应的 MAC 已变化，加快切换收敛。
### 追问 3：抢占模式要不要开？

看业务需求，开启可让高优先级节点恢复后接回，关闭可减少来回切换。

## 易错点

- 只部署 Keepalived，不写业务健康检查。
- 防火墙拦截 VRRP 协议 112。
- 切换后不关注 ARP 缓存刷新。

## 相关命令 / 配置 / 示例

```bash
ip addr show
systemctl status keepalived
journalctl -u keepalived -f
sudo tcpdump -ni eth0 'vrrp or arp'
```
