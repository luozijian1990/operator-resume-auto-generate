# Prometheus Targets 大面积 Down？

# 题目：Prometheus Targets 大面积 Down？

## 使用说明

Prometheus 通过 Kubernetes 服务发现采集 1200 个目标，一次 RBAC 变更后 70% targets 消失，保留的目标仍正常采集，日志出现 `list/watch forbidden`，配置重载成功。回答重点不是罗列服务发现原理，而是判断"targets 消失"与"目标真实故障"是两类不同问题，先验证 ServiceAccount 权限与发现对象，再以回滚或修复 RBAC 止损，最后确认目标与时间序列的连续性。

题目中的目标数量、消失比例、变更时间窗口和保留目标成功率是为形成面试判断而构造的条件，不代表固定生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.observability，可观测性）
- 技术主题：Prometheus Kubernetes 服务发现失效导致 Targets 大面积消失
- 难度：中级
- 高频程度：中
- 适合岗位：可观测性工程师 / SRE / 运维工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立多个假设（RBAC、selector/relabel 变化、API 发现延迟），独立确定证据优先级，并在"不能逐个静态添加目标、需恢复动态发现并保持最小权限"的约束下完成在线止损、恢复和验证。

## 面试官考察点

- 是否理解 Kubernetes 服务发现依赖 Prometheus 运行身份的 RBAC 权限（对 Service、Endpoint、Pod 等资源的 list/watch），而不是只依赖网络连通。
- 是否能区分"targets 在抓取列表里消失"和"targets 存在但 down"：前者是发现层失效，后者才是采集或 exporter 问题。
- 是否能解释为什么配置重载成功不能证明发现正常（语法校验与权限校验是两回事）。
- 是否能给出最小权限修复方案，并验证目标与时间序列的连续性，避免出现监控盲区。

## 回答思路

1. 先确认影响面和紧急程度：70% targets 消失意味着大面积监控盲区，但保留目标仍正常采集，说明采集引擎本身健康；先确认业务侧是否真实故障，避免把"监控失明"误判为"业务恢复"。
2. 建立可证伪假设：RBAC 权限变更导致 list/watch forbidden、selector/relabel 规则变化、Kubernetes API 服务发现延迟或中断；同时保留配置语法错误之外的观测口径问题。
3. 按证据优先级取证：看 Prometheus 日志（`list/watch forbidden` 关键词）、`/-/targets` 的发现结果、最近变更时间线（RBAC 变更与 targets 消失是否 3 分钟内对齐）、ServiceAccount 绑定情况。
4. 在业务约束内止损：优先回滚 RBAC 变更或修复权限，恢复动态发现；不逐个静态添加目标，因为那既违反最小权限目标，也无法覆盖持续变化的目标集合。
5. 恢复验证：确认 1200 个目标重新发现并 `up`，关键时间序列没有产生不可恢复的缺口，采样连续性回到基线。
6. 防复发：RBAC 变更护栏、变更后自动验证、目标数量告警、定期巡检。

## 标准答案

### 结论

这是 Kubernetes 服务发现权限失效导致的大面积目标消失：一次 RBAC 变更后，Prometheus 使用的 ServiceAccount 失去了对发现对象（如 Service、Endpoint、Pod）的 list/watch 权限，日志出现 `list/watch forbidden`，所以 70% 的 targets 从抓取列表消失。保留目标仍正常采集说明采集引擎本身没问题。止损方式是恢复 RBAC 权限（回滚变更或按最小权限重新授予），而不是逐个静态添加目标。

### 原理

Prometheus 的 `kubernetes_sd_configs` 通过 Kubernetes API 以 list/watch 方式发现目标：它需要以运行身份（ServiceAccount）获取 Service、Endpoint、Pod、Ingress 等资源的读取权限，权限由 ClusterRole + RoleBinding/ClusterRoleBinding 授予。RBAC 变更后，list/watch 被拒绝，发现结果清空，targets 就从抓取列表消失。配置重载成功只说明配置文件语法正确，与运行时权限无关，所以"重载成功"不能作为发现正常的证据。保留目标仍正常采集，则证明 scrape 引擎、网络和 exporter 链路正常，问题收敛在发现层。

### 实战

