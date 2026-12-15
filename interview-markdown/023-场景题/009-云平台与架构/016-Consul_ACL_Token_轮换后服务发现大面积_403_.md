# Consul ACL Token 轮换后服务发现大面积 403？

# 题目：Consul ACL Token 轮换后服务发现大面积 403？

## 使用说明

default_policy=deny 的 Consul 数据中心注册了 900 个服务，agent、应用与 DNS 分别使用不同来源的 token，TTL 24h；token 轮换约一小时后，HTTP API 大面积 403、比例约 38%，DNS 服务发现部分正常，170 个 Agent 的注册与健康检查上报开始失败。回答重点不是背诵 ACL 错误码清单，而是先用审计与 accessor 对账定位三条 token 链的断点，在"不能关闭 ACL、不能切 allow、不能发放管理级 token"的约束下用最小权限恢复。

题目中的 服务 900 个、403 比例 38%、token TTL 24h 和受影响 Agent 170 个是为形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.cloud-architecture，云平台与架构）
- 技术主题：Consul ACL Token 轮换与最小权限恢复
- 难度：高级
- 高频程度：中
- 适合岗位：运维 / SRE / 云原生运维 / 安全运维
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：现象是部分可用、部分 403 的混合状态，DNS 与 HTTP API、Agent 与应用使用不同 token 来源；候选人必须在不能关闭 ACL、不能放宽默认策略的约束下，区分“agent token 未同步”“应用 token 权限过小或已吊销”“DNS 走缓存暂时正常”“审计显示匿名拒绝”等假设，并依据 ACL 审计、accessor 对账和 policy 内容设计短期最小权限 token 的下发顺序与续期验证，同时应对 24h TTL 带来的时间压力。

## 面试官考察点

- 是否理解 Consul 新 ACL 系统中 token/policy/role/service identity/node identity 的关系，以及 agent 注册、反熵、健康检查各自需要什么权限。
- 是否知道 `default_policy = deny` 下，任何未携带有效 token 或 token 无权限的请求都会 403，包括 DNS 查询（启用 ACL 后）。
- 是否能解释“DNS 部分正常”的候选来源：本地缓存、解析器 token 未轮换、agent 缓存命中。
- 是否能通过 ACL 审计日志与 accessor ID 对账定位断点，而不是直接批量重建 token。
- 是否能用最小权限 token 恢复注册、续约与查询，并在 TTL 约束下验证续期。

## 回答思路

1. 先确认 403 的分布：按调用方（agent 反熵、应用查询、DNS）、按节点、按 API 端点拆分，找出受影响边界。
2. 核对轮换时间线与审计日志：哪些 token 被创建/吊销、哪些 accessor 在失败。
3. 建立可证伪假设：agent token 未同步、应用 token 被吊销或权限不足、DNS 依赖缓存暂未暴露、轮换脚本改错了 policy。
4. 按验证成本排序证据：ACL 审计与 accessor 对账 → 各节点 agent token 比对 → 新 token 的 policy/role 内容 → 匿名请求统计。
5. 止损：暂停轮换脚本；对受影响对象签发短期最小权限 token；保留未吊销的旧 token 作为过渡。
6. 验证：403 比例归零、注册/反熵/续约恢复、DNS 全量恢复。

## 标准答案

### 1. 确认影响面和紧急程度

先给 403 分层：有多少比例来自 agent 反熵/注册，多少来自应用对 `/v1/health`、`/v1/catalog` 的查询，DNS 失败的占比。38% 的 403 集中在 170 个 Agent，说明不是集群级 ACL 故障（否则应该是 100%），而是某个 token 链局部断裂。紧急程度高：如果注册和反熵持续被拒，服务实例会因健康检查上报失败被逐步标记为 critical，影响会随时间扩大。

### 2. 建立多个可证伪假设

