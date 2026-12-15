# Deployment、StatefulSet、ReplicaSet 和 ReplicationController 在机制上到底有什么区别？

# 题目：Deployment、StatefulSet、ReplicaSet 和 ReplicationController 在机制上到底有什么区别？

## 面试官考察点

- 能否从"版本管理、身份稳定、选择器能力"三个维度区隔四种控制器。
- 是否理解 ReplicationController 是旧版、ReplicaSet 是升级版的关键差异在 selector 表达力。
- 能否说清为什么日常操作对象是 Deployment 而不是底下的 ReplicaSet。

## 回答思路

1. 先按年代和功能演进讲：RC → RS → Deployment（在 RS 之上加版本管理）。
2. 再讲 StatefulSet 根本不同于前三者——它管的是"有身份"的 Pod。
3. 用选择器能力、Pod 命名规则、更新策略三个对比表收束。

## 标准答案

这四种控制器可以从演进路径和功能定位两个维度区分。

演进路径：ReplicationController（RC）是 K8s 最早的副本管理控制器，后来 ReplicaSet（RS）出现并取代了它——两者的核心差异在选择器。RC 只支持等式选择器（`env=prod`），RS 支持集合选择器（`env in (prod,staging)`、`tier notin (cache)`、`app` 存在性检查）。这使得 RS 的表达能力远超 RC，能更灵活地管理 Pod 集合。目前 RC 已基本废弃，Deployment 底层用的是 RS。

功能定位：RS 是"一个版本 PodTemplate 的副本数量保证者"——它只关心"这个 version 的 Pod 够不够 N 个"，不关心版本升级和回滚。Deployment 在 RS 之上加了一层版本管理——每次 PodTemplate 变更（改镜像、改环境变量、改探针），Deployment 创建一个新的 RS，通过调整新旧 RS 的副本数实现滚动更新，旧 RS 保留作为回滚目标。这就是著名的"三层模型"：Deployment 管发布策略，ReplicaSet 管版本快照，Pod 是运行实例。日常扩缩容、滚动更新、回滚都应该操作 Deployment，不要直接动它管的那几个 RS——Deployment 控制器会在下一轮调谐中覆盖你手改的值。

StatefulSet 和前三者根本不同——它管理的 Pod 有稳定的序号身份（0, 1, 2, ...）和独立的持久卷绑定。Pod 命名为 `<sts-name>-<ordinal>` 而不是随机哈希，DNS 名也固定（如 `mysql-1.mysql-headless.svc.cluster.local`）。创建和删除都是有序的（从 0 到 N-1 逐个创建，从 N-1 到 0 逐个删除），滚动更新也默认从大到小。这些特性使 StatefulSet 成为数据库、消息队列、分布式存储等有状态中间件的标准部署方式。

Pod 命名规则是最直观的鉴别手段。Deployment → Pod 名含两个随机哈希（如 `nginx-7d8f4c5b6-x9k3l`，中间是 RS 的 hash，最后是 Pod 的 hash）。StatefulSet → Pod 名是编号（`kafka-0`, `kafka-1`, `kafka-2`）。DaemonSet → Pod 名含节点信息（`fluentd-abcde`，后 5 位是节点名的 hash）。裸 Pod → 名字就是用户写的。

## 简短回答

演进：RC（等号选择器）→ RS（集合选择器，in/notin/exists）→ Deployment（在 RS 上加版本管理+滚动更新+回滚）→ StatefulSet（稳定序号+独立 PVC+有序部署）。日常操作 Deployment 做版本管理，不要直接操作 RS。RC 基本废弃。StatefulSet 与前三者根本不同——管的是"有身份"的 Pod，适合有状态中间件。

## 实战场景

线上一个 Deployment 滚动更新中发现新版本有问题，执行 `kubectl rollout undo deploy/nginx --to-revision=3` 秒级回滚。背后的机制是 Deployment 保留了 revision 3 的 RS（副本数为 N），将其 scale up 到期望值，同时 scale down 当前版本 RS——用户只操作了 Deployment 的一行命令，底层完成了两个 RS 的副本切换。如果用裸 RS，这种操作需要手工协调多个 RS，极易出错。

## 常见追问

### 追问 1：RC 和 RS 可以共存于同一个集群吗？

可以。它们是不同的 API 对象（apiVersion: v1 vs apps/v1），完全可以共存。但同一个 Pod 不应该被 RC 和 RS 同时管理——如果两者 selector 重叠，它们会相互抢占，不断创建和删除 Pod。新项目应统一使用 RS（通过 Deployment）。

### 追问 2：Deployment 的 revision history 存在哪里？

每个 Deployment revision 对应一个 RS。旧 RS 的 `spec.replicas` 缩为 0 但对象不删除——它的 PodTemplate 就是该 revision 的快照。`kubectl rollout history deploy/<name>` 列出 revision 编号，每个 revision 包含"这个版本用的 PodTemplate 是什么"。`spec.revisionHistoryLimit`（默认 10）控制保留多少个旧 RS，超出数量的旧 RS 被删除。

### 追问 3：StatefulSet 的 Pod 名字如果是 0, 1, 2，那它用什么容器名？

Pod 名字如 `mysql-0`，这是 Pod 的 metadata.name。容器名是用户在 spec.template.containers 中定义的 name 字段，和 Pod 名字无关。一个 StatefulSet 的每个 Pod 里的容器名都一样——比如都是 `mysql`。DNS 解析时用的是 Pod 名（`mysql-0`），容器名只在 `kubectl logs mysql-0 -c mysql` 时用。

## 易错点

- 以为 RS 已经过时不需要学——Deployment 底层就是 RS，排查时要看 RS 的状态和 Events。
- 在 Deployment 的 YAML 中手写 `kind: ReplicaSet`——应该写 `kind: Deployment`，RS 由 Deployment 自动创建。
- 把 StatefulSet 当成"有状态的 Deployment"——两者从创建顺序、更新策略到删除行为完全不同。

## 相关命令 / 配置 / 示例

```bash
# 看 Deployment → RS → Pod 层级
kubectl get deploy,rs,pod -n <ns> -l app=web

# 看 Deployment 的 revision 历史（每个 revision 对应一个旧 RS）
kubectl rollout history deploy/<name> -n <ns>

# 对比 RS 和 RC 的选择器能力
kubectl get rs <name> -o jsonpath='{.spec.selector}'
kubectl get rc <name> -o jsonpath='{.spec.selector}'  # 只有等式选择器
```

```yaml
# RS 的集合选择器（RC 不支持）
apiVersion: apps/v1
kind: ReplicaSet
metadata:
  name: demo-rs
spec:
  replicas: 3
  selector:
    matchLabels:
      app: demo
    matchExpressions:                    # RC 不支持 matchExpressions
      - {key: tier, operator: In, values: [frontend, backend]}
      - {key: version, operator: NotIn, values: [canary]}
```
