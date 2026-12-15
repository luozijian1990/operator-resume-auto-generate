# Terraform variable 如何提升配置复用，类型和默认值应该怎么设计？

# 题目：Terraform variable 如何提升配置复用，类型和默认值应该怎么设计？

## 面试官考察点

- 是否理解变量用于抽离环境差异和避免硬编码。
- 是否熟悉 Terraform 变量类型体系和默认类型 `any`。
- 是否能设计安全、可维护的默认值和类型约束。

## 回答思路

1. 先说明变量解决重复硬编码和多环境复用问题。
2. 再列出常见基础类型与集合/结构类型。
3. 最后讲默认值、必填变量、validation 和生产风险参数设计。

## 标准答案

Terraform variable 的作用是把会随环境、区域、容量或业务变化的输入从资源定义中抽出来。比如实例规格、区域、CIDR、标签、开关、磁盘大小、镜像 ID 等，如果硬编码在多个资源里，修改时容易漏；改成变量后，模块可以在开发、测试、生产使用同一份结构，只通过输入值改变行为。

Terraform 支持 `string`、`number`、`bool`，以及 `list(type)`、`set(type)`、`map(type)`、`object({...})`、`tuple([...])` 等复杂类型。如果不写类型，默认是 `any`，虽然灵活，但会把错误推迟到更后面才暴露。生产模块建议显式声明 type、description，必要时加 validation，让错误在 plan 前期就被发现。

默认值要谨慎设计。对低风险、通用、可预期的输入可以给默认值，例如常规标签、是否启用监控、开发环境小规格；对生产容量、网络 CIDR、数据库密码、删除开关、公开访问开关等高风险输入，不应给随意默认值，而应让调用方显式传入。这样模块既能复用，也不会因为“忘了传变量”而创建出错误规格或不安全资源。

## 简短回答

变量用于参数化模块和减少硬编码；类型应显式约束，默认类型 `any` 不适合严肃模块。默认值只给安全通用项，高风险容量、网络和密钥应要求显式传入。

## 实战场景

同一个 ECS/EC2 模块在 dev 使用小规格、单实例，在 prod 使用大规格、多 AZ 和严格标签。模块结构不变，只通过 `dev.tfvars`、`prod.tfvars` 提供不同变量值。

## 常见追问

### 追问 1：不写 type 会怎样？

变量类型默认为 `any`。Terraform 会尝试自动推断和转换，灵活但容易让类型错误晚暴露。

### 追问 2：什么时候不给 default？

密钥、生产实例规格、网络段、数据库参数、删除确认等必须由调用方明确决定的输入，通常不应设置默认值。

### 追问 3：变量和 locals 有什么区别？

变量是模块外部传入的输入；locals 是模块内部派生值，调用方不能直接覆盖。

## 易错点

- 所有变量都写 `type = any`，模块契约不清晰。
- 给生产敏感或高风险参数设置随意默认值。
- 变量命名只表达实现细节，不表达业务含义和单位。

## 相关命令 / 配置 / 示例

```hcl
variable "instance_type" {
  type        = string
  description = "EC2 instance type for the application nodes"
  default     = "t3.micro"

  validation {
    condition     = can(regex("^t3\\.", var.instance_type))
    error_message = "Only t3 instance families are allowed in this module."
  }
}
```
