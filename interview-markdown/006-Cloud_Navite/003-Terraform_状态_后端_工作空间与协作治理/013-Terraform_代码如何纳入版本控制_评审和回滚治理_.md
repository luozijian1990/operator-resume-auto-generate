# Terraform 代码如何纳入版本控制、评审和回滚治理？

# 题目：Terraform 代码如何纳入版本控制、评审和回滚治理？

## 面试官考察点

- 是否能区分 Terraform 配置代码应进 Git，而 state 不应进 Git。
- 是否理解 PR、plan 审核、受控 apply 和审计记录的流程。
- 是否能说明基础设施回滚与应用代码回滚的差异。

## 回答思路

1. 先说明 Terraform 配置、模块和锁文件的版本控制对象。
2. 再说明 PR 中应运行 fmt、validate、plan 和安全检查。
3. 最后讨论回滚方式、state 后端治理和敏感信息处理。

## 标准答案

Terraform 代码应像应用代码一样纳入 Git，包括 `*.tf`、模块代码、非敏感 tfvars、README、策略文件以及 provider 锁文件 `.terraform.lock.hcl`。不应提交 `.terraform/`、`terraform.tfstate`、`*.tfstate.backup` 和含密钥的 tfvars。这样既能审计基础设施变更，又不会把状态和敏感信息放进版本历史。

评审流程应让 PR 展示真实影响。基础检查包括 `terraform fmt -check`、`terraform validate`、provider 版本锁定检查和静态安全扫描；核心步骤是针对目标环境生成 `terraform plan`，把新增、更新、替换、删除、敏感输出变化和成本影响给评审人看。apply 应由受控 CI 在合并后执行，生产环境需要人工审批、变更窗口和最小权限角色。

回滚不能简单等同于 `git revert`。回退 Terraform 代码后还要重新 plan，确认会对真实资源产生什么影响；某些资源降级或删除不可逆，例如数据库版本、存储桶数据和网络地址。可靠治理需要远程 state、锁、状态版本化、plan/apply 日志、模块版本标签和变更记录。对模块升级，建议小步发布、固定版本、先低环境验证再推广。

## 简短回答

Terraform 的 HCL、模块和锁文件进 Git，state 和密钥不进 Git。每次变更走 PR、自动 fmt/validate/plan、人工审核和受控 apply；回滚要通过新 plan 验证真实资源影响。

## 实战场景

一次 RDS 参数组变更通过 PR 提交。CI 生成 plan 显示会替换数据库实例，评审据此拒绝合并。开发改为使用可在线修改的参数，并在 stage 验证无替换后再进入 prod 审批。

## 常见追问

### 追问 1：`.terraform.lock.hcl` 要不要提交？

通常应该提交。它锁定 provider 版本和校验信息，能让团队和 CI 使用一致的 provider，减少同一代码在不同机器上 plan 不一致。

### 追问 2：回滚 Terraform 变更一定安全吗？

不一定。回退代码可能触发资源替换、删除或降级失败。必须先 plan，评估数据、网络和依赖影响，再决定回滚、前滚修复或手工恢复。

### 追问 3：plan 文件能直接跨环境复用吗？

不能。plan 绑定当前配置、变量、provider、state 和环境。prod 应生成 prod 自己的 plan，并在同一流水线中 apply 对应 plan 文件。

## 易错点

- 把 state 当成版本控制对象提交到 Git。
- PR 只看 HCL diff，不看目标环境 plan。
- 以为 `git revert` 后基础设施一定恢复原状，忽略不可逆资源操作。

## 相关命令 / 配置 / 示例

```bash
terraform fmt -check -recursive
terraform init -backend-config=prod.backend.hcl
terraform validate
terraform plan -var-file=prod.tfvars -out=prod.tfplan
terraform apply prod.tfplan
```
