# 节点亲和性 required/preferred 规则实践的核心机制和生产边界是什么？

# 题目：节点亲和性 required/preferred 规则实践的核心机制和生产边界是什么？

## 面试官考察点

- 能否写出正确的 matchExpressions 语法，区分 In/NotIn/Exists/DoesNotExist/Gt/Lt 的使用场景。
- 是否理解 required 规则导致 0-fit 时的故障模式，以及 preferred 的 weight 如何影响多候选节点平局时的 tie-breaking。
- 能否区分 nodeAffinity 和 podAffinity/podAntiAffinity 的评估范围——前者只看节点标签，后者看已调度 Pod 的分布。

## 回答思路

1. 先讲 matchExpressions 的语法和操作符——这是写对亲和性规则的基础。
2. 再通过一个"多 Zone 多机型"的真实拓扑示例，演示 required + preferred 组合策略怎么设计。
3. 最后对比 nodeAffinity 和 podAffinity，说明各自的性能开销。

## 标准答案

nodeAffinity 的 matchExpressions 支持 6 种操作符。In——标签值在给定列表中即匹配（最常用）；NotIn——标签值不在列表中；Exists——存在该标签即可（不关心值）；DoesNotExist——不存在该标签；Gt/Lt——标签值大于/小于给定值（要求标签值是数字字符串，如 `kubernetes.io/hostname`）。多个 matchExpressions 之间是 AND 关系，同一个 expression 的 values 之间是 OR 关系。

requiredDuringSchedulingIgnoredDuringExecution 是硬约束。调度时节点必须满足所有 required 规则，任何一条不满足节点就被 Filter 淘汰。如果一条 required 也没写，等于没有硬约束。典型用法：`required: nodeSelectorTerms: matchExpressions: {key: topology.kubernetes.io/zone, operator: In, values: [us-east-1a, us-east-1b]}`——Pod 只跑在这两个 Zone。如果两个 Zone 都没资源，Pod 就 Pending。

preferredDuringSchedulingIgnoredDuringExecution 是软偏好。每个 preferred 规则带一个 weight（1-100），满足规则的节点在 Score 阶段获得 `weight * 插件分数` 的加分。典型用法：`preferred: {weight: 80, preference: matchExpressions: {key: node-type, operator: In, values: [compute-optimized]}}`——优先选计算优化型节点，没这类节点也行。weight 越高，这个偏好在决策中的影响越大。

nodeAffinity vs podAffinity 的区别常被混淆。nodeAffinity 只评估节点自身的标签；podAffinity 评估"目标节点上是否已经有匹配标签的 Pod 在跑"，依赖 `topologyKey` 定义作用域（如 hostname 表示只看本节点、zone 表示看同 Zone）。podAffinity 的计算开销远大于 nodeAffinity——调度器需要查所有候选节点上已有 Pod 的分布，大规模集群里可能成为性能瓶颈。K8s 对此有保护：podAffinity 的计算限制了最大评估节点数。

## 简短回答

nodeAffinity 通过 matchExpressions（In/NotIn/Exists/DoesNotExist/Gt/Lt）选择节点。required 是硬约束——不满足就 Pending；preferred 是软偏好——带 weight（1-100），满足的节点加分。nodeAffinity 看节点标签，podAffinity 看已调度 Pod 的分布，后者计算开销更大。多个 matchExpressions 是 AND，同 expression 的 values 是 OR。

## 实战场景

一个微服务需要跑在 3 个 Zone（us-east-1a/1b/1c），但其中 1c 是灾备 Zone 资源少，不希望默认调度过去。策略：required 限定 topology.kubernetes.io/zone In [1a,1b,1c]（允许但不强迫 1c），preferred 给 1a 和 1b 各 weight 100（优先），给 1c weight 10（备选）。这样正常时 Pod 都在 1a/1b，1a 和 1b 都满了才落到 1c，而不是随机分布。用 `kubectl describe node` 查看 topology.kubernetes.io/zone 标签确认各节点归属。

## 常见追问

### 追问 1：matchExpressions 的 Gt/Lt 操作符生产里实际怎么用？

不太常用但特定场景有价值。比如自建的节点标记了一个 `node-restarts` 标签记录重启次数，可以用 `Gt 5` 过滤掉近期频繁重启的不稳定节点。或者标记了 `cpu-cores` 用 Gt 选核心数多的节点。注意标签值是字符串比较——"9" < "10" 在字符串比较里是 false（"9" > "10"），所以不适合做数值排序，应避免依赖字符串的数字比较。

### 追问 2：required 写了多个 nodeSelectorTerms 是什么意思？

nodeSelectorTerms 之间是 OR 关系。如果写两个 term，只要满足任一即可。这个设计主要是为了兼容性——实际生产里很少需要 OR 逻辑，通常一个 term 里多个 matchExpressions 的 AND 就够用了。

### 追问 3：nodeAffinity 和 nodeSelector 能同时用吗？

能，但 nodeSelector 最终会被转换为 required nodeAffinity 的一个 nodeSelectorTerm。如果两者矛盾（nodeSelector 要求 node-type=web，nodeAffinity 的 required 要求 node-type=db），几乎没有节点能同时满足，结果就是 Pod 永远 Pending。

## 易错点

- preferred weight 设置不合理——所有 preferred 都给 weight 100 等于没给权重的区别，应该按重要程度拉开 weight（如 100/50/10）。
- 用 DoesNotExist 操作符但不指定 values——DoesNotExist 不需要也不能指定 values，否则校验报错。
- nodeAffinity 的 matchExpressions 和 podAffinity 的 labelSelector 语法不同——前者用 matchExpressions，后者用 matchLabels/matchExpressions，容易写混。

## 相关命令 / 配置 / 示例

```yaml
# nodeAffinity required + preferred 组合示例
apiVersion: v1
kind: Pod
metadata:
  name: web-server
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: topology.kubernetes.io/zone
            operator: In
            values: [us-east-1a, us-east-1b]
      preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 100
        preference:
          matchExpressions:
          - key: instance-type
            operator: In
            values: [c6i.xlarge]
  containers:
  - name: web
    image: nginx:1.25
```

```bash
# 验证节点上存在你依赖的标签
kubectl get nodes -L topology.kubernetes.io/zone,instance-type

# 模拟：检查某个 Pod 的 nodeAffinity 是否有任何节点能满足
kubectl describe pod <pod> | grep -A 5 "nodeAffinity"
```
