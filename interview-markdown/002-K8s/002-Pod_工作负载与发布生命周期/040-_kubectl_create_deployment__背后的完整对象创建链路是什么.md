# `kubectl create deployment` 背后的完整对象创建链路是什么？为什么有 RS 还需要 Deployment？

# 题目：`kubectl create deployment` 背后的完整对象创建链路是什么？为什么有 RS 还需要 Deployment？

## 面试官考察点

- 能否完整说出 `kubectl create deployment` 从命令行到 Pod Running 的每个步骤。
- 是否理解 Deployment 在 RS 之上提供的核心能力：版本管理、滚动更新、回滚。
- 能否解释"RS 可以独立工作但我为什么还要用 Deployment"——这背后的架构演进逻辑。

## 回答思路

1. `kubectl create deployment` 的全链路：客户端 → ApiServer → Deployment Controller → RS Controller → Scheduler → Kubelet。
2. Deployment vs 裸 RS 的四个关键能力差异。
3. 架构演进：从 RC 到 RS 到 Deployment 的设计动机。

## 标准答案

`kubectl create deployment nginx --image=nginx:1.25` 执行后的完整链路如下。第一步，kubectl 客户端根据命令行参数生成一个 Deployment 对象——自动填充字段包括 `replicas: 1`、`selector: matchLabels: app: nginx`、`template.metadata.labels: app: nginx`、`strategy.type: RollingUpdate`（maxSurge=25%, maxUnavailable=25%）。`--dry-run=client -o yaml` 可以查看生成的完整 YAML。第二步，客户端将对象 POST 到 ApiServer，ApiServer 经过认证、鉴权、Mutating Admission（如注入 sidecar）、Validating Admission（如安全策略）、Schema 校验通过后写入 etcd。第三步，Deployment Controller 检测到新 Deployment，计算期望的 RS 状态——当前没有任何 RS 匹配，于是创建一个新的 RS 对象。第四步，RS Controller 检测到新 RS，发现匹配 Pod 数为 0 < replicas=1，按 RS template 创建一个 Pod 对象。第五步，Scheduler 检测到未绑定 Pod，经过预选加优选选出节点，将 nodeName 写回 Pod。第六步，kubelet 检测到分配给自己节点的 Pod，创建 sandbox、拉镜像、创建容器、启动。第七步，探针通过后 Pod Ready，RS 更新 readyReplicas，Deployment 更新 availableReplicas。

为什么有了 RS 还需要 Deployment？RS 只提供了副本计数功能——"维护 N 个 Pod 在运行"。它没有版本管理、没有滚动更新策略、没有回滚机制。如果只用裸 RS 做发布：你需要手动创建新 RS（带新镜像），然后通过调整两个 RS 的 replicas 手动实现"滚动"——这容易出错且不可重复。Deployment 把这些操作自动化了：改 Deployment template → 自动创建新 RS → 按策略自动调副本 → 自动清理旧 RS（根据 revisionHistoryLimit）→ 一键回滚。此外 Deployment 还支持 `rollout pause/resume`、`rollout status`、`minReadySeconds`、`progressDeadlineSeconds` 等高级控制。

架构演进路径：RC (v1) → RS (apps/v1beta1) → Deployment (apps/v1beta2 → apps/v1)。每一步解决的问题：RC 的 selector 太简单（只等式）→ RS 加了集合选择器；RS 缺乏版本管理 → Deployment 在 RS 上加了版本和发布策略。所以 Deployment 不是"替代"RS——它包含了 RS 的能力并增加了发布管理。今天裸 RS 的使用场景仅限于"自己写控制器时用 RS 作为 Pod 管理单元"或"极简单的固定副本场景，不需要版本更新"。

## 简短回答

创建链路：kubectl → ApiServer（默认 replicas=1、RollingUpdate）→ Deployment Controller（创建 RS）→ RS Controller（创建 Pod）→ Scheduler（选节点）→ Kubelet（起容器）→ 探针通过 → Ready。RS 只做副本计数，无法版本管理和滚动更新。Deployment 在 RS 上加了三层能力：版本历史（旧 RS 保留）、滚动策略（maxSurge/maxUnavailable）、回滚（rollout undo）。演进路径：RC → RS（集合选择器）→ Deployment（版本管理）。

## 实战场景

一个团队一直用裸 RS 部署服务，每次发布需要登录到集群上手动 `kubectl edit rs` 改镜像，然后再创建新 RS 手动调副本——整个流程 20 分钟且容易出错。切换到 Deployment 后，改镜像 commit YAML 到 Git → CI 执行 `kubectl apply -f deploy.yaml` → Deployment 自动滚动更新 → 1 分钟内完成，且出问题 `kubectl rollout undo` 秒回滚。

## 常见追问

### 追问 1：`kubectl create deployment` 生成的 selector 是什么格式？

默认生成集合选择器：`matchLabels: app: <name>`。从 1.16 开始 Deployment 默认使用 apps/v1，selector 是 `matchLabels` 而非旧的等式 selector。这个 selector 在 Deployment 创建后不可修改。

### 追问 2：Deployment 每次滚动更新都创建新 RS，会不会 RS 越来越多？

会。但 Deployment 的 `spec.revisionHistoryLimit`（默认 10）限制保留的旧 RS 数量。当旧 RS 超过这个限制时，最老的 RS 被删除（即使它的 replicas 已经是 0）。这个清理由 Deployment Controller 自动执行，不需要手动干预。

### 追问 3：如果不配 `strategy.rollingUpdate.maxSurge` 和 `maxUnavailable`，默认值是什么？

两个默认都是 25%。即 replicas 为 4 时，maxSurge=1（最多多创建 1 个 Pod 超副本数），maxUnavailable=1（最多允许 1 个 Pod 不可用）。这两个值可以设为绝对数字或百分比。`maxSurge=0` 和 `maxUnavailable=0` 不能同时为 0。

## 易错点

- 以为 `kubectl run` 也能创建 Deployment——行为取决于 kubectl 版本：1.18+ `kubectl run` 默认创建 Pod，老版本创建 Deployment。生产明确用 `kubectl create deployment`。
- 在纯 RS 环境中做了次版本发布尝试手动调副本数——新老 RS 的 Pod 通过 Service selector 都收了流量，导致客户端请求在两个版本间跳转。
- Deployment 的 revisionHistoryLimit 设太小——0 或 1，出问题无法回滚。

## 相关命令 / 配置 / 示例

```bash
# 查看创建链路的每一步产物
kubectl create deployment web --image=nginx:1.25 --dry-run=client -o yaml  # 看生成的 YAML
kubectl create deployment web --image=nginx:1.25
kubectl get deploy,rs,pod -l app=web -o wide
kubectl describe deploy web | grep -A5 "Conditions"

# 对比 RS 独立管理和 Deployment 管理
kubectl create deployment test --image=nginx --dry-run=client -o yaml | grep -A20 "spec:"
# 注意 selector、strategy 等字段是 Deployment 自动填充的
```