1. 先确认影响面和紧急程度：确认 1200 个目标里约 70% 消失（约 840 个），保留目标 100% 采集成功；同时对照业务侧是否真实异常，避免把监控盲区误读为业务健康。发现失效意味着核心告警可能出现大面积盲区，需要按事故处理。
2. 取证：先看 Prometheus 日志中的 `list/watch forbidden` 及涉及的资源；再看最近变更——RBAC 变更与 targets 消失是否在约 3 分钟窗口内对齐；然后用 `kubectl` 核对 Prometheus 所在命名空间的 ServiceAccount、ClusterRole 和绑定，确认它是否还有 Service/Endpoint/Pod 的 get/list/watch 权限。
3. 排除其他假设：selector/relabel 变化只会影响部分目标，不会出现大规模 forbidden 日志；Kubernetes API 发现延迟通常表现为目标缓慢恢复而非日志直接报权限错误。以日志关键词为第一证据。
4. 止损：优先回滚本次 RBAC 变更（应用上一版 ClusterRole/Binding），或按最小权限补全缺失资源权限并等待发现结果刷新。不逐个静态添加目标：1200 个目标的集合是动态的，静态添加既无法覆盖未来变化，也与"保持最小权限"的目标冲突。
5. 恢复验证：确认 `/targets` 页面所有目标重新出现，`up` 时间序列回补；检查关键业务的时间序列在盲区窗口前后是否连续，是否存在无法用重扫补回的数据缺口；观察一个完整抓取周期或高峰窗口，确认发现结果稳定。
6. 根因与防复发：直接原因是 RBAC 权限被收窄，根因是缺少变更护栏，放大因素是发现失效时没有"目标数量断崖"类告警。防复发：RBAC 变更纳入评审与演练、变更后自动执行发现自检、对 target 总数和 `up` 比例建立告警、定期核对 ServiceAccount 权限基线。

### 注意事项

- 权限收窄要以最小权限为边界，不能为了恢复监控一次性授予过宽权限。
- `list/watch forbidden` 的日志关键词是区分 RBAC 问题与其他发现问题的关键证据，但具体日志字段和格式随版本变化。
- 本场景所有数值都是构造条件；目标数、盲区比例、时间窗口的告警阈值必须结合版本、历史基线和业务 SLO 验证。

## 简短回答

先判断这是发现层失效而不是目标故障：保留目标正常采集，说明采集引擎没问题；日志里的 `list/watch forbidden` 指向 RBAC 权限变更。

取证把时间线对齐：RBAC 变更后约 3 分钟 targets 开始消失，说明是权限收窄导致 ServiceAccount 无法 list/watch Service、Endpoint、Pod。

止损优先回滚 RBAC 变更或按最小权限补权，等待发现刷新；不逐个静态添加目标。恢复后用 `/targets`、`up` 指标和关键时间序列连续性验证，再补目标数量告警和变更护栏防复发。

## 实战场景

### 环境

- Prometheus 通过 Kubernetes 服务发现（`kubernetes_sd_configs`）采集约 1200 个目标（模拟构造值，用于体现动态发现的规模）。
- Prometheus 运行在 Kubernetes 中，使用专属 ServiceAccount 与 RBAC 权限访问 API。

### 异常现象

- 一次 RBAC 变更后，约 70% 的 targets 从抓取列表消失（模拟构造值，用于衡量监控盲区比例）。
- Prometheus 日志出现 `list/watch forbidden` 相关记录。
- 保留的约 30% 目标仍 100% 正常采集（模拟构造值，用于排除采集引擎故障）。

### 已知条件

- targets 消失发生在 RBAC 变更后约 3 分钟（模拟构造值，用于把现象与变更时间线对齐）。
- 配置重载成功：说明配置文件语法正常，但权限问题不会被重载检查发现。

### 排除条件

- 目标 Pod 与 exporter 自身健康，网络可达：目标真实故障可以排除。
- 保留目标 100% 采集成功：scrape 引擎和抓取链路正常。

### 业务约束

- 不能逐个静态添加目标：目标集合动态变化，静态配置无法覆盖，且与保持最小权限的目标冲突。
- 需要恢复动态发现并保持最小权限：不能为恢复监控授予过宽权限。

### 要求做出的处理判断

