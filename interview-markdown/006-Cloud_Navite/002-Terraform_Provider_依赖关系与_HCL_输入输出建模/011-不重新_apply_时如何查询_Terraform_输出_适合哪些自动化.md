# 不重新 apply 时如何查询 Terraform 输出，适合哪些自动化场景？

# 题目：不重新 apply 时如何查询 Terraform 输出，适合哪些自动化场景？

## 面试官考察点

- 是否知道 `terraform output` 可以不 apply 查询当前 state 中的输出。
- 是否能区分查询全部输出和指定输出。
- 是否理解 output 存在 state 中，可供脚本、remote_state 和自动化流程消费。

## 回答思路

1. 先说明 output 的值来自当前 state，不需要再次修改资源。
2. 再讲 `terraform output`、`terraform output name`、`-json` 的使用。
3. 最后说明自动化消费场景和 state 新鲜度风险。

## 标准答案

如果只是查询 Terraform 已记录的输出，不需要重新 plan 或 apply，可以直接运行 `terraform output`。这个命令读取当前 state 中的 root module outputs，并打印所有输出值；如果只想看某一个输出，可以运行 `terraform output <name>`。对于脚本，`terraform output -json` 更适合，因为它保留类型和 sensitive 元信息，方便后续解析。

output 的值来自 state。也就是说，它反映的是上一次成功 apply 后 Terraform 记录的结果，而不是每次都重新计算并修改真实资源。它常用于自动化链路：部署脚本读取负载均衡 DNS，监控注册读取实例地址，配置管理读取私有 IP，另一个 Terraform 配置通过 `terraform_remote_state` 读取网络模块输出。

风险在于 state 可能过期或权限过宽。如果有人手工改了资源，output 不一定能立即反映真实环境；如果输出敏感信息，能读取 state 或 output 的人也可能获得这些值。生产脚本应明确使用哪个 backend、workspace 和目录，必要时先做 refresh-only plan 或对关键输出进行外部探测验证。

## 简短回答

用 `terraform output` 查全部输出，用 `terraform output <name>` 查单个输出，不需要重新 apply。它读取 state，适合部署脚本、监控注册、CMDB 和跨模块传值。

## 实战场景

应用发布完成基础设施 apply 后，后续部署阶段不再修改资源，只执行 `terraform output -raw lb_dns_name` 获取负载均衡域名，写入发布系统和冒烟测试参数。

## 常见追问

### 追问 1：`terraform output` 会访问云 API 吗？

通常主要读取 state 中的 outputs，不会像 plan 那样计算变更。关键是确保 state 是最新且 backend 指向正确。

### 追问 2：脚本里应该用文本还是 JSON？

简单单值可用 `-raw`，结构化数据建议用 `-json`，避免解析人类可读文本。

### 追问 3：跨 Terraform 项目如何读取输出？

可以用远程状态数据源读取另一个 state 的 output，但要谨慎控制耦合、权限和敏感值。

## 易错点

- 在错误 workspace 或 backend 下读取 output，拿到另一套环境的值。
- 把 output 当成实时云 API 查询结果，忽略 state 过期。
- 脚本解析普通文本输出，遇到列表或对象时不稳定。

## 相关命令 / 配置 / 示例

```bash
terraform output
terraform output lb_dns_name
terraform output -raw lb_dns_name
terraform output -json > outputs.json
```
