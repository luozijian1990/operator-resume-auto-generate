# 从 main.tf 到生产变更，Terraform init、plan、apply 应如何落地？

# 题目：从 main.tf 到生产变更，Terraform init、plan、apply 应如何落地？

## 面试官考察点

- 是否理解 init、plan、apply 三个阶段分别做什么。
- 是否知道生产流水线中应保存并应用同一个 plan 文件。
- 是否关注 validate、审批、后端初始化、Provider 下载和执行权限。

## 回答思路

1. 先从 main.tf 写完后的第一步 init 讲起。
2. 再说明 plan 如何对比配置、state 和真实资源来生成预览。
3. 最后讲 apply 在生产中的审批、执行和验证方式。

## 标准答案

写完 `main.tf` 后，第一步通常是 `terraform init`。它会初始化工作目录，识别配置中需要的 Provider，下载插件，处理 `.terraform.lock.hcl`，并初始化 backend。没有完成 init，Terraform 无法可靠地解析 Provider schema，也无法连接远程状态后端。生产流水线里 init 阶段还要限制插件来源、使用锁文件、配置后端参数，并确保执行角色具备最小权限。

`terraform plan` 是变更评审阶段。它读取 HCL 配置、变量、当前 state 和部分远端资源信息，计算如果执行会新增、更新、替换或删除哪些资源。plan 不应该修改真实环境。生产中建议生成二进制 plan 文件并作为流水线 artifact 保存，同时把文本或 JSON 摘要给评审人看，重点检查删除、替换、实例规格、网络规则、数据库参数和成本标签。

`terraform apply` 才会真正调用云 API 修改资源。直接运行 apply 时 Terraform 会先做一次计划并要求确认，但生产环境更稳的方式是审批后执行 `terraform apply tfplan`，确保 apply 的就是被审查过的计划。执行后要用云审计日志、Terraform output、监控、健康检查和账单标签验证结果。若代码或变量在 plan 和 apply 之间变化，应重新 plan，而不是继续应用旧结论。

## 简短回答

`init` 初始化后端和 Provider，`plan` 生成不改环境的变更预览，`apply` 执行真实变更。生产上应保存 plan 文件，审批后 apply 同一个 plan，并在执行后做监控和审计验证。

## 实战场景

业务要把 RDS 规格从中型升到大型。流水线先 init 和 validate，再 plan 出规格变更和可能重启影响；DBA 审批后在维护窗口 apply 指定 plan，随后检查连接数、延迟和应用错误率。

## 常见追问

### 追问 1：为什么生产不建议只点 `terraform apply`？

直接 apply 虽然会展示计划，但审查、审批、留痕和复现都弱。保存 plan 文件能保证审批内容和执行内容一致。

### 追问 2：plan 阶段会访问云 API 吗？

会。Terraform 需要读取当前远端对象和 Provider schema 来计算差异，所以权限、网络和 API 配额问题可能在 plan 阶段暴露。

### 追问 3：plan 通过后代码又合并了怎么办？

应废弃旧 plan，重新基于最新代码、变量和 state 生成计划。旧 plan 只适合对应当时配置和状态。

## 易错点

- 把 init 当成只下载 Provider，忽略 backend 和 lock 文件初始化。
- plan 只看是否成功，不审查替换、删除和高风险属性。
- apply 时不使用已审批的 plan 文件，导致执行内容和评审内容不一致。

## 相关命令 / 配置 / 示例

```bash
terraform init -input=false
terraform fmt -check -recursive
terraform validate
terraform plan -input=false -out=tfplan
terraform show -no-color tfplan > tfplan.txt
terraform apply -input=false tfplan
```
