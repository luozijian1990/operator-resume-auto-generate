# VPA Eviction 与 PDB 形成升级死锁？

# 题目：VPA Eviction 与 PDB 形成升级死锁？

## 使用说明

12 副本服务的 VPA 处于 Auto 模式，当前内存 2Gi、推荐提升到 5Gi，PDB 为 disruptionsAllowed=0；应用观察窗口内 OOM 18 次/h、VPA updater 驱逐持续失败，节点组余量约 8Gi 不足以同时容纳新旧 Pod，OOM 由 limit 过低触发。回答重点不是背诵 VPA 组件名或驱逐 API，而是先核算滚动容量并补充节点余量，再经业务确认放宽 PDB、逐实例更新，同时保证不因同时重启全部副本而中断服务。

题目中的副本数、OOM 频率、推荐内存、节点余量和观察窗口是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：Kubernetes VPA 资源更新与 PDB 死锁的滚动处置
- 难度：高级
- 高频程度：中
- 适合岗位：SRE / 云原生运维 / DevOps / 平台工程师
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要在“持续 OOM 的紧迫性”与“不能同时重启全部副本”的可用性约束之间找平衡，理解 VPA recommender / updater / admission 三层的职责与失效点，规划“扩容加余量 → 最小幅度放开 PDB → 逐实例重建 → 回退”的完整流程，并验证 OOM、延迟与预算约束同时恢复。

## 面试官考察点

- 是否理解 VPA 的三层架构：recommender 计算推荐值、updater 驱逐并重建 Pod、admission controller 在创建时写入推荐资源。
- 是否理解 updater 驱逐受 PDB 约束时的表现：无法驱逐导致资源更新停滞，形成“推荐有了、落地不了”的死锁。
- 是否理解 OOM 的紧迫性与“同时重启全部副本”的可用性风险之间的权衡。
- 是否能设计“加容量、放开最小 disruption、逐实例更新、可回退”的组合处置。
- 是否理解 VPA 与 HPA 同时使用时的冲突风险，以及有状态 / 无状态工作负载的差异。

## 回答思路

1. 先确认影响面：OOM 18 次/h 的分布（是否集中在某几个实例）、业务延迟与错误率。
2. 区分 VPA 三层：recommender 推荐 2Gi→5Gi 是否合理，updater 为什么驱逐不动，admission 是否对新 Pod 生效。
3. 核对死锁链条：PDB=0 阻止驱逐 → 无驱逐就无法应用新资源 → 旧资源继续 OOM。
4. 找平衡点：先加节点容量或临时提高单批资源，再最小幅度放开 PDB（disruptionsAllowed=1），逐实例滚动。
5. 回退预案：如果新资源值有问题，如何快速回到 2Gi 并保护服务。
6. 验证：OOM 归零、延迟恢复、PDB 预算未超、VPA 更新模式恢复正常。

## 标准答案

### 1. 先确认影响面和紧急程度

第一步是量化紧迫性与可用性边界：

1. OOM 18 次/h 是随机分布还是集中在特定实例？OOM 后业务是否快速恢复？
2. 12 个副本中同时不可用的上限是什么（PDB=0 意味着业务承诺一个都不能主动损失）？
3. 节点余量 8Gi 是否足够支持“先起新 Pod 再删旧 Pod”的滚动模式？
4. 推荐内存 2Gi→5Gi 的来源：VPA 的观察窗口是否可信，有没有异常样本污染？

紧急度：高。持续 OOM 说明服务处于不稳定状态；但 PDB=0 说明任何一次性多副本重启都可能直接造成业务不可用。这是典型的“既要快、又不能冒险”。

### 2. 建立多个可证伪假设

**假设 A：PDB 过严导致 updater 无法驱逐。** PDB=0 让 updater 的驱逐请求被拒绝，资源更新死锁。这是表面最直接的卡点，但“放开 PDB”必须与业务冗余核对。

**假设 B：节点余量不足，即使驱逐也无法滚动。** 8Gi 余量不足以支撑 5Gi 的新 Pod 与旧 Pod 并存，滚动更新会因资源不足卡住。此时只放开 PDB 也解决不了问题。

**假设 C：推荐值不可信或 VPA 配置不当。** 5Gi 的推荐可能被异常样本（如启动抖动、内存泄漏周期）污染；或者 VPA 的 updateMode / minAllowed / maxAllowed 配置有问题。

三者可以叠加：PDB 死锁（A）+ 容量不足（B）是主要矛盾，推荐值可信度（C）决定方案是否正确。

### 3. 按风险、概率和验证成本排证据优先级

1. VPA 状态与推荐来源：查推荐值的置信度和观察窗口。
2. PDB 与业务冗余核对：确认是否真的一个副本都不能损失。
3. 节点资源账：8Gi 余量是否支持“先起后删”的滚动。
4. OOM 事件分布：确认 OOM 是否因内存 limit 过低而非泄漏。
5. 回退条件：如果新值有问题，回退到 2Gi 的代价。

### 4. 获取能区分假设的证据

