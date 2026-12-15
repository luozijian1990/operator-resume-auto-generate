# Service 有 ClusterIP 但 EndpointSlice 为空？

# 题目：Service 有 ClusterIP 但 EndpointSlice 为空？

## 使用说明

一个 Deployment 运行着 10 个 Ready Pod，Service 暴露内部 API。调用 ClusterIP 全部超时，直接访问 Pod IP 却全部成功；Endpoints/EndpointSlice 为空，Service selector 与 Pod label 只差一个版本值。kube-proxy/CNI 和 DNS 均正常。回答重点不是背 Service 概念，而是理解"ClusterIP 不可达"如何沿"selector → EndpointSlice → kube-proxy 规则"的链路定位，以及如何在不能修改所有调用方、需避免错误选中旧版本的约束下选择修 Service 还是修 Pod 标签，并做端到端验证。

题目中的 Pod 数、成功率与恢复目标是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.network-gateway，网络与入口）
- 技术主题：K8s Service 服务发现与 EndpointSlice 排障
- 难度：中级
- 高频程度：高
- 适合岗位：Kubernetes 平台工程师 / SRE / 运维工程师 / 网络运维
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"selector 不匹配、readiness 未满足、端口/targetPort 映射错误"等多个假设，独立确定证据优先级，并在"不能修改所有调用方、需恢复稳定服务发现并避免错误选中旧版本"的约束下完成修复选择与端到端验证。

## 面试官考察点

- 是否理解 Service 到后端的完整链路：selector 匹配 → EndpointSlice 生成 → kube-proxy/CNI 规则 → 数据面转发，并知道 ClusterIP 超时与直接访问 Pod 成功的差异说明问题在服务发现层。
- 是否能通过对比 Service selector 与 Pod label 找出"只差一个版本值"的漂移，并判断修复 Service 还是修复 Pod 标签的爆炸半径。
- 是否具备在恢复目标（5 分钟）内完成止损、修正、端到端验证与防复发的闭环能力。

## 回答思路

1. 先确认影响面和紧急程度：所有 ClusterIP 调用超时的范围、与最近发布的版本标签变更时间线是否一致。
2. 建立多个可证伪假设：selector 与 label 不匹配、Pod readiness 未满足、端口/targetPort 映射错误、EndpointSlice 生成链路异常。
3. 按"低成本且高解释力"优先取证：先看 EndpointSlice 内容与 Service selector，再对照 Pod label 与 readiness。
4. 在线止损：在 5 分钟目标内选择修复点，优先改 Service selector（不改 Pod，避免触发滚动）。
5. 定向处置：修正后验证 EndpointSlice 生成与转发链路，再做端到端验证。
6. 验证恢复并给出防复发措施：服务发现稳定、调用恢复、观察一个完整窗口。

## 标准答案

结论：直接访问 Pod IP 成功、kube-proxy/CNI 与 DNS 正常，说明应用本身、节点转发基础都健康，问题收敛在 Service 的服务发现层：Service 的 selector 没有匹配到任何 Pod（或匹配到的 Pod 不满足条件），Endpoints/EndpointSlice 为空，kube-proxy 没有可用的后端地址，ClusterIP 转发自然全部失败。已知"selector 与 Pod label 只差一个版本值"，最可能的直接原因是版本标签漂移，而不是转发链路故障。

### 1. 原理：ClusterIP 的转发依赖什么

Service 建立后，Endpoint 控制器持续执行 selector 匹配：只有 label 与 selector 完全一致、且处于 Ready 状态的 Pod 才会进入 Endpoints/EndpointSlice。kube-proxy（或 CNI 的 Service 处理组件）再根据 Endpoints 生成 ClusterIP 的转发规则。链路中任何一环为空，ClusterIP 就不可达：

- selector 与 Pod label 不完全相等 → 匹配 0 个 Pod；
- 匹配到的 Pod 未 Ready → 被过滤（除非 `publishNotReadyAddresses` 被显式开启）；
- 端口/targetPort 不匹配 → 转发到错误端口，表现为连接失败而不是纯超时（本题明确是超时 + EndpointSlice 为空，指向第一种）。

"直接访问 Pod IP 成功"与"ClusterIP 超时"并存，是服务发现层故障的典型指纹：后端在，但没进入 Service 的可用后端集合。

### 2. 取证：先看链路每层

第一优先：`kubectl get endpointslices -n <ns> -l kubernetes.io/service-name=<svc>` 确认 addresses 是否为空、以及 EndpointSlice 本身是否存在；`kubectl get svc <svc> -o yaml` 读取 selector 的精确值。

