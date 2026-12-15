# Controller 的控制循环和期望状态机制是什么？

# 题目：Controller 的控制循环和期望状态机制是什么？

## 面试官考察点

- 能否定义控制器并说出几个常见控制器及其职责。
- 是否理解控制循环（observe-diff-act）是 K8s 自愈的核心机制。
- 是否知道是哪个进程承载并运行这些控制器。

## 回答思路

1. 定义控制器和它在期望状态模型里的角色。
2. 列举常见控制器及负责的资源。
3. 讲控制循环三步，并说明谁运行控制器。

## 标准答案

Controller（控制器）是 Kubernetes 期望状态模型的执行者。API Server 只负责接收和保存对象，本身不让世界发生变化；真正驱动变化的是控制器。每个控制器盯着一类对象，持续比对"用户声明的期望状态"和"系统当前的实际状态"，有差就采取行动去补平。这就是 K8s "声明式 + 自愈"的根基。

常见控制器各管一摊：Deployment 控制器管理 ReplicaSet，ReplicaSet 控制器维持 Pod 副本数，Node 控制器处理节点上下线和不可达，Job 控制器跟踪任务完成，CronJob 控制器按时间触发 Job，EndpointSlice 控制器根据 Service selector 和就绪 Pod 维护服务后端，命名空间控制器处理命名空间删除时的级联清理，等等。这些内置控制器绝大多数被打包进一个进程统一运行——kube-controller-manager，它是控制面组件，里面跑着这一大批控制器的循环（多副本时通过 leader election 选主，只有 leader 实际工作）。涉及云的控制器（节点、路由、负载均衡）则在 cloud-controller-manager 里。

控制循环（reconcile loop）的步骤是：observe（观察当前实际状态，通过 list-watch 拿对象）→ diff（和期望状态比对，算出差异）→ act（执行动作消除差异，如创建/删除/更新资源）→ 然后继续 watch、循环往复。它不是一次性脚本，而是永不停歇的调谐：只要对象还在、期望还在，控制器就会持续把实际拉向期望。正因如此，你手删一个被 Deployment 管的 Pod，控制器发现副本少了立刻重建——这正是控制循环在工作。

## 简短回答

控制器是期望状态模型的执行者：API Server 只存对象，控制器持续比对期望和实际、有差就补平，是 K8s 声明式自愈的核心。常见控制器有 Deployment/ReplicaSet/Node/Job/CronJob/EndpointSlice 等，绝大多数内置控制器由 kube-controller-manager 这一个进程统一运行（多副本时 leader 选主），涉云的在 cloud-controller-manager。控制循环三步：observe（观察）→ diff（比对）→ act（执行），不停循环。手删被管的 Pod 会被重建，就是它在工作。

## 实战场景

新人疑惑"我明明 `kubectl delete pod` 删了，怎么过一会儿又有个一模一样的 Pod"。用控制循环解释：这个 Pod 由 Deployment→ReplicaSet 管理，期望副本数没变，ReplicaSet 控制器 observe 到实际副本少了一个、diff 出缺口、act 重建一个。要真正"删掉"得改上层 Deployment 的期望（缩容或删 Deployment），而不是删 Pod。

## 常见追问

### 追问 1：哪个进程负责运行这些控制器？

绝大多数内置控制器跑在 kube-controller-manager 这一个控制面进程里（它内部启动几十个控制器的循环）。和云厂商相关的节点/路由/负载均衡控制器在 cloud-controller-manager 里。多副本部署时它们用 leader election，同一时刻只有 leader 真正执行循环。

### 追问 2：举两个你熟悉的控制器并说职责。

比如 Deployment 控制器：根据 Deployment 期望管理 ReplicaSet、驱动滚动更新和回滚。Node 控制器：监控节点心跳，节点失联超时就标记 NotReady、触发 Pod 驱逐和重建。两者都体现"持续比对期望与实际并行动"。

### 追问 3：控制循环和触发式回调有什么不同？

控制循环是声明式、幂等的：它不依赖"收到某个事件才做某件事"，而是每次都重新观察当前实际、和期望对齐，哪怕漏了事件、重复执行也能收敛到正确状态。这比"事件触发→执行动作"的命令式回调更健壮，是 K8s 选 reconcile 模型的原因。

## 易错点

- 以为 API Server 自己会让对象"运行起来"，忽略控制器才是执行者。
- 不知道控制器集中在 kube-controller-manager 里运行。
- 把控制循环理解成一次性脚本，而非持续调谐。

## 相关命令 / 配置 / 示例

```bash
kubectl get deploy,rs,pod -l app=web              # 看控制器层级
kubectl get lease -n kube-system kube-controller-manager   # 当前 leader
# 验证控制循环：删一个被管 Pod，立刻被重建
kubectl delete pod <pod> && kubectl get pods -w
kubectl -n kube-system logs <kube-controller-manager-pod> | tail
```
