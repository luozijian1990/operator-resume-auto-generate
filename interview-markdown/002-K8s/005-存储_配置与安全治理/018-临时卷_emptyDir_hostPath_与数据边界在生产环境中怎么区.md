# 临时卷、emptyDir、hostPath 与数据边界在生产环境中怎么区分？

# 题目：临时卷、emptyDir、hostPath 与数据边界在生产环境中怎么区分？

## 面试官考察点

- 能否给 emptyDir、hostPath、ephemeral generic volume 划定明确的使用边界：哪些场景用哪个，踩线了就是事故。
- 是否理解 emptyDir 的 sizeLimit 和 medium: Memory 的内存消耗——它不是免费的"随便写"。
- 能否讲清 hostPath 的安全隐患：特权容器逃逸、节点文件泄露、清理残留。

## 回答思路

1. 先用"数据丢失容忍度"这个维度排序：emptyDir 随 Pod 丢 -> hostPath 节点存活则数据在 -> ephemeral volume 有 CSI 能力但 Pod 删了也丢。
2. 讲 emptyDir 的两个关键参数：sizeLimit 防止节点磁盘被打满，medium: Memory 把数据放在 tmpfs（速度快但占内存）。
3. 讲 hostPath 的三个安全问题和替代方案。

## 标准答案

临时卷的核心特征是数据生命周期不超过 Pod。K8s 提供了几种临时卷方案，各有边界。

emptyDir 是最简单的临时卷。Pod 创建时 kubelet 在节点的 `/var/lib/kubelet/pods/<pod-uid>/volumes/kubernetes.io~empty-dir/` 下创建一个目录作为卷。默认使用节点磁盘，也可以设 `medium: Memory` 使用 tmpfs——但注意 tmpfs 的大小默认是节点总内存的一半，而且这部分内存是不能被 Pod 或系统回收的。必须设 `sizeLimit` 来限制 emptyDir 的大小，否则某个容器日志或临时文件爆炸会填满节点磁盘，导致节点 NotReady（DiskPressure）。sizeLimit 在节点磁盘模式下由 kubelet 的 eviction manager 监控，超过限制后 Pod 会被驱逐；在 tmpfs 模式下就是 tmpfs 自身的大小限制。

hostPath 是最危险的临时卷。它直接把节点上的一个路径挂载进容器，容器可以读写节点文件系统的指定路径。生产上的合理场景极少：DaemonSet 的日志收集 agent 需要访问节点的 `/var/log/containers` 和 `/var/lib/docker/containers`；节点级别的监控 agent 需要访问 `/proc` 和 `/sys`；kube-proxy、CNI 等系统组件。业务 Pod 不该挂 hostPath——安全隐患有三：容器逃逸风险（如果容器以 root 运行，通过 hostPath 可以修改节点系统文件）、数据丢失风险（Pod 被重调度后数据不可达）、残留风险（Pod 删了数据还在节点上，占用磁盘且可能泄露敏感信息）。

ephemeral generic volume（1.21 alpha，后续 GA）是一个新方向：它看起来像 PVC，但卷的生命周期和 Pod 绑定——Pod 创建时通过 CSI 动态创建卷，Pod 删除时自动删除卷。这让 CSI 驱动的存储系统（如某些本地存储或网络存储）也能用作临时卷，比 emptyDir 性能好、有 CSI 能力（快照、加密等），但 Pod 删了数据就丢。

## 简短回答

emptyDir 是最简单的临时卷（磁盘或 tmpfs），数据随 Pod 删而删，要设 sizeLimit 防节点磁盘满。hostPath 绑定节点路径，安全性极差——业务 Pod 不应该用，仅系统组件（DaemonSet agent）可谨慎使用。ephemeral generic volume 提供类 PVC 体验但生命周期绑定 Pod。

## 实战场景

一个开发用 hostPath 挂载节点的 `/tmp` 目录跑测试，结果测试脚本错误地执行了 `rm -rf /tmp/*`，清掉了节点上所有 `/tmp` 内容——包括 kubelet 和其他系统进程的临时文件，导致节点异常。教训：hostPath 是给容器提供了节点文件系统的读写权限，必须极其谨慎。该开发后来改用 emptyDir，Pod 删了就清理干净，不会影响节点。

## 常见追问

### 追问 1：emptyDir sizeLimit 超了 Pod 会怎样？

Pod 会被 kubelet 驱逐——状态变成 Evicted，Events 里会看到 `Pod exceeded emptyDir volume size limit`。kubelet 的驱逐分 soft 和 hard：默认 emptyDir 超限是 hard eviction，马上驱逐。被驱逐的 Pod 会被调度器重新调度，但如果没有 places 放也可能反复驱逐。

### 追问 2：hostPath 在 Docker Desktop/Minikube 能用，为什么生产不行？

本地环境只有一台机器，"重调度"不存在——Pod 永远在那个节点上，hostPath 数据不会丢。生产是多节点集群，Pod 被调度器分配到哪台节点是不确定的，hostPath 在节点 A 上的数据，Pod 调度到节点 B 后就访问不到了。所以本地能跑不代表生产能跑。

### 追问 3：什么情况下 emptyDir 比 PVC 更合适？

临时缓存、渲染中间文件、sidecar 间共享的 socket 文件或共享内存——这些数据不需要持久化，Pod 删了重建后重新生成即可。用 PVC 反而多了一步云资源的创建和删除，慢且浪费。emptyDir 免费且快。

## 易错点

- 业务 Pod 用 hostPath 挂载 `/var/run/docker.sock`，等于把集群的 root 权限给了这个 Pod。
- emptyDir 不设 sizeLimit，容器日志写满节点磁盘导致 DiskPressure 驱逐。
- 用 emptyDir + medium: Memory 做大数据缓存，把 Pod 的内存吃满导致 OOMKill。

## 相关命令 / 配置 / 示例

```bash
# 查看 emptyDir 的实际使用量（在节点上）
du -sh /var/lib/kubelet/pods/*/volumes/kubernetes.io~empty-dir/*

# 检查节点磁盘压力
kubectl describe node <node> | grep -A 5 "Conditions"

# 查看 Pod 因为 emptyDir sizeLimit 被驱逐的记录
kubectl describe pod <pod> | grep -E "Evicted|emptyDir"
```

```yaml
# emptyDir 安全配置
volumes:
  - name: cache
    emptyDir:
      sizeLimit: 2Gi        # 必须设！
      medium: ""            # 默认磁盘，或者设为 Memory 用 tmpfs
```
