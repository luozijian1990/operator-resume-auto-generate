# Deployment Rollout 卡在 Readiness？

# 题目：Deployment Rollout 卡在 Readiness？

## 使用说明

一个 30 副本的服务以 maxUnavailable 10%、maxSurge 20% 的滚动策略发布，发布 20 分钟仍处于 Progressing，新 Pod 都是 Running 但 Ready 0/1。已知 readiness 端点依赖"新建缓存键"，旧版本不需要该键；Service、镜像和节点资源均正常。回答重点不是背滚动更新参数，而是理解滚动策略如何被"新副本不 Ready"卡住、如何沿 readiness 失败链取证，并在旧版本容量只剩峰值 80%、不能继续大量下线的约束下决定修配置、回滚还是调整发布策略。

题目中的副本数、Ready 数量、持续时间与容量比例是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.cicd-release，CI/CD 与发布）
- 技术主题：K8s Deployment 滚动发布卡在 Readiness
- 难度：中级
- 高频程度：高
- 适合岗位：Kubernetes 平台工程师 / SRE / DevOps / 云原生运维
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"readiness 语义与启动依赖、配置未同步、progressDeadline 与滚动参数不匹配"等多个假设，独立确定证据优先级，并在"旧版本容量只剩峰值 80%、不能继续大量下线"的约束下完成暂停、修复/回滚与恢复验证。

## 面试官考察点

- 是否理解 maxUnavailable/maxSurge 如何决定滚动节奏，以及"新副本不 Ready"为什么会让 rollout 停摆而不是继续替换。
- 是否能沿 readiness 失败链取证：先看探针端点本身，再看它依赖的缓存键、配置与初始化顺序。
- 是否具备在"不能继续大量下线"约束下，正确选择暂停、修配置、回滚或调整发布策略的能力，并给出可证伪的恢复标准。

## 回答思路

1. 先确认影响面和紧急程度：发布 20 分钟仍 Progressing、新 Pod 0/9 Ready 的范围，判断是否已接近 progressDeadline。
2. 建立多个可证伪假设：readiness 依赖未初始化（缓存键缺失）、配置未同步（新版本引用的配置没有下发）、探针语义或超时设置不合理、滚动参数与容量不匹配。
3. 按"低成本且高解释力"优先取证：先看 rollout 状态与探针失败原因，再查缓存键是否存在、配置是否一致。
4. 在线止损：暂停 rollout，控制影响面；评估回滚是否比修复更快更安全。
5. 定向处置：按证据选择"补初始化/修配置"或"回滚"或"调整发布参数"。
6. 验证恢复并给出防复发措施：rollout 完成、新 Pod 全部 Ready、业务成功率恢复并观察一个完整高峰窗口。

## 标准答案

结论：rollout 卡住是新副本 readiness 一直不通过的直接结果：maxUnavailable 10%（最多 3 个）限制了旧副本可下线数量，maxSurge 20%（最多 6 个）限制了新副本数量（30+6=36，其中 9 个新 Pod 已创建），新 Pod Ready 0/9 无法进入 available，Deployment 既不能继续替换也不会回滚，只能停在 Progressing。20 分钟已经接近或超过 progressDeadlineSeconds 的默认预算，需要尽快决策。readiness 依赖"新建缓存键"而旧版本不需要，是最有价值的线索：新版本探针在等一个尚未就绪的依赖。

### 1. 原理：滚动参数如何决定卡点

Deployment 滚动更新的每一步都在 `maxUnavailable` 与 `maxSurge` 的边界内进行：新 ReplicaSet 按 surge 上限创建新 Pod；新 Pod 必须 Ready（available）后，旧副本才被允许继续下线。如果新 Pod 永远不 Ready，available 数量不足，控制器就停在"旧副本 27 个 + 新副本 9 个但 0 available"的状态。Progressing 状态持续超过 `progressDeadlineSeconds`（默认为 600 秒，具体以版本为准）后，Deployment 会把条件标记为 Progressing=False，但不会自动回滚——回滚始终是人的决策。

### 2. 取证：沿 readiness 失败链走

第一优先：看 rollout 状态与新 Pod 的探针失败原因：`kubectl rollout status`、`kubectl describe deploy` 的 Conditions、`kubectl get pod -o yaml` 里 readinessProbe 的配置与 `kubectl describe pod` 的 Unhealthy 事件。确认失败的是探针端点的返回内容还是超时。

