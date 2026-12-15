# ServiceAccount、用户账户与默认账户行为在生产环境中如何落地和排查？

# 题目：ServiceAccount、用户账户与默认账户行为在生产环境中如何落地和排查？

## 面试官考察点

- 能否讲清云环境下的 ServiceAccount 联合认证：EKS 的 IRSA、GKE 的 Workload Identity、Azure 的 Workload Identity Federation。
- 是否理解 `automountServiceAccountToken` 和 `--service-account-extend-token-expiration` 等参数对 Pod 行为的影响。
- 能否排障"Pod 能访问 API Server 但一直 403"的场景——Token 有效但 RBAC 权限不足。

## 回答思路

1. 先讲云环境 SA 联合认证：把 K8s SA 映射到云 IAM Role，Pod 通过 OIDC 获取云 API 的临时凭证。
2. 讲 SA Token 的行为参数和常见配置错误。
3. 讲 401（认证失败）vs 403（授权失败）的区别——这是排障的第一步分叉。

## 标准答案

云环境下的 ServiceAccount 联合认证是生产安全的关键能力。EKS 的 IRSA（IAM Roles for Service Accounts）：你在 AWS IAM 里创建一个 Role，在 trust policy 里指定某个 EKS 集群的 OIDC provider 的特定 SA 可以 assume 这个 Role。然后在 K8s SA 上标注 `eks.amazonaws.com/role-arn`。Pod 启动后，AWS SDK 通过 OIDC token（由 projected volume 提供）换取 AWS STS 临时凭证，Pod 就拥有了对应的 AWS 资源访问权限。整个过程没有长期 AWS AccessKey，安全性极高。GKE 的 Workload Identity 和 Azure 的 Workload Identity Federation 机制类似——都是用 OIDC 把 K8s SA 映射到云 IAM。

几个 SA 相关的参数容易出错。`automountServiceAccountToken` 默认为 true——如果设为 false，Pod 内部不会挂载 SA Token，应用无法调用 API Server。有些安全基线要求设为 false，但如果应用确实需要访问 K8s API，这会让功能失败。`spec.serviceAccountName` 必须在 Pod 创建时设定，不能改——Pod 的 SA 是 immutable 的。如果你改 Deployment 的 template 里的 serviceAccountName，已经运行的 Pod 不受影响，新 Pod 用新 SA。`--service-account-extend-token-expiration` 是 API Server 的参数，控制 TokenRequest API 生成的 Token 的最大有效期（默认 3600 秒即 1 小时）。

排障权限问题首先要分清 401 还是 403。401 Unauthorized 是认证失败——API Server 不认识你是谁，通常是 Token 无效、过期、或者没传 Authorization header。用 `curl -k -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" https://kubernetes.default.svc/api/v1/namespaces/` 在容器内测试。403 Forbidden 是授权失败——API Server 认识你，但你的 RBAC 权限不够。用 `kubectl auth can-i --as=system:serviceaccount:<ns>:<sa>` 检查。绝大多数 Pod 报告权限问题是 403 而不是 401——Token 由 kubelet 自动管理，通常不会过期，但 RBAC 可能配错了。

## 简短回答

云 SA 联合认证（IRSA/Workload Identity）通过 OIDC 把 K8s SA 映射到云 IAM Role，Pod 自动获取临时云凭证。关键参数：automountServiceAccountToken（默认 true）、serviceAccountName（immutable 创建后不能改）。排障先分 401（认证失败，Token 问题）和 403（授权失败，RBAC 问题）。

## 实战场景

一个在 EKS 上跑的应用需要读取 S3 桶，开发配了 IRSA——在 SA 上加 annotation，在 IAM 里配了 trust policy。但 Pod 启动后一直 AccessDenied。排查：`kubectl exec` 进去发现 `AWS_ROLE_ARN` 和 `AWS_WEB_IDENTITY_TOKEN_FILE` 环境变量不存在。原来用的 AWS SDK 版本太旧，不支持 OIDC web identity。更新 SDK 后问题解决。教训：IRSA 不仅需要配置正确，还需要应用 SDK 支持 OIDC 流程。

## 常见追问

### 追问 1：IRSA 和直接在 Pod 里塞 AWS_ACCESS_KEY_ID 有什么区别？

IRSA 使用 OIDC Token + STS AssumeRole，凭证是临时的（默认 1 小时自动刷新），且权限和特定 SA 绑定。直接在 Pod 里塞长期 AccessKey 是不安全的——Key 泄露后攻击者可以永久使用，且 Key 通常绑定用户而非角色。IRSA 的最小爆炸半径和自动轮转是质的区别。

### 追问 2：automountServiceAccountToken 设为 false 后 Pod 还能访问 K8s API 吗？

不能通过默认的 projected volume。但你可以手动挂载一个特定 SA 的 Secret Token（如果创建了的话）。一般不需要 API 访问的应用就应该设为 false——减少不必要的权限暴露面。

### 追问 3：SA 被删了，用到它的 Pod 会怎样？

已经在运行的 Pod 不受影响——它们的挂载的 Token 已经在文件系统里了。但如果 Pod 被重建（滚动更新、节点故障迁移），新 Pod 创建时会因为找不到 SA 而失败——Events 里会出现 `serviceaccount "xxx" not found`。

## 易错点

- 在 Deployment template 里改了 serviceAccountName，以为现有 Pod 会更新——Pod 的 SA 只在创建时读取，已运行的 Pod 不变。
- 把 AWS AccessKey 塞进 K8s Secret 然后挂载到 Pod，不利用 IRSA——安全等级差了太多。
- Token 自动轮转后应用不重新读 Token 文件，导致 API 调用开始 401。

## 相关命令 / 配置 / 示例

```bash
# 在容器内测试 SA Token 是否有效
TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)
curl -k -H "Authorization: Bearer $TOKEN" https://kubernetes.default.svc/api/v1/namespaces/

# 检查 EKS IRSA 关联
kubectl describe sa app-sa -n team-a | grep amazonaws

# 查看 SA Token 的过期时间（解码 JWT）
kubectl exec myapp-xxx -- cat /var/run/secrets/kubernetes.io/serviceaccount/token | cut -d. -f2 | base64 -d 2>/dev/null | jq '.exp'
```
