# 如何确认当前 Namespace，以及 kube-public 这类命名空间的用途？

# 题目：如何确认当前 Namespace，以及 kube-public 这类命名空间的用途？

## 面试官考察点

- 能否说出确认当前命名空间的多种方法。
- 是否清楚 kube-public 的设计用途和典型内容。
- 能否把内置命名空间的角色区分开。

## 回答思路

1. 给出确认当前命名空间的命令。
2. 解释 kube-public 的"公开可读"设计。
3. 对比它和其他内置命名空间的不同定位。

## 标准答案

确认当前命名空间有几种方式。最直接：`kubectl config view --minify -o jsonpath='{..namespace}'` 读当前 context 的 namespace 字段；或 `kubectl config get-contexts` 看 NAMESPACE 列。如果该字段为空，kubectl 实际会用 default。装了 kubens 工具的话 `kubens` 直接显示并切换。养成习惯在做变更前先确认当前命名空间，能避免不少误操作。

kube-public 的特别之处在它的"公开可读"设计。它由 kubeadm 创建，里面的资源被设置为对所有用户可读，包括未认证用户。典型内容是一个名为 cluster-info 的 ConfigMap，存放集群的公开信息（如 API Server 地址和 CA 数据的公开部分），用于节点加入时的 discovery——新节点能在还没有完整凭据时读到这份信息来发现并信任集群。实际生产里业务很少主动往 kube-public 放东西，它的存在主要服务于这种"需要被广泛读取的非敏感信息"场景。

把内置命名空间的定位对比一下就清楚了：default 是用户资源的兜底落点；kube-system 是核心系统组件的家、权限敏感；kube-node-lease 专放节点心跳的 Lease；kube-public 则是"公开可读的少量集群信息"。它们各有明确职责，不该混用——尤其别把业务塞进 kube-system 或 kube-public。理解 kube-public 是"可被所有人读"的，也就明白了不能往里放任何敏感信息。

## 简短回答

确认当前命名空间：`kubectl config view --minify -o jsonpath='{..namespace}'` 或看 `get-contexts` 的 NAMESPACE 列，空则为 default。kube-public 由 kubeadm 创建、对所有用户（含未认证）可读，典型放 cluster-info ConfigMap 供节点 discovery 用，业务一般不往里放。对比：default 兜底、kube-system 核心组件、kube-node-lease 节点心跳、kube-public 公开信息。因为它公开可读，绝不能放敏感数据。

## 实战场景

排查节点加入问题时，想确认集群的 discovery 信息是否正常。可以 `kubectl -n kube-public get configmap cluster-info -o yaml` 查看那份公开的集群信息是否完整。这正是 kube-public 的用途场景——节点加入流程依赖它来发现集群。

## 常见追问

### 追问 1：为什么 kube-public 要对未认证用户开放？

因为节点加入等流程需要在还没拿到完整凭据前读取一些集群公开信息（如 cluster-info）来发起信任建立。把这类信息放在一个明确"公开可读"的命名空间，既满足 discovery 需求，又把可公开的内容和敏感内容隔离开。

### 追问 2：当前命名空间字段为空意味着什么？

意味着该 context 没显式设默认命名空间，kubectl 对 namespaced 资源会落到 default。这常是"我创建的资源 get 不到"的根因——其实是落在了 default 而非你以为的命名空间。

### 追问 3：能往 kube-public 放配置给全集群共享吗？

技术上能放，但要意识到它对所有人（含未认证）可读，只适合完全公开、非敏感的信息。共享业务配置应该用各命名空间各一份或外部配置中心，不要因为"公开方便"就把东西堆进 kube-public。

## 易错点

- 分不清几个内置命名空间各自的用途，混着用。
- 往 kube-public 放敏感信息，忽略它公开可读。
- 不确认当前命名空间就操作，资源落错地方还以为没创建成功。

## 相关命令 / 配置 / 示例

```bash
kubectl config view --minify -o jsonpath='{..namespace}{"\n"}'
kubectl config get-contexts                       # 看 NAMESPACE 列
kubectl -n kube-public get configmap cluster-info -o yaml
```
