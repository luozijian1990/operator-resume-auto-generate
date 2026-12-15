# CoreDNS 延迟导致全链路偶发超时？

# 题目：CoreDNS 延迟导致全链路偶发超时？

## 使用说明

集群约 800 个 Pod 依赖 Service DNS 进行解析，CoreDNS 只有两个副本且运行在同一节点上。DNS P99 从 8ms 升到 1.2s，约 6% 的应用请求超时。观测显示 CoreDNS CPU throttling 高、缓存命中率下降，问题节点的 conntrack 使用率约 90%，而目标 Service 的 Endpoint 正常、直接 IP 调用成功。回答重点不是背 DNS 解析流程，而是区分 CoreDNS 资源瓶颈、上游 DNS 慢与节点 conntrack 压力三类假设，并在不能让应用全部改 IP、需快速恢复解析并避免单节点风险的约束下止损和治理。

题目中的规模、延迟和比例是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.network-gateway，网络与入口）
- 技术主题：K8s CoreDNS 延迟与全链路超时治理
- 难度：中级
- 高频程度：中
- 适合岗位：Kubernetes 平台工程师 / SRE / 运维工程师 / 网络运维
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"CoreDNS 副本同故障域、CPU quota、上游慢、conntrack 压力"等多个假设，独立确定证据优先级，并在"不能让应用全部改 IP、需快速恢复解析并避免单节点风险"的约束下完成扩容/调参止损与恢复验证。

## 面试官考察点

- 是否理解 Pod DNS 请求的完整路径（节点 resolv.conf → CoreDNS → 上游），并知道直接 IP 调用成功只排除目标 Service 侧，不能排除 DNS 链路本身。
- 是否能从 CPU throttling、缓存命中率与 conntrack 使用率三个信号出发，区分 CoreDNS 自身资源、上游转发和节点网络三类假设。
- 是否具备在"不能改 IP、避免单节点风险"约束下先快速恢复解析、再治理根因并验证缓存与 conntrack 的闭环能力。

## 回答思路

1. 先确认影响面和紧急程度：6% 应用超时的分布、与 DNS P99 恶化的时间线是否一致，判断是否达到立即扩容止损阈值。
2. 建立多个可证伪假设：CoreDNS 副本集中在单一故障域、CPU request/limit 不足导致 throttling、上游 DNS 慢、节点 conntrack 压力导致丢包。
3. 按"低成本且高解释力"优先取证：从 CoreDNS 指标里区分本地处理时间与上游转发时间，再查节点 conntrack 与变更时间线。
4. 在线止损：扩副本并分散到多节点，或临时调高 CPU 预算，快速恢复解析。
5. 定向处置：按证据分别治理 CPU 配额、上游依赖与 conntrack。
6. 验证恢复并给出防复发措施：P99 回到基线、超时率归零、缓存命中率与 conntrack 使用率回落，观察一个完整高峰窗口。

## 标准答案

结论：目标 Service 的 Endpoint 正常、直接 IP 调用成功，说明业务后端没问题，故障在 DNS 解析链路。三个观测信号共同指向：800 个 Pod 的解析流量集中在同一节点上的两个 CoreDNS 副本，CPU throttling 说明计算配额或节点 CPU 争抢成为瓶颈，缓存命中率下降说明查询重复走上游，conntrack 90% 说明节点连接表压力可能进一步丢包。三者叠加把 DNS P99 从 8ms 推到 1.2s，应用侧 6% 超时只是链路的末端表现。

### 1. 原理：Pod 解析路径与"单故障域"风险

Pod 内的解析请求默认发给节点 kubelet 配置的 DNS（CoreDNS Service 的 ClusterIP）。CoreDNS 收到后先查本地缓存，未命中再转发到上游（如集群外的 DNS 服务器或集群域名服务器）。因此一个解析请求的延迟由三部分组成：CoreDNS 自身处理（含 CPU 排队）、上游响应、以及节点网络（含 conntrack 建立新连接的能力）。

两个副本在同一节点 = 单故障域 + 单点容量上限：节点 CPU 被其他工作负载争抢或 cgroup quota 用尽时，两个副本同时 throttling；`conntrack` 表接近上限时，新的 UDP/DNS 连接可能被丢弃或建立失败（`nf_conntrack: table full, dropping packet`）。这些都是"节点级"因素，换个节点放副本即可显著缓解。

### 2. 取证：把三类假设分开

第一优先：CoreDNS 自身 vs 上游。用 CoreDNS 指标（prometheus 暴露的 `coredns_dns_request_duration_seconds`、`coredns_cache_hits_total/misses`、`coredns_forward_request_duration` 等）分别看：若本地处理高但上游转发正常 → CPU 配额/节点争抢；若上游转发延迟本身高 → 上游 DNS 问题；若缓存命中率骤降 → 查询模式变化（新应用上线、扩容、`ndots` 配置变化）。

