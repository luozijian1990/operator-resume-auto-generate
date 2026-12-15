# 为什么 workspace 不一定适合强隔离生产环境？

# 题目：为什么 workspace 不一定适合强隔离生产环境？

## 面试官考察点

- 是否能指出 workspace 只隔离 state 的边界。
- 是否理解生产强隔离需要账号、网络、权限和流程共同完成。
- 是否能给出替代方案，如独立目录、后端、账号和流水线。

## 回答思路

1. 先说明 workspace 的隔离粒度不足以覆盖生产风险。
2. 再列举生产环境常见差异：权限、拓扑、审批、密钥和变更窗口。
3. 最后说明何时可以用 workspace，何时应改用更强的环境分离。

## 标准答案

workspace 不一定适合强隔离生产环境，因为它主要隔离 Terraform state，而不是隔离云账号、provider 凭据、后端访问、网络边界和审批流程。使用同一目录、同一套 provider 配置和同一个 CI runner 时，工程师或流水线只要选错 workspace，就可能用生产凭据对错误状态执行变更，或者用开发变量创建生产命名资源。

生产环境通常有更严格的差异：独立账号或订阅、不同 CIDR 和连接方式、不同密钥来源、更高配额、更严格审计、手工审批和变更窗口。这些差异如果都塞进 `terraform.workspace` 条件判断，配置会变得难读，也难在 PR 中确认生产到底会改变什么。强隔离更适合使用独立目录、独立 backend key 或后端实例、独立 CI environment 和独立云角色。

workspace 仍然有价值，但应放在合适位置。它适合相同拓扑的临时环境、开发沙箱或测试矩阵，不适合作为生产安全边界。若必须用 workspace 管理 prod，也要显式校验 workspace、锁定 CI 变量、限制生产凭据可用范围，并让 prod apply 只能通过受保护流程触发。

## 简短回答

workspace 只隔离 state，不隔离账号、权限、网络和审批。生产强隔离通常需要独立目录、独立后端、独立凭据和受保护流水线，避免选错 workspace 造成误操作。

## 实战场景

某团队用同一目录管理 dev 和 prod，工程师本地保留生产云 profile。一次排查时忘记切回 dev workspace，plan 显示要替换生产负载均衡。后续整改为 prod 独立目录和后端，只允许 CI 生产角色 apply。

## 常见追问

### 追问 1：能不能在脚本里检查 workspace 名称降低风险？

可以作为防线之一，例如 CI 执行前校验 `terraform workspace show`。但脚本检查不能替代权限隔离，因为人仍可能绕过脚本或使用错误凭据。

### 追问 2：Terraform Cloud 的 workspace 是否也有这个问题？

Terraform Cloud workspace 提供变量、状态和执行环境隔离，比 CLI workspace 更强。但仍要设计组织权限、变量集、审批和云凭据边界，不能只依赖名称区分。

### 追问 3：生产是否必须完全不用 workspace？

不是绝对。关键看风险边界。如果生产与其他环境共享账号和流程，workspace 风险较高；如果平台已经把权限、变量、后端和审批隔离好，workspace 可以作为状态分组的一部分。

## 易错点

- 把 workspace 当成云账号或安全边界。
- 用本机默认 profile 跑多个 workspace，凭据来源不可控。
- 生产和开发混在同一目录，PR 无法清楚展示生产专属变更。

## 相关命令 / 配置 / 示例

```bash
current_workspace="$(terraform workspace show)"
test "$current_workspace" = "prod" || {
  echo "refuse to run prod pipeline from workspace: $current_workspace"
  exit 1
}
terraform plan -var-file=prod.tfvars -out=prod.tfplan
```
