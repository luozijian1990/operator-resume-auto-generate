# Evicted、大量驱逐与资源压力处理应该怎么向面试官讲清楚？

# 题目：Evicted、大量驱逐与资源压力处理应该怎么向面试官讲清楚？

## 面试官考察点

- 能否区分三种"Pod 被干掉"的场景：Eviction（kubelet 驱逐，节点资源压力）、Preemption（scheduler 抢占，优先级竞争）、OOMKill（cgroup OOM，容器内存超限）——各自的事件、退出码和后续行为都不同。
- 是否理解 kubelet eviction 的 hard threshold 和 soft threshold 的配置语义，特别是 `eviction-minimum-reclaim` 和 `eviction-pressure-transition-period` 的作用。
- 能否讲清大规模驱逐的连锁反应：驱逐→Pod 重调度→节点负载升高→更多驱逐 → 雪崩，以及如何用 PDB 和优先级打破这个链路。

## 回答思路

1. 先从区分 Eviction / Preemption / OOMKill 三者开始——概念清晰是面试基础。
2. 再深入 kubelet eviction 的配置细节和大规模驱逐的雪崩风险。
3. 最后给出防雪崩的三层防线：合理的 requests/limits + PDB + 优先级。

## 标准答案

Pod 被干掉有三种路径，区分清楚是理解驱逐的第一步。Eviction：kubelet 节点级，节点资源压力（memory/disk/inode/PID）达阈值→kubelet 按 QoS 优先级选 Pod 发出 eviction 信号→Pod 状态变为 Failed（Reason: Evicted）→被删除并重新调度。Preemption：scheduler 集群级，高 Priority Pod 找不到节点→scheduler 通过 PostFilter 驱逐低 Priority Pod 腾资源→Pod 状态变为 Failed（Reason: Preempted）。OOMKill：cgroup 级，容器内存超 memory limit→cgroup OOM killer 杀进程→Pod 退出码 137（OOMKilled）→根据 restartPolicy 重启。

kubelet eviction 配置是生产的关键调优点。hard threshold（如 `memory.available<1Gi`）一旦达到立即驱逐，无 grace period。soft threshold（如 `memory.available<1.5Gi`）配合 `eviction-soft-grace-period`（如 2 分钟）——在阈值下等待该时间后才驱逐，给 Pod 一个"自己释放内存"的窗口。`eviction-minimum-reclaim` 很重要——比如设 `memory.available: 500Mi`，驱逐一个 Pod 后释放了 300Mi，还不够——kubelet 会继续驱逐直到达到 reclaim 量。`eviction-pressure-transition-period` 控制"压力解除后等多久再把节点标记回正常"——防止压力瞬时缓解后又马上再驱逐。

大规模驱逐雪崩的链：某节点因内存压力驱逐一批 BestEffort Pod → 这些 Pod 被调度到其他节点 → 目标节点接收 Pod 后内存压力升高 → 触发新一轮驱逐 → 新的驱逐 Pod 再跳到别的节点……这就是"驱逐传染"。破链路的三层防线：第一层，合理的 requests 让调度器在初始放置时就不过度承诺节点容量；第二层，PodDisruptionBudget 对关键服务设 maxUnavailable 上限——驱逐和抢占都要尊重 PDB，超过 maxUnavailable 就停止驱逐（kubectl drain 会被阻塞，但 kubelet eviction 在某些极端场景仍可能绕过 PDB）；第三层，PriorityClass 分层——BestEffort + low priority 的"炮灰" Pod 先被驱逐，保护 Guaranteed + high priority 的关键 Pod。

## 简短回答

三种"干掉"：Eviction（kubelet 节点资源压力）、Preemption（scheduler 抢占优先级竞争）、OOMKill（cgroup 内存超限）。Eviction 分 hard threshold（立即）和 soft threshold（有 grace period），eviction-minimum-reclaim 决定了驱逐量。雪崩防护：合理 requests + PDB + PriorityClass 三层防线。

## 实战场景