- 请说明如何取证区分 RBAC 权限、selector/relabel 变化和 API 发现延迟三类假设。
- 请说明止损选择：回滚 RBAC 变更还是补全权限，为什么不能静态添加目标。
- 请说明如何验证发现恢复和时间序列连续性，以及如何防复发。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 1200 个目标 | 模拟构造值 | 体现动态发现规模，排除"逐个静态添加"方案的可行性。 |
| 消失 70% | 模拟构造值 | 衡量监控盲区大小，决定按事故处理并优先恢复。 |
| 变更后 3 分钟 | 模拟构造值 | 把 targets 消失与 RBAC 变更对齐，用于区分发现延迟与权限失效。 |
| 保留目标 100% 成功 | 模拟构造值 | 排除采集引擎和网络假设，把问题收敛到发现层。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的版本、配置、监控口径、历史基线和业务 SLO 为准。

## 常见追问

### 追问 1：为什么配置重载成功不能说明发现正常？

重载只做配置文件的语法和一致性校验，不检查运行时权限。`kubernetes_sd_configs` 的 list/watch 权限是运行时对 API 的请求，重载时 Prometheus 不会发起这些请求，因此权限被收窄时重载依然成功，直到下一次发现刷新才报 `forbidden`。这正好解释了"重载成功 + 大面积目标消失"并存的现场。

### 追问 2：如果回滚 RBAC 变更也回滚不了（比如配置已不可用），怎么办？

按最小权限补全权限：核对 Prometheus 发现需要的资源（Service、Endpoint、Pod 以及用到的 Ingress/Node 等）的 get/list/watch 权限，以现有 ServiceAccount 为基础补全并复核绑定对象是否指对了 ServiceAccount。补全后观察发现结果刷新，并用 `kubectl auth can-i` 一类校验先行验证权限再等待生效。

### 追问 3：怎么区分"目标消失"和"目标存在但 down"？

目标消失是发现层问题：targets 页面里目标直接不见，`up` 序列整个缺失；目标 down 是采集层问题：目标仍在列表里，但 `up` 为 0 且有 `scrape_error` 之类信息。两者的止损手段完全不同：前者修发现权限，后者查 exporter、网络和抓取配置。本题 70% 目标从列表消失且日志报 forbidden，指向前者。

### 追问 4：恢复后发现盲区窗口内的时间序列有缺口，怎么处理？

先确认缺口的量级和覆盖范围：如果缺口窗口内有重要指标需要补数据，评估能否用重放、备份或二次抓取补回；无法补回的缺口要明确记录，并评估是否影响告警审计。防复发层面，把"发现目标总数断崖"和"up 比例低于基线"纳入告警，让这类盲区在下次发生时第一时间被看到。

## 易错点

- 看到 targets 大面积消失就怀疑 exporter 或网络，忽略发现层权限问题。
- 把"配置重载成功"当作发现正常的证据。
- 为快速恢复逐个静态添加目标，既违反最小权限原则，也掩盖了动态发现的真实问题。
- 回滚权限时过度授权，把生产权限基线彻底放宽。
- 恢复后只看 `/targets` 变绿，没有验证关键时间序列在盲区窗口是否连续。
- 把 1200 个目标、70% 消失等模拟值当成通用生产阈值，实际阈值必须结合历史基线和 SLO 验证。

## 相关命令 / 配置 / 示例

```bash
# 查看当前发现结果、up 状态和错误信息
curl -s http://localhost:9090/api/v1/targets | jq '.data.activeTargets[] | {scrapeUrl, health, lastError}'

# 查看最近变更与发现相关的日志（具体日志字段随版本变化）
journalctl -u prometheus --since "1 hour ago" | grep -iE "discovery|kubernetes|forbidden"

# 核对 ServiceAccount 是否还有发现所需权限
kubectl auth can-i list services --as=system:serviceaccount:<ns>:<prometheus-sa>
kubectl auth can-i list endpoints --as=system:serviceaccount:<ns>:<prometheus-sa>

# 回滚最近一次 RBAC 变更
kubectl rollout undo clusterrolebinding/prometheus-discovery
```

```yaml
# 最小权限示例：只授予发现所需资源（按实际版本与资源核对，NEEDS_VERIFY）
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: prometheus-sd-reader
rules:
  - apiGroups: [""]
    resources: ["services", "endpoints", "pods", "nodes"]
    verbs: ["get", "list", "watch"]
  - apiGroups: ["networking.k8s.io"]
    resources: ["ingresses"]
    verbs: ["get", "list", "watch"]
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 故障恢复
- 动画说明：可以展示"Prometheus 以 ServiceAccount 对 Kubernetes API list/watch → RBAC 变更后请求被拒 → 发现结果清空 → targets 从抓取列表消失 → 修复权限后目标逐步回填"的状态链，并对比 targets 消失与 target down 两种现象的区别。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
