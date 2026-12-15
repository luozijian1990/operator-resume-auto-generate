# IAM Permission Boundary 导致发布 AccessDenied？

# 题目：IAM Permission Boundary 导致发布 AccessDenied？

## 使用说明

发布角色通过 AssumeRole 管理 12 个账户，新项目给部分账户的发布角色统一挂载了新的 Permission Boundary。流水线能创建实例，但给角色附加标签和部分策略时报 AccessDenied，人工管理员执行相同操作正常。回答重点不是罗列 IAM 概念，而是按“身份策略 ∩ Permission Boundary ∩ SCP ∩ 会话策略”的有效权限交集定位责任策略，并在不能授予 AdministratorAccess、必须维持最小权限和审计的约束下完成取证、止损、修复与无越权验证。

题目中的失败 Action 数量、受影响账户比例、阻塞时长和验证用例规模是构造条件，不代表固定生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.cloud-architecture，云平台与架构）
- 技术主题：AWS IAM Permission Boundary 与最小权限治理
- 难度：中级
- 高频程度：中
- 适合岗位：云平台工程师 / SRE / 架构师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立多个假设，独立确定证据优先级，并完成在线止损、恢复和验证。

## 面试官考察点

- 是否理解 IAM 有效权限是“身份策略 ∩ Permission Boundary ∩ SCP ∩ 会话策略”的交集，CloudTrail 出现 AccessDenied 不等于身份策略里没有对应 Action。
- 是否会使用 IAM Policy Simulator（`simulate-principal-policy` 并显式传入 Permission Boundary 输入）和 CloudTrail 事件来定位到底是哪一层策略截断了权限，而不是凭“策略里写了”下结论。
- 是否能在“不能临时授予 AdministratorAccess”的约束下完成止损、最小权限修复、无越权验证和防复发治理。

## 回答思路

1. 先确认影响面和紧急程度：发布阻塞持续 45 分钟、只影响发布角色、无数据丢失，属于发布链路受阻；先暂停流水线扩大影响，同时保留 CloudTrail 现场证据。
2. 建立多个可证伪假设：新挂载的 Permission Boundary 缺 Action、组织 SCP 限制、AssumeRole 会话策略限制、观测口径或事件源错误。
3. 按“先验证高风险且低成本证据”排序：先看 CloudTrail 事件源是哪个角色、哪种会话；再带 Boundary 输入跑 Policy Simulator 复现；最后对比受影响账户（3/12）与正常账户的策略差异，定位组织边界。
4. 在最小权限与审计约束下止损：暂停流水线相关变更，不授予 AdministratorAccess，不用扩大权限掩盖问题。
5. 定向处置：按交集原则补齐缺口，逐 Action 修复而不是整体放开。
6. 用 12 个允许 + 6 个拒绝的验证用例证明“修复后无越权”，再恢复流水线并观察一个完整发布窗口。
7. 根因治理与防复发：Boundary 进 IaC、Simulator 验证进 CI、变更护栏和审计告警。

## 标准答案

结论：这是典型的“身份策略表面允许、但有效权限被 Permission Boundary/SCP/会话策略截断”的 AccessDenied，而不是身份策略本身缺 Action，也不是配额或限流。CloudTrail 的显式拒绝只能说明请求被拒绝，不能定位是哪一层策略拒绝。

### 1. 原理：IAM 有效权限是交集

IAM 对主体（用户或角色）的最终权限是所有授权机制的交集：身份策略给了什么，还要看 Permission Boundary 是否覆盖、组织 SCP 是否允许、AssumeRole 时传入的会话策略是否包含。任意一层缺失，请求就落在“显式拒绝”之外的结果——表现为 CloudTrail 事件里的 `errorCode: AccessDenied`，而身份策略文档里明明能查到对应 Action。这正是“人工管理员操作正常”的原因：管理员会话与流水线角色的 Boundary/SCP/会话策略不同，不能把管理员正常当作流水线策略正确的证据。

### 2. 实战：取证优先级

先把 4 个失败 Action 逐一定位：

- CloudTrail：按事件名（如 `TagRole`、`AttachRolePolicy`）和资源名查 `lookup-events`，确认事件源是哪个角色、哪个会话，记下 `errorCode` 和 `errorMessage`。
- Policy Simulator：对流水线角色跑 `simulate-principal-policy`，并把疑似 Boundary 作为 `--permissions-boundary-policy-input-list` 传入；分别用“只传身份策略”和“身份策略+Boundary”两组跑，对照结果即可判断是否是 Boundary 截断。
- 组织边界：受影响账户只有 3/12，说明这不是全局策略问题。对比受影响账户与正常账户：是否只有这 3 个账户给发布角色挂了新 Boundary，或这几个账户所在的 OU 有不同 SCP。若 SCP 是根因，模拟器要按组织策略上下文验证。
- 会话策略：如果流水线通过 AssumeRole 并传入 session policy，也要把该策略纳入交集一起模拟。

### 3. 止损与处置

