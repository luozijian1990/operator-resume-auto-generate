# 防火墙基本原理是什么，Linux iptables 和 Windows 规则如何配置排查？

# 题目：防火墙基本原理是什么，Linux iptables 和 Windows 规则如何配置排查？

## 面试官考察点

- 是否理解包过滤、状态跟踪和默认策略。
- 是否能说明 iptables 表、链和规则匹配顺序。
- 是否知道 Windows 防火墙也要按方向、配置文件和端口检查。

## 回答思路

1. 先说明防火墙按策略允许或拒绝流量。
2. 再讲 iptables filter/nat 和 INPUT/OUTPUT/FORWARD。
3. 最后给出 Linux/Windows 排查命令。

## 标准答案

防火墙根据源目 IP、端口、协议、连接状态、接口和应用等条件决定放行、拒绝或记录。现代防火墙通常是有状态的，能识别 ESTABLISHED/RELATED 回包，而不是只看单个包。

iptables 常见表有 filter、nat、mangle，filter 负责访问控制，nat 负责地址转换。常见链包括 INPUT 进本机、OUTPUT 出本机、FORWARD 转发流量。规则按顺序匹配，默认策略和前置规则会影响后续规则是否命中。

Windows 防火墙要看入站/出站规则、Domain/Private/Public 配置文件、程序路径、端口和远端地址。排障要从客户端探测、服务端监听、本机防火墙、云安全组和中间网络逐层确认。

## 简短回答

防火墙按规则和连接状态控制流量。iptables 要看表、链、顺序和默认策略；Windows 要看入站/出站规则和网络配置文件。

## 实战场景

服务端 ss 显示 8080 监听，但客户端 nc 超时，服务端 iptables INPUT 链或云安全组可能未放行。

## 常见追问

### 追问 1：DROP 和 REJECT 有什么区别？

DROP 静默丢弃导致超时，REJECT 主动拒绝，客户端通常更快得到错误。
### 追问 2：iptables 规则顺序重要吗？

重要，先匹配的终止规则会决定结果。
### 追问 3：云安全组算防火墙吗？

算一种云侧虚拟防火墙，需和主机防火墙一起排查。

## 易错点

- 只关心主机防火墙，忘记云安全组和网络 ACL。
- 规则追加到错误链或被前面规则挡住。
- Windows 网络配置文件不对导致规则未生效。

## 相关命令 / 配置 / 示例

```bash
iptables -L -n -v --line-numbers
iptables -t nat -L -n -v
ss -lntp
nc -vz <server> 8080
powershell -Command "Get-NetFirewallRule | ? Enabled -eq True | select -First 5"
```
