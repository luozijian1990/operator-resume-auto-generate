# for_each 和 dynamic block 如何表达差异化多实例配置？

# 题目：for_each 和 dynamic block 如何表达差异化多实例配置？

## 面试官考察点

- 是否理解 `for_each` 用稳定 key 创建多个资源实例。
- 是否知道 `each.key`、`each.value` 适合表达差异化配置。
- 是否能区分 `for_each` 资源循环和 `dynamic` 嵌套块生成。

## 回答思路

1. 先说明 for_each 适合多实例且每个实例有稳定身份。
2. 再讲 dynamic block 用于资源内部重复嵌套块。
3. 最后比较 count、for_each、dynamic 的边界和生产风险。

## 标准答案

`for_each` 适合创建多个同类型但有稳定业务身份的资源。输入可以是 map 或 set，Terraform 资源地址会带 key，例如 `aws_iam_user.users["alice"]`。这样新增或删除某个 key 不会像 count 那样让后续索引整体漂移。通过 `each.key` 和 `each.value`，可以为每个实例设置不同名称、标签、规格或权限。

例如根据用户列表创建 IAM 用户时，可以先把列表转成 set：`for_each = toset(var.users)`，然后 `name = each.value`。如果每个实例配置不同，更常见的是用 map(object)，key 是实例名，value 包含实例类型、磁盘、标签等字段。这样 plan 中的变化可读性更强，也更适合生产审查。

`dynamic` block 解决的是另一类问题：资源或模块内部有重复嵌套块，数量由输入决定，例如安全组 ingress 规则、负载均衡 listener condition、IAM inline_policy。它不会创建多个顶层 resource，而是在一个 resource 内生成多个嵌套块。选择时可以这样判断：多个资源实例用 `for_each`，单个资源内部重复块用 `dynamic`，简单同质数量才考虑 `count`。

## 简短回答

`for_each` 用稳定 key 创建多个资源，适合用户、实例、DNS 等有身份的对象；`dynamic` 用来生成资源内部重复嵌套块，如安全组规则或 IAM policy。二者解决的层级不同。

## 实战场景

平台要为不同业务创建 IAM 用户，用 `for_each = toset(var.users)` 保持资源地址稳定；同时一个安全组的多条 ingress 规则用 dynamic block 根据变量生成，避免手写重复块。

## 常见追问

### 追问 1：for_each 输入为什么常用 map？

map 的 key 可以作为稳定资源身份，value 放差异化配置。plan 里能清楚看到哪个 key 被新增、修改或删除。

### 追问 2：dynamic 能替代 for_each 吗？

不能完全替代。dynamic 只能生成支持的嵌套块，不能创建多个独立顶层资源。

### 追问 3：set 和 map 用在 for_each 有什么差异？

set 只有 value，适合每个元素本身就是身份；map 有 key 和 value，适合 key 做身份、value 放复杂配置。

## 易错点

- 用 dynamic 试图生成普通属性或顶层资源。
- for_each 的 key 来自不稳定值，导致资源地址变化。
- 把 list 直接用于 for_each，未转换或未设计稳定 key。

## 相关命令 / 配置 / 示例

```hcl
variable "users" {
  type    = list(string)
  default = ["mario", "luigi", "peach"]
}

resource "aws_iam_user" "users" {
  for_each = toset(var.users)
  name     = each.value
}
```

```hcl
variable "ingress_rules" {
  type = map(object({
    port = number
    cidr = string
  }))
}

resource "aws_security_group" "app" {
  name = "app-sg"

  dynamic "ingress" {
    for_each = var.ingress_rules
    content {
      from_port   = ingress.value.port
      to_port     = ingress.value.port
      protocol    = "tcp"
      cidr_blocks = [ingress.value.cidr]
    }
  }
}
```
