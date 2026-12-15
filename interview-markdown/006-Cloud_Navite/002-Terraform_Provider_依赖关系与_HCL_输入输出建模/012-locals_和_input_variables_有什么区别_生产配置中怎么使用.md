# locals 和 input variables 有什么区别，生产配置中怎么使用？

# 题目：locals 和 input variables 有什么区别，生产配置中怎么使用？

## 面试官考察点

- 是否能区分外部输入变量和模块内部本地值。
- 是否知道 locals 用 `locals {}` 定义、用 `local.<name>` 引用。
- 是否能说明 locals 适合派生命名、标签和重复表达式，不能被调用方覆盖。

## 回答思路

1. 先对比 variable 是模块输入，locals 是内部派生值。
2. 再说明 locals 的定义、引用和典型用例。
3. 最后讲生产中如何避免滥用 locals 掩盖可配置项。

## 标准答案

input variable 是模块的外部输入，调用方可以通过 tfvars、命令行、环境变量或默认值传入；locals 是模块内部定义的命名表达式，调用方不能直接覆盖。两者都能减少重复，但职责不同：变量表达模块接口和环境差异，locals 表达模块内部的派生逻辑。

locals 用 `locals { ... }` 定义，引用时使用 `local.name`。它适合组合命名、统一标签、计算派生值、封装重复表达式。例如根据 `var.app` 和 `var.env` 生成资源名前缀，根据业务标签和平台标签合并出 `common_tags`，或者把复杂条件表达式命名为更容易阅读的本地值。

生产配置中，locals 能提升可读性，但不能用来隐藏应该暴露的环境差异。如果实例规格、网络段、开关或业务参数需要由不同环境传入，就应作为 variable；如果只是从输入推导出的标准命名、标签、路径或中间计算，才放到 locals。过度使用 locals 也会让调试困难，因此命名要清晰，表达式不要堆得过长。

## 简短回答

variable 是模块外部输入，可由调用方赋值；locals 是模块内部派生值，不可被调用方覆盖。生产中用变量表达环境差异，用 locals 组织命名、标签和重复表达式。

## 实战场景

模块输入 `app=payment`、`env=prod`，locals 生成 `name_prefix = "payment-prod"` 和统一 `common_tags`，所有资源复用这些派生值，避免各处手写名称和标签。

## 常见追问

### 追问 1：locals 能引用变量吗？

可以。locals 常常基于 `var.*` 计算派生值，也可以引用其他 locals，但要避免循环引用。

### 追问 2：调用模块时能覆盖 locals 吗？

不能。调用方只能给变量赋值。需要外部可配置的内容应设计为 variable。

### 追问 3：locals 会写入 state 吗？

locals 本身不是资源，不作为独立对象写入 state；但它们参与计算出的资源属性可能进入 state。

## 易错点

- 把需要环境传入的配置写死在 locals，导致模块不可复用。
- locals 表达式过长且无说明，反而降低可读性。
- 忘记引用语法是 `local.name`，写成 `locals.name` 或 `var.name`。

## 相关命令 / 配置 / 示例

```hcl
variable "app" {
  type = string
}

variable "env" {
  type = string
}

locals {
  name_prefix = "${var.app}-${var.env}"
  common_tags = {
    app = var.app
    env = var.env
  }
}

resource "aws_s3_bucket" "logs" {
  bucket = "${local.name_prefix}-logs"
  tags   = local.common_tags
}
```
