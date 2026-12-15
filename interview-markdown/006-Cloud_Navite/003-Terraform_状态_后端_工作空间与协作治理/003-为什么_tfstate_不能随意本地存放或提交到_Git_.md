# 为什么 tfstate 不能随意本地存放或提交到 Git？

# 题目：为什么 tfstate 不能随意本地存放或提交到 Git？

## 面试官考察点

- 是否知道 tfstate 泄露会暴露资源拓扑和敏感属性。
- 是否能说明本地 state 丢失、分叉和并发修改的后果。
- 是否理解 Git 版本历史不适合作为 Terraform 状态协作机制。

## 回答思路

1. 先说明 tfstate 对 Terraform 执行结果的决定性作用。
2. 再从安全、协作和恢复三个角度说明本地或 Git 存放的问题。
3. 最后给出远程后端、`.gitignore`、密钥隔离和审计建议。

## 标准答案

tfstate 不能随意本地存放，首先是因为它对 Terraform 来说是资源账本。某个人电脑上的 state 如果丢失、回滚或没有同步给其他人，下一次 apply 就可能基于错误历史计算变更。常见事故包括重复创建云资源、无法识别已存在对象、误删仍在使用的资源，或者多个工程师各自维护一份分叉状态。

把 tfstate 提交到 Git 也不合适。state 可能包含云资源 ID、内网地址、数据库连接信息、输出值和 provider 返回的敏感属性；一旦进入 Git 历史，即使后续删除也很难彻底清理。Git 也没有 Terraform 所需的状态锁，无法防止两个人从同一个 commit 拉出 state 后分别 apply，再把不同结果提交回来。merge state JSON 更是高风险操作，人工合并很容易破坏资源映射。

生产做法是代码进 Git，状态进远程 backend。仓库应通过 `.gitignore` 排除 `*.tfstate`、`*.tfstate.backup`、本地变量文件和 `.terraform/`，敏感变量走密钥系统或受控 tfvars。远程后端要具备加密、锁、版本保留和访问审计；如果已经误提交 state，需要立即轮换泄露的凭据或密钥，清理 Git 历史，并迁移到远程后端。

## 简短回答

tfstate 可能含敏感信息，也是 Terraform 判断资源映射的关键数据。本地保存容易丢失和分叉，提交 Git 会泄露历史且不能提供锁；生产应放到加密、可审计、支持锁的远程后端。

## 实战场景

某团队把 `terraform.tfstate` 提交到私有仓库，后来仓库授权给外包人员。安全审计发现 state 中包含数据库 endpoint、随机密码输出和云资源 ID。修复时不仅要删文件，还要清理历史、轮换敏感值，并把状态迁到远程 backend。

## 常见追问

### 追问 1：Git 有历史版本，为什么不能当 state 备份？

Git 能保存文本历史，但不能提供 Terraform 写锁、敏感字段保护和一致性写入。state 备份应由后端版本化或快照承担，而不是由人工提交 JSON 文件承担。

### 追问 2：本地实验项目也不能有 state 吗？

本地实验可以使用默认本地 state，但要避免提交仓库和长期保存敏感资源。只要进入多人协作、真实云账号或生产数据，就应迁移到远程后端。

### 追问 3：误提交 tfstate 后第一步做什么？

先评估泄露范围，轮换可能出现在 state 中的密钥、token 和密码，再清理 Git 历史并强制团队重新拉取。随后迁移到远程后端并加上提交前检查。

## 易错点

- 只在最新 commit 删除 state，却忽略 Git 历史仍可恢复。
- 认为私有仓库就可以存放明文状态。
- 将 `.tfstate.backup` 忘在仓库里，泄露内容与主 state 类似。

## 相关命令 / 配置 / 示例

```text
# .gitignore
.terraform/
*.tfstate
*.tfstate.*
*.tfvars
crash.log
override.tf
override.tf.json
```

```bash
git log --all -- terraform.tfstate
terraform init -migrate-state
```