第二优先：`kubectl get pods -n <ns> --show-labels` 对照 Pod label；"只差一个版本值"意味着例如 Service selector 是 `app: api, version: v2`，而当前 Ready Pod 的 label 是 `version: v1`（或反之）。用 `kubectl get pods -n <ns> -l <selector 表达式>` 直接验证匹配数。

第三优先：确认 Pod 的 readiness（`kubectl get pods` 的 READY 列）与 `targetPort` 是否与容器实际监听端口一致，排除被 Ready 过滤与端口错误两类假设。

### 3. 止损：5 分钟内先恢复服务发现

在"不能修改所有调用方"的约束下，修复点只能在 Service 或 Pod 标签上选：

- 优先修改 Service 的 selector 使其与当前 Ready Pod 的 label 精确一致——这是控制面对象，改动即时且不影响 Pod 生命周期；
- 不建议为止损去批量改 Pod label：label 由 Deployment 模板管理，直接改 Pod label 会与控制器期望不一致，且可能触发意外滚动；
- 若存在旧版本 Pod 同时在跑，修改 selector 时要保持"版本值"精确匹配，避免只按 `app` 匹配导致把旧版本 Pod 也纳入后端（约束明确要求避免错误选中旧版本）。

### 4. 处置：修正并验证

- 修改 Service selector 后，Endpoint 控制器会立即重建 Endpoints/EndpointSlice；用 `kubectl get endpointslices` 确认 addresses 出现 10 个 Pod IP，addressType 与 ports 正确；
- 端到端验证：从任意 Pod 通过 ClusterIP 访问服务（如 `curl http://<cluster-ip>:<port>`），再从 Service DNS 名访问一次，确认两条路径都通；
- 若验证中发现端口仍不对，再检查 `port/targetPort` 映射与容器监听端口；若发现匹配数量不足，检查 Pod readiness 与 `publishNotReadyAddresses` 配置。

### 5. 恢复验证与防复发

验证：EndpointSlice addresses 10/10；通过 ClusterIP 与 DNS 名访问成功率恢复；业务成功率回到基线；观察至少一个完整高峰窗口，确认无间歇性空 Endpoints。

防复发：发布流水线在变更 label/selector 后自动校验"selector 匹配到的 Ready Pod 数 > 0"；为"Endpoints 数量为 0"和"匹配数骤降"配置告警；把 selector 与 Deployment 模板 label 的一致性检查纳入发布门禁。

直接原因/根因/放大因素：直接原因是 Service selector 与 Pod label 的版本值不一致导致 0 匹配；根因是发布流程缺少"selector 匹配校验"；放大因素是只监控 Pod 可用性、不监控 Endpoints 数量，导致问题在流量层面暴露前无人察觉。

## 简短回答

ClusterIP 全部超时 + 直接访问 Pod IP 成功 + kube-proxy/CNI/DNS 正常，问题基本锁定在服务发现层。我先看 `kubectl get endpointslices` 确认 addresses 为空，再对比 Service 的 selector 和 Pod 的 label——已知只差一个版本值，比如 selector 是 `version=v2` 而 Ready Pod 是 `version=v1`，匹配 0 个，Endpoints 自然为空，ClusterIP 就没有后端可转发。

止损上优先改 Service selector 与当前 Ready Pod 精确匹配，不改 Pod label（避免触发滚动），同时保持版本值精确，防止把旧版本 Pod 也纳入后端。改完确认 EndpointSlice 出现 10 个地址，再从 Pod 里用 ClusterIP 和 DNS 名各访问一次做端到端验证。防复发靠发布流水线校验 selector 匹配数、监控 Endpoints 数量为 0 的告警。

## 实战场景

### 环境

- Deployment 运行 10 个 Ready Pod（模拟构造值），对外以 Service（ClusterIP）暴露内部 API。
- kube-proxy/CNI 与 DNS 均正常（模拟构造值，排除数据面与解析层原因）。

### 异常现象

- 调用 ClusterIP 全部超时（模拟构造值，衡量影响面）。
- 直接访问 Pod IP 成功，成功率 10/10（模拟构造值，提供后端健康对照）。

### 已知条件

- Endpoints/EndpointSlice 为空（模拟构造值，定位到服务发现层）。
- Service selector 与 Pod label 只差一个版本值（模拟构造值，如 `version=v2` vs `version=v1`，构成核心证据方向）。

### 排除条件

- kube-proxy/CNI 和 DNS 正常（模拟构造值，排除转发与解析链路）。
- 应用本身健康（直接访问 Pod IP 10/10 成功）。

### 业务约束

- 不能修改所有调用方（调用方众多，只能修 Service/Pod 侧）。
- 需恢复稳定服务发现，并避免错误选中旧版本 Pod 进入后端。

