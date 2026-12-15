# kubelet 停止、节点 NotReady 与维护影响应该如何排查和验证？

# 题目：kubelet 停止、节点 NotReady 与维护影响应该如何排查和验证？

## 面试官考察点

- 能否说清 Node 的 `Ready` condition 是如何变成 False/Unknown 的：kubelet 通过 node-lease 和 node-status 上报心跳，`--node-status-update-frequency` 默认 10s，`--node-monitor-grace-period` 默认 40s——这些参数如何决定节点 NotReady 的判定。
- 是否理解 NotReady 对调度和运行中 Pod 的影响分两个阶段：先是 node-lifecycle-controller 给节点打 `node.kubernetes.io/unreachable` taint（NoExecute），一段时间后（默认 5 分钟，由 `--pod-eviction-timeout` 控制，虽然 1.18+ 已改用 taint toleration 机制）开始驱逐 Pod。
- 能否对 node condition 做完整的健康检查：不只看 Ready，还要查看 MemoryPressure、DiskPressure、PIDPressure 和 NetworkUnavailable 四个附加 condition。

## 回答思路

1. 从 `kubectl get nodes` 和 `kubectl describe node <node>` 的 Conditions 块入手，确认是 Ready 变 False/Unknown 还是只是 SchedulingDisabled（cordon 导致的）。
2. 如果是 NotReady，先区分是 kubelet 宕了（`systemctl status kubelet`）、容器运行时宕了（`systemctl status containerd` / `crictl info`）、CNI 异常（Pod 网络沙箱无法创建）、还是节点本身的系统资源耗尽（磁盘满、内存满、PID 耗尽）。
3. 确定根因后说明恢复流程：如果 kubelet 停止，重启 kubelet 后等 lease 续上（需要 `--node-status-update-frequency` 时间 + lease-renew 的逻辑），再验证 Pod 状态和调度恢复；如果节点确实需要下线维护，走 cordon → drain → 维护 → 验证 → uncordon 的五步法。

## 标准答案

kubelet 是每个节点上最核心的 agent，负责四件事：向 API Server 注册节点并持续上报状态（node-status + lease）、从 API Server Watch 本节点上的 Pod 变更并执行（创建/更新/删除）、运行 liveness/readiness/startup 探测器、上报容器和节点资源的 cAdvisor 指标。kubelet 停了，这四条全断。

Node 的 Ready condition 变成 Unknown（kubelet 不再上报）或 False（kubelet 正常上报但节点状态不健康），是通过 node-lifecycle-controller 感知的。kubelet 每 10 秒（默认）发一次心跳（lease 对象），同时更新 node-status。如果 controller-manager 在 `--node-monitor-grace-period`（默认 40 秒）内没收到心跳，将该节点标记为 Unknown 或 NotReady。注意这里有两层：lease 用于快速检测失联（heartbeat），node-status 用于完整状态汇报——lease 更新了但 node-status 没更新也会触发 NotReady。

NotReady 对 Pod 的影响通过 taint 机制实现。node-lifecycle-controller 检测到节点失联后，会给节点添加 `node.kubernetes.io/unreachable:NoExecute` taint（对应 Unknown）或 `node.kubernetes.io/not-ready:NoExecute` taint（对应 False）。已经有 toleration 的 Pod 可以继续"留"在这台节点上不迁移，但大多数用户 Pod 没有这两条 toleration，所以会被驱逐。驱逐不是即时发生的——默认 tolerationSeconds 是 300 秒。所以从 kubelet 失联到 Pod 被驱逐到新节点，总延迟至少 5 分钟+调度时间。

排查顺序非常重要。首先 `kubectl describe node <node> | grep -A 10 Conditions`，如果看到 MemoryPressure 为 True，大概率是节点 OOM；如果 DiskPressure 为 True，是磁盘使用超过阈值（kubelet 的 `--eviction-hard` 参数控制，默认 imagefs.available < 15% 或 nodefs.available < 10% 触发）；如果 PIDPressure 为 True，是进程数超过限制。这三种 Pressure 都由 kubelet 自己检测并上报。

kubelet 进程本身也可能出问题。`systemctl status kubelet` 看进程是否在跑，`journalctl -u kubelet --since "10 minutes ago" | tail -100` 看最近的日志。常见 kubelet 挂掉的原因：证书过期（`/var/lib/kubelet/pki/kubelet-client-current.pem` 到期）、磁盘 I/O 满导致无法写入 node-status、API Server 不可达（网络策略或防火墙变更）。容器运行时挂了（containerd 崩溃），kubelet 虽然活着但无法操作容器，新的 Pod 创建会失败，表现为 ContainerCreating 或 NodeNotReady。

