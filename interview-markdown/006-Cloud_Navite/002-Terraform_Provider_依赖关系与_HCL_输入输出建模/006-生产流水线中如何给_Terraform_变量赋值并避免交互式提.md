# 生产流水线中如何给 Terraform 变量赋值并避免交互式提示？

# 题目：生产流水线中如何给 Terraform 变量赋值并避免交互式提示？

## 面试官考察点

- 是否知道 `-var`、`-var-file`、`*.tfvars`、`*.auto.tfvars`、`TF_VAR_` 等赋值方式。
- 是否理解变量优先级以及后加载覆盖先加载。
- 是否能设计 CI/CD 中非交互式、可审计、可保护的变量注入方式。

## 回答思路

1. 先列出 Terraform 变量值来源和没有值时的交互式提示。
2. 再说明生产流水线应显式传变量文件和 secret。
3. 最后强调变量优先级、环境隔离和避免泄密。

## 标准答案

Terraform 变量可以通过多种方式赋值：变量块里的 `default`、`terraform.tfvars`、`*.auto.tfvars`、命令行 `-var`、命令行 `-var-file`，以及形如 `TF_VAR_name` 的环境变量。如果变量没有 default，也没有从这些来源得到值，Terraform 在交互模式下会提示输入；这在 CI/CD 中通常是不允许的，因为流水线应可重复、非交互、可审计。

生产流水线一般会显式指定环境变量文件，例如 `-var-file=env/prod.tfvars`，并关闭交互输入 `-input=false`。普通配置如区域、实例规格、标签、网络 ID 可以放入受版本控制的 tfvars；敏感值应从 CI Secret、Vault、云 Secret Manager 或 OIDC 临时凭据注入，不应写入仓库。对于紧急覆盖，可以用 `-var`，但要控制日志脱敏和审批记录。

变量优先级要清楚：后加载的来源会覆盖先加载的来源，命令行 `-var` 和 `-var-file` 通常优先级较高，`TF_VAR_` 和自动加载文件也会参与合并。团队应避免同一个变量在多个地方重复定义，尤其是生产流水线中既有 `prod.tfvars` 又有环境变量覆盖，否则 plan 结果难以解释。推荐把变量来源固定成少数几类，并在 plan 输出和流水线日志里记录使用的 var-file。

## 简短回答

CI/CD 中用 `-input=false` 禁止交互，显式传 `-var-file`，敏感值从 Secret 注入。要控制变量优先级，避免同一变量被 tfvars、环境变量和命令行多处覆盖。

## 实战场景

生产发布流水线固定执行 `terraform plan -input=false -var-file=env/prod.tfvars`，数据库密码通过 `TF_VAR_db_password` 从 CI Secret 注入，plan 日志只显示敏感标记，不打印明文。

## 常见追问

### 追问 1：如何避免 apply 时提示输入变量？

给必填变量提供 `-var`、`-var-file`、自动加载 tfvars、环境变量或 default，并在 CI 中加 `-input=false` 让缺失变量直接失败。

### 追问 2：变量优先级导致问题怎么排查？

检查命令行参数、自动加载文件、`terraform.tfvars`、环境变量和默认值，必要时在 CI 日志中打印使用的 var-file 名称，但不要打印敏感值。

### 追问 3：可以把生产 tfvars 提交到仓库吗？

非敏感配置可以提交，便于审计；密钥、Token、私钥和临时凭据不应提交，应从 Secret 系统注入。

## 易错点

- CI 没有加 `-input=false`，缺变量时流水线卡住。
- 同一变量在多个来源重复赋值，评审人不知道实际生效值。
- 用 `-var` 在命令行传密码，导致敏感值进入日志或 shell history。

## 相关命令 / 配置 / 示例

```bash
export TF_VAR_db_password="$CI_DB_PASSWORD"
terraform plan -input=false -var-file=env/prod.tfvars -out=tfplan
terraform apply -input=false tfplan
```