### 要求做出的处理判断

请说明如何验证 selector/label 与 readiness，如何选择修 Service 或 Pod 标签，如何在 5 分钟恢复目标内完成止损与端到端验证。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| Ready Pod 10 个 | 模拟构造值 | 确认后端数量，用于验证修复后 EndpointSlice 应出现 10 个地址。 |
| Endpoint 0 | 模拟构造值 | 定位故障在服务发现层：后端存在但未被纳入。 |
| 直接 Pod 成功 10/10 次 | 模拟构造值 | 排除应用与节点转发，收敛到 selector 匹配链路。 |
| 恢复目标 5 分钟 | 模拟构造值 | 约束动作选择：优先可逆且快速的 Service 侧修改。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的 Service 配置、版本标签策略与业务 SLO 为准。

## 常见追问

### 追问 1：为什么优先改 Service selector 而不是 Pod label？

改 Service 是控制面对象的原子修改，Endpoint 控制器即时重建 Endpoints，不触碰 Pod 生命周期；改 Pod label 则与 Deployment 模板不一致，控制器可能在下次 reconcile 时把 label 改回来或触发滚动。对"版本值漂移"这种错位，修哪一端取决于哪端才是期望的真相——通常以 Deployment 模板（Pod label）为真相，修改 Service 去匹配它。

### 追问 2：如果匹配到的 Pod 存在但全部未 Ready，Endpoints 会是什么样？

默认情况下 Ready 条件不满足的 Pod 不会出现在 EndpointSlice 的 ready addresses 里（会被过滤或标记为 not-ready），效果同样是"有 Pod 但可用后端为空"。所以要同时核对 READY 列与 readiness 探针，不能只看 label 匹配数。

### 追问 3：为什么不能直接放宽 selector 只匹配 `app` 标签？

selector 是精确匹配集合，放宽成只匹配 `app` 会把所有版本、所有环境标签的 Pod 都纳入后端；如果旧版本 Pod 还在线且行为不兼容，流量会被错误转发到旧版本，造成混流问题。本题明确要"避免错误选中旧版本"，所以必须保持版本值精确。

### 追问 4：怎么验证修复真的生效，而不只是 EndpointSlice 有值？

三层验证：一是 EndpointSlice 的 addresses 数量与 Ready Pod 一致且 addressType/ports 正确；二是从集群内 Pod 通过 ClusterIP 和 Service DNS 名各访问一次成功；三是观察一个完整高峰窗口确认业务成功率恢复、无间歇性空 Endpoints。任何一层不过都说明还有未闭合的环节。

## 易错点

- 一看到 ClusterIP 不通就怀疑 kube-proxy/CNI，忽略先查 EndpointSlice 是否为空。
- 直接把 selector 放宽到只匹配 app 标签，把旧版本 Pod 错误纳入后端。
- 通过批量改 Pod label 止损，与 Deployment 模板不一致导致控制器回改或触发滚动。
- 只看 EndpointSlice 有地址就宣布恢复，不做 ClusterIP 与 DNS 名的端到端验证。

## 相关命令 / 配置 / 示例

```bash
# 查看 EndpointSlice 内容（最优先证据）
kubectl get endpointslices -n <namespace> -l kubernetes.io/service-name=<svc> -o yaml
kubectl get endpoints -n <namespace> <svc>

# 查看 Service selector 与 Pod label 对照
kubectl get svc <svc> -n <namespace> -o jsonpath='{.spec.selector}{"\n"}'
kubectl get pods -n <namespace> --show-labels

# 用 selector 表达式直接验证匹配数量
kubectl get pods -n <namespace> -l 'app=api,version=v2'
kubectl get pods -n <namespace> -l 'app=api,version=v1'

# 端到端验证：从 Pod 内访问 ClusterIP 与 DNS 名
kubectl exec -it <pod> -n <namespace> -- curl -sS http://<cluster-ip>:<port>/healthz
kubectl exec -it <pod> -n <namespace> -- curl -sS http://<svc>.<namespace>.svc:<port>/healthz
```

```yaml
# Service selector 示例：必须与 Ready Pod 的 label 精确一致
apiVersion: v1
kind: Service
metadata:
  name: internal-api
  namespace: production
spec:
  selector:
    app: api
    version: v2
  ports:
    - port: 8080
      targetPort: 8080
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：网络路径 / 状态变化 / 故障恢复
- 动画说明：可以展示"Pod Ready → selector 匹配 → EndpointSlice 生成 → kube-proxy 规则 → ClusterIP 转发"的链路，并对比"版本标签不匹配时 EndpointSlice 为空、ClusterIP 超时"与"修正 selector 后地址恢复、流量打通"两种状态。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