- 止损：先暂停流水线继续发布，避免失败范围和日志噪音扩大；保留 CloudTrail、角色和策略快照作为证据。不授予 AdministratorAccess——那会绕过所有交集控制、扩大爆炸半径并破坏审计。
- 处置：按最小权限补齐。若是 Boundary 缺 Action，就给 Boundary 增加最少的对应 Action（如 `iam:TagRole` 及必要的条件键）；若是 SCP/会话策略，则在组织策略或会话策略侧做同样的小步调整。不要为了“快点通”而删掉 Boundary 或放大到 `iam:*`。
- 验证用例：用 12 个允许 + 6 个拒绝的用例（模拟构造值）跑 Simulator 或真实小流量验证——允许侧覆盖 4 个失败 Action 及正常发布路径，拒绝侧覆盖明显越权动作（如删除角色、修改管理员策略），确认修复只放开该放开的。

### 4. 恢复验证与防复发

- 恢复验证：流水线重跑通过 4 个失败 Action；CloudTrail 不再新增该角色相关 AccessDenied；验证用例全绿；观察一个完整发布窗口，业务成功率回到基线。
- 防复发：Boundary 和身份策略模板纳入 IaC 与版本管理；CI 中加入 Policy Simulator 校验（模拟关键发布动作，失败即阻断）；为 Boundary 变更建立审批护栏；对 AccessDenied 事件建立告警，区分“真越权”和“策略漂移”。

### 5. 注意事项

- 模拟数值（4 个失败 Action、3/12 账户、45 分钟、12 允许 + 6 拒绝）只是本题诊断条件，不是通用标准；实际判定以生产环境的策略文档、账户结构、审计基线和发布 SLO 为准。
- 4 个失败 Action 要逐个验证，不能因为 3 个是同一类就合并处置，可能存在多种原因叠加。
- 不要只补身份策略而不核对 Boundary/SCP：下次变更可能再次被同一层截断。

## 简短回答

我会先定性：这是有效权限交集被截断，不是配额也不是身份策略缺 Action。先暂停流水线保留证据，然后用 CloudTrail 确认事件源角色和会话，再对流水线角色跑 Policy Simulator——单独传身份策略跑一遍、带上 Permission Boundary 再跑一遍，比较结果就能确认是不是 Boundary 截断；结合受影响账户只有 3/12，再去对比这些账户和其他账户的 Boundary/SCP 差异。

止损不授 AdministratorAccess，按交集最小化补 Boundary 或 SCP；用 12 允许 + 6 拒绝的用例验证无越权后恢复流水线，并观察一个完整发布窗口。防复发靠 Boundary 进 IaC、模拟器校验进 CI 和变更护栏。

## 实战场景

### 环境

- 发布角色通过 AssumeRole 管理 12 个账户，流水线负责创建实例、给角色附加标签和策略。
- 新项目上线时给发布角色统一挂载了新的 Permission Boundary（待核实：是否已挂载到全部账户，以及边界策略内容）。
- 受影响账户 3/12 个（模拟构造值：用于定位组织边界——若只有部分账户被截断，优先怀疑 Boundary 挂载范围或 OU 级 SCP 差异，而不是全局策略）。

### 异常现象

- 流水线能创建实例，但无法给角色附加标签和部分策略；失败 Action 共 4 个（模拟构造值：用于缩小权限集合，要求逐 Action 模拟验证，不能合并处置）。
- 发布阻塞已持续 45 分钟（模拟构造值：用于衡量紧急度——属于发布链路受阻但无数据风险，可先暂停流水线止损，不必连夜扩大权限）。
- 人工管理员执行相同操作正常。

### 已知条件

- CloudTrail 显示显式权限缺失（AccessDenied），身份策略表面包含对应 Action。
- 资源配额和服务控制面正常，不是 API 限流。
- 失败集中在最近一次发布角色策略变更之后（待核实：变更前是否有正常发布对照）。

### 排除条件

- 排除 API 限流与配额：配额指标和 CloudTrail 中无 `Throttling`/`QuotaExceeded` 类事件。
- 不能仅凭“身份策略包含该 Action”就排除 Boundary/SCP/会话策略——交集语义下任意一层缺失都会得到相同表象。

### 业务约束

- 不能临时授予 AdministratorAccess，必须维持最小权限和审计。
- 恢复发布前必须证明修复无越权：验证用例 12 个允许 + 6 个拒绝（模拟构造值：用于证明权限边界——允许侧覆盖 4 个失败 Action，拒绝侧覆盖越权动作）。
- 需要保留 CloudTrail 与策略快照作为审计证据。

### 要求做出的处理判断

请说明如何按有效权限交集定位是 Permission Boundary、组织 SCP 还是会话策略截断；在不能授予 AdministratorAccess 的约束下如何止损、最小化修复并验证无越权；以及如何恢复发布并防复发。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 失败 Action 4 个 | 模拟构造值 | 缩小权限集合，要求逐 Action 用 Simulator 验证，不能合并处置。 |
| 受影响账户 3/12 个 | 模拟构造值 | 定位组织边界，引导对比受影响与正常账户的 Boundary/SCP 差异。 |
| 发布阻塞 45 分钟 | 模拟构造值 | 衡量紧急度：发布链路受阻但无数据风险，先暂停止损、保留证据。 |
| 验证用例 12 允许 + 6 拒绝 | 模拟构造值 | 证明修复后无越权，作为恢复标准的一部分。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的策略文档、账户结构、审计基线和发布 SLO 为准。