第二优先：验证"新建缓存键"假设：查新版本代码引用的缓存键在缓存集群中是否存在、是否由初始化 Job/迁移步骤创建、初始化是否已成功执行。readiness 端点返回失败的具体内容（如 key not found）是决定性证据。

第三优先：核对配置同步：新版本引用的 ConfigMap/环境变量（如缓存地址、key 前缀）是否与预发一致，是否漏下发导致探针查了错误的缓存实例。

### 3. 止损：暂停与评估回滚

- 先 `kubectl rollout pause` 冻结，防止参数变化或后续操作继续扩大影响；
- 评估两条止损路径：旧版本容量只剩峰值 80%（模拟构造值），意味着旧版本仍能承载大部分流量但余量有限，不能继续大量下线——因此"把 rollout 推到底"的风险高于"暂停后修复或回滚"；
- 若新版本 readiness 依赖的数据缺失（缓存键未初始化），先评估补初始化是否比回滚更快、更完整；若修复链路长或不确定，回滚到上一版本更稳妥。

### 4. 处置：按证据选择路径

- 若证据指向"依赖未初始化"：执行缓存预热/初始化（如补跑 Job 或触发初始化逻辑），验证探针端点返回正常后恢复 rollout（`kubectl rollout resume`），新 Pod 会陆续 Ready 并自动完成替换；
- 若证据指向"配置未同步"：修正 ConfigMap/环境变量，触发滚动或直接修改后验证探针；注意配置修改会再生成一批 Pod，评估 maxSurge 余量；
- 若证据指向"探针语义设计缺陷"（如把需要人工初始化的依赖放进 readiness）：短期可先修配置补数据，长期要把依赖初始化纳入发布前置步骤，而不是放宽探针；
- 明确回滚时用 `kubectl rollout undo` 回到上一版本，并确认旧镜像可用、旧副本恢复满容量。

### 5. 恢复验证与防复发

验证：`kubectl rollout status` 显示成功完成；新副本全部 Ready 且 available 达到期望；业务成功率回到基线；观察至少一个完整高峰窗口（覆盖缓存预热后的首次高峰）。若走了回滚，验证旧版本容量恢复到 100% 且无混合版本流量。

防复发：把"依赖初始化/迁移"纳入发布 checklist 并在流水线预检；readiness 探针设计评审（区分应用就绪与外部依赖就绪）；为 Progressing 超时配置告警与自动通知；对大服务评估金丝雀/分批发布以降低同批次爆炸半径。

直接原因/根因/放大因素：直接原因是新版本 readiness 依赖的缓存键未就绪导致 0/9 Ready；根因是发布流程未把依赖初始化前置；放大因素是 maxUnavailable 10% + 旧容量 80% 的组合使"继续推进"与"大范围回滚"都受限，延长了决策窗口。

## 简短回答

先判断这是"卡住"而不是"慢"：maxUnavailable 10% 只允许 3 个旧副本下线，新 Pod 0/9 Ready 就永远没有 available 副本去推进替换，rollout 只能停在 Progressing，20 分钟已经逼近 progressDeadline。核心线索是新版本 readiness 端点依赖"新建缓存键"，旧版本不需要——我会先 `kubectl rollout pause` 冻结，然后查探针失败的具体返回，确认缓存键是否被初始化、初始化 Job 是否跑过、配置是否同步下发。

止损上，旧版本只剩 80% 容量，继续推进比暂停修复风险大；如果缓存键缺失，补初始化后 resume 是最快路径；如果修复链路不确定，回滚更稳妥。恢复验证以 rollout 成功、新副本全 Ready、业务成功率回基线、观察一个完整高峰窗口为准。防复发靠发布前置依赖初始化和 Progressing 超时告警。

## 实战场景

### 环境

- 30 副本服务（模拟构造值），采用 maxUnavailable 10%、maxSurge 20% 的滚动更新策略（模拟构造值）。
- 新版本 readiness 端点依赖一个"新建缓存键"，旧版本不需要该键（模拟构造值，构成核心依赖线索）。

### 异常现象

- 发布 20 分钟仍处于 Progressing（模拟构造值，接近 progressDeadline 预算）。
- 新 Pod 全部 Running，但 Ready 0/1；当前已创建的新副本数为 9（0/9 Ready，模拟构造值，由 maxSurge 20% 推出）。

### 已知条件

- Service、镜像和节点资源均正常（模拟构造值，排除 Service/镜像/节点侧原因）。
- readiness 探针失败的具体返回指向缓存键未就绪（模拟构造值，作为核心证据方向）。

