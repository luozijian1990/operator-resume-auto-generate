# 什么是 GitOps，为什么 Git 仓库能成为交付的事实来源？

# 题目：什么是 GitOps，为什么 Git 仓库能成为交付的事实来源？

## 面试官考察点

- 能否说清 GitOps 的三条核心原则：Git 是唯一事实来源（期望状态全部在 Git 中声明）、声明式描述系统状态（用 YAML/Helm/Kustomize 而非 kubectl 命令）、自动收敛（控制器持续把集群拉向 Git 状态）。
- 能否区分 pull 模型和 push 模型的本质差异——push 模型是 CI 工具主动推 kubectl 命令到集群，pull 模型是集群内 Agent 主动从 Git 拉取期望状态，并说明 pull 模型在凭据安全和漂移检测上的优势。
- 能否举例说明 Git 作为事实来源在审计、回滚、灾备重建上的具体价值——任何变更都有 commit log 可追溯，回滚是 git revert，灾备重建只需新集群安装 Operator 后指向 Git。

## 回答思路

1. 先解释 GitOps 的基本循环：开发提交 MR 修改环境仓中的部署清单 → CI 可选地做渲染验证（helm template/kustomize build）→ GitOps Agent 检测变更 → diff 期望状态 vs 集群实际 → 同步收敛集群状态。
2. 再对比 push vs pull 模型的攻防面：push 需要把 kubeconfig 存在 CI 工具里，CI 系统被攻破等于所有集群沦陷；pull 凭据在集群内部、集群主动向外拉取，攻击面更小且符合最小权限。
3. 最后说明 Git 作为单点依赖的风险：Git 仓库损毁不会导致已部署服务停服，但失去了期望状态来源——无法再同步、无法发现漂移、无法用 revert 回滚、灾备重建也失去依据，所以 GitOps 仓库必须高可用和定期备份。

## 标准答案

GitOps 把 Git 作为系统期望状态和审计来源。应用部署清单、Helm values、Kustomize overlay、ArgoCD Application 都通过 MR 修改；控制器持续比较 Git 与集群实际状态，并把集群收敛到 Git。

收益是变更可审计、回滚是 Git revert、漂移可发现、灾备可重建。GitOps 仓库不是普通代码仓，它代表环境期望状态，权限和审批应比应用代码更严格。

## 简短回答

GitOps 的核心是把 Git 作为系统期望状态的唯一事实来源。所有部署清单（Helm values、Kustomize overlay、Application YAML）通过 MR 修改，集群内 GitOps Agent（ArgoCD/Flux）持续比对 Git 与集群实际状态并自动收敛。收益有三：任何变更有 git log 可审计、回滚就是 git revert 再 sync、灾备重建只需新集群装 Operator 指向 Git 仓库即可。关键约束：GitOps 仓库的权限和审批应比应用代码仓库更严格，因为改环境仓直接等于改生产。

## 实战场景

某团队半夜收到告警：生产 Deployment replicas 被未知操作从 5 调成 1。ArgoCD 在 reconciliation 周期内发现应用变为 OutOfSync，diff 显示 replicas 字段偏离 Git。因为生产未开 selfHeal，ArgoCD 只告警不自动修复。on-call 确认这是误操作后，执行 `argocd app sync web-prod --prune` 让集群回归 Git 状态（replicas: 5）。事后通过 audit log 定位到有人在 kubectl 里误操作了错误的 context，收窄了生产集群的 kubectl 写权限。

## 常见追问

### 追问 1：GitOps 仓库和应用代码仓库应该分开吗？为什么？

应该分开。应用代码仓负责业务逻辑和 CI 构建，GitOps 环境仓负责声明期望状态。两者权限模型不同：应用仓开发可提交，环境仓需要更严格的审批。分开后回滚和审计范围更清晰，不会因为一次代码回滚连带环境配置一起回退。

### 追问 2：既然 Git 是事实来源，紧急情况下能不能直接 kubectl 改集群止血？

可以止血但必须立刻回写 Git。GitOps 的核心约束是集群状态最终向 Git 收敛，手工 kubectl 改完后如果不补提交，开启 selfHeal 的应用会很快把你的修改覆盖回去，没开 selfHeal 的下次同步也会覆盖。正确流程是：先 kubectl 止血恢复服务，再把同样的变更提交到环境仓，让 Git 重新成为事实来源。

### 追问 3：Git 仓库本身被删除或损坏了，已经在跑的服务会立刻挂掉吗？

不会立刻挂。集群里运行的工作负载和 Git 仓库是解耦的，仓库丢了正在跑的 Pod 仍然存活，只是失去了期望状态来源——无法再同步、无法发现漂移、无法用 Git revert 回滚。所以 GitOps 仓库必须有高可用和备份，它代表整个环境的期望状态，丢失等于丢失灾备重建能力。

## 易错点

- 回答"GitOps 理念、仓库语义与收益"时只背定义，没有落到生产约束。
- 把 ArgoCD 当构建工具。
- 手工改集群后不回写 Git。

## 相关命令 / 配置 / 示例

```yaml
# GitOps 环境仓目录结构示例
# 每个环境独立目录，含 Application + values/base
environments/
  staging/
    web/
      kustomization.yaml  # 引用 base 并覆盖 staging 参数
      patches/
        replicas.yaml     # staging: replicas=2
  prod/
    web/
      kustomization.yaml
      patches/
        replicas.yaml     # prod: replicas=5
```
```bash
# 用 git log 做发布审计
git log --oneline environments/prod/web/ --since="2026-06-01"
# 回滚：revert 后 ArgoCD 自动收敛
git revert <bad-commit-sha>
git push origin main
```
