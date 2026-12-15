# Cilium kube-proxy replacement 与 Socket LB 如何工作，兼容边界是什么？

# 题目：Cilium kube-proxy replacement 与 Socket LB 如何工作，兼容边界是什么？

## 使用说明

本题考察 Cilium kube-proxy replacement 与 Socket LB 的机制与兼容边界：eBPF 接管 Service 转发、Socket LB 让首跳即 Pod IP，以及内核版本下限、加密功能互斥、API Server 配置要求等硬边界。回答重点是讲清不同 hook 的数据路径差异与迁移前的能力核对。适合高级岗位，要求候选人能评估替换 kube-proxy 的收益与风险而不是盲目启用。

## 元信息

- 分类目录：k8s
- 技术主题：Kubernetes 网络数据面 / Cilium eBPF Service 负载均衡
- 难度：高级
- 高频程度：中
- 适合岗位：运维 / SRE / 云原生运维 / 平台工程
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要在"性能收益"与"兼容矩阵"之间做数据面架构选型，评估内核版本、加密功能、API Server 访问方式、masquerade 行为等相互冲突的约束，并负责回退预案与升级治理；涉及集群网络核心路径的不可逆影响与爆炸半径，定级高级。

## 面试官考察点

- 候选人是否理解三种模式的递进关系——with kube-proxy（iptables 处理 Service）、kube-proxy replacement（eBPF 处理 Service）、eBPF Host Routing（叠加 Socket LB 绕过宿主机协议栈）。
- 候选人是否理解 Socket LB 与 iptables DNAT 的本质差异——Service 到 Pod 的解析发生在 Pod 的 socket 层，第一跳目的 IP 就是 Pod IP。
- 候选人是否掌握兼容边界（内核要求、加密功能互斥、API Server 显式配置）与验证方法（cilium status、cilium bpf lb list、抓包对比）。

## 回答思路

1. 先给出明确结论：kube-proxy replacement 把 Service 负载均衡从 iptables 移到 eBPF，Socket LB 则把解析提前到 Pod 的 socket 层；两者叠加收益大但兼容边界必须显式评估。
2. 解释核心原理：三种模式的 Service 处理位置、Socket LB 的 DNAT 位置差异、SNAT/masquerade 的变化。
3. 结合生产环境：内核版本矩阵、加密功能互斥、API Server 访问、验证与回退。
4. 补充边界条件：partial 与 strict 的差异、版本敏感行为以官方文档为准。

## 标准答案

先说结论：kube-proxy replacement 是用 eBPF 完全接管 Service 的 ClusterIP/NodePort 负载均衡，替代 kube-proxy 维护的 iptables 规则链；Socket LB 是在此基础上，把"Service → Pod"的解析进一步提前到 Pod 进程的 socket 层——连接发出去的第一跳目的地址就已经是后端 Pod IP，而不是 ClusterIP 经宿主机 DNAT 再转换。两者都带来性能和可观测性收益，但都带着明确的兼容边界，选型时必须先对矩阵再做决定。

原理层面，三种模式是递进的。模式一"with kube-proxy"：Cilium 只负责 CNI 连通，Service 仍走 kube-proxy + iptables，兼容性最好、性能一般。模式二"kube-proxy replacement"：Service 的 ClusterIP 与 NodePort 由挂在内核钩子点上的 eBPF 程序直接处理，不再需要 kube-proxy 进程和 iptables 规则，性能提升来自避免长规则链的线性匹配。模式三"eBPF Host Routing"：除替代 kube-proxy 外，用 bpf_redirect_peer/bpf_redirect_neigh 让包绕过宿主机协议栈转发，并启用 Socket LB——应用发起到 ClusterIP 的连接时，eBPF 在 socket 层查 Service→Pod 映射并改写目的 IP:Port，第一跳就是 Pod IP；配合 eBPF masquerade 做 SNAT。

