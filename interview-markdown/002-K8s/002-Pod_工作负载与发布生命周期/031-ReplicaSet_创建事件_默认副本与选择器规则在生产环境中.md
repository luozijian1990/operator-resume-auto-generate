# ReplicaSet 创建事件、默认副本与选择器规则在生产环境中如何落地和排查？

# 题目：ReplicaSet 创建事件、默认副本与选择器规则在生产环境中如何落地和排查？

## 面试官考察点

- 能否按顺序说出 ReplicaSet 从创建到 Pod 就绪的完整事件链，而不是把调度、创建、就绪混在一起。
- 是否知道 ReplicaSet 默认副本数是 1，以及不写 selector 会直接报错拒绝入库。
- 能否在排障时把 `kubectl get rs`、`kubectl describe rs` 和 `kubectl get events` 三件套配合使用。

## 回答思路

1. 按时间线讲清事件链：API Server 接受对象 → RS Controller 侦测到事件 → 创建 Pod → scheduler 绑定节点 → kubelet 起容器。
2. 补充默认副本数（1）和 selector 必填的约束，说明它们在 API 校验阶段就会被拦截。
3. 落到排查：用 events 看"控制器到底干了什么"，用 describe 看 spec 是否正确被写入。

## 标准答案

ReplicaSet 创建后的事件链是典型的 K8s 控制循环流程。第一步，`kubectl create` 或 `apply` 提交 RS 对象到 API Server，经过认证、鉴权、准入控制、schema 校验后写入 etcd。如果 spec.replicas 没写，API Server 会自动补为 1；如果 spec.selector 没写或为空，API Server 直接拒绝——selector 是必填字段，没有它 RS controller 无法判断哪些 Pod 属于自己。第二步，RS Controller（作为 kube-controller-manager 的一部分）通过 list-watch 侦测到新的 RS 对象，比对当前匹配 selector 的 Pod 数量与期望副本数，发现差 1（或更多），于是根据 spec.template 创建对应数量的 Pod 对象并写回 API Server。此时 Pod 处于 Pending、nodeName 为空。第三步，scheduler watch 到未绑定的 Pod，执行调度策略选出节点，写回绑定结果。第四步，目标节点 kubelet watch 到自己名下的新 Pod，调用 CRI 拉镜像起容器，CNI 分配 IP，探针通过后 Pod 变为 Running/Ready。

排查时有三条命令是关键组合。`kubectl get rs <name>` 看 DESIRED / CURRENT / READY 三列的收敛情况——三列一致说明状态对齐，DESIRED=3 但 READY=0 说明 Pod 没起来。`kubectl describe rs <name>` 底部 Events 能看到控制器做了什么动作：`Created pod: xxx` 表示它已下发创建指令，`(combined from similar events): Scaled up replica set xxx to 3` 是扩缩记录。如果没有创建事件，可能是 selector 没匹配到任何已有 Pod，且 template 有问题导致 Pod 创建失败——此时 `kubectl get events --field-selector involvedObject.name=<rs-name>` 能从集群事件流里看出问题。如果 selector 和已有 Pod 的标签恰好匹配，RS 会把它们计入当前副本数，可能不会创建新 Pod——这也是排查时常见的"为什么我写了 replicas=3 但没新建 Pod"的根因。

## 简短回答

ReplicaSet 创建事件链：API Server 接受对象（自动补 replicas=1，selector 必填否则拒绝）→ RS Controller 侦测事件，对比期望与实际，按需调用 template 创建 Pod → scheduler 调度 Pod 到节点 → kubelet 起容器。排查用三件套：`kubectl get rs` 看 DESIRED/CURRENT/READY，`kubectl describe rs` 看 Events 有没 Created pod，`kubectl get events` 找失败原因。

## 实战场景

线上一个 RS YAML 忘了写 replicas，apply 后发现只有一个 Pod 在跑。排查第一步 `kubectl get rs <name> -o yaml | grep replicas` 发现值是 1——正是 API Server 自动补的默认值。改 YAML 加上 `replicas: 5` 重新 apply，RS Controller 立即创建了 4 个新 Pod。另一个场景：RS 定义 replicas=3，但 `kubectl get rs` 显示 DESIRED=3、CURRENT=3、READY=3，然而 Pod 列表却有 5 个——说明有 2 个 Pod 的标签恰好和 RS 的 selector 重合，被 RS "认领"了却没被计入 template 管理。排查时 `kubectl describe rs` 的 Events 没有对应创建记录，`kubectl get pods --show-labels` 看到了那 2 个额外 Pod 带着同样的标签，是之前手动创建的。

## 常见追问

### 追问 1：为什么 RS 的 replicas 字段可以不写，selector 却必须写？

replicas 有合理的默认值（1），且 RS Controller 可以按这个默认值工作——一份副本。selector 没有合理的默认值，因为 RS 不知道你想管理哪些 Pod。API Server 在 schema 校验阶段就会拒绝没有 selector 的 RS 对象，不给它进 etcd 的机会。

### 追问 2：`kubectl get rs` 的 DESIRED 和 CURRENT 不一致说明什么？

DESIRED 是 spec.replicas 的值，CURRENT 是 controller 已经创建但未必 Ready 的 Pod 数。两者不一致说明 controller 正处在缩放过程中——比如刚改了 replicas 值、Pod 正在创建或删除，controller 还没调谐到位。如果长时间不一致，通常是创建 Pod 失败（镜像拉不下来、资源不足、准入拦截），要去看 Events。

### 追问 3：RS Controller 怎么判断一个 Pod 是否属于自己？

它用 spec.selector 的标签去匹配集群中所有 Pod。匹配上的就纳入管理，计入当前副本数；不匹配的完全无视。这里的要点是 RS 不关心 Pod 是谁创建的——裸 Pod、另一个 RS 创建的 Pod、甚至手工写的 Pod，只要标签对上就算数。

## 易错点

- 忘记 replicas 默认值是 1，YAML 里没写导致单副本跑生产。
- 把 `CURRENT` 当成 `READY`，以为 CURRENT=3 就表示 3 个 Pod 都在服务——实际上 Pod 可能在 ContainerCreating 或 CrashLoopBackOff 状态。
- 排查时孤立地看 `kubectl get rs`，不看 describe 的 Events 和 Pod 的实际状态。

## 相关命令 / 配置 / 示例

```bash
# RS 三件套排查
kubectl get rs -o wide                        # DESIRED/CURRENT/READY，-o wide 看镜像和 selector
kubectl describe rs <name>                    # 底部 Events 是控制器的操作记录
kubectl get events --sort-by='.lastTimestamp' | grep <rs-name>  # 集群事件流里的相关条目

# 查看 RS 的完整 spec，确认 replicas 和 selector
kubectl get rs <name> -o jsonpath='{.spec.replicas}{"\n"}{.spec.selector}{"\n"}'

# 匹配 RS selector 的所有 Pod（无论谁创建的）
kubectl get pods -l "$(kubectl get rs <name> -o jsonpath='{.spec.selector.matchLabels}' | jq -r 'to_entries|map("\(.key)=\(.value)")|join(",")')"

# 验证 RS 的 Pod 模板（镜像、端口等）
kubectl get rs <name> -o jsonpath='{.spec.template.spec.containers[*].image}'
```
