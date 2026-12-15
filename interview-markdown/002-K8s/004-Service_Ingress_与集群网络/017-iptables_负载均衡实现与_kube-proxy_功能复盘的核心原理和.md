# iptables 负载均衡实现与 kube-proxy 功能复盘的核心原理和生产边界是什么？

# 题目：iptables 负载均衡实现与 kube-proxy 功能复盘的核心原理和生产边界是什么？

## 面试官考察点

- 能否深入解释 iptables 随机负载均衡的具体实现：`statistic --mode random --probability` 和 `statistic --mode nth` 的区别。
- 是否理解 conntrack 在 iptables DNAT 中的作用：为什么一个连接只匹配一次规则，后续包直接通过 conntrack 转发。
- 能否在复盘时给出从 iptables 规则反推 Service 和后端映射的方法。

## 回答思路

1. 深入 iptables 的随机匹配机制：probability 链式递推的原理。
2. 展开 conntrack 的角色：为什么 iptables 规则只影响新连接。
3. 复盘实践：读懂 iptables-save 输出中的 KUBE-SVC 和 KUBE-SEP 链。

## 标准答案

iptables 模式下的负载均衡不像传统 LB 有"选择一个后端"的决策过程。它通过链式规则实现概率分流：

```text
KUBE-SVC-xxxx:
  -m statistic --mode random --probability 0.333  → KUBE-SEP-aaaa  (后端1)
  -m statistic --mode random --probability 0.500  → KUBE-SEP-bbbb  (后端2)
  → KUBE-SEP-cccc  (后端3, 兜底)
```

第一个包：33% 概率命中第一条去后端 1；67% 概率继续下一条。67% 里又有 50%（即总量的 33%）去后端 2；剩余 33% 去后端 3。最终三个后端各 1/3 概率。这不是"随机选一个"的算法，而是"每条规则独立随机决定是否走这个后端"。

conntrack（连接跟踪）是理解 iptables Service 转发的关键。当一个新连接的第一个包（SYN）进入时，它被 iptables 规则匹配并 DNAT。conntrack 记录这条连接的转换信息（源 IP:Port → 目标 ClusterIP:Port 被 NAT 为目标 Pod IP:Port）。后续同一个连接的所有包（SYN-ACK, ACK, DATA, FIN）直接在 conntrack 中命中记录，不再走 iptables NAT 规则链。这也是为什么修改 Service 后端不会断开已有连接——已有连接的 conntrack 记录不变。

复盘 iptables 规则时，可以用以下方法映射：
1. `iptables-save -t nat | grep "KUBE-SVC-"` 列出所有 Service 链。
2. 选一个 KUBE-SVC 链：`iptables-save -t nat | grep -A10 "KUBE-SVC-<hash>"`，看它跳到哪些 KUBE-SEP 链。
3. 每个 KUBE-SEP 链最后都是 `-j DNAT --to-destination <PodIP>:<Port>`，这就是最终后端。

生产边界：iptables 规则在内核中按表存储，规则量大时 `iptables-save` 本身都卡（遍历整个表）。如果 `iptables-save | wc -l` 超过 50000，说明你该切 IPVS 了。另外，conntrack 表的默认大小（65536）在高流量集群中完全不够，生产建议至少 262144。

## 简短回答

iptables 用链式 `statistic --mode random --probability` 实现等概率分流——每个后端一条规则，概率递推算。conntrack 记录 NAT 映射，已有连接不重新匹配规则，所以 Service 后端变更不断已有连接。复盘时反向追踪：KUBE-SVC 链 → KUBE-SEP 链 → DNAT 目标 Pod IP。规则数超 5 万条、conntrack 表默认 65536 需调大。

## 实战场景

某 Service 被误删后重建，ClusterIP 变了，但仍有旧 IP 的流量打进来且被转发到了后端。运维困惑：Service 都删了怎么还能通？排查发现：Service 删除时 kube-proxy 可能没有立刻清理该 ClusterIP 的 iptables 规则（极端情况），conntrack 表里还有旧 IP 的连接记录，已有连接能继续通信。新连接匹配不到 DNAT 规则会失败。手动清理 conntrack 旧记录（`conntrack -D -d <old-ClusterIP>`）后旧 IP 彻底不可达。

## 常见追问

### 追问 1：conntrack 条目什么时候被回收？

连接关闭（FIN/RST）或超时后。TCP 的 established 连接默认超时 5 天（432000 秒），time_wait 超时 120 秒。大量短连接（HTTP/1.0）会导致 time_wait 条目堆积。可以在 kube-proxy 配置里设 `conntrack.tcpEstablishedTimeout` 缩短超时。

### 追问 2：kube-proxy 重启会清空 conntrack 吗？

不会。conntrack 表独立于 kube-proxy，kube-proxy 重启只清 iptables/IPVS 规则。但 kube-proxy 启动时如果有 `--cleanup` 参数（或以前的 `--cleanup-iptables`），会清理旧的 iptables 规则。已有 conntrack 记录的包匹配不到清理后的规则会在内核层被 drop。

### 追问 3：iptables 的 `statistic --mode nth` 为什么不用？

nth 模式是按包计数器取模——每 n 个包选中一次，不是随机是轮询。但 Kubernetes 用 random 而非 nth，因为 nth 在多个并发连接下有严重的聚集效应（同一时间窗口的连接容易落到同一个后端）。random 模式在统计意义上更均匀。

## 易错点

- 以为 conntrack 条目少等于没流量——conntrack 只跟踪 NAT 连接，不走 Service 的 Pod 直连不经过 conntrack。
- 在节点上 `iptables -F` 或重启 iptables——会清掉 kube-proxy 写的所有规则，集群网络瘫痪。
- conntrack 事件日志（`conntrack -E`）在高流量节点上会刷爆终端——查询用 `conntrack -C` 和 `conntrack -S` 更安全。

## 相关命令 / 配置 / 示例

```bash
# iptables 规则复盘
iptables-save -t nat | grep -E 'KUBE-SVC|KUBE-SEP' | awk '{print $NF}' | sort | uniq -c | sort -rn | head -20
iptables-save -t nat | grep -A20 ":KUBE-SVC-<hash>"

# conntrack 分析
conntrack -C                           # 当前条目数
conntrack -L -s <Pod-IP> -d <ClusterIP>    # 某 Pod 到某 Service 的连接
conntrack -S                           # 统计摘要
sysctl net.netfilter.nf_conntrack_max
```

```bash
# 追踪一个请求的 iptables 路径
iptables -t nat -L KUBE-SERVICES -nv --line-numbers | grep <ClusterIP>
# 找到 KUBE-SVC-xxxx，继续追踪
iptables -t nat -L KUBE-SVC-xxxx -nv
# 找到 KUBE-SEP-yyyy，继续追踪
iptables -t nat -L KUBE-SEP-yyyy -nv
```
