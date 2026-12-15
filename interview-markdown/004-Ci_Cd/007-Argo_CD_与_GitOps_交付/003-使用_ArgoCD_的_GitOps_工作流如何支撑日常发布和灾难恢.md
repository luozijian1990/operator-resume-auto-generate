# 使用 ArgoCD 的 GitOps 工作流如何支撑日常发布和灾难恢复？

# 题目：使用 ArgoCD 的 GitOps 工作流如何支撑日常发布和灾难恢复？

## 面试官考察点

- 能否画出完整的日常发布工作流：CI 构建镜像 → 推送 Harbor → 自动/人工更新环境仓 image digest → ArgoCD 检测 OutOfSync → sync 到目标集群 → 健康检查 → Synced/Healthy，涉及的工具和操作步骤。
- 能否区分灾难恢复的两个层次：GitOps 能恢复的是声明式 Kubernetes 资源（Deployment/Service/ConfigMap/Ingress 等），不能恢复的是有状态数据（数据库、对象存储、密钥系统），两者需要独立的备份恢复方案和演练。
- 能否说明生产环境仓中写 image digest 而非可变 tag 的重要性——digest 是内容寻址不可变，确保灾备重建时按 Git 重建出来的就是当时跑的镜像，可变 tag 可能被覆盖导致灾备恢复出的版本不一致。

## 回答思路

1. 先描述正常发布的一天：开发者提交功能代码 → CI 构建并推镜像 → CI 更新环境仓 staging 的 image digest → ArgoCD 自动同步到 staging → QA 测试通过 → 创建 promotion MR 修改 prod 目录 image digest → SRE 审批合并 → ArgoCD 同步到生产 → 监控确认。
2. 再讲灾难恢复流程：新集群安装 ArgoCD → argocd cluster add 注册目标集群 → 创建 Application 或 App of Apps 指向 GitOps 仓库 → ArgoCD 按 Git 重建所有 Kubernetes 资源 → 恢复外部有状态数据（从备份还原数据库、对象存储）→ 验证端到端业务可用。
3. 最后补充灾备演练的频率和通过标准：核心系统至少季度级演练，以端到端业务流程跑通为通过标准（不是只看 ArgoCD 显示 Healthy），分别记录 GitOps 资源恢复的 RTO 和数据恢复的 RTO。

## 标准答案

典型 ArgoCD 工作流是：CI 构建镜像并推送 Harbor；自动或人工更新 GitOps 环境仓中的 image tag/digest；ArgoCD 检测到 Git 变更后显示 OutOfSync；同步到目标集群；健康检查通过后记录为 Synced/Healthy。

灾难恢复时，只要 Git 仓、制品仓、集群凭据和外部有状态数据可用，新集群安装 ArgoCD 后即可按环境仓重建资源。GitOps 恢复的是声明式资源，数据库数据仍需要备份体系。

## 简短回答

日常发布：CI build 镜像推 Harbor → CI 用 image digest 更新环境仓 → ArgoCD 检测 Git 变更标记 OutOfSync → 通过 manual sync 或 auto-sync 推送到集群 → 健康检查通过后进入下一环境。灾难恢复：新集群装 ArgoCD → 注册目标集群 → 创建 Application 指向 GitOps 仓库 → ArgoCD 按 Git 重建所有 K8s 资源 → 从备份恢复数据库/对象存储 → 端到端验证业务。GitOps 能恢复的是声明式 K8s 资源层，DB 数据恢复要有独立备份体系，灾备演练必须把两者作为独立步骤分别记录 RTO/RPO。

## 实战场景

某次生产集群节点池因底层硬件故障被整体替换，上面 30 多个服务全部丢失。恢复过程：运维团队先用 Terraform 建新节点池，然后在新集群里 `helm install argocd` 安装 ArgoCD，用备份的 argocd-cm 和 argocd-secret 恢复 ArgoCD 配置，执行 `argocd cluster add` 注册集群。App of Apps root Application 同步后 15 分钟内把所有微服务重建完成（Deployment/Service/Ingress/HPA 全部从 Git 恢复）。随后从 Velero 备份中恢复 PVC 数据，从 RDS 快照恢复数据库实例。端到端测试验证支付流程可走通，总 RTO 约 45 分钟。

## 常见追问

### 追问 1：灾难恢复时，ArgoCD 能恢复数据库数据吗？不能恢复的部分怎么办？

不能。ArgoCD 只能恢复声明式 Kubernetes 资源。数据库、对象存储、密钥管理系统中的有状态数据仍需独立备份恢复方案。灾难恢复演练应把 GitOps 资源恢复和数据恢复作为两个独立步骤验证。

### 追问 2：发布时是用可变 tag（如 latest 或 v1.2）还是 image digest？为什么？

生产环境仓应该写 image digest（sha256），而不是可变 tag。可变 tag 指向的镜像内容可能被覆盖，导致 Git 里写的版本和实际拉到的镜像不一致，破坏 GitOps 的可重现性和审计性；digest 是内容寻址、不可变的，确保灾难恢复时按 Git 重建出来的就是当时跑的那个镜像。CI 在更新环境仓时应同时写入 tag 和 digest，以 digest 为准。

### 追问 3：灾难恢复演练应该多久做一次？只看 ArgoCD 显示 Healthy 就算演练通过了吗？

不能只看 Healthy。GitOps 资源恢复成功不代表业务真的可用——数据库数据、密钥、外部依赖、DNS 切换都要单独验证。演练建议按业务等级定期做（核心系统至少季度级），并以端到端业务流程跑通为通过标准，把"GitOps 资源恢复"和"数据/依赖恢复"作为两个独立检查项，分别记录 RTO/RPO。

## 易错点

- 回答"ArgoCD 工作流、实践实现与灾难恢复"时只背定义，没有落到生产约束。
- 把 ArgoCD 当构建工具。
- 手工改集群后不回写 Git。

## 相关命令 / 配置 / 示例

```yaml
# 环境仓中 image digest 写法（不可变，灾备友好）
# staging/api/image.yaml
image:
  name: registry.example.com/api
  tag: v1.5.2
  digest: sha256:a1b2c3d4e5f6...  # 以 digest 为准
```
```bash
# ArgoCD 灾备恢复命令序列
helm repo add argo https://argoproj.github.io/argo-helm
helm install argocd argo/argo-cd -n argocd --create-namespace \
  -f argocd-values-backup.yaml
argocd cluster add prod-cluster --name prod
kubectl apply -f environments/prod/app-of-apps.yaml  # 级联重建所有应用
argocd app sync root-app --async
```
