# Terraform workspace 如何隔离状态，适合哪些环境场景？

# 题目：Terraform workspace 如何隔离状态，适合哪些环境场景？

## 面试官考察点

- 是否理解 workspace 是同一配置下的多份 state。
- 是否知道本地和远程后端中 workspace 状态路径的差异。
- 是否能判断 workspace 适合轻量环境、临时环境和个人沙箱。

## 回答思路

1. 先定义 workspace 与 default workspace 的关系。
2. 再说明每个 workspace 拥有独立 state，但共享同一套 HCL。
3. 最后说明适用场景和与变量、backend、权限的组合方式。

## 标准答案

Terraform workspace 是在同一个配置目录下维护多份状态的机制。默认工作空间叫 `default`，创建 `dev`、`stage` 等 workspace 后，Terraform 会把相同 HCL 的资源映射写入不同 state。也就是说，workspace 隔离的是 state，不是代码目录；同一份 `main.tf` 在不同 workspace 中可以管理不同的一组真实资源。

本地后端通常会把非 default workspace 的状态放到 `terraform.tfstate.d/<workspace>/terraform.tfstate`。远程后端的具体存储方式取决于 backend，例如可能在 key 前后加 workspace 前缀，或由 Terraform Cloud workspace 托管。配置中可以用 `terraform.workspace` 读取当前 workspace 名称，再选择环境参数、标签或命名后缀，但这不等于完整环境治理。

workspace 适合轻量差异场景，例如同一套模块快速创建开发、测试、个人沙箱或短生命周期验证环境。资源拓扑基本一致、权限边界相近、审批流程相同的时候，它能减少目录重复。若生产环境需要独立云账号、独立网络、不同审批和更严格权限，应把 workspace 作为辅助机制，而不是唯一隔离手段。

## 简短回答

workspace 让同一套 Terraform 配置对应多份 state，每个 workspace 管理一组独立资源。它适合 dev/test/临时环境等轻量隔离，配置差异可配合 `terraform.workspace` 和 tfvars 处理。

## 实战场景

研发团队需要为每个功能分支创建一套短期测试环境。CI 根据分支名创建 workspace，实例命名使用 `${terraform.workspace}` 后缀，测试结束后切换到该 workspace 执行 destroy，再删除 workspace。

## 常见追问

### 追问 1：workspace 会自动隔离 provider 认证吗？

不会。provider 凭据仍来自环境变量、profile、CI secret 或配置。需要按 workspace 选择不同账号时，要显式设计认证注入和权限边界。

### 追问 2：如何在配置中引用当前 workspace？

可以使用内置值 `terraform.workspace`，常用于命名、标签、locals 映射或选择变量。但不要把复杂业务逻辑都写成 workspace 条件分支。

### 追问 3：default workspace 能删除吗？

不能按普通 workspace 一样删除。default 是 Terraform 的基础工作空间，生产流程应明确当前 workspace，避免误在 default 中创建资源。

## 易错点

- 认为 workspace 会隔离账号、权限、变量和 backend 权限。
- 在同一 HCL 中堆大量 `terraform.workspace == "prod"` 条件，导致配置难审计。
- CI 没有显式 `workspace select`，误在 default 上 plan/apply。

## 相关命令 / 配置 / 示例

```hcl
locals {
  size_by_workspace = {
    dev   = "t3.micro"
    stage = "t3.small"
    prod  = "m6i.large"
  }

  instance_type = local.size_by_workspace[terraform.workspace]
}
```

```bash
terraform workspace new dev
terraform workspace select dev
terraform workspace show
terraform plan
```
