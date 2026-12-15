# 如何设计 CloudFormation 模板、Stack、Change Set、StackSet 与宏 的权限、安全和访问边界？

# 题目：如何设计 CloudFormation 模板、Stack、Change Set、StackSet 与宏 的权限、安全和访问边界？

## 面试官考察点

- 能否区分"调用者权限"和"服务角色（Service Role）权限"，理解 CloudFormation 用哪个身份建资源。
- 能否讲清 StackSet 的两种权限模型：自管理（管理角色+执行角色）与服务管理（基于 Organizations）。
- 能否把宏 Lambda、跨栈引用、密钥引用都纳入最小权限和审计设计。

## 标准答案

CloudFormation 操作资源用的是哪个身份，是这题的核心。默认情况下它用"发起操作的调用者"的权限去创建/改资源；一旦给栈指定了 Service Role（`--role-arn`），后续所有资源操作都用这个角色——这正是收缩权限的关键：可以只给开发者"操作 CloudFormation 这个栈"的权限，把真正创建资源的高权限关进 Service Role，开发者拿不到这个角色就无法绕过模板直接建资源，从而把变更强制收敛进 IaC 流程。

StackSet 有两套权限模型。自管理（Self-managed）需要在管理账号建 `AWSCloudFormationStackSetAdministrationRole`、在每个目标账号建 `AWSCloudFormationStackSetExecutionRole`，管理角色 assume 执行角色去目标账号建栈。服务管理（Service-managed）基于 AWS Organizations 的可信访问，无需手工逐账号建角色，新加入 OU 的账号还能自动纳管（auto-deployment），组织级基线优先用它。

最小权限要贯穿到每个扩展点：宏的 Lambda 用独立的执行角色、只给它改写模板必需的权限，且要防止它能读到敏感参数；跨栈 Export 暴露的是值（如 VPC ID），不要把密钥放进 Output 导出；密钥统一走 Secrets Manager/SSM 动态解析，靠资源策略限定哪些栈/角色能解。审计上全程依赖 CloudTrail：谁建的 Change Set、谁执行的、用的什么角色，都能溯源；对生产栈再叠加 Stack Policy 限制可被更新的资源，形成"身份 + 资源 + 审计"三层边界。

## 回答思路

1. 先把"调用者权限 vs Service Role"这条主线讲透，这是 CloudFormation 安全设计的命门。
2. 再展开 StackSet 自管理与服务管理两种模型及各自的角色。
3. 最后把宏、跨栈引用、密钥引用收进最小权限 + 审计的统一框架。

## 简短回答

核心是"建资源用哪个身份"：给栈配 Service Role，让开发者只能操作栈、不能直接拿高权限建资源，把变更逼进 IaC。StackSet 两模型——自管理（管理角色 assume 各账号执行角色）/ 服务管理（基于 Organizations，可自动纳管新账号）。扩展点最小权限：宏 Lambda 独立窄角色、密钥走 Secrets Manager 资源策略、Output 别导密钥。全程 CloudTrail 审计 + 生产栈 Stack Policy。

## 实战场景

平台团队要让业务方能自助发布基础设施，又不想发出 AdministratorAccess。给每个业务栈配一个职责收窄的 Service Role，业务方的 IAM 只允许对该栈做 CloudFormation 操作并附带 `iam:PassRole` 限定到这个角色；他们无法在 CloudFormation 之外创建资源，所有变更都留痕在 Stack Events 和 CloudTrail。

## 常见追问

### 追问 1：给栈配了 Service Role，开发者还需要什么权限？

需要 CloudFormation 自身的操作权限（create/update/execute-change-set 等）和对这个 Service Role 的 `iam:PassRole`，且 PassRole 要用 Condition 限定只能传这一个角色，防止他们传一个更高权限的角色提权。

### 追问 2：StackSet 自管理和服务管理怎么选？

账号都在一个 AWS Organization 里、要按 OU 自动纳管新账号，选服务管理（省去逐账号建执行角色）；账号不在组织内、或要精细控制每个目标账号的执行角色，选自管理。

### 追问 3：宏的 Lambda 会不会成为安全隐患？

会。宏在部署期对模板有改写能力，若它的执行角色过宽或逻辑被污染，可能注入恶意资源。要给它独立的最小权限角色、对源码做评审与版本固定、并通过 CloudTrail 监控它被哪些栈调用。

## 易错点

- 不配 Service Role，全靠调用者权限建资源，等于把高权限直接发给每个开发者。
- 给了 PassRole 却不加 Condition 限定角色，开发者可传任意高权限角色提权。
- 把密钥、令牌放进 Output 并 Export，跨栈一引用就全 Region 可见。

## 相关命令 / 配置 / 示例

```bash
# 给栈指定收窄的 Service Role，后续资源操作都用它
aws cloudformation create-stack \
  --stack-name app-stack \
  --template-body file://app.yaml \
  --role-arn arn:aws:iam::111122223333:role/cfn-app-deploy-role
```

```json
// 开发者侧 PassRole 用 Condition 锁死只能传这一个角色，防止提权
{
  "Effect": "Allow",
  "Action": "iam:PassRole",
  "Resource": "arn:aws:iam::111122223333:role/cfn-app-deploy-role"
}
```
