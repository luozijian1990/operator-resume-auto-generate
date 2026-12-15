# Terraform 如何管理 dev、stage、prod 的状态和配置隔离？

# 题目：Terraform 如何管理 dev、stage、prod 的状态和配置隔离？

## 面试官考察点

- 是否能区分状态隔离、配置差异和权限隔离。
- 是否知道目录、backend key、workspace、tfvars 和账号隔离的取舍。
- 是否能设计多环境 CI/CD 审批和回滚流程。

## 回答思路

1. 先明确多环境不能共享同一份 state。
2. 再说明环境差异应通过变量、目录或模块调用表达，而不是复制粘贴散落配置。
3. 最后补充生产环境权限、审批、锁和后端 key 设计。

## 标准答案

dev、stage、prod 的隔离至少包含三层：状态隔离、配置隔离和权限隔离。状态隔离意味着每个环境有独立 state，例如不同 backend key、不同 Terraform Cloud workspace 或不同存储账号。配置隔离意味着实例规格、CIDR、容量、开关和标签等差异通过 `*.tfvars`、locals、目录结构或模块输入传递。权限隔离意味着生产环境的凭据、云账号、后端访问和 apply 审批不与开发环境混用。

常见结构有两类。差异小的项目可以共用一套模块，在 `envs/dev`、`envs/stage`、`envs/prod` 下分别调用模块，并配置不同 backend key 和 tfvars。差异非常轻量时可以用 workspace 复用同一目录，但要清楚 workspace 主要隔离 state，不天然隔离权限、provider 账号和审批流程。对生产环境，独立目录、独立后端、独立云账号或订阅通常更清晰。

流水线应按环境拆 plan/apply 权限。开发环境可以自动 apply，stage 需要测试通过，prod 需要人工审批、变更窗口和保存 plan 文件。所有环境都要使用远程状态和锁，并在 PR 中展示计划差异。敏感变量不要提交 Git，放入 CI secret、Vault、云密钥服务或 Terraform Cloud variables。

## 简短回答

多环境管理要分开 state、变量和权限。常见做法是每个环境独立目录或 backend key，复用模块和不同 tfvars；workspace 适合轻量隔离，生产通常还需要独立账号、审批和流水线。

## 实战场景

一个服务在 dev 使用单 NAT、prod 使用多 AZ NAT 和更严格安全组。团队将网络模块放在 `modules/network`，三个环境分别在 `envs/<env>` 调用模块，state key 为 `service/<env>/terraform.tfstate`，prod apply 只能由受保护分支触发。

## 常见追问

### 追问 1：workspace 和目录隔离怎么选？

如果只是相同拓扑、少量参数不同，workspace 可以降低目录数量。如果环境权限、网络拓扑、发布流程差异明显，独立目录和独立后端更容易审计和保护。

### 追问 2：tfvars 文件是否都能提交 Git？

非敏感的环境参数可以提交，例如实例规格、区域和标签。密码、token、私钥和生产密钥不应提交，应通过密钥系统或 CI 受保护变量注入。

### 追问 3：如何防止 dev 凭据误操作 prod？

使用独立云账号或订阅、独立后端权限、独立 CI environment 和审批规则。provider 认证不要依赖工程师本机默认 profile。

## 易错点

- 所有环境共用一个 state key，只靠变量区分环境。
- 复制三套 Terraform 代码后长期分叉，模块修复无法同步。
- prod 与 dev 使用同一组云凭据和同一条 apply 流水线。

## 相关命令 / 配置 / 示例

```text
envs/
  dev/
    main.tf
    backend.hcl
    dev.tfvars
  prod/
    main.tf
    backend.hcl
    prod.tfvars
modules/
  network/
  app/
```

```bash
terraform init -backend-config=backend.hcl
terraform plan -var-file=prod.tfvars -out=prod.tfplan
terraform apply prod.tfplan
```
