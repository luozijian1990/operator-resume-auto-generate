# 从功能和对象两个角度，如何说明 Kubernetes 的核心能力？

# 题目：从功能和对象两个角度，如何说明 Kubernetes 的核心能力？

## 面试官考察点

- 能否把"功能视角"和"对象视角"两条线分别讲清，而不是混成一锅。
- 是否知道常见 API 对象各自承担什么职责。
- 能否点出"所有功能最终都落到某个对象的期望状态"这一本质。

## 回答思路

1. 功能视角：列出 K8s 对外提供的能力（编排、发现、配置、伸缩、自愈、发布）。
2. 对象视角：把每个能力对应到具体的 API 对象。
3. 收束：说明对象是功能的载体，声明对象就是声明期望。

## 标准答案

讲 K8s 能力最好用两条线交叉说。功能视角看它提供什么：容器编排（决定谁跑在哪）、服务发现与负载均衡（Service/Ingress）、配置与密钥管理（ConfigMap/Secret）、存储编排（PV/PVC/StorageClass）、自动伸缩（HPA/VPA/Cluster Autoscaler）、自愈（探针 + 控制器重建）、滚动发布与回滚（Deployment rollout）、批处理（Job/CronJob）。

对象视角看这些能力靠什么承载。最小可调度单元是 Pod，里面跑一个或多个共享网络和存储的容器。无状态服务用 Deployment 管理 ReplicaSet 再管理 Pod；有状态服务用 StatefulSet，提供稳定网络标识和有序部署；每个节点都要跑一份的用 DaemonSet；一次性任务用 Job，定时任务用 CronJob。访问入口靠 Service（集群内稳定 VIP）和 Ingress（七层路由）。配置和敏感信息分别用 ConfigMap 和 Secret 注入。存储用 PVC 申领、PV 提供、StorageClass 动态供给。权限用 ServiceAccount/Role/RoleBinding 管理。

关键是把两者连起来：每个对象都有 spec（期望状态）和 status（实际状态），你提交的功能需求最终都变成某个对象 spec 的字段，控制器再持续把 status 拉到 spec。所以"K8s 能做什么"本质上等于"它有哪些对象、这些对象的 spec 能描述什么"。

## 简短回答

功能上 K8s 提供编排、服务发现、配置密钥、存储、伸缩、自愈和滚动发布。这些能力分别由 Pod、Deployment、StatefulSet、DaemonSet、Job/CronJob、Service/Ingress、ConfigMap/Secret、PV/PVC 等对象承载。每个对象有 spec 和 status，声明 spec 就是声明期望，控制器负责调谐。

## 实战场景

新人问"K8s 到底能干嘛"。与其背一堆名词，不如拿一个真实部署举例：一个 Web 服务用 Deployment 跑 3 副本，配置塞 ConfigMap，证书塞 Secret，对内用 ClusterIP Service，对外用 Ingress，数据库用 StatefulSet + PVC，日志收集用 DaemonSet。一个图就把功能和对象对上了。

## 常见追问

### 追问 1：Deployment 和 StatefulSet 最核心的区别是什么？

StatefulSet 给每个 Pod 稳定的网络标识（固定的 hostname/序号）和独立的持久卷，且按序创建/删除/更新；Deployment 的 Pod 是可互换的、无序的、共享或无持久身份。有状态中间件（数据库、消息队列）用 StatefulSet，无状态应用用 Deployment。

### 追问 2：为什么不直接创建 Pod，而要用 Deployment？

裸 Pod 没有控制器看护，节点挂了不会重建，也没有滚动发布和副本管理。Deployment 通过 ReplicaSet 维持副本数、支持滚动升级和回滚，是生产里管理无状态应用的标准方式。

### 追问 3：任意对象的必填字段有哪些？

apiVersion、kind、metadata（至少有 name）、spec。大多数对象的 spec 是必填的（少数如 Namespace 可省）。这四个字段是 K8s 对象的统一骨架。

## 易错点

- 只背对象名，说不出每个对象解决什么功能问题。
- 把 Pod 和容器混为一谈，忽略 Pod 是共享网络/存储的容器组。
- 不知道 spec/status 分离，无法解释声明式调谐。

## 相关命令 / 配置 / 示例

```bash
kubectl api-resources                  # 列出本集群支持的所有对象类型
kubectl explain deployment.spec        # 查某对象 spec 字段含义
kubectl get deploy,rs,pod -l app=web   # 看 Deployment->RS->Pod 的层级
```
