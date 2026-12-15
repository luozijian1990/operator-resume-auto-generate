# CRI/CNI/CSI 边界、运行时选择与网络插件复盘在生产环境中怎么区分？

# 题目：CRI/CNI/CSI 边界、运行时选择与网络插件复盘在生产环境中怎么区分？

## 面试官考察点

- 能否清晰区分 CRI（Container Runtime Interface）、CNI（Container Network Interface）、CSI（Container Storage Interface）三个插件的职责边界。
- 是否理解 kubelet 创建 Pod 时调用这三个插件的顺序和依赖关系。
- 能否在故障现场快速判断问题是 CRI（容器创建失败）、CNI（网络分配失败）还是 CSI（卷挂载失败）。

## 回答思路

1. 从 kubelet 创建 Pod 的时间线出发：CRI 先创建 sandbox → CNI 分配网络 → CSI 挂载卷 → CRI 启动容器。
2. 每个接口说明典型调用链和故障表现。
3. 给出通过 Pod Events 和 kubelet 日志快速定位问题的规则。

## 标准答案

kubelet 创建 Pod 时按固定顺序调用三个插件，理解这个顺序是做故障定位的基础。

1. CRI（Container Runtime Interface）：kubelet 通过 CRI 调用容器运行时（containerd、CRI-O）。首先 `RunPodSandbox` 创建 Pod 的基础设施容器（pause container）——它持有网络命名空间和 IPC 命名空间，所有业务容器共享。此时容器还没网络、没存储。

2. CNI（Container Network Interface）：kubelet 调用 CNI 插件的 ADD 命令，传入 pause 容器的 netns 路径。CNI 插件创建 veth pair（一端在 pod netns、一端在宿主）、分配 IP、配置路由。成功后 Pod 有了 IP 地址。如果 CNI 失败，Pod 卡在 ContainerCreating，Event 显示 "network: failed to set up sandbox container network"。

3. CSI（Container Storage Interface）：kubelet 调用 CSI 插件的 `NodeStageVolume`（块存储格式化/挂载）→ `NodePublishVolume`（bind mount 到 Pod 的卷路径）。如果 CSI 失败，Pod 可能卡在 ContainerCreating 或 Running 但卷没挂上（取决于 kubelet 的重试策略）。

4. CRI 启动业务容器：`CreateContainer` + `StartContainer`。此时容器有了网络（从 pause 容器继承 netns）和存储（挂载的卷）。

故障定位规则：`kubectl describe pod` 看 Events 中的第一条错误：
- "FailedCreatePodSandBox" 或 "failed to create containerd task" → CRI 问题（运行时挂了、镜像拉不下来、资源不足）。
- "network: failed to allocate" 或 "CNI plugin not initialized" → CNI 问题。
- "unable to mount volumes" 或 "MountVolume.SetUp failed" → CSI 问题。

还需要关注三个插件的版本兼容性。kubelet 和 containerd 有版本对齐要求（通过 CRI API 版本）。CNI 配置文件版本和 CNI 插件二进制版本要匹配。CSI driver 和 K8s 的 CSI spec 版本要对齐。升级前用 `kubectl version` 和 CSI driver 的文档确认兼容矩阵。

## 简短回答

Pod 创建顺序：CRI 创建 sandbox（pause 容器）→ CNI 分配网络（IP + 路由）→ CSI 挂载存储卷 → CRI 启动业务容器。故障：sandbox 失败看 CRI，IP 分配失败看 CNI，卷挂载失败看 CSI。Pod Events 第一条错误能直接指向哪个插件出问题。

## 实战场景

Pod 一直 ContainerCreating，Events 显示 "failed to create containerd task: cgroup: cannot enter cgroupv2"。排查发现节点上的 containerd 版本和内核 cgroupv2 不兼容——旧版 containerd（< 1.6）不完全支持 cgroupv2。但运维一开始以为是 CNI 问题（看到 "failed to set up sandbox"），重启了 CNI DaemonSet 无效。根因是 CRI 层面的 cgroup 不兼容。升级 containerd 后解决。

## 常见追问

### 追问 1：CRI-O 和 containerd 怎么选？

containerd 是 Docker 的核心运行时（CNCF 毕业项目），生态最广、文档最多。CRI-O 专为 Kubernetes 设计（不是通用容器运行时），更轻量、和 K8s 版本对齐更紧密，Red Hat OpenShift 默认用 CRI-O。一般集群选 containerd（社区大、排查资料多），OpenShift 或 RHEL 生态选 CRI-O。

### 追问 2：怎么知道集群用的什么 CRI 和 CNI？

```bash
kubectl get nodes -o wide
# 节点上
crictl version  # 或 ctr version (containerd)
ls /etc/cni/net.d/
systemctl status containerd crio
```

### 追问 3：CSI driver 挂了会影响已有 Pod 吗？

不会影响已有 Pod 的正常运行（卷已经挂载好，bind mount 在内核 VFS 层）。但会影响新建 Pod 的卷挂载（CSI NodePublishVolume 调用失败）和已有 Pod 的卷卸载（Pod 删除时 CSI NodeUnpublishVolume 调用失败可能导致卷无法回收）。所以即使已有 Pod 不受影响，CSI driver 挂掉也要尽快恢复。

## 易错点

- Pod Events 里有多条错误时只看最后一条——第一条往往才是 root cause，后面的是重试导致的连带错误。
- CRI 和 CNI 的故障表现混淆——都是 "ContainerCreating"，但看 Event message 能区分。
- 升级容器运行时后没重启 kubelet——kubelet CRI shim 可能缓存了旧的运行时 socket 路径。

## 相关命令 / 配置 / 示例

```bash
# 快速判断故障层面
kubectl describe pod <name> | grep -A3 'Events:'
kubectl get events -n <ns> --sort-by='.lastTimestamp' | tail -10

# CRI 状态
crictl ps
systemctl status containerd
cat /etc/containerd/config.toml

# CNI 状态
ls /etc/cni/net.d/
ls /opt/cni/bin/

# CSI 状态
kubectl get csidriver
kubectl get pods -A | grep csi
```
