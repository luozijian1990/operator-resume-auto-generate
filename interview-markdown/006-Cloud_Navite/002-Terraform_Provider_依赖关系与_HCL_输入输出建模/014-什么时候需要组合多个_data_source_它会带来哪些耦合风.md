# 什么时候需要组合多个 data source，它会带来哪些耦合风险？

# 题目：什么时候需要组合多个 data source，它会带来哪些耦合风险？

## 面试官考察点

- 是否理解一个 data source 可以使用另一个 data source 的结果作为过滤条件。
- 是否能说出引用非 Terraform 管理资源、跨模块资源和计算型数据源的场景。
- 是否能识别多数据源组合带来的耦合、权限和漂移风险。

## 回答思路

1. 先说明组合 data source 的形式和目的。
2. 再举默认 VPC 查询子网、读取外部模块资源、生成 IAM 文档等例子。
3. 最后分析上游变化、过滤条件和跨团队所有权带来的风险。

## 标准答案

组合 data source 指一个数据源的查询结果被另一个数据源使用。例如先查询默认 VPC，再用它的 ID 过滤子网：`data.aws_subnets.default` 的 filter 使用 `data.aws_vpc.default.id`。这种方式可以避免硬编码中间 ID，适合在已有平台资源上继续编排新资源。

使用场景包括三类。第一，引用不是当前 Terraform 配置管理的资源，例如共享 VPC、企业 DNS zone、KMS key。第二，引用由其他 Terraform 模块或项目管理的资源，可以通过标签、命名或远程状态拿到关键属性。第三，使用计算型数据源，例如 `aws_iam_policy_document` 生成 IAM policy JSON，减少手写 JSON 错误。

风险是耦合被隐藏在查询条件里。上游资源改名、改标签、切换账号或区域，会让下游 plan 失败或选错对象；多个 data source 串联还会放大权限需求和 API 查询失败面。生产中应约定稳定标签和所有权，尽量用明确 ID、remote state output 或平台目录服务传递关键资源，避免对“默认资源”“最新资源”产生脆弱依赖。

## 简短回答

当一个查询需要另一个查询的结果做过滤条件时，会组合 data source。它能减少硬编码，但会把模块和外部资源标签、命名、权限、区域强耦合起来，需要稳定契约。

## 实战场景

应用模块先查共享 VPC，再查该 VPC 下带 `tier=private` 的子网，最后创建数据库子网组。网络团队改了子网标签后，应用模块 plan 失败，暴露出跨团队标签契约缺失。

## 常见追问

### 追问 1：组合 data source 和 remote state 该怎么选？

同一 Terraform 体系内的稳定模块输出更适合 remote state 或显式输入；跨系统或非 Terraform 管理资源可用 data source，但要有稳定过滤条件。

### 追问 2：如何降低组合查询的脆弱性？

使用唯一标签、明确账号区域、最小查询范围、输出契约和监控告警；避免依赖默认资源或 latest 语义。

### 追问 3：data source 查到多个结果怎么办？

有些数据源会报错，有些会返回列表。要根据 Provider 行为处理，并明确选择规则，避免隐式取第一个。

## 易错点

- 用宽泛标签查询关键生产资源，导致选错对象。
- 把其他团队资源当成稳定内部实现，未约定变更通知。
- 串联太多 data source，plan 对权限和 API 可用性过度敏感。

## 相关命令 / 配置 / 示例

```hcl
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "private" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }

  tags = {
    tier = "private"
  }
}
```