### 排除条件

- 镜像拉取、节点资源与 Service 配置正常（模拟构造值）。

### 业务约束

- 旧版本容量只剩峰值的 80%（模拟构造值），不能继续大量下线旧副本。
- 服务处于在线状态，不能接受长时间不可用或容量缺口扩大。

### 要求做出的处理判断

请说明如何暂停 rollout、如何沿 readiness 失败链取证，以及如何在"不能继续大量下线"约束下决定修配置、回滚还是调整发布策略，并验证恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 副本 30 个 | 模拟构造值 | 定义容量与滚动边界（maxUnavailable 3、maxSurge 6）。 |
| 新 Pod Ready 0/9 | 模拟构造值 | 限定故障状态：已创建但零 available，rollout 无法推进。 |
| 发布持续 20 分钟 | 模拟构造值 | 与 progressDeadline 预算对比，判断决策紧迫性。 |
| 旧版容量峰值 80% | 模拟构造值 | 约束止损方案：继续推进 vs 暂停修复 vs 回滚的取舍。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的滚动参数、progressDeadline 配置、缓存基线与业务 SLO 为准。

## 常见追问

### 追问 1：progressDeadline 超了 Deployment 会自动回滚吗？

不会。progressDeadline 超时只是把 Progressing 条件置为 False 并产生事件，提醒需要人工介入；回滚是人的决策。所以告警配置很重要，不能依赖 Deployment 自动恢复。

### 追问 2：maxSurge 20% 与"9 个新 Pod"是怎么对应的？

30 副本的 20% 是 6 个，即任意时刻允许的新副本数最多 6 个（总数最多 36）。发布中已创建 9 个新 Pod 是因为"新 Pod 创建后未 Ready 不占用 available 名额，但继续创建受 surge 限制"——需要结合 controller 实际分批节奏看，9 个是模拟值，用于说明"创建了但没一个可用"的卡死状态。

### 追问 3：为什么不能直接把 readiness 探针改成"不检查缓存键"来恢复发布？

那等于把外部依赖就绪语义从发布门禁里拿掉：新版本没有缓存键也能接流量，会导致请求失败甚至雪崩。readiness 的价值就是"依赖没就绪就不接流量"，正确做法是把依赖初始化前置到发布步骤，而不是删除门禁。

### 追问 4：回滚前要确认什么？

确认三件事：上一版本镜像在 Registry 可用；旧版本配置（ConfigMap/Secret）与镜像匹配，不会被本次变更带跑；回滚后旧副本能恢复满容量并满足 maxUnavailable 边界。rollout undo 到上一版本而不是无脑删新 ReplicaSet，让控制器按策略安全替换。

## 易错点

- 看到 Running 就以为 Pod 正常，忽略 Ready 0/1 才是 rollout 卡住的直接原因。
- 把"卡在 Progressing"当成分批发布本来就慢，不对比 progressDeadline 预算，错过干预窗口。
- 为了恢复直接放宽或删除 readiness 探针，把依赖未就绪的风险放给线上流量。
- 在旧容量只剩 80% 时强行推进发布或大规模回滚，扩大容量缺口。

## 相关命令 / 配置 / 示例

```bash
# 查看 rollout 状态与卡住原因
kubectl rollout status deploy/<app> -n <namespace>
kubectl describe deploy <app> -n <namespace> | grep -A10 Conditions

# 暂停与恢复发布
kubectl rollout pause deploy/<app> -n <namespace>
kubectl rollout resume deploy/<app> -n <namespace>

# 查看新 Pod 的探针失败事件与探针配置
kubectl get pod -n <namespace> -o wide | grep -i <app>
kubectl describe pod <pod> -n <namespace> | grep -B2 -A5 "Unhealthy"
kubectl get deploy <app> -n <namespace> -o yaml | grep -A12 "readinessProbe"

# 查看上一版本（回滚决策参考）
kubectl rollout history deploy/<app> -n <namespace>
```

```yaml
# 滚动更新策略示例：参数必须与容量规划和 SLO 匹配
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 10%
      maxSurge: 20%
  progressDeadlineSeconds: 600
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：滚动更新 / 状态变化 / 故障恢复
- 动画说明：可以展示"新 ReplicaSet 按 maxSurge 建 Pod → 新 Pod 探针失败 Ready 0/1 → available 不足 → rollout 停在 Progressing → 补初始化后 resume → 新 Pod 陆续 Ready → 旧副本按 maxUnavailable 下线"的滚动状态链。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