- 如果 updater 日志显示驱逐被 PDB 拒绝，且 PDB 确实为 0 → 支持假设 A。
- 如果 5Gi 新 Pod 无法调度（资源不足事件），且余量只有 8Gi → 支持假设 B。
- 如果推荐值的历史曲线显示 5Gi 是被异常峰值拉高，正常值接近 3Gi → 支持假设 C，可考虑用 minAllowed / maxAllowed 收敛推荐。
- 如果 OOM 事件显示容器在 2Gi limit 处被 kill 而实际需求稳定超过 2Gi → 确认资源不足是真实的。

### 5. 在业务约束内止损与恢复

约束是“不能同时重启全部副本”。正确顺序：

- 先加容量：如果节点余量 8Gi 不足以滚动，先扩容节点组或调整调度，让“先起新 Pod 再删旧 Pod”可行。这是最安全的第一步，不动业务。
- 核对 PDB 与冗余：与业务确认是否可以临时放开一个 disruption。如果业务确认 12 副本中允许 1 个重建，把 PDB 临时调整为 disruptionsAllowed=1（或 minAvailable=11）。
- 逐实例更新：让 VPA updater 或手动滚动逐个重建实例，每个实例用新资源（5Gi）启动、通过 readiness 后再处理下一个。绝不并行重建多个。
- 回退预案：如果 5Gi 有问题（如调度失败、成本超限、行为异常），回退 VPA 推荐或用 maxAllowed 限制，逐步回到安全值。
- 同时核查 OOM 根因：如果是内存泄漏，加内存只是延缓，必须排进修复计划。

### 6. 验证服务、数据和依赖恢复

- OOM 次数归零，持续观察一个完整周期（数小时）确认不是暂时缓解。
- 业务延迟与错误率回到基线，所有实例 Ready。
- PDB 恢复原值（或更新为与真实冗余匹配的新值），确认后续维护驱逐正常。
- VPA 进入稳定状态：推荐值与实际 request 收敛，updater 不再持续尝试驱逐。

### 7. 区分直接原因、根因和放大因素

- 直接原因：内存 limit 2Gi 低于实际需求，容器持续 OOM。
- 根因：资源配置长期偏低（或应用存在内存增长问题），VPA 的纠正动作又被 PDB 卡住。
- 放大因素：PDB=0 让所有自动驱逐都失败；节点余量不足让即使放开 PDB 也无法滚动；两者把“一次资源配置调整”放大成持续 OOM 的升级死锁。

### 8. 防复发

- 把“PDB 与滚动更新能力”作为 VPA 启用的前置条件审查：VPA Auto 模式要求工作负载能承受逐个重建。
- 为资源敏感的 Workload 建立 OOM 与 request 偏离的告警，而不是等 VPA 被动发现。
- 定期核对节点余量与滚动更新需求，保证“先起后删”始终可行。
- 对推荐值设置 minAllowed / maxAllowed 边界，避免异常样本污染。
- 明确 VPA 与 HPA 的互斥或协同策略，避免两个控制器同时修改资源与副本。

## 简短回答

先拆死锁链条：推荐 5Gi 是对的，但 PDB=0 让 updater 驱逐不动，节点 8Gi 余量又不足以“先起后删”，OOM 只能继续。三步解：先加节点容量保证滚动空间；与业务确认后临时把 PDB 放开到 disruptionsAllowed=1；再让 VPA 逐实例重建，每个实例就绪后处理下一个。

回退预案是 maxAllowed 限幅 + 回到 2Gi 的路径。验证标准：OOM 归零、延迟恢复、PDB 恢复原值、VPA 收敛稳定。

## 实战场景

### 环境

- 一个 12 副本的服务由 Deployment 管理，VPA 处于 Auto 模式。
- 当前内存 request/limit 为 2Gi，VPA 推荐提升到 5Gi。
- 服务的 PDB 设置为 disruptionsAllowed=0（业务曾要求不可同时损失任何副本）。

### 异常现象

- 应用持续 OOM，观察窗口内 OOM 18 次/h。
- 服务延迟升高，部分请求失败。
- VPA updater 一直尝试驱逐 Pod 应用新资源，但驱逐失败。
- 节点组余量约 8Gi，不足以同时容纳 5Gi 新 Pod 与旧 Pod 的滚动叠加。

### 已知条件

- VPA recommender 的观察窗口内，内存使用持续超过 2Gi，推荐 5Gi 置信度较高。
- PDB=0 是历史配置，当前业务对“允许 1 个副本重建”的口径待确认。
- 节点组可以扩容，预计需要一定时间。
- 应用无已知内存泄漏，但未完全排除。

### 排除条件

- OOM 由 limit 过低触发，而非节点内存压力，排除节点级驱逐。
- VPA admission 对新 Pod 生效，排除“推荐值不落地”的配置问题，但不排除 updater 路径被 PDB 卡住。
- 不排除推荐值被异常样本影响的可能，需核对历史曲线。

### 业务约束

- 不能同时重启全部 12 个副本。
- 必须先经业务确认，才能调整 PDB。
- 任何资源调整必须可回退，且不突破成本与配额边界。

