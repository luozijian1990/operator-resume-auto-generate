# DaemonSet 解决了什么问题？它的工作方式和典型运维场景是什么？

# 题目：DaemonSet 解决了什么问题？它的工作方式和典型运维场景是什么？

## 面试官考察点

- 能否说清 DaemonSet 的"每节点一个 Pod"是"逻辑保证"而非"物理强制"——scheduler + affinity 实现。
- 是否理解 DaemonSet 的调度方式演进：从绕过调度器硬绑 nodeName 到 1.12 起回归调度全流程。
- 能否列举三种以上典型场景（日志采集、监控、存储插件、网络 CNI）及其配置关键点。

## 回答思路

1. 先定义 DaemonSet 解决的问题：确保每个符合条件的节点运行一份 Pod，由节点变化驱动而非副本数驱动。
2. 讲实现机制：nodeAffinity + tolerations + scheduler。
3. 展开四个典型场景及其 YAML 配置要点。

## 标准答案

DaemonSet 解决的核心问题是"每节点部署"，即确保指定的每个（或满足条件的）节点上都恰好运行一份 Pod。它的驱动源不是"我要 N 个副本"而是"集群有多少符合条件的节点"。当节点加入集群，DaemonSet Controller 自动为新节点创建 Pod；当节点被移除，对应的 Pod 被自动回收。这使它天然适合需要在"每个节点"上运行的基础设施组件。

实现机制在 1.12 前后有根本变化。早期 DaemonSet 让 kubelet 直接在 Pod 上设 nodeName 绕过了 scheduler——这意味着调度器完全不参与，DaemonSet Pod 不算在调度统计中，也不能利用调度器的预选优选逻辑。从 1.12 起（GA 1.17），DaemonSet Controller 改为给 Pod 自动添加 `nodeAffinity` 规则（`requiredDuringSchedulingIgnoredDuringExecution`，限定到特定节点），然后 Pod 走标准调度流程——scheduler 的 DaemonSet 调度插件负责处理"每节点一个"的约束。这样做的好处：DaemonSet Pod 的调度失败能被标准 Events 追踪，节点资源不足时会触发正常的 FailedScheduling 事件。

DaemonSet 不像 Deployment 用 replicas 数字——它的状态字段是 `desiredNumberScheduled`（应部署节点数）、`currentNumberScheduled`（已部署节点数）、`numberReady`（就绪数）。`kubectl get ds <name>` 会显示这些数字而非 DESIRED/CURRENT/READY。

典型运维场景有四类。第一类：日志采集 Agent（如 Fluent Bit / Filebeat），用 hostPath 挂载 `/var/log` 读取宿主机日志，通常配置 `hostNetwork: true` 以便上报日志不走 CNI 代理。第二类：节点监控（如 Node Exporter / Datadog Agent），采集节点 CPU、内存、磁盘等指标，需要 hostPID/hostNetwork 等特权访问。第三类：网络插件（CNI 如 Calico、Cilium），在节点上运行网络代理，需要容忍所有污点（以免 Node NotReady 时网络组件先被驱逐）。第四类：存储插件（CSI 如 EBS、Ceph），运行在每个节点上的卷插件 daemon，负责挂载/卸载操作。

配置关键点：`hostNetwork: true`（绕过 CNI 直接共享宿主机网络栈，常用在日志和监控场景）、`hostPID: true`（访问宿主机进程）、`tolerations`（容忍节点污点，如 `node.kubernetes.io/not-ready`、`node.kubernetes.io/unschedulable`）、`updateStrategy.type: RollingUpdate`（逐个节点更新，配合 `maxUnavailable` 控制并发度）。

## 简短回答

DaemonSet 保证每个符合条件的节点运行一个 Pod，由节点集合驱动而非副本数。1.12+ 改由 nodeAffinity + scheduler 实现（不再硬绑 nodeName）。四大场景：日志采集（Fluent Bit + hostPath）、节点监控（Node Exporter + hostNetwork）、CNI 网络插件（Calico + 全污点容忍）、CSI 存储插件（卷挂载 daemon）。配置关键：hostNetwork、tolerations、updateStrategy。

## 实战场景

生产 ES 集群的 Filebeat 日志采集通过手动在每个节点上部署 systemd 服务实现。节点频繁扩缩容（Auto Scaling Group 自动加减节点），每次加节点需要人工登录部署 Filebeat——漏一个节点那个节点的日志就不采集，排查时发现"日志丢失"频频发生。切换到 DaemonSet 部署 Filebeat——新节点加入后 30 秒内 Filebeat Pod 自动创建并开始采集，"漏节点"问题消失。

## 常见追问

### 追问 1：DaemonSet 怎么保证关键基础组件（如网络 CNI）在节点还没 Ready 时就运行？

通过配置极强的 tolerations 容忍所有污点，包括 `node.kubernetes.io/not-ready:NoExecute`、`node.kubernetes.io/unreachable:NoExecute` 等。同时设置 `priorityClassName: system-node-critical` 确保不会被驱逐。网络组件 DaemonSet 通常容忍一切污点，这样即使在节点加入集群之前的初始化阶段，CNI Pod 也能被调度并运行。

### 追问 2：DaemonSet 的 Pod 如果被手动删除会怎样？

DaemonSet Controller 会在调谐中重建。和 RS 的行为一样——Controller 发现某个节点的"期望 Pod"不存在，立即按 template 创建新的。所以清理 DaemonSet Pod 的正确方法不是删 Pod，而是从节点上移除标签或给节点加污点使其不再符合 DaemonSet 的调度条件。

### 追问 3：同一个节点上能跑同一个 DaemonSet 的多个 Pod 吗？

不能。DaemonSet 的保证是"每个符合条件的节点最多一个 Pod"。如果手动创建了第二个同 DaemonSet 标签的 Pod，DaemonSet Controller 会在调谐时认为"这个节点已经有我的 Pod 了"而不会处理，但第二个 Pod 不会被自动删除——它是额外的手动 Pod。要避免标签冲突。

## 易错点

- 认为 DaemonSet 的 Pod 像 RS Pod 一样可以在节点间漂移——不能，DaemonSet Pod 通过 nodeAffinity 绑定到特定节点。
- 忘记给 DaemonSet 配置 tolerations，导致有污点的节点（如 master 节点）没有部署本该部署的组件。
- 修改了 DaemonSet 的 updateStrategy 但忘记 `maxUnavailable` 影响——设为 0 等于暂停滚动更新。

## 相关命令 / 配置 / 示例

```yaml
# DaemonSet 日志采集典型配置
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluent-bit
  namespace: logging
spec:
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 3              # 一次最多 3 节点同时更新
  selector:
    matchLabels:
      app: fluent-bit
  template:
    metadata:
      labels:
        app: fluent-bit
    spec:
      hostNetwork: true               # 日志上报直连后端
      tolerations:
        - operator: Exists            # 容忍所有污点
      containers:
        - name: fluent-bit
          image: fluent/fluent-bit:2.2
          volumeMounts:
            - name: varlog
              mountPath: /var/log
              readOnly: true
      volumes:
        - name: varlog
          hostPath:
            path: /var/log
```

```bash
# DaemonSet 状态检查
kubectl get ds -A
kubectl describe ds fluent-bit -n logging | grep -E "Desired|Current|Ready"
kubectl get pods -l app=fluent-bit -o wide | sort -k7  # 看节点分布
```