第二优先：节点网络。在问题节点上看 `conntrack -S` 的 insert 失败计数与 `nf_conntrack_max`，确认 90% 使用率是否伴随 drop；同时确认两个 CoreDNS Pod 确实调度在同一节点（`kubectl get pods -o wide`）。

第三优先：变更时间线。对齐 800 Pod 规模扩张、节点变更、上游 DNS 变更与 P99 恶化的时间点，排除"扩容本身放大了查询量"这类相关因素。

### 3. 止损：快速恢复解析并消除单节点风险

在"不能让应用全部改 IP"的约束下：

- 立即把 CoreDNS 副本从 2 个扩到 4～6 个，并配置 pod anti-affinity 强制分散到不同节点——同时解决容量与单故障域两个问题；
- 若证据指向 CPU throttling，同步调高 CoreDNS 的 CPU request/limit（需结合节点容量评估），或把节点上挤占 CPU 的其他工作负载移走；
- 临时把上游超时/重试参数按实际转发延迟调整，避免一次上游抖动被放大成 1.2s 的 P99。

### 4. 处置：按证据治理

- CPU 配额路径：基于 CoreDNS 的请求量与 CPU 使用率基线重新定 request/limit，或迁移到更充裕的节点池；确认 throttling 归零。
- 上游路径：检查上游 DNS 的健康与延迟，治理慢的上游或增加本地缓存插件配置（如 `cache` 的 TTL 与 preloading 设置，具体行为按 CoreDNS 版本核验）；缓存命中率应回升。
- conntrack 路径：排查什么连接在暴涨（抓取 `conntrack -L` 统计，常见是大规模出站连接或健康检查风暴）；在确认节点内存足够的前提下评估调大 `nf_conntrack_max`，同时治理连接建立方的行为；这不是 CoreDNS 配置能解决的问题。

### 5. 恢复验证与防复发

验证：DNS P99 回到 8ms 基线量级；应用超时率从 6% 降到基线；缓存命中率回升；conntrack 使用率回落并保持稳定；观察至少一个完整高峰窗口，确认扩副本后无新故障域。

防复发：CoreDNS 部署强制反亲和与多节点分布；为 DNS 延迟 P99、缓存命中率、CPU throttling 和 conntrack 使用率建立监控告警；应用侧治理 `ndots`/搜索域配置减少无效查询；把上游 DNS 健康纳入依赖监控。

直接原因/根因/放大因素：直接原因是解析流量在单节点两个副本上同时过载（CPU throttling + conntrack 压力）；根因是 CoreDNS 副本未做故障域分散且资源配额未随查询量增长校准；放大因素是缓存命中率下降让更多请求走上游，以及缺少 DNS 延迟告警导致问题持续到 6% 超时。

## 简短回答

直接 IP 成功说明后端没问题，故障在 DNS 链路。三个信号连起来看：两个 CoreDNS 副本在同一节点，CPU throttling 说明配额或节点 CPU 争抢是瓶颈；缓存命中率下降说明查询重复走上游；conntrack 90% 说明节点连接表有压力、可能丢包。三者叠加把 P99 从 8ms 推到 1.2s，6% 超时是末端表现。

止损先把 CoreDNS 扩到 4～6 个副本并配反亲和分散到不同节点，同时解决容量和单故障域；证据指向 CPU 的话调高配额。然后按证据分线治理：上游慢就治上游并优化缓存，conntrack 压力就排查什么连接在暴涨。验证以 P99 回基线、超时归零、缓存命中回升、conntrack 回落、观察一个完整高峰窗口为准，并补 DNS 延迟和 conntrack 告警。

## 实战场景

### 环境

- 集群约 800 个 Pod 依赖 Service DNS 解析（模拟构造值，体现查询规模）。
- CoreDNS 两个副本运行在同一节点（模拟构造值，制造单故障域风险）。
- 目标 Service 的 Endpoint 正常（模拟构造值）。

### 异常现象

- DNS P99 从 8ms 升至 1.2s（模拟构造值，衡量退化幅度）。
- 约 6% 的应用请求超时（模拟构造值，关联业务影响）。

### 已知条件

- CoreDNS CPU throttling 高（模拟构造值，指向配额/节点争抢）。
- CoreDNS 缓存命中率下降（模拟构造值，指向查询重复走上游）。
- 问题节点 conntrack 使用率约 90%（模拟构造值，指向节点连接表压力）。

### 排除条件

- 目标 Service 的 Endpoint 正常，直接 IP 调用成功（模拟构造值，排除业务后端故障）。

