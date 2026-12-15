# Argo Rollouts 回滚新版本时发生什么，如何操作？

# 题目：Argo Rollouts 回滚新版本时发生什么，如何操作？

## 面试官考察点

- 围绕"Argo Rollouts 回滚语义与新版本回退"，是否理解 Rollout CRD、blueGreen、canary、AnalysisTemplate、promote、abort 和 undo。
- 能否说明 Argo Rollouts 与 ArgoCD、Deployment、Service/Ingress/Service Mesh 的边界。
- 能否用指标和 CLI 说明渐进式发布如何自动验收和回退。

## 回答思路

1. 先说明 Rollouts 回滚的实际动作：active service selector 切回旧 ReplicaSet，新版本 ReplicaSet 缩容或保留，Rollout status 更新为 degraded 并记录回滚原因。
2. 区分三种回退路径：CLI undo（紧急止血）、Git 回退 image tag 后 ArgoCD 同步（正规路径）、Analysis 自动 abort（无人值守）。
3. 强调回滚后的关键动作：补提交回写 Git 使事实来源一致，检查数据库 schema 兼容性，复盘 Analysis 为什么没提前拦住。

## 标准答案

Rollouts 回滚时会让稳定 ReplicaSet 重新接管流量，缩小或停止异常新版本，并更新 Rollout 状态。若新版本是新镜像 tag，回退可以通过 kubectl argo rollouts undo，也可以在 Git 中把 image tag/digest 改回稳定版本后由 ArgoCD 同步。

生产要优先保持 Git 事实来源一致：紧急 CLI undo 后，应补提交回写环境仓，否则 GitOps 同步可能再次推回坏版本。

## 简短回答

回滚的核心动作就是让 active service 重新指向旧的稳定 ReplicaSet。kubectl argo rollouts undo 是紧急止血的第一选择，但注意这只是改集群状态，Git 里的 image tag 还是坏的——下次 ArgoCD 同步会再推回去。所以标准流程是：先 undo 止血，再把环境仓的 image digest 改回稳定版本 commit 进去，保持 Git 是唯一事实来源。另外要警惕数据库 schema 兼容性：镜像能回退，但如果新版本改过表结构，旧代码连上新 schema 会炸。

## 实战场景

新版本先进入 10% 金丝雀，Rollouts 运行 Analysis 检查错误率和 P95 延迟。指标异常时自动 abort，active service 继续指向稳定 ReplicaSet，发布记录关联到本次 commit。

## 常见追问

### 追问 1：CLI undo 之后忘记回写 Git 会有什么后果？如何避免 Git 和集群状态不一致？

ArgoCD 下次同步会按 Git 中的 image tag 重新推回坏版本，覆盖 CLI undo 的结果。避免方式是：紧急 undo 是止血第一优先，但必须在处理完故障后立刻把 image tag/digest 改回稳定版本并提交环境仓，确保 Git 是事实来源。

### 追问 2：kubectl argo rollouts undo 默认回到哪个版本？能指定回到更早的某一版吗？

undo 默认回到上一个稳定版本（revision -1）。Rollouts 会保留历史 ReplicaSet，可以用 --to-revision 指定回到更早的具体 revision，前提是那个 revision 的 ReplicaSet 还在（受 revisionHistoryLimit 限制，旧的会被清理）。所以如果想保留较深的回滚能力，要把 revisionHistoryLimit 设得足够大；但更可靠的回退仍是改 Git 里的 image digest，因为 Git 的历史不受集群 ReplicaSet 清理影响。

### 追问 3：回滚是回到旧镜像，但数据库 schema 已经迁移到新版本了，直接回滚安全吗？

不安全，这是回滚最大的坑。如果新版本做了不兼容的 schema 变更（删列、改类型），旧镜像连不上新结构会直接报错，回滚反而扩大故障。安全前提是迁移做成向后兼容（扩展式变更：先加列不删列、双写过渡），让新旧版本能同时跑在同一套 schema 上。Rollouts 能秒级切流量，但数据层兼容性必须在设计阶段保证，否则镜像可回、数据回不去。

## 易错点

- 回答"Argo Rollouts 回滚语义与新版本回退"时只背定义，没有落到生产约束。
- 只看 Pod Ready 就继续放量。
- Analysis 指标没有业务意义。

## 相关命令 / 配置 / 示例

```bash
# 紧急回滚到上一个稳定版本
kubectl argo rollouts undo web -n prod

# 回滚到指定的历史 revision（需 revisionHistoryLimit 足够大）
kubectl argo rollouts undo web -n prod --to-revision=3

# 查看 Rollout 的回滚历史记录
kubectl argo rollouts history rollout/web -n prod

# 查看新旧 ReplicaSet 的流量分配情况
kubectl argo rollouts get rollout web -n prod --watch
```
```yaml
# Analysis 失败自动 abort：分析模板检测到错误率超阈值后自动终止发布
apiVersion: argoproj.io/v1alpha1
kind: AnalysisTemplate
metadata:
  name: error-rate-check
spec:
  metrics:
  - name: error-rate
    interval: 30s
    successCondition: result < 0.01
    failureLimit: 2
    provider:
      prometheus:
        address: http://prometheus.monitoring:9090
        query: |
          sum(rate(http_requests_total{status=~"5.."}[2m])) /
          sum(rate(http_requests_total[2m]))
```