理解 Socket LB 的关键是对比抓包视角：iptables 模式下，包离开 Pod 时目的 IP 仍是 ClusterIP，宿主机上完成 DNAT；Socket LB 模式下，包从 Pod 发出时目的 IP 已是 Pod IP，宿主机不再做 Service DNAT。这带来两个直接后果：一是连接建立前的解析开销移到发送端；二是 externalTrafficPolicy=Cluster 场景下原本需要的额外 SNAT 环节可以被省掉或改变形态，抓包时看不到 ClusterIP→Pod IP 的转换过程——这也是排障时容易"找不到 DNAT 规则"而误判的原因。另一个语义变化是"后端选择时点"：解析发生在 socket 创建时，后端变更后新建的连接立即看到新后端集合，而存量连接保持原后端——这个"新连接新视图"的语义在发布切换时要单独验证。

兼容边界是这道题的必答项，要点：一是内核要求——kube-proxy replacement 对内核有版本下限（参考来源文档口径：约 4.19+），eBPF Host Routing 要求更高（约 5.10+），老内核只能退回 with kube-proxy；二是加密功能互斥——IPsec 与 WireGuard 需要流量进入协议栈做加解密，与"绕过协议栈"的 Host Routing 不兼容，启用加密就不能开 Host Routing（部分 NetworkPolicy 能力也受协议栈绕过影响）；三是 strict 模式没有 kube-proxy 之后，API Server 的访问方式要显式提供（k8sServiceHost/k8sServicePort）；四是 bpf.masquerade 是否开启影响 egress SNAT 的行为。验证与回退：cilium status 看 KubeProxyReplacement 与 Host Routing 字段（BPF/Legacy），cilium bpf lb list 看 eBPF 负载均衡条目，抓包对比目的 IP 变化；回退路径是 kubeProxyReplacement=disabled 并恢复 kube-proxy。所有内核版本要求与特性支持矩阵都随 Cilium 与内核版本演进，以官方文档为准。

排障证据链要换思路：replacement 模式下 iptables 不再负责 Service 转换，但 conntrack 依然存在且语义变了——iptables 模式依赖 netfilter conntrack 完成回程地址还原与状态跟踪，eBPF 模式则由 BPF 程序维护自己的连接跟踪（CT map），两者表项相互独立，混跑过渡期要特别注意"某条连接走了哪套跟踪"。取证命令从 iptables-save 切换到 cilium service list（Service 到后端的 eBPF 映射）、cilium bpf nat list（SNAT 表项）与 cilium monitor --type trace（包级决策路径）。监控上关注 service_implementation_delay 类指标（Service 变更到各节点数据面生效的延迟）与 BPF 程序加载/编译失败事件；告警阈值结合基线与 SLO 设计，例如数据面配置延迟的 P95 突然上升通常先于业务报障，可以比错误率更早暴露数据面分发问题。

## 简短回答

kube-proxy replacement 用 eBPF 接管 ClusterIP/NodePort 负载均衡，替代 kube-proxy 的 iptables 规则链；Socket LB 把 Service→Pod 解析提前到 Pod 的 socket 层，包发出第一跳就是 Pod IP，宿主机不再做 DNAT。兼容边界：内核有版本下限（Host Routing 要求更高）；IPsec/WireGuard 与 Host Routing 互斥；strict 模式必须显式配置 API Server 地址；masquerade 行为随之变化。验证看 cilium status 与 cilium bpf lb list，抓包对比目的 IP。选型要按兼容矩阵权衡。

记忆锚点：三种模式是"Service 转换发生在哪里"的递进——iptables（宿主机规则链）、eBPF（宿主机钩子点）、Socket LB（Pod socket 层），转换越靠前，宿主机协议栈的参与越少，兼容边界也越硬。

## 实战场景

场景：集群要迁移到 kube-proxy replacement 以解决 Service 规则膨胀问题（示意数值：节点 iptables 规则约 2.5 万条，Service 变更全量刷规则时偶发秒级延迟抖动；节点内核版本不一，约 15% 节点为老内核）。