**H1：agent 的 ACL token 未随轮换同步**
- 假设：轮换脚本只更新了应用侧 secret store，未更新 agent 配置文件里的 agent token，或更新了但未 reload，导致 170 个 agent 用旧 token（已吊销）执行反熵与注册，被 403。
- 支持证据：403 与 agent 节点高度重合；agent 日志出现 ACL not found / Permission denied；对账发现这些 agent 的 token accessor 与当前有效 token 列表不匹配。
- 反证：所有 agent 的 accessor 都能在 ACL 系统中查到且未过期。
- 止损与恢复：暂停轮换；为受影响 agent 重新配置有效 agent token 并 reload；保留旧 token 若尚未吊销则作为过渡。

**H2：应用使用的 service token 被轮换后权限不足或被吊销**
- 假设：新 token 绑定的 policy/role 与旧 token 不一致（比如漏了 `service_prefix ""` 的 read），或旧 token 在应用侧生效前被提前吊销。
- 支持证据：应用侧 403 集中在特定 service token；读取新 token 的 policies/roles 与旧 token 对比存在差异；审计显示旧 token 的吊销时间早于应用配置更新时间。
- 反证：新旧 token 权限等价且应用已完成切换。
- 止损与恢复：按旧 token 的权限集重建最小权限 policy 并重新绑定；对尚未切换的应用继续保留旧 token 有效期。

**H3：DNS 部分正常是因为缓存或解析器 token 未被轮换**
- 假设：部分 DNS 客户端命中本地缓存，或经统一 DNS 解析器（持有独立 token）转发，暂时掩盖了权限问题。
- 支持证据：失败的 DNS 查询都来自直连 agent 且带 token 的路径，正常的来自缓存命中或解析器路径；缓存 TTL 到期后失败率上升。
- 反证：DNS 查询全部直连且全部正常。
- 止损与恢复：不要因为“DNS 看起来正常”漏掉根因；同样按 token 链修复后验证 DNS 全路径。

**H4：轮换脚本本身改错了 policy 或绑错了 token**
- 假设：自动化把 service identity 写错（服务名拼写、namespace 缺失），或把 token 绑到了错误的 role。
- 支持证据：ACL 变更审计显示 policy 内容在轮换窗口内被修改；新 token 的 ServiceIdentities 与注册服务名不一致。
- 反证：policy 与 role 无变更。
- 止损与恢复：回滚 policy 变更，重新签发正确绑定。

### 3. 按风险、概率和验证成本排证据优先级

最便宜且区分度最高的是 ACL 审计与 accessor 对账：失败请求的 accessor ID 是否还存在于系统、是否已过期/吊销。其次是各 agent 的 token 配置比对（H1 与 H4）；再是新旧 token 的 policy/role 内容对比（H2）；最后才是匿名请求与 DNS 缓存路径分析（H3）。任何“关闭 ACL”“切 default allow”都不在候选内。

### 4. 获取能区分假设的证据

- 从 ACL 审计日志提取失败请求的 accessor ID、时间与端点，与 38% 的 403 分布对账。
- 对 170 个受影响 agent 的 token 配置做哈希比对，找出与正常 agent 的差异。
- 用管理 token 读取新 token 的 policies/roles/ServiceIdentities，与旧 token 逐项 diff。
- 统计 DNS 失败来源：直连 agent 的带 token 查询 vs 解析器转发/缓存命中。

### 5. 业务约束内止损或恢复

不能关闭 ACL、不能切 default allow，也不能给所有应用发管理 token：

- 暂停轮换脚本，防止继续吊销旧 token 扩大影响。
- 优先恢复 agent 平面：对 170 个 agent 下发有效的 node identity / agent token（最小权限，能覆盖注册、反熵与自身节点读），reload 使其立即生效。
- 对应用侧：按旧 token 权限集签发新的最小权限 service token（service identity 或等价 policy），灰度切换；对尚未切换的应用保留旧 token 至其 TTL 内。
- 由于 token TTL 24h，所有临时 token 必须记录过期时间与续期责任人，避免 24 小时后复发。
- DNS：确认解析路径使用的 token 也纳入轮换清单，统一修复。

### 6. 验证服务、数据和依赖恢复

