# 多团队环境下如何用 Namespace、Label 和 RBAC 做资源可见性治理？

# 题目：多团队环境下如何用 Namespace、Label 和 RBAC 做资源可见性治理？

## 面试官考察点

- 能否把"可见性/权限治理"落到 RBAC + 命名空间的组合上。
- 是否清楚哪些资源是集群级、不能放进命名空间。
- 能否区分"可见性"和"网络/资源隔离"是不同维度。

## 回答思路

1. 把"只让人看到自己团队资源"的需求映射到 RBAC + 命名空间。
2. 讲集群级资源不在命名空间内，治理方式不同。
3. 给出多团队治理的整体组合拳。

## 标准答案

"工程师只想看自己团队的资源，却看到了全组织的资源"——这道经典题的答案核心是用命名空间划分 + RBAC 限权。把每个团队的资源放进各自的命名空间，然后用 RBAC：给团队成员绑定只作用于本命名空间的 Role/RoleBinding（而不是集群级的 ClusterRole/ClusterRoleBinding），他们就只能 get/list 自己命名空间的资源，看不到别人的。之所以原来他看到全组织，多半是给他绑了集群范围的权限（ClusterRoleBinding），把作用域收回到命名空间即可。可见性本质就是"list/get 权限的作用域"，靠 RBAC 控制。

但要注意资源的作用域。有些资源是集群级的，不能创建在命名空间内，比如 Node、PersistentVolume、StorageClass、ClusterRole、CRD 定义、Namespace 本身。对这类资源的可见性只能用 ClusterRole 控制，命名空间隔离对它们无效。所以"列出绑定到命名空间的资源"用 `kubectl api-resources --namespaced=true`，"列出不绑定命名空间的资源"用 `--namespaced=false`——前者能靠命名空间隔离，后者只能靠集群级 RBAC。

完整的多团队治理是组合拳，不只可见性：命名空间分团队（边界）+ RBAC 限可见和可操作范围（权限）+ ResourceQuota/LimitRange 限资源（容量）+ NetworkPolicy 限访问（网络）+ 统一标签规范（聚合与查询）。要分清这几个维度解决的是不同问题——RBAC 管"能看能改谁"，配额管"能用多少资源"，NetworkPolicy 管"能连谁"。把它们叠加，才构成多团队共享集群的安全可控环境。在命名空间里创建对象用 `kubectl create/apply -n <ns>`，列命名空间内组件用 `kubectl get all -n <ns>`，是日常治理的基本操作。

## 简短回答

"只看自己团队资源"= 命名空间划团队 + RBAC 收作用域：用只作用于本命名空间的 Role/RoleBinding 替代集群级绑定，可见性本质是 list/get 权限的范围。注意集群级资源（Node/PV/ClusterRole/CRD）不在命名空间内，只能用 ClusterRole 控制，`api-resources --namespaced=true/false` 可区分。完整治理是组合拳：命名空间（边界）+ RBAC（权限）+ 配额（容量）+ NetworkPolicy（网络）+ 标签规范（聚合），各管一个维度。

## 实战场景

某工程师反馈"我能 kubectl get pods 看到全公司所有团队的 Pod"。排查发现他被绑了一个 ClusterRoleBinding（view 集群级）。整改：删掉集群级绑定，改为在他团队的命名空间里建 RoleBinding 绑 view 角色。之后他只能看到本命名空间资源，跨命名空间一律 Forbidden，符合最小权限。

## 常见追问

### 追问 1：哪些资源不能创建在命名空间里？

集群级资源：Node、PersistentVolume、StorageClass、ClusterRole、ClusterRoleBinding、CRD 定义、Namespace 本身、PriorityClass 等。它们不属于任何命名空间，`kubectl api-resources --namespaced=false` 能列全。对它们的权限只能用 ClusterRole 管理。

### 追问 2：Role 和 ClusterRole 的区别？

Role 是命名空间级的，权限只在它所属命名空间内生效（配 RoleBinding）；ClusterRole 是集群级的，可授予集群范围权限（配 ClusterRoleBinding），也可被 RoleBinding 引用以在单个命名空间内复用一套通用权限定义。要限制可见性到命名空间就用 Role + RoleBinding。

### 追问 3：可见性和网络隔离是一回事吗？

不是。可见性是"能不能通过 API 看到/操作对象"，由 RBAC 控制；网络隔离是"Pod 之间能不能通信"，由 NetworkPolicy 控制。一个工程师看不到别命名空间的对象，不代表他的 Pod 连不上别命名空间的服务——两者要分别配。

## 易错点

- 用 ClusterRoleBinding 授权，导致用户看到全集群资源。
- 以为命名空间隔离能管住集群级资源的可见性。
- 把可见性（RBAC）和网络隔离（NetworkPolicy）当成一回事。

## 相关命令 / 配置 / 示例

```bash
# 给团队成员在本命名空间内授只读权限（不用集群级绑定）
kubectl -n team-a create rolebinding team-a-view \
  --clusterrole=view --user=alice
kubectl auth can-i list pods -n team-b --as=alice    # 验证看不到别处
kubectl api-resources --namespaced=true              # 可被命名空间隔离的资源
kubectl api-resources --namespaced=false             # 只能集群级管的资源
```
