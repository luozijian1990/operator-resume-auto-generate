# 如何讲清 Organizations、SCP、资源组与架构最佳实践 的定位、适用场景和边界？

# 题目：如何讲清 Organizations、SCP、资源组与架构最佳实践 的定位、适用场景和边界？

## 面试官考察点

- 能否说清 Organizations 解决的两个核心问题：多账号集中治理和合并账单。
- 是否理解 SCP 是「权限上限」而非「授权」这一关键语义，以及它和 IAM 的关系。
- 能否区分按业务/通讯录分账号（错）和按环境/风险/管控边界分账号（对）。

## 回答思路

1. 先定位 Organizations：为什么要多账号、合并账单和集中策略带来什么。
2. 讲 SCP 的语义边界：只设上限、不授权、对 root 用户也部分生效但管理账号本身不受约束。
3. 用一个 30 账号的公司场景说明账号结构和 SCP 落地，再点明 Resource Groups 的辅助作用。

## 标准答案

AWS Organizations 解决两件事：多账号的集中治理和合并账单（Consolidated Billing）。把多个账号纳入一个组织后，所有账号的用量汇总到管理账号统一出账，从而共享 Reserved Instance / Savings Plans 折扣和阶梯定价；同时管理账号能对成员账号统一下发 SCP、集中开启 CloudTrail/Config/GuardDuty。账号是 AWS 最强的隔离边界——不同账号之间默认完全隔离，这是用多账号而非一个大账号塞所有东西的根本原因。

OU（组织单元）是账号的分层容器，可以嵌套，策略沿 Root → OU → 子 OU → 账号 逐级继承。SCP（服务控制策略）是这里的核心机制，必须讲清它的语义：SCP 只定义成员账号里 IAM 主体能获得的最大权限边界，它本身不授予任何权限。一个操作最终被允许，需要 SCP 允许「且」账号内的 IAM/资源策略也允许；任一处是显式 Deny 就被拒。所以 SCP 是「天花板」，不是「门票」。另外 SCP 不作用于管理账号本身（这是它的一个安全边界，也意味着管理账号要尽量空、不放业务负载）。

账号划分应该按环境、风险等级和管控策略，而不是按部门通讯录。典型结构是把 prod、dev、sandbox 放进不同 OU，因为它们需要不同的 SCP（比如 prod 禁止删 CloudTrail、限制只能在批准区域开资源，sandbox 限制实例规格和预算）。Resource Groups 是另一回事，它不属于治理策略，只是按标签或资源类型把资源逻辑分组，方便批量查看、运维和成本归集，是账号「内」的组织手段。

## 简短回答

Organizations 干两件事：多账号集中治理 + 合并账单共享折扣。SCP 是权限天花板不是授权，最终允许要 SCP 和 IAM 都放行。账号按环境/风险分（prod/dev/sandbox 不同 OU），别按通讯录分。Resource Groups 只是账号内按标签分组的辅助工具。

## 实战场景

公司有 30 个账号散乱无管控。落地方案：建 Organizations 把所有账号纳入，开合并账单；按 Security、Log Archive、Network、Shared Services、Prod、Dev 建 OU；在 Prod OU 挂 SCP 禁止 StopLogging/DeleteTrail 和限制非批准区域开资源；集中 CloudTrail/Config 投递到 Log Archive 账号。这样治理、审计、账单一次性收口。

## 常见追问

### 追问 1：SCP 能直接给用户授权吗？

不能。SCP 只是权限上限，把一个 Action 放进 SCP 的 Allow 不会让用户获得该权限，真正的授权仍来自账号内的 IAM 策略或资源策略。SCP 的作用是「即使 IAM 给了，超出 SCP 上限的部分也用不了」。

### 追问 2：OU 应该按什么维度设计？

按环境、风险和管控差异，不是按组织架构通讯录。判断标准是「这批账号是否需要同一套 SCP 和基线」——prod 和 dev 管控强度不同就该分到不同 OU。

### 追问 3：AWS 账号类型/层级是怎样的？

组织里有管理账号（management/payer，承担账单和组织管理，应保持干净）和成员账号；结构上是 Root → OU（可嵌套）→ 账号 的树，策略自上而下继承。

## 易错点

- 把 SCP 当成授权工具，以为在 SCP 里 Allow 就等于用户能用。
- 按部门/通讯录划账号和 OU，导致同一 OU 里 prod 和实验环境共用一套策略。
- 在管理账号里跑业务负载，既扩大爆炸半径又因 SCP 不约束管理账号留下治理盲区。

## 相关命令 / 配置 / 示例

```bash
# 查看组织结构与 OU
aws organizations list-roots
aws organizations list-organizational-units-for-parent --parent-id r-exampleroot
# 把 SCP 挂到某个 OU
aws organizations attach-policy --policy-id p-examplepolicy --target-id ou-exampleou
```
