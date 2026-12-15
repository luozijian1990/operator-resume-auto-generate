# Terraform module 如何设计复用边界并传递跨模块依赖？

# 题目：Terraform module 如何设计复用边界并传递跨模块依赖？

## 面试官考察点

- 是否理解 module 是 Terraform 配置的复用和封装单元。
- 是否能设计 input/output 边界，而不是暴露模块内部资源地址。
- 是否知道跨栈依赖可通过 output、remote state 或 Terragrunt 等方式传递。

## 回答思路

1. 先说明模块解决重复配置、标准化和团队复用问题。
2. 再讲清模块目录、变量输入、输出和版本引用。
3. 最后说明跨模块依赖的传递方式和耦合风险。

## 标准答案

Terraform module 是一组 Terraform 配置的封装单元，通常用来复用网络、计算、数据库、权限等标准能力。一个模块目录会包含 `main.tf`、`variables.tf`、`outputs.tf` 等文件，对外通过变量接收输入，通过 output 暴露少量必要结果。调用方使用 `module` block 指定 `source`，可以来自本地目录、Registry 或 Git tag。

好的模块边界应该围绕稳定职责设计，而不是简单按文件大小拆分。网络模块输出 `vpc_id`、`private_subnet_ids`，应用模块把这些值作为输入；数据库模块输出 endpoint 或 secret 引用，而不是让调用方直接访问模块内部每个资源地址。这样模块内部可以重命名资源、调整实现，而调用方只依赖稳定接口。

跨模块依赖有两种常见层次。同一 root module 内，直接使用 `module.network.vpc_id` 作为另一个模块输入，Terraform 会自动建立依赖图。不同 root module 或不同状态之间，可以通过 `terraform_remote_state` 读取对方 outputs，或使用 Terragrunt、CI 参数、服务目录、SSM/Secrets Manager 等外部机制注入。remote state 简单直接，但会耦合状态权限和 output 版本；跨团队场景更要控制输出面和变更兼容。

## 简短回答

module 用输入变量和输出值封装一组资源，复用标准架构。跨模块依赖应通过 output 传递，同一 root module 直接引用，跨状态可用 remote state 或外部配置系统，但要控制耦合和权限。

## 实战场景

平台团队提供 `modules/vpc`，业务团队调用后拿到 `private_subnet_ids` 创建 ECS 服务。后来平台把子网资源从 `count` 改为 `for_each`，由于 output 名称和类型不变，业务模块无需修改内部资源地址。

## 常见追问

### 追问 1：模块应该暴露多少 output？

只暴露调用方确实需要的稳定接口。暴露过多内部属性会让模块实现细节变成外部契约，后续重构困难。

### 追问 2：模块版本如何管理？

共享模块应使用 Registry 版本或 Git tag 固定版本。调用方升级模块时先在低环境 plan/apply，确认输出和资源变更后再推广。

### 追问 3：跨 root module 为什么不能直接引用资源？

不同 root module 有不同 state 和依赖图，Terraform 不能直接解析另一个状态里的资源地址。需要通过 output、remote state 或外部系统传递结果。

## 易错点

- 模块内部资源地址被调用方到处引用，导致模块无法重构。
- 模块输入缺少类型和校验，错误参数到 apply 才暴露。
- 跨状态直接共享敏感 output，扩大 state 读取权限。

## 相关命令 / 配置 / 示例

```hcl
module "network" {
  source = "git::https://git.example.com/iac/modules.git//vpc?ref=v1.4.0"

  name       = "orders-prod"
  cidr_block = "10.20.0.0/16"
}

module "app" {
  source = "./modules/app"

  vpc_id     = module.network.vpc_id
  subnet_ids = module.network.private_subnet_ids
}
```

```hcl
output "private_subnet_ids" {
  value = aws_subnet.private[*].id
}
```
