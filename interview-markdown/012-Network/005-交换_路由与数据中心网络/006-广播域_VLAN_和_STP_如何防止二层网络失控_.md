# 广播域、VLAN 和 STP 如何防止二层网络失控？

# 题目：广播域、VLAN 和 STP 如何防止二层网络失控？

## 面试官考察点

- 是否理解广播泛洪和二层环路的危害。
- 是否知道 STP 通过阻塞冗余链路形成无环树。
- 是否能说明 VLAN trunk/access 和生成树边界。

## 回答思路

1. 先说明广播域和环路问题。
2. 再讲 STP 根桥、端口角色和收敛。
3. 最后联系 VLAN trunk 和生产风险。

## 标准答案

广播域过大时，ARP、DHCP、未知单播和广播会影响更多主机。二层环路更危险，因为以太网帧没有 TTL，广播帧会被循环泛洪，导致广播风暴、MAC 地址表震荡和业务中断。

STP 通过选举根桥、计算端口角色并阻塞部分冗余路径，把物理环形拓扑逻辑上变成无环树。RSTP 收敛更快，MSTP 可按实例管理多个 VLAN。接入口通常启用 PortFast/edge，但要配合 BPDU Guard 防止误接交换机。

VLAN access 口承载一个 VLAN，trunk 口通过 802.1Q 标签承载多个 VLAN。生产要规划允许 VLAN 列表、Native VLAN、STP 根桥位置和链路冗余，避免误放通或环路。

## 简短回答

VLAN 控制广播域，STP 防止二层环路。Trunk 承载多 VLAN，必须管理允许列表、根桥和边缘端口保护。

## 实战场景

机柜里有人把两根网线接到同一小交换机形成环路，交换机 MAC 表震荡，STP 或 BPDU Guard 能降低事故影响。

## 常见追问

### 追问 1：为什么二层环路比三层环路更危险？

二层帧没有 TTL，广播会无限循环直到设备被打满。
### 追问 2：Native VLAN 风险是什么？

未打标签流量进入 Native VLAN，配置不一致可能导致 VLAN 泄漏或安全问题。
### 追问 3：STP 会不会浪费链路？

传统 STP 会阻塞冗余链路，链路聚合或 MLAG 可更充分利用带宽。

## 易错点

- 为了冗余随意互联交换机但不启用 STP。
- Trunk 默认放通所有 VLAN。
- 接入口开 PortFast 却没有 BPDU Guard。

## 相关命令 / 配置 / 示例

```bash
bridge vlan show
bridge fdb show
ip -s link show
printf '交换机侧重点查看 STP root、blocked port、MAC flapping 日志\n'
```
