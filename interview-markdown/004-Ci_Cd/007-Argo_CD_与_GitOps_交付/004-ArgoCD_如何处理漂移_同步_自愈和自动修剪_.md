# ArgoCD 如何处理漂移、同步、自愈和自动修剪？

# 题目：ArgoCD 如何处理漂移、同步、自愈和自动修剪？

## 面试官考察点

- 能否准确描述 ArgoCD 的 reconciliation 循环：refresh（拉取最新 Git commit 并渲染清单）→ compare（diff desired vs live state）→ 如果 syncPolicy 是 automated 且 selfHeal 为 true 则自动 sync，否则仅标记状态。
- 能否说明 selfHeal 和 prune 的生产风险：selfHeal 会把手工紧急修复覆盖掉，prune 可能误删有状态资源（PVC 被删数据丢失），因此生产环境需要谨慎配置并配合 ignoreDifferences 忽略冲突字段。
- 能否给出 ignoreDifferences 的典型场景：HPA 管理的 replicas 字段、mutating webhook 注入的 sidecar container/annotation、自动添加的 toleration/nodeSelector，这些都不应在 Git 中声明也不应被 ArgoCD 回退。

## 回答思路

1. 先解释漂移的检测机制：ArgoCD 每 3 分钟（默认 reconciliation 周期）或收到 webhook 时，重新拉取 Git 仓库内容并与集群 live state 做 three-way diff（Git 期望 / 集群实际 / 上次同步状态）。
2. 再分别说明 syncPolicy 三个关键开关的作用和风险：automated（自动同步还是手动同步）、selfHeal（是否自动修复漂移）、prune（是否删除 Git 中已移除但集群仍存在的资源），以及生产环境的推荐配置。
3. 最后说明 ignoreDifferences 的配置方式和典型用法——不是否定 GitOps，而是承认有些字段的权威来源不是 Git（如 HPA 管 replicas、webhook 管 sidecar），在 Git 和集群之间划定清晰的管理边界。

## 标准答案

ArgoCD 会持续比较 Git 期望状态和集群 live state。手工修改受管资源后，应用变为 OutOfSync；启用 selfHeal 时会自动改回 Git 状态；启用 prune 时会删除 Git 中已移除但集群仍存在的资源。手动同步适合生产审批，自动同步适合低风险或高自动化环境。

生产中紧急手工修复必须随后回写 Git，否则下次同步或自愈会覆盖。对于 HPA replicas、mutating webhook 注入字段等可接受差异，可以用 ignoreDifferences 精细忽略。

## 简短回答

ArgoCD 的 reconciliation 循环做三件事：pull（拉取 Git）→ diff（对比 desired vs live）→ sync/标记（根据 syncPolicy 决定是否自动收敛）。selfHeal=true 时检测到漂移自动修复回 Git 状态，适合非生产和低风险环境；生产建议手动 sync 或 selfHeal+告警。prune=true 时删除 Git 中已移除的资源，有误删风险，生产建议用 AppProject 限制 prune 范围并标注 Prune=false 保护关键资源。ignoreDifferences 用于排除 HPA replicas、webhook sidecar 等非 Git 管理的字段，避免 ArgoCD 和控制器互相打架。

## 实战场景

某团队的生产 HPA 把 Deployment 从 5 个副本扩到 12 个，但开发人员在 Git 里写了 replicas: 5 且开了 selfHeal。结果是 HPA 刚扩到 12，ArgoCD 的 reconciliation 发现 replicas 偏离 Git，又改回 5；HPA 发现负载又上来了再扩到 12，ArgoCD 再改回 5......持续震荡。修复方案是在 Application YAML 中配置 ignoreDifferences 跳过 Deployment 的 replicas 字段，让 HPA 全权管理副本数，ArgoCD 只管其余字段。之后 HPA 平滑扩容不再被干扰。

## 常见追问

### 追问 1：生产环境应该开启 selfHeal 和 auto prune 吗？为什么？

要分场景。selfHeal 防止手工漂移积累，但紧急手工修复时可能被覆盖，建议生产开启 selfHeal 但配合告警通知。auto prune 有删除资源的风险，建议先在 staging 验证，生产可考虑手动 prune 或通过 AppProject 严格限制 prune 的资源范围。

### 追问 2：HPA 调整了 replicas，ArgoCD 会不会判定为漂移并把副本数改回去？

会，如果 Git 里写死了 replicas 又开了 selfHeal，ArgoCD 会把 HPA 扩上去的副本数改回 Git 值，和 HPA 互相打架。正确做法是用 ignoreDifferences 忽略 Deployment 的 /spec/replicas 字段（或干脆在 Git 中不写 replicas），让 HPA 全权管理副本数，ArgoCD 只管其余字段。同理 webhook 注入的 sidecar、annotation 等也应配置忽略规则。

### 追问 3：auto prune 误删了一个生产资源，怎么快速恢复？

因为资源定义在 Git 里，恢复的本质是 Git 操作：先在环境仓 git revert 掉那个删除资源的 commit，再 argocd app sync 把资源同步回来。这正是 GitOps 的价值——误删可追溯、可回滚。但 prune 删除有状态资源（如 PVC）可能已造成数据丢失，所以 prune 前应配合 finalizer 保护或 PrunePropagationPolicy，关键资源加 Prune=false 注解禁止自动修剪。

## 易错点

- 回答"漂移检测、同步策略、自愈与自动修剪"时只背定义，没有落到生产约束。
- 把 ArgoCD 当构建工具。
- 手工改集群后不回写 Git。

## 相关命令 / 配置 / 示例

```yaml
# Application 中配置 ignoreDifferences 示例
spec:
  syncPolicy:
    automated:
      selfHeal: true
  ignoreDifferences:
    - group: apps
      kind: Deployment
      jsonPointers:
        - /spec/replicas  # HPA 管理的副本数，不归 ArgoCD 管
    - group: apps
      kind: Deployment
      jsonPointers:
        - /spec/template/metadata/annotations/checksum~1config
        # webhook 注入的 annotation，ArgoCD 忽略
```
```bash
# 查看漂移详情
argocd app diff web-prod  # 显示 desired vs live 的逐字段差异
argocd app sync web-prod --dry-run  # 模拟同步，看会改什么，不实际执行
```
