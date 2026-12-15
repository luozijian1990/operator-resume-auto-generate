# 使用远程 backend 后 apply 工作流有什么变化，如何安全迁移回本地？

# 题目：使用远程 backend 后 apply 工作流有什么变化，如何安全迁移回本地？

## 面试官考察点

- 是否理解远程 backend 下 state 读写不再依赖本地文件。
- 是否知道 apply 前会获取远程锁并刷新远程状态。
- 是否能安全执行远程到本地的状态迁移。

## 回答思路

1. 先说明远程 backend 改变的是 state 存取和锁，不改变 HCL 语义。
2. 再说明 init、plan、apply 与远程状态交互的流程。
3. 最后给出迁回本地前的冻结、备份、init 迁移和验证步骤。

## 标准答案

使用远程 backend 后，`terraform apply` 仍然根据配置、变量、provider 和 state 计算变更，但 state 的读写位置变了。执行前 Terraform 会从远程后端读取当前 state，必要时获取锁，然后刷新真实资源并生成执行计划。apply 成功后，新 state 写回远程后端，本地目录通常不再保存权威 `terraform.tfstate`。这让 CI 和多人协作可以共享状态，也让锁和审计成为工作流的一部分。

远程 backend 也会改变故障处理方式。锁冲突时要等待或排查已有执行；网络或后端权限异常会导致 init、plan 或 apply 失败；state 版本恢复要在后端中处理。CI 中应保存 plan 文件、执行日志和触发人信息，避免工程师在本地绕过远程状态直接 apply。

迁回本地时要把它当状态迁移操作，而不是复制文件。先冻结该环境的所有 apply，备份远程 state，然后修改或移除 backend 配置，运行 `terraform init -migrate-state` 让 Terraform 将远程状态迁回 local backend。迁移后执行 `terraform state list` 和 `terraform plan` 验证状态完整，并明确本地 state 的保管责任。生产环境通常不建议长期迁回本地，除非是救援或退役场景。

## 简短回答

远程 backend 下 apply 会读取远程 state、获取锁、执行后写回远程。迁回本地要停止并发、备份 state、修改 backend 配置后用 `terraform init -migrate-state`，再用 plan 验证。

## 实战场景

某项目从 Terraform Cloud 下线，需要归档到本地。团队先禁用 workspace 的自动 apply，导出 state 备份，删除 backend 配置并执行迁移。迁移后 `terraform plan` 显示无变更，才把本地 state 加密存入归档系统。

## 常见追问

### 追问 1：远程 backend 会让 plan 变慢吗？

可能会增加后端读写和锁等待时间，但主要耗时通常仍来自 provider 刷新云资源。大规模项目可通过拆分状态、减少无关资源和合理刷新策略优化。

### 追问 2：迁移时 `init` 提示复制 state，应该怎么判断？

确认源后端、目标后端和当前 workspace 正确，且已备份源状态。确认无并发执行后再接受迁移，不要在不确定环境下盲目确认。

### 追问 3：为什么迁回本地后还要 plan？

迁移只证明状态文件被写到新位置，不证明资源映射仍符合当前配置。plan 可以检查是否出现缺失、漂移或后端环境选错。

## 易错点

- 以为远程 backend 还会在本地保留权威 state，手工复制旧文件排查。
- 迁移前没有冻结 CI，导致迁移过程中远端 state 又被写入。
- 迁回本地后把 state 留在普通工作目录或提交到 Git。

## 相关命令 / 配置 / 示例

```bash
terraform state pull > remote-state-backup.json
terraform init -migrate-state
terraform state list
terraform plan
```
