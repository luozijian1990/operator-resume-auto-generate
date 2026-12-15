# 生产环境里如何验证控制器关系——Deployment 与 RS 的调谐机制及 RS 与 DaemonSet 的对比？

# 题目：生产环境里如何验证控制器关系——Deployment 与 RS 的调谐机制及 RS 与 DaemonSet 的对比？

## 面试官考察点

- 能否用 kubectl 命令展示 Deployment 调谐 RS 的因果关系——比如改 Deployment replicas 后 RS 的 replicas 如何变化。
- 是否理解 RS 与 DaemonSet 的核心差异：一个按计数驱动、一个按节点集合驱动。
- 能否解释为什么 DaemonSet 用 NodeName 绑定曾经算是一个"特例"而从 1.12 开始回归了调度器。

## 回答思路

1. 调谐验证：用 `kubectl get deploy,rs,pod -w` 观察改动后的级联效应。
2. RS vs DaemonSet 对比：驱动模式、Pod 命名、扩容逻辑、资源声明。
3. DaemonSet 调度演进的历史背景。

## 标准答案

验证 Deployment → RS 调谐关系的最直观方法是 watch 连带观察。在终端 A 执行 `kubectl get deploy,rs,pod -l app=web -n <ns> -w`；在终端 B 执行 `kubectl scale deploy web --replicas=5`。你会看到：Deployment 的 DESIRED 先变 5 → RS 的 DESIRED 随之为 5 → 新 Pod 逐个出现。如果改的是 Deployment 的 image，会看到：出现新 RS（DESIRED 从 0 逐渐增加）+ 旧 RS DESIRED 逐渐减少 → 新 Pod 随新 RS 增加 → 旧 Pod 随旧 RS 减少。这个 watch 过程是理解调谐机制的最好方式。

RS 与 DaemonSet 的根本区别在"驱动模式"。RS 的驱动模式是"数量驱动"——spec.replicas 决定要多少个 Pod，Controller 持续确保匹配 Pod 数等于这个数字。DaemonSet 的驱动模式是"节点集合驱动"——不是"我要 N 个 Pod"，而是"每个符合条件的节点上都要有一个 Pod"。新节点加入集群 → DaemonSet Controller 自动在该节点上创建一个 Pod。节点下线 → 该节点上的 DaemonSet Pod 被清理（但不是立刻删除——如果节点只是暂时 NotReady，Pod 保留）。

从技术演进看，DaemonSet 的 Pod 曾经绕过调度器，直接设置 nodeName 硬绑到节点——这相当于"不调度"。从 1.12 开始（GA 1.17），DaemonSet 改为使用调度器加节点亲和性（nodeAffinity）来实现"每节点一个"的要求。每个 DaemonSet Pod 被正常的调度器调度，只是 DaemonSet Controller 自动添加了强制 nodeAffinity 规则。这样做的好处是统一了 Pod 的生命周期管理——调度失败事件、资源不足错误等都和其他 Pod 一样走标准流程。

在副本行为上两者也不同：RS 的 Pod 可以任意在节点间移动（当节点宕机时被调度到其他节点）；DaemonSet 的 Pod 绑定到特定节点——节点挂了 Pod 不会被调度到其他节点，等节点恢复后 Pod 被重建在原节点。RS 的滚动更新是按 maxSurge/maxUnavailable 的百分比控制；DaemonSet 默认是逐个节点的滚动更新（`updateStrategy.type: RollingUpdate` 配合 `maxUnavailable`）。

## 简短回答

验证调谐：`kubectl get deploy,rs,pod -w` 观察级联。RS vs DaemonSet：RS 数量驱动（replicas），DaemonSet 节点集合驱动（每节点一个）。DaemonSet 1.12+ 回归调度器（用 nodeAffinity 代替硬绑 nodeName）。Pod 移动：RS Pod 节点宕机后调度到新节点，DaemonSet Pod 绑定原节点。