某节点内存突然从 60% 飙到 98%。kubelet 检测到 `memory.available < 1Gi`（hard threshold），立刻将节点上 3 个 BestEffort Pod 驱逐掉——释放了约 2Gi 内存，内存降到 85%。但 5 分钟后，其中一个被驱逐的 Pod 重新调度回了同一节点（因为其他节点也满了），它启动后快速分配内存，节点内存又飙到 98%——kubelet 再次驱逐……来回了 4 次。根因是那 3 个 BestEffort Pod 共同有内存泄漏，应该先修泄漏，而不是让驱逐系统兜底。同时给集群加了 Descheduler 的 RemoveDuplicates 策略，散开这些 Pod。

## 常见追问

### 追问 1：eviction 和 OOMKill 哪个先发生？

容器内存超 limit → cgroup OOMKill 是秒级（立即）。节点内存低于 eviction threshold → kubelet eviction 有 soft grace period（如 2 分钟）或 hard 立即。理想情况下 kubelet eviction 先于节点 OOM——因为 eviction threshold 通常设得比节点实际 OOM 点高，给 kubelet 一个"主动管理"的窗口。但如果内存下降速度太快（如瞬时分配了 10Gi），kubelet 采样间隔和驱逐动作可能来不及，kernel OOM 直接介入。

### 追问 2：kubelet eviction 会和 scheduler preemption 同时作用吗？

会。Scheduler 在集群层面做抢占决策（腾出节点放高优 Pod），kubelet 在节点层面做 eviction 决策（节点资源不够驱逐 Pod）。两者独立运作——scheduler preempt 了某节点的低优 Pod，kubelet 同时因为该节点内存压力 evict 了一批 BestEffort Pod——各自有不同的触发条件和动作。被驱逐和被抢占的 Pod 都会触发"重新调度"。

### 追问 3：为什么用 `kubectl drain` 而不是手动 `kubectl delete pod` 做节点排空？

drain 会检查 PDB——如果驱逐会违反 PDB，drain 拒绝操作并报错。手动 delete pod 完全绕过 PDB 保护，可能导致关键服务瞬间低于可用副本数。drain 还会自动处理 DaemonSet（加 `--ignore-daemonsets` 跳过）、emptyDir 数据（加 `--delete-emptydir-data` 允许清空）、以及有 nodeName 绑定的孤儿 Pod。生产节点维护一定要用 drain 而非手删。

## 易错点

- 把 Evicted、Preempted、OOMKilled 混在一起说"Pod 被杀了"——面试里这是区分基础功和机械记忆的分水岭。
- 驱逐只配了 hard threshold 没配 soft——没有 grace period，被驱逐的 Pod 连 graceful shutdown 的机会都没有（Pod 收到 SIGTERM 后 `terminationGracePeriodSeconds` 也起作用，但 hard threshold 下驱逐动作比 soft 更快）。
- 关键服务没设 PDB——驱逐时一口气把所有副本都干掉，服务瞬间不可用。

## 相关命令 / 配置 / 示例

```bash
# 看被驱逐的 Pod 历史
kubectl get pods -A --field-selector=status.phase=Failed | grep -E "Evicted|Preempted"

# 看节点当前压力状态（Conditions 里的 MemoryPressure/DiskPressure/PIDPressure）
kubectl describe node <node> | grep -A 5 "Conditions"

# 看 kubelet eviction 配置（在节点上执行）
cat /var/lib/kubelet/config.yaml | grep -A 10 "eviction"

# 检查 PDB 状态
kubectl get pdb -A
```

```yaml
# 推荐的 eviction 配置片段（kubelet config.yaml）
evictionHard:
  memory.available: "1Gi"
  nodefs.available: "5%"
  nodefs.inodesFree: "5%"
  imagefs.available: "10%"
evictionSoft:
  memory.available: "1.5Gi"
evictionSoftGracePeriod:
  memory.available: "2m"
evictionMinimumReclaim:
  memory.available: "500Mi"
```