- 现象：全量开启 strict 后，老内核节点的 Pod 出现 Service 访问失败，且带加密需求的业务线发现跨节点流量异常；API Server 访问在 kube-proxy 下线后中断。
- 如何判断：按节点内核分组验证——确认失败集中在老内核节点（不满足 replacement 的下限）；加密业务线检查到 Host Routing 与加密功能的互斥冲突；API Server 中断源于 strict 模式下未配置 k8sServiceHost；三组证据对应三个独立的兼容约束，分别圈定受影响节点与业务线。
- 怎么处理：制定分步迁移——老内核节点先保持 with kube-proxy 模式；其余节点开 kube-proxy replacement 但暂不开 Host Routing；加密业务线保持 Host Routing 关闭；统一显式配置 API Server 地址后再下掉 kube-proxy；每批切换后观察一段观察窗口（结合基线与 SLO 判断连接失败率是否可接受），而不是按时间表机械推进。
- 如何验证恢复：cilium status 逐节点确认 KubeProxyReplacement 与 Host Routing 状态符合预期；cilium bpf lb list 确认 Service 条目加载；抓包对比迁移前后同一条 Service 访问的目的 IP 变化（Socket LB 生效时首跳为 Pod IP）；对加密业务线做跨节点压测，确认流量正常且加密链路未受影响。
- 复盘与治理：迁移前把"每节点内核版本 × 功能矩阵"做成清单逐节点确认；cilium status 的 KubeProxyReplacement/Host Routing 字段纳入巡检；加密业务线单独固化回归用例，防止后续升级悄悄开启 Host Routing 引发互斥故障。
- 升级纪律：Cilium 版本升级按批次滚动，每批后观察新连接失败率与存量连接中断数（结合基线），偏离即暂停，不按时间表机械推进。

## 常见追问

### 追问 1：partial 和 strict 模式有什么区别？

strict 是完全替代——kube-proxy 彻底下线，Service 全部由 eBPF 处理，因此必须显式提供 API Server 的地址与端口（因为没有 kube-proxy 来代理 Kubernetes API 访问了）。partial 是部分替代，仍保留一部分 kube-proxy 承担的功能（比如某些健康检查或特殊 Service 语义），迁移期用它做过渡、验证 eBPF 路径稳定后再切 strict。两者的取舍是"功能完整性"与"兼容风险"的平衡，具体哪些功能保留随版本变化。

### 追问 2：Socket LB 和 iptables DNAT 在抓包里怎么区分？

看第一跳目的 IP：iptables 模式下，Pod 发出的包目的地址是 ClusterIP，宿主机上才发生 ClusterIP→Pod IP 的 DNAT；Socket LB 模式下，包从 Pod 的网卡抓到时目的地址已经是后端 Pod IP，整个宿主机层面看不到 Service 转换。排障含义是：在 replacement 模式下用"找 DNAT 规则"的旧思路排查会一无所获，要先确认模式，再用 cilium bpf lb list 与 cilium monitor 看 eBPF 层的决策。抓包地点也要注意：必须抓 Pod 侧（或 Pod 网卡 veth 对端），宿主机物理网卡上的包已经是转换后的形态。

### 追问 3：为什么加密功能（IPsec/WireGuard）与 eBPF Host Routing 不兼容？

加密需要在网络栈里对包做加解密处理，而 Host Routing 的核心是 bpf_redirect 直接把包在接口间跳转、绕过宿主机协议栈——包不进协议栈，加解密就没有执行位置。所以启用加密的集群不能开 Host Routing，可以停留在 kube-proxy replacement（Service 仍由 eBPF 处理）或按官方兼容矩阵选择组合。这是典型的"性能路径"与"安全路径"互斥，选型时必须把加密需求放进前置条件。

### 追问 4：如何安全回退？

回退方向是把数据面切回 kube-proxy：配置 kubeProxyReplacement=disabled，恢复 kube-proxy 组件（DaemonSet）并确认 iptables 规则重建、API Server 访问恢复；升级或切换前要留当前模式配置快照，并在测试集群演练一遍"strict → disabled"的完整回退流程。注意回退过程中 Service 流量会有短暂中断窗口，应选择低峰期，并用 cilium status 与端到端连通性测试确认两套数据面没有同时生效或同时失效的中间状态。

### 追问 5：replacement 模式下 conntrack 还起作用吗？和 iptables 模式有什么不同？

还起作用，但归属变了：iptables 模式的 conntrack 由内核 netfilter 维护，负责 DNAT/SNAT 的还原与状态跟踪；replacement 模式下 Service 转换不再经过 netfilter，Cilium 用 BPF 程序维护自己的连接跟踪表（CT map），普通 conntrack 工具看不到这些条目。这带来两个排障差异：一是排查连接状态要用 cilium bpf ct list 而不是 conntrack；二是混跑过渡期同一节点上两套跟踪并存，流量走哪套取决于模式配置，跨模式切换时已建立的连接可能因跟踪丢失而中断——这也是回退演练要覆盖"存量连接"场景的原因。