## 实战场景

运维在 3 节点集群上用 DaemonSet 部署 Fluent Bit 做日志采集。后发现集群扩到 10 个节点，DaemonSet Controller 自动在新节点上创建了 Fluent Bit Pod——没有任何人工干预。对比之前手动在每个节点上装 Agent 的时代，这是日常运维的巨大提升。同时用 RS 部署的无状态 API 通过 Deployment 扩容时，新 Pod 可以落在任何节点上——它们不绑定节点。

## 常见追问

### 追问 1：DaemonSet 怎么保证关键系统 Pod（如 CNI 插件）在 Node 还没 Ready 时就启动？

DaemonSet 的 Pod 使用 `tolerations` 容忍 Node 的 `NotReady` 和 `Unreachable` 污点。CNI 插件 DaemonSet 通常配置容忍所有污点，确保即使节点还没加入集群（NotReady）也已经运行 CNI 组件。这是 DaemonSet 独有的能力——RS 的 Pod 不会容忍 NotReady 节点。

### 追问 2：DaemonSet 会影响调度器性能吗？

在大规模集群中（数千节点），如果所有 DaemonSet Pod 都走调度器，确实会增加调度队列长度。DaemonSet 的调度通过优先级机制优化——DaemonSet Controller 设置 Pod 的 `schedulerName` 为 `default-scheduler` 并使用默认优先级，调度器在绑定阶段通过调度框架（Scheduling Framework）的插件处理 DaemonSet Pod 的特殊逻辑，减少了不必要的筛选计算。

### 追问 3：能不能用 RS 模拟 DaemonSet 的行为？

理论上可以用 `replicas: N`（N=节点数）+ `podAntiAffinity` 要求每节点最多一个 Pod 来模拟。但问题在于：RS 不能自动感知节点变化增减 replicas，也不能容忍节点污点。新节点加入时需手动 scale。所以"模拟"非常不可靠——真正需要每节点一个的场景必须用 DaemonSet。

## 易错点

- 看到 DaemonSet 的 DESIRED/CURRENT/READY 数字和节点数不一样时以为有错——可能有节点被 taint 排除了，或 NodeSelector 限制了范围。
- 以为 DaemonSet 删了节点上的 Pod 就不会再出现——Controller 会立即重建（和 RS 一样的行为）。
- 忽略 DaemonSet 的 `updateStrategy` 默认为 RollingUpdate——可能导致部分节点先更新部分节点后更新。

## 相关命令 / 配置 / 示例

```bash
# 观察调谐关系
kubectl get deploy,rs,pod -l app=web -w &        # 终端 A
kubectl scale deploy web --replicas=5             # 终端 B：观察级联变化

# RS vs DaemonSet 对比
kubectl get rs <name> -o jsonpath='Replicas: {.spec.replicas}, Selector: {.spec.selector}{"\n"}'
kubectl get ds <name> -o jsonpath='NodeSelector: {.spec.template.spec.nodeSelector}, Desired: {.status.desiredNumberScheduled}{"\n"}'

# DaemonSet 节点覆盖检查
kubectl get ds fluentd -n kube-system -o jsonpath='{range .status}{.currentNumberScheduled}/{.desiredNumberScheduled}{"\n"}{end}'
kubectl get pods -l app=fluentd -o wide | sort -k7  # 按 NODE 列出，看每节点分布
```

```yaml
# DaemonSet 基础 YAML
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-exporter
spec:
  updateStrategy:
    type: RollingUpdate        # 默认
    rollingUpdate:
      maxUnavailable: 1        # 一次只更新一个节点上的 Pod
  selector:
    matchLabels:
      app: node-exporter
  template:
    metadata:
      labels:
        app: node-exporter
    spec:
      hostNetwork: true         # DaemonSet 常用 hostNetwork
      containers:
        - name: exporter
          image: prom/node-exporter:latest
```