还有一个容易被忽略的角度是 CNI 的 readiness。如果 CNI 插件（如 Calico、Cilium）的 agent 崩溃，节点上仍然可以创建 sandbox，但网络不通——kubelet 并不会因此立刻报告 NotReady，但 Pod 的通信用不了。这时 `kubectl describe node <node> | grep NetworkUnavailable` 可能为 True。

## 简短回答

Node NotReady 的分诊流程：先看 `describe node` 的 Conditions（Ready / MemoryPressure / DiskPressure / PIDPressure），定位是 kubelet 宕了、运行时挂了、CNI 异常还是系统资源耗尽。kubelet 通过 lease（10s 心跳）和 node-status 上报状态，controller-manager 40s 收不到就标记 Unknown，5 分钟后开始驱逐 Pod。恢复时重启 kubelet 等 lease 续上即可，不要急着手动删 Pod——它们有 toleration 时间窗口。

## 实战场景

半夜收到告警：3 个节点的 MemoryPressure 为 True，多个 Pod 从这些节点被驱逐。SSH 到其中一台，`free -h` 显示内存只用了 60%，`dmesg` 无 OOM 记录。最终 `systemctl status kubelet` 发现 kubelet 在频繁重启——kubelet 自身的 `--eviction-hard=memory.available<500Mi` 设置过低，而该节点上有个 DaemonSet 内存缓慢增长，某个时间点跨过阈值触发 kubelet 驱逐 Pod，但驱逐 Pod 的过程中 kubelet 自身的日志写入又占用了一些内存，形成恶性循环。修复：将 eviction-hard 的 memory.available 提到 1Gi，同时给 DaemonSet 加上 memory limits。

## 常见追问

### 追问 1：cordon 和 drain 的区别？

cordon 只给节点打 `node.kubernetes.io/unschedulable:NoSchedule` taint，阻止新 Pod 调度上去，但不影响已有 Pod。drain 在 cordon 基础上还要安全驱逐已有 Pod：发 SIGTERM 给每个 Pod，等它们优雅终止后在别的节点重建。drain 遇到无法驱逐的 Pod（如 bare pod 没有控制器、DaemonSet Pod、带 `local-storage` 的 Pod）会报错，此时需要加 `--force --ignore-daemonsets --delete-emptydir-data` 绕过。

### 追问 2：节点 NotReady 超过 5 分钟，为什么还有 Pod 没被驱逐？

情况一：Pod 自带 `node.kubernetes.io/unreachable` 的 toleration（用了 `tolerationSeconds: 0` 或很大的值）。情况二：Pod 是被驱逐了但新节点没有资源调度它——kube-scheduler 会把它置为 Pending。情况三：控制面组件（API Server 的 static Pod）不会被打 taint 驱逐。情况四：该集群启用了 PodDisruptionBudget（PDB），驱逐会先满足 PDB 的最低可用数。

### 追问 3：怎么处理 `kubelet client certificate expired` 导致的 NotReady？

kubeadm 部署的集群有自动证书轮转机制：`kubeadm certs renew` 或 kubelet 自身的 `--rotate-certificates`。如果证书已经过期，kubelet 无法向 API Server 发心跳，手动执行 `kubeadm certs renew all` 然后 `systemctl restart kubelet`。二进制部署的集群没有自动轮转，需要手动签发新证书并分发到每个节点——这正是二进制维护成本高于 kubeadm 的一个缩影。

## 易错点

- NotReady 时不是先重启 kubelet 再看问题是否消失——应该先收集 node conditions、kubelet 日志和系统资源快照再操作，丢了现场就不知道根因了。
- 把 drain 当成普通的"重启前操作"，忽略了 PDB、本地存储和 DaemonSet 的约束，导致 drain 卡住或业务中断。
- 只盯着 node 的 Ready condition，不看 MemoryPressure 和 DiskPressure——很多驱逐是由这俩触发的，Ready 反而还是 True。

## 相关命令 / 配置 / 示例

```bash
# Node condition 一览
kubectl describe node <node> | grep -E "Conditions:|Ready|MemoryPressure|DiskPressure|PIDPressure" -A 1

# 查看 taint 和调度状态
kubectl get node <node> -o json | jq '.spec.taints'
kubectl get node <node> -o json | jq '.spec.unschedulable'

# kubelet 日志（揪出证书过期 / 磁盘 I/O 满 / API Server 断连）
journalctl -u kubelet --since "30 minutes ago" --no-pager | tail -100
# 运行时状态
crictl info | jq '.config.containerd.grpc'
systemctl status containerd

# 节点上 Pod 的驱逐顺序
kubectl get events --field-selector reason=Evicted -A
```

```bash
# 标准节点维护流程
kubectl cordon <node>
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=300s
# --- 维护操作 ---
# 维护完成后
kubectl uncordon <node>
kubectl describe node <node> | grep Conditions  # 确认恢复
```
