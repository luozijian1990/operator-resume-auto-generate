# ServiceAccount、用户账户与默认账户行为的核心机制和生产边界是什么？

# 题目：ServiceAccount、用户账户与默认账户行为的核心机制和生产边界是什么？

## 面试官考察点

- 能否准确区分 ServiceAccount（集群内身份）和 User Account（集群外人类身份）——它们是两套完全不相关的体系。
- 是否理解 SA Token 从静态 Secret 演进到 TokenRequest API + projected volume 的安全意义。
- 能否讲清 default ServiceAccount 在每个 namespace 自动创建的行为及安全风险。

## 回答思路

1. 先讲清楚 ServiceAccount 是在集群内给 Pod 用的机器身份，User Account 是从外部（OIDC、证书、webhook）认证的人类身份。
2. 讲 SA Token 的演进：老版本的静态 Secret -> 1.22 开始默认不自动创建 Secret -> 1.24 推荐的 TokenRequest API（有时效性、自动轮转）。
3. 讲 default SA 的权限和风险——默认没有 RBAC 权限，但如果被人绑了 role 就会成为一个"隐形高权限入口"。

## 标准答案

ServiceAccount 和 User Account 是 Kubernetes 中两套完全独立的身份体系。ServiceAccount 是给 Pod 内部进程用的——当你的应用需要调用 K8s API（比如 controller 模式的 Operator、或者 Pod 启动后注册自己到某个服务发现的程序），它用所在 Pod 的 ServiceAccount 身份向 API Server 发请求。User Account 是给人用的——管理员、开发者通过 kubeconfig 里的证书、Token、或 OIDC 登录集群。它们不是"一个是人的账号、一个是机器的账号"这种简单的对应关系——它们使用不同的认证机制、不同的命名方式（SA 有 namespace、User 没有）、不同的管理方式。

SA Token 的演进是 K8s 安全的重要改进。老版本（1.23 前）：每个 SA 创建时会自动生成一个对应的 Secret（类型 kubernetes.io/service-account-token），里面包含一个永久有效的 Token。Pod 通过挂载这个 Secret 获得 API 访问能力。问题在于：Token 不过期、泄露后影响无限、每个 SA 就多一个 Secret 对象。1.22 开始默认不自动创建 Secret。1.24 推荐的机制是 TokenRequest API：kubelet 在 Pod 创建时通过 `serviceAccountToken` projected volume 向 API Server 请求一个有时效性（默认 1 小时）的 Token，kubelet 负责在过期前自动刷新并更新文件。对应用来说，只需要定期重新读 Token 文件即可——大部分 K8s client 库已经内置了这个逻辑。

每个 namespace 创建时会自动有一个 `default` ServiceAccount。关键理解：default SA 本身没有任何 RBAC 权限——创建 namespace 时不自动创建任何 RoleBinding。但如果你通过 RoleBinding 给 default SA 绑定了权限，那么所有没有显式指定 serviceAccountName 的 Pod 都会拥有这个权限。所以生产上：要么确保 default SA 没有任何权限（默认就是这样，保持它），要么在 Pod spec 里显式指定专用的 ServiceAccount，不要让任何 Pod 依赖 default SA。另外，从 1.24 开始，default SA 也不再自动挂载到 Pod 中（`automountServiceAccountToken: false` 成为默认行为），需要显式声明才会挂载。

## 简短回答

ServiceAccount 是 Pod 的集群内机器身份，User Account 是人的集群外身份，两套独立体系。SA Token 从永不过期的静态 Secret 演进到有时效性自动轮转的 TokenRequest API。default SA 在每个 namespace 自动创建但没有 RBAC 权限——生产上不要依赖它，每个应用使用专属 SA 并最小权限。

## 实战场景

集群从 1.21 升级到 1.24 后，一个老的自研 controller 突然无法调用 API Server。排查发现它用的是老的静态 SA Secret，Secret 还在但 Token 失效了。原因是 1.24 的 TokenRequest API 生成的 Token 有时效性，而老代码用的 K8s client 库版本太旧，不支持自动刷新 Token。临时解决：手动创建一个长期 Secret 绑定到 SA。长期方案：升级 client 库到支持自动 Token 刷新的版本。

## 常见追问

### 追问 1：ServiceAccount 的 Token 挂载到 Pod 的哪个路径？

默认挂载到 `/var/run/secrets/kubernetes.io/serviceaccount/token`，同时还有 `ca.crt` 和 `namespace` 文件。从 1.22 开始推荐用 projected volume 挂载到 `/var/run/secrets/kubernetes.io/serviceaccount/`，路径相同但 Token 会自动轮转。你可以通过 `automountServiceAccountToken: false` 禁止自动挂载。

### 追问 2：怎么创建一个长期有效的 SA Token？

不推荐，但如果必须：手动创建一个类型为 `kubernetes.io/service-account-token` 的 Secret，在 metadata 里加 `kubernetes.io/service-account.name: <sa-name>` 的 annotation。K8s 的 token controller 会填充这个 Secret 的 token 字段。这个 Token 不会过期——所以生产上要严格限制这种用法。

### 追问 3：多个 Pod 可以共用同一个 ServiceAccount 吗？

可以，而且这是推荐的——按功能角色分配 ServiceAccount。比如所有前端 Pod 用一个 `frontend-sa`，所有后端 Pod 用一个 `backend-sa`。这样权限管理是 group 级别的，而不是每个 Pod 单独一个 SA。但权限要按"最小公共集"原则——`frontend-sa` 只给前端需要的权限，不要顺带给了后端才需要的权限。

## 易错点

- 给 default SA 绑了 cluster-admin，然后所有不显式指定 SA 的 Pod 都拥有了集群管理员权限。
- SA Token 泄露后只换 Token 不改密码——实际上泄露的 Token 可以被用于和 SA 绑定的所有 RBAC 权限。
- 1.24 升级后老应用因不支持 Token 自动刷新而 API 调用失败。

## 相关命令 / 配置 / 示例

```bash
# 查看 SA 和绑定的权限
kubectl get sa -n team-a
kubectl describe sa default -n team-a
kubectl auth can-i --list -n team-a --as=system:serviceaccount:team-a:default

# 查看 SA Token 的过期时间
kubectl get secret -n team-a -o json | jq '.items[] | select(.type=="kubernetes.io/service-account-token") | {name:.metadata.name, sa:.metadata.annotations."kubernetes.io/service-account.name"}'

# 创建专用 SA（不给任何权限，等 RoleBinding 授予）
kubectl create sa app-sa -n team-a
```

```yaml
# Pod 显式指定 ServiceAccount
spec:
  serviceAccountName: app-sa
  automountServiceAccountToken: true  # 显式声明
```