### 追问 6：Cilium agent 升级或重启时，eBPF 程序重载的窗口内 Service 流量会中断吗？

会存在一个重载窗口：agent 重启后需要重新加载 BPF 程序并重建 Service 映射，窗口内部分连接可能因跟踪表重建或映射短暂缺失而失败。缓解手段：升级用滚动方式（逐节点排空后升级）；评估是否依赖长连接——存量长连接在重载窗口的表现要在升级演练里实测；对升级期间的新连接，k8s 的 readiness 探测与 Pod 排空策略负责把流量导向已就绪节点。生产上把"agent 重启导致的连接失败率"纳入升级观察项，结合基线与 SLO 判断是否放行后续批次，而不是只看 cilium status 是否 ready。

这也可以反过来作为升级分批的判据：每批升级后看"新连接失败率"与"存量连接中断数"两个指标，任一偏离基线就暂停下一批——数据面升级的灰度依据是流量指标，不是进程存活。

## 易错点

- 把 kube-proxy replacement 当成零前置：内核版本下限、API Server 显式配置、加密功能互斥都是硬约束。
- 在 Socket LB 生效后用找 DNAT 规则的思路排障：转换发生在 Pod socket 层，宿主机上看不到，容易误判为 Service 失效。
- 忽视 masquerade 语义变化：externalTrafficPolicy 与 egress SNAT 的行为随模式变化，回源地址问题要在迁移前验证。
- 一次性全量切换：没有按节点内核分组和业务线（加密需求）分步迁移，也没有回退演练。
- 用 conntrack -L 排查 replacement 模式连接问题：BPF 的连接跟踪在 CT map 里，netfilter 的 conntrack 看不到，取证方向就错了。
- 只验证出向流量不验证 NodePort 回程：外部访问的回程路径与 masquerade 语义随模式变化，源 IP 保留与负载分布都要实测。

## 相关命令 / 配置 / 示例

```bash
# 查看 Cilium 状态，确认数据面模式
cilium status --verbose

# 关键输出字段（示意）
# KubeProxyReplacement:    Strict
# Host Routing:            BPF        # Legacy 表示未启用绕过
# Masquerading:            BPF
```

```bash
# 查看 eBPF 负载均衡条目
cilium bpf lb list

# 抓包对比：Socket LB 生效时 Pod 内抓到的目的 IP 已是 Pod IP
kubectl exec -it <pod> -- tcpdump -pne -i eth0 port 80
```

```bash
# 概念示意：安装参数（strict + 显式 API Server 地址）
helm install cilium cilium/cilium \
  --namespace kube-system \
  --set kubeProxyReplacement=strict \
  --set k8sServiceHost=<api-server-ip> \
  --set k8sServicePort=6443 \
  --set bpf.masquerade=true
```

```bash
# 查看 eBPF 层的 Service 映射与连接跟踪（替代 iptables-save 的取证视角）
cilium service list

# BPF 连接跟踪表项（replacement 模式下 Service 转换不经过 netfilter）
cilium bpf ct list global

# 包级决策路径追踪
cilium monitor --type trace --related-to <endpoint-id>

# 对比取证：同一连接在 Pod 内抓包看首跳目的 IP（Socket LB 生效时为 Pod IP）
kubectl exec -it <pod> -- tcpdump -pne -i eth0 port 80
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：网络路径 / 状态变化
- 动画说明：适合动画的知识点是两条数据路径的并排对比——iptables 路径（Pod 发出目的 IP 为 ClusterIP → 宿主机 iptables DNAT → 后端 Pod）与 Socket LB 路径（Pod 的 socket 层 eBPF 查表改写目的 IP:Port → 第一跳即 Pod IP）；以及三种模式（with kube-proxy / replacement / Host Routing）的递进切换与兼容边界标注（内核版本、加密互斥）。

## Desktop 复用说明

P2 desktop 可以把元信息、标准答案、简短回答、实战场景、常见追问、易错点、命令示例、动画讲解预留映射成编辑表单、draft inbox 或预览样式。P1a/P1b 不新增前端，也不新增结构化字段。