### 要求做出的处理判断

请说明：如何区分 recommender、updater、admission 三层的失效点；先加容量还是先放开 PDB；如何逐实例更新并设置回退预案；如何验证 OOM、延迟与 PDB 同时恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 副本 12 + OOM 18 次/h | 构造条件 | 量化紧迫性，并要求解释 OOM 分布与 limit 的关系。 |
| 推荐内存 2Gi → 5Gi | 构造条件 | 定义目标资源值，同时要求验证推荐值的可信度。 |
| 节点余量 8Gi | 构造条件 | 判断滚动更新（先起后删）是否可行，决定是否必须先扩容。 |
| PDB disruptionsAllowed=0 | 构造条件 | 定义驱逐死锁的直接卡点，并要求与业务冗余口径核对。 |
| VPA Auto 模式 + admission 正常 | 构造条件 | 把失效点锁定在 updater 驱逐路径，缩小排查范围。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的配置、版本、监控口径、历史基线和业务 SLO 为准，不能把题中的数值当成通用生产阈值。

## 常见追问

### 追问 1：updater 为什么会被 PDB 卡住？

VPA updater 应用新资源的方式是驱逐 Pod 让其以新 request 重建，驱逐走的是 Eviction API，必须尊重 PDB。disruptionsAllowed=0 时驱逐被拒绝，updater 只能不断重试，形成“推荐有了、落地不了”的死锁。这不是 VPA 的 bug，而是预算约束如实生效。

### 追问 2：先加容量还是先放开 PDB？

先加容量。8Gi 余量不足以支撑 5Gi 新 Pod 与旧 Pod 并存的滚动，即使放开 PDB，新 Pod 也会因资源不足 Pending，驱逐旧 Pod 反而让服务少一个实例。加容量保证“先起后删”可行，是所有后续动作的前提。如果扩容太慢，可以临时把新资源值压到余量允许的范围（如先 3.5Gi）分两步走。

### 追问 3：为什么不用 Recreate 模式一次重建完事？

Recreate 模式会一次性删除全部旧 Pod 再创建新 Pod，对 12 副本服务等于全量停摆，直接违反“不能同时重启全部副本”的业务约束，也违反 PDB 的精神。Auto 模式 + 逐个重建才是与约束兼容的路径。

### 追问 4：VPA 和 HPA 能同时用吗？

不能简单同时用。两者都基于 CPU/内存做决策时会互相打架：VPA 改 request、HPA 改副本数，可能造成震荡。社区建议二者使用不同指标或明确分工，比如 HPA 基于 CPU 时 VPA 只调内存。题目场景若未来需要 HPA，必须先把两者关系设计清楚。

## 易错点

- 为了尽快解决 OOM 直接放开 PDB 并让 updater 并发驱逐多个副本，违背业务约束。
- 不先核算节点余量就放开 PDB，结果新 Pod 全部 Pending，服务副本反而减少。
- 不核对推荐值可信度，盲目接受 5Gi，可能被异常样本误导或造成成本浪费。
- 忽略 OOM 可能是内存泄漏，加内存只是暂时压制，泄漏仍在增长。
- 事后不恢复 PDB 原值，或未与业务确认新的冗余口径，留下配置漂移。
- VPA 稳定后不检查与 HPA 的冲突，未来引入 HPA 时再次打架。

## 相关命令 / 配置 / 示例

```bash
# 查看 VPA 状态、推荐值与更新模式
kubectl get vpa -n <ns>
kubectl describe vpa <vpa-name> -n <ns>

# 查看 PDB 与当前可用副本
kubectl get pdb -n <ns>
kubectl describe pdb <pdb-name> -n <ns>

# 查看 OOM 事件分布
kubectl get events -n <ns> --sort-by=.lastTimestamp | grep -i oom | tail -n 20

# 经业务确认后临时放开一个 disruption
kubectl patch pdb <pdb-name> -n <ns> --type merge -p '{"spec":{"maxUnavailable":1}}'

# 观察 updater 驱逐与 Pod 重建
kubectl get pods -n <ns> -l app=<app> -w
```

```yaml
# VPA 示例：Auto 模式要求工作负载可承受逐个重建，边界按官方文档验证
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: web-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web
  updatePolicy:
    updateMode: Auto
  resourcePolicy:
    containerPolicies:
      - containerName: web
        minAllowed:
          memory: 3Gi
        maxAllowed:
          memory: 5Gi
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 滚动更新 / 故障恢复
- 动画说明：可以展示死锁环“内存 2Gi 过低 → 持续 OOM → VPA 推荐 5Gi → updater 驱逐被 PDB=0 拒绝 → 无法应用新资源 → 继续 OOM”，以及解法“扩容节点 → PDB 临时放开 1 → 逐个重建（先起后删）→ OOM 归零 → 恢复 PDB”的完整过程。

## Desktop 复用说明

Desktop 可以把元信息、考察点、标准答案八步推理链、简短回答、实战场景六要素、数据与阈值说明表、常见追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