- 403 比例从 38% 回落到 0 并保持一个完整观察窗口。
- 服务注册、反熵、健康检查上报全部恢复，无实例因上报失败被误标 critical。
- DNS 查询全路径（含缓存过期后）返回正确结果。
- 短期 token 的 TTL 续期机制生效，24h 后无复发。

### 7. 区分直接原因、根因和放大因素

- 直接原因：轮换后一部分 agent/应用仍在使用已吊销的旧 token，或新 token 权限不足。
- 根因：token 轮换缺少“使用方—来源—权限集”三者的全量对账清单，各 token 来源（agent 配置、应用 secret store、DNS 解析器）不同步。
- 放大因素：`default_policy = deny` 使任何遗漏都表现为硬失败 403；24h TTL 使过渡 token 有二次过期风险。
- 触发条件：轮换脚本的吊销动作早于消费方配置更新。

### 8. 防复发

- 建立 token 使用方清单：agent token、service token、DNS token、监控 token，各自来源与更新方式明确。
- 轮换流程改为“签发新 token → 消费方切换并验证 → 观察窗口 → 吊销旧 token”，吊销永远放在最后。
- 对 agent token 的配置一致性做持续监控（按节点哈希对账），403 按 accessor 聚合告警。
- ACL 变更审计与审批双人复核，policy diff 必须可见。
- token TTL 与续期自动化纳入值班交接，过期前告警。

允许存在的不确定性：如果审计日志保留不完整，可能无法确认某些 403 是“token 已吊销”还是“token 权限不足”，需要结合 ACL API 的实时查询结果判定，不能只凭错误文本宣布结论。

## 简短回答

先按调用方把 403 拆开：agent 反熵、应用查询、DNS 三条链的 token 来源不同，38% 集中在 170 个 agent，说明是局部 token 链断裂而不是集群级故障。核对 ACL 审计里失败请求的 accessor、各 agent 的 token 配置哈希、新旧 token 的 policy diff，找到是“旧 token 被提前吊销”还是“新 token 权限不足”。

短期：暂停轮换，给受影响 agent 下发最小权限的 node/service identity token 并 reload；应用侧按旧权限集重签 token 灰度切换；不能关闭 ACL。最后用 403 归零、注册与反熵恢复、DNS 全路径正常、24h TTL 续期生效来验证。

## 实战场景

### 环境

- 生产 Consul 数据中心：ACL 启用，`default_policy = deny`，900 个服务注册在册。
- 服务与 agent 使用多种 token 来源：agent token 来自节点配置文件，应用 token 来自 secret store，DNS 走本地 agent 与统一解析器两条路径。
- 正在执行一次 token 轮换，新旧 token TTL 均为 24h。

### 异常现象

- 轮换开始后，HTTP API 的 `/v1/catalog`、`/v1/health` 出现大面积 403，比例约 38%。
- DNS 服务发现部分正常：部分客户端能解析到服务，部分失败。
- 170 个 Agent 的注册与健康检查上报开始失败，个别服务实例的健康状态出现漂移。

### 已知条件

- 集群 ACL 系统本身正常，管理 token 可用，策略未被整体清空。
- 403 请求能到达 API 层并返回明确的 ACL 拒绝响应。
- 轮换脚本在一个小时前执行，包含 token 创建与旧 token 吊销两步。

### 排除条件

- 排除了网络问题：请求到达 API 并返回 403，而非超时或连接失败。
- 排除了 KV/配置故障：失败集中在服务发现与注册类端点。

### 业务约束

- 不能关闭 ACL，也不能把默认策略切成 allow。
- 不允许给应用发放管理级 token。
- token TTL 24h，临时过渡 token 必须可续期，否则 24 小时后会二次故障。

### 要求做出的处理判断