## 常见追问

### 追问 1：为什么人工管理员能成功，反而说明流水线策略有问题？

管理员的会话主体与流水线角色不同：管理员可能没有 Permission Boundary、不在受限 SCP 下、AssumeRole 时没有传入会话策略。同一 Action 在管理员主体下有效、在流水线角色下无效，恰恰说明截断发生在流水线角色这一侧（Boundary/SCP/会话策略），所以“管理员能做”是定位责任层的线索，而不是排除问题的理由。

### 追问 2：Permission Boundary 会限制别人对我管理的角色附加策略吗？

Boundary 限制的是该角色自己的最大权限，不直接限制其他主体对它执行 `AttachRolePolicy`。本场景中需先确认被拒绝的操作是流水线“以自己为主体”执行（此时流水线角色自身的 Boundary/SCP/会话策略生效），还是附带 `PassRole` 语义的委派操作——两者责任层不同，要用 CloudTrail 的 `userIdentity` 和 `requestParameters` 区分，不能混为一谈。

### 追问 3：SCP 拒绝时 Policy Simulator 能直接看出吗？

Simulator 支持按“组织策略上下文”模拟 SCP 效果，但要准确，需要把目标账户所属 OU 的完整 SCP 集合与推断结果核对，并确认 SCP 生效策略版本和 `Effect: Deny` 显式拒绝。若模拟结果与生产现象不一致，应回到 CloudTrail 与 `list-policies-for-target` 核实，不能只信模拟器。

### 追问 4：能不能给流水线角色临时加一个 `iam:*` 的 AdministratorAccess 先恢复发布？

不能。它绕过了全部交集控制，把“最小权限被截断”变成“全面越权”，破坏审计且扩大爆炸半径；即使事后回收，在审计窗口内任何持该角色会话的人都能做任何事。正确做法是保留现场、用 Simulator 快速定位并做最小修复，45 分钟量级的阻塞不值得用越权换取。

## 易错点

- 看到 CloudTrail 的 AccessDenied 就认为是身份策略问题，忽略“有效权限是交集”，边界/SCP/会话策略缺一层都会表现为显式拒绝。
- 只跑 Simulator 不传 `--permissions-boundary-policy-input-list`，模拟结果与生产现象不符就怀疑工具，而不是补上 Boundary 输入。
- 用“人工管理员能操作”排除策略问题，没有意识到管理员与流水线主体的策略上下文不同。
- 为快速恢复直接授予 AdministratorAccess 或删掉 Boundary，扩大了爆炸半径且不可审计。
- 只修复失败的 1 个 Action，没有把同层其他 Action 一起按最小权限核对，恢复后再次被截断。
- 把 4 个失败 Action、3/12 账户、45 分钟等模拟值当成通用阈值或行业标准。

## 相关命令 / 配置 / 示例

```bash
# 确认当前会话主体（哪个角色、哪个会话）
aws sts get-caller-identity

# 查看被拒角色的当前边界和身份策略
aws iam get-role --role-name pipeline-deploy-role
aws iam list-role-policies --role-name pipeline-deploy-role

# CloudTrail 定位 AccessDenied 事件源（事件名按实际失败 Action 调整）
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=TagRole \
  --start-time "$(date -v-2d +%Y-%m-%dT%H:%M:%SZ)"

# 带 Permission Boundary 输入复现：分别跑“仅身份策略”与“身份策略+边界”两组
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::ACCOUNT_ID:role/pipeline-deploy-role \
  --action-names iam:TagRole iam:AttachRolePolicy \
  --permissions-boundary-policy-input-list file://permission-boundary.json

# 对比受影响账户与正常账户的组织策略差异
aws organizations list-policies-for-target --target-id ou-xxxx \
  --filter SERVICE_CONTROL_POLICY
```

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowPipelineActions",
      "Effect": "Allow",
      "Action": ["iam:TagRole", "iam:AttachRolePolicy"],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "ap-southeast-1"
        }
      }
    }
  ]
}
```

```bash
# 示例：对修复后的策略组做允许/拒绝用例校验（12 允许 + 6 拒绝为模拟构造值）
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::ACCOUNT_ID:role/pipeline-deploy-role \
  --permissions-boundary-policy-input-list file://permission-boundary.json \
  --action-names iam:TagRole iam:AttachRolePolicy iam:DeleteRole iam:PutRolePolicy
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：流程 / 状态变化
- 动画说明：可以用集合图展示“身份策略 ∩ Permission Boundary ∩ SCP ∩ 会话策略”的有效权限交集，并演示同一 Action 在“仅身份策略”与“加入 Boundary”两种条件下从 Allowed 变为 Denied 的状态变化。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
