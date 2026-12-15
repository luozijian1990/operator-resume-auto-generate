# Namespace 的隔离边界是什么，Annotation 和 Label 怎么区分？

# 题目：Namespace 的隔离边界是什么，Annotation 和 Label 怎么区分？

## 面试官考察点

- 是否清楚 Namespace 提供的是"作用域"而非网络/安全隔离。
- 能否准确回答"两个命名空间的 Pod 默认能不能通信"。
- 能否从职责和能力上区分 Annotation 与 Label。

## 回答思路

1. 明确 Namespace 隔离的是命名/作用域，不是网络和安全。
2. 回答跨命名空间默认连通性这个判断题。
3. 对比 Annotation 和 Label 的本质差异。

## 标准答案

Namespace 的隔离是有限的，这是高频考点。它隔离的是命名作用域：同名对象可以在不同命名空间各存一份；配合 RBAC 可以按命名空间授权；配合 ResourceQuota/LimitRange 可以按命名空间限额。但它默认不隔离网络，也不是强安全边界。

判断题"默认情况下，两个不同命名空间中的 Pod 之间没有通信"是错的。K8s 的网络模型要求所有 Pod 之间默认全互通（flat network），不管在不在同一个命名空间——只要拿到对方 Pod IP 或通过 Service 就能访问。命名空间不会自动切断这种连通性。要做网络隔离，必须用支持 NetworkPolicy 的 CNI（Calico、Cilium 等）显式编写策略来允许/拒绝跨命名空间流量。所以"命名空间 = 网络隔离"是典型误解。

Annotation 和 Label 都是 metadata 里的键值，但本质不同。Label 是可选择的：能被 selector 查询和圈定，有字符和长度约束，追求短小可索引，用于组织、筛选、被 Service/控制器选中。Annotation 是不可选择的：不能用于 selector，专门存放给人或工具读的非标识信息，可以更长、更结构化，比如发布元数据、控制器的扩展配置（很多 Ingress、cert-manager 的行为就靠 annotation 配置）、最后应用的配置快照等。判断"该用哪个"的标准就一句话：要被选择就用 Label，只是附带信息就用 Annotation。

## 简短回答

Namespace 只隔离命名作用域（配合 RBAC/配额可做权限和限额边界），默认不隔离网络。判断题"不同命名空间 Pod 默认不通"是错的——K8s 要求 Pod 默认全互通，跨命名空间也通，要隔离得靠 NetworkPolicy + 支持它的 CNI。Label 可被 selector 选择、短小可索引；Annotation 不可选择、放给人/工具看的长信息（如控制器扩展配置）。要选就 Label，附信息就 Annotation。

## 实战场景

安全团队要求"prod 命名空间的服务不能被 dev 命名空间访问"。如果以为建了不同命名空间就隔离了，会留下漏洞——dev 的 Pod 默认能直连 prod 的 Pod/Service。正确做法是在 prod 命名空间部署 NetworkPolicy，默认拒绝入站，只放行同命名空间或白名单来源，前提是 CNI 支持 NetworkPolicy。

## 常见追问

### 追问 1：那 Namespace 到底"隔离"了什么？

隔离命名（同名对象可共存）、作为 RBAC 授权的边界（按命名空间发权限）、作为资源配额的边界（ResourceQuota/LimitRange 按命名空间限额）。它是逻辑分组和治理单元，不是网络或运行时的强隔离。

### 追问 2：要真正隔离不同租户该怎么做？

多管齐下：命名空间分租户 + RBAC 限权 + ResourceQuota 限额 + NetworkPolicy 限网络 + 必要时 Pod 安全标准（PSA）限运行时权限。要更强隔离甚至用独立节点池、独立集群。单靠命名空间远远不够。

### 追问 3：annotation 能放敏感信息吗？

不建议。annotation 是明文元数据，会随对象被有读权限的人看到，不加密。密钥应放 Secret（并开 etcd 加密），不要为图方便塞进 annotation。

## 易错点

- 以为不同命名空间的 Pod 默认网络隔离。
- 把 Namespace 当强安全/多租户边界，不加 NetworkPolicy 和 RBAC。
- 把需要被 selector 选中的信息放进 Annotation。

## 相关命令 / 配置 / 示例

```bash
# 验证跨命名空间默认连通（在 dev 的 Pod 里访问 prod 的 Service）
kubectl -n dev exec <pod> -- curl -s svc-name.prod.svc.cluster.local
# 用 NetworkPolicy 做隔离（需 CNI 支持），默认拒绝入站
kubectl -n prod get networkpolicy
```