### 业务约束

- 不能让应用全部改 IP（不能靠绕开 DNS 来恢复）。
- 需快速恢复解析，并避免单节点风险（副本必须分散）。

### 要求做出的处理判断

请说明如何区分 CoreDNS 资源、上游 DNS 与节点 conntrack 三类假设，如何快速止损并避免单节点风险，以及如何验证缓存与 conntrack 恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| Pod 800 个 | 模拟构造值 | 体现查询规模，判断副本数与 CPU 配额是否匹配。 |
| DNS P99 8ms→1.2s | 模拟构造值 | 衡量退化幅度，判断止损紧迫性。 |
| 超时率 6% | 模拟构造值 | 关联业务影响，决定是否需要立即扩容止损。 |
| conntrack 90% | 模拟构造值 | 提示节点级因素：连接表压力可能叠加丢包。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的 CoreDNS 配置、节点规格、上游依赖与业务 SLO 为准。

## 常见追问

### 追问 1：为什么 800 个 Pod 的查询量会让 CoreDNS CPU 吃紧？

每个 Pod 的每次解析都先到 CoreDNS，常见的 `ndots:5` 配置还会让一次查询产生多次搜索域尝试；如果缓存命中率低，每次都要向上游转发并等待。QPS 与单副本的 CPU 吞吐不匹配时，cgroup CPU quota 用尽即开始 throttling，延迟以排队为主。所以扩容副本和降低无效查询（调 `ndots`/搜索域）是同一问题的两面。

### 追问 2：conntrack 满了为什么表现为 DNS 延迟而不是连接失败？

conntrack 表满时新连接建立可能被内核丢弃或报错，UDP 的 DNS 请求表现为"请求发出但无响应"，客户端重试后累积延迟；TCP 应用则表现为连接失败或超时。题中 90% 使用率意味着临界风险，需要看 insert 失败计数确认是否已经在丢包，而不只是看使用率。

### 追问 3：把 CoreDNS 副本扩到 6 个就一定快吗？

不一定。扩容解决的是"CPU/单故障域"维度；如果瓶颈在上游 DNS 慢或 conntrack 满，副本再多也快不起来。所以先看指标分流：`forward` 相关指标的延迟高说明上游有问题；本地处理延迟高说明 CPU；节点丢包说明 conntrack。扩容只是第一步止损，根因治理要按证据走。

### 追问 4：`nf_conntrack_max` 能直接调大吗？

要谨慎。调大 conntrack 表会占用节点内存（每项约几百字节，具体随内核版本），还要确认系统没有依赖该参数的调整（如 systemd 配置），改完验证 `conntrack -S` 的失败计数归零。更根本的做法是治理连接暴涨的来源——比如批量健康检查、长连接泄漏、出站连接风暴。

## 易错点

- 看到应用超时先查业务后端，忽略"直接 IP 成功"已经排除了后端，问题在 DNS 链路。
- 把 P99 恶化全部归因于 CPU，忽略缓存命中率与 conntrack 两个独立信号。
- 只扩副本不配反亲和，把 800 个 Pod 的解析流量继续压在同一节点的多个副本上。
- 恢复后只看"超时少了"，不看缓存命中率与 conntrack 是否回落，遗漏复发隐患。

## 相关命令 / 配置 / 示例

```bash
# 确认 CoreDNS 副本分布与资源使用
kubectl get pods -n kube-system -l k8s-app=kube-dns -o wide
kubectl top pods -n kube-system -l k8s-app=kube-dns

# 从问题节点看 conntrack 使用与丢弃计数
# 在对应节点执行（需节点权限）：
conntrack -S | grep -E "insert_failed|drop"
sysctl net.netfilter.nf_conntrack_max net.netfilter.nf_conntrack_count

# 从 Pod 内直接测 DNS 解析延迟（对比 CoreDNS 与上游）
kubectl exec -it <pod> -n <namespace> -- time nslookup <svc>.<namespace>.svc

# 查看 CoreDNS 配置与缓存插件
kubectl get configmap -n kube-system coredns -o yaml
```

```yaml
# CoreDNS Deployment 反亲和示例：强制副本分散到不同节点
spec:
  replicas: 4
  template:
    spec:
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            - labelSelector:
                matchLabels:
                  k8s-app: kube-dns
              topologyKey: kubernetes.io/hostname
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：网络路径 / 状态变化 / 故障恢复
- 动画说明：可以展示"Pod 查询 → 节点 resolv.conf → CoreDNS（CPU 排队、缓存未命中转发上游、节点 conntrack 压力）→ 上游响应 → P99 恶化 → 扩副本分散 + 治理上游/conntrack 后恢复"的解析路径与状态变化。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