请说明：如何识别断掉的 token 链（agent / 应用 / DNS）；如何用 ACL 审计与 accessor 对账定位受影响对象；如何在最小权限约束下恢复注册、查询与续约；以及如何验证 DNS 与 HTTP API 全量恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 服务 900 个 | 构造条件 | 定义影响面规模，说明 403 是局部而非全量。 |
| 403 比例 38% | 构造条件 | 用于与受影响 agent 集合对账，判断断裂范围。 |
| token TTL 24h | 构造条件 | 引入二次过期风险，要求候选人设计续期验证。 |
| 受影响 Agent 170 个 | 构造条件 | 与 403 比例共同定位 token 链断点，排除全集群故障假设。 |

这些数据只定义本题的诊断条件，均为面试用构造条件，不代表真实生产采样、官方默认值或通用生产阈值。实际处置必须以生产环境的配置、版本、监控口径、历史基线和业务 SLO 为准。

## 常见追问

### 追问 1：为什么 DNS 只是“部分正常”而不是全部 403？

可能有三条路径在掩盖问题：本地 agent 的 DNS 缓存命中；统一解析器持有未被轮换的独立 token 转发查询；部分客户端走不带 token 但被本地缓存放行的路径。缓存 TTL 到期后失败率会上升。所以 DNS 部分正常不是根因排除项，反而要求把 DNS 解析路径也纳入 token 清单。

### 追问 2：直接把旧 token 恢复回来可以吗？

如果旧 token 尚未被吊销，恢复是合理的过渡手段，但必须在审计中记录，并且不能停止轮换治理。如果旧 token 已吊销，需要重新签发；签发时必须核对旧 token 的完整权限集，而不是给一个更宽的权限。任何“临时放大权限”都要有 TTL 和回收计划。

### 追问 3：agent token 和应用 token 都换完还是 403，还可能是什么？

检查反熵和注册所需的更多权限：agent 还需要 node identity（本节点 write）与 `service_prefix ""` 的 read 来完成反熵同步；sidecar/proxy 注册还涉及 `-sidecar-proxy` 服务名；若集群有 namespace（企业版），token 的 namespace 限定也会导致 403。逐项核对 policy 的 resource 覆盖，而不是只看 token 是否有效。

### 追问 4：24h TTL 会让这件事变得更复杂吗？

会。过渡 token 在 24 小时内有效，容易让问题“暂时消失”后复发。处置时必须同步登记每个临时 token 的过期时间与续期 owner，并在告警里加入“token 即将过期”的监控；否则一天后会出现第二轮相同故障，且人工可能已经离开现场。

## 易错点

- 看到 403 就重建 token 或扩大权限，没有先按调用方和 accessor 定位断点。
- 忽略 DNS 路径，认为“DNS 正常 = token 链正常”。
- 只检查 token 是否有效，不比对新旧 token 的 policy/role 权限集差异。
- 在 default deny 下给应用发过宽 token“应急”，事后不回收。
- 忽略 TTL 带来的二次过期风险，没有设计续期与过期告警。

## 相关命令 / 配置 / 示例

```bash
# 查看 token 详情（含 accessor、policies、roles、过期时间）
consul acl token read -id <token-accessor-or-secret>

# 列出策略并查看规则
consul acl policy read -name <policy-name>

# 为服务签发最小权限 token（service identity）
consul acl token create \
  -description="temporary service token" \
  -service-identity="<service-name>" \
  -expires-ttl=24h

# 为 agent 签发节点级最小权限 token（node identity）
consul acl token create \
  -description="temporary agent token" \
  -node-identity="<node-name>:<datacenter>" \
  -expires-ttl=24h
```

```hcl
# 反熵/查询类最小权限策略示例；具体资源按实际服务名收敛
node_prefix "" {
  policy = "read"
}
service_prefix "" {
  policy = "read"
}
query_prefix "" {
  policy = "read"
}
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：协议交互 / 状态变化
- 动画说明：可以展示一次请求沿“调用方 → 携带 token → ACL 校验（accessor → policy/role → resource）→ allow/deny”的路径，以及轮换后三条 token 链（agent/应用/DNS）中断的差异，再叠加“暂停轮换 → 最小权限 token 下发 → 验证归零”的恢复流程。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题 stable-id 为 SCN-236，章节标识为 scenario.cloud-architecture，可用于题库归类与表单预填；不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
