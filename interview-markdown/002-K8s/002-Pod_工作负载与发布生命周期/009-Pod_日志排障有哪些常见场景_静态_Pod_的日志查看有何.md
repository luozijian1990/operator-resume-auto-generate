# Pod 日志排障有哪些常见场景，静态 Pod 的日志查看有何特殊之处？

# 题目：Pod 日志排障有哪些常见场景，静态 Pod 的日志查看有何特殊之处？

## 面试官考察点

- 能否识别几种日志排障的典型场景（CrashLoopBackOff、OOMKilled、启动慢、应用错误）并用不同命令组合应对。
- 是否知道静态 Pod 的日志不仅可以通过 kubectl 查看（依赖 ApiServer），也可以通过节点本地运行时命令查看。
- 能否对比 kubectl logs、crictl logs 和 /var/log/pods 三条日志获取路径的适用场景。

## 回答思路

1. 按故障类型分类：起不来（CrashLoop）→ 看 previous；被杀死（OOM）→ 看 describe State；运行中报错 → 看当前 logs；启动慢 → 看 events + logs 时间戳。
2. 讲静态 Pod 的日志查看在 ApiServer 不可用时的替代路径。
3. 总结三条日志路径的适用场景和依赖条件。

## 标准答案

Pod 日志排障应按照故障类型选择不同的命令组合。

CrashLoopBackOff 场景：容器反复崩溃被退避。第一步用 `kubectl describe pod` 看 Last State 的 Reason 和 Exit Code——Exit Code 137 意味着 SIGKILL（通常是 OOM），Exit Code 1 或非零通常是应用自身错误。第二步用 `kubectl logs <pod> --previous` 查看上一个崩溃实例的日志——这是最关键的步骤，当前运行的容器可能就是刚拉开还没来得及输出错误就又要崩了，`--previous` 捕获的是上一次运行期间的输出。第三步如果 `--previous` 也没有输出，说明应用可能在进入 main 函数之前就崩了（比如加载动态库失败），需要看容器的启动命令是否正确。

OOMKilled 场景：容器因内存超限被内核 OOM Killer 杀死。`kubectl describe pod` 的 Last State 会明确写 `Reason: OOMKilled`，Exit Code 为 137。此时 `kubectl logs --previous` 可能看到应用在最后时刻的日志但通常来不及输出。关键信息是 `kubectl top pod` 看到的内存使用曲线和 Pod spec 中 memory limit 的对比——如果 limit 设置过低，高峰时必然被 kill。另一个容易被忽略的点：节点级别的 OOM——如果节点内存不足，系统 OOM Killer 可能不按容器的 cgroup 边界 kill，而是随意选择高内存进程，可能 kill 掉 Pause 容器导致整个 Pod 网络栈坍塌。

启动慢场景：Pod 卡在 ContainerCreating 或 Running 但未 Ready。排查重点是 Events（`kubectl describe pod`）而不是日志——镜像拉取进度、volume 挂载错误、CNI 分配 IP 失败都在 Events 中。如果 Events 显示 `FailedCreatePodSandBox` 或 `network: failed to allocate for range`，说明 CNI 出了问题。

静态 Pod 的日志查看多了一层复杂性：当 ApiServer 不可用时（比如 etcd 或 apiserver 本身挂了），无法通过 kubectl logs 查看日志。此时有三条替代路径。SSH 到对应节点用 `crictl logs <container-id>` 直接读取容器日志——这绕过了 kubelet 和 ApiServer，直接和容器运行时通信。或者查看 `/var/log/pods/` 下按命名空间和 Pod 名组织的日志文件，这是 kubelet 将容器 stdout/stderr 重定向写入的本地路径。还可以通过 `journalctl -u kubelet` 查看 kubelet 自身关于该静态 Pod 的管理日志。

## 简短回答

按故障类型选命令：CrashLoop → `kubectl logs --previous` 看上次崩溃；OOMKilled → `kubectl describe pod` 看 Last State Reason/Exit Code（137）；启动慢 → Events 看镜像拉取和 volume 挂载；运行时报错 → `kubectl logs -f` 实时跟踪。静态 Pod 日志三条路径：`kubectl logs`（依赖 ApiServer，简单）、`crictl logs <container-id>`（绕过 ApiServer，节点直接访问运行时）、`/var/log/pods/`（本地文件，ApiServer 和 kubelet 都不依赖）。

## 实战场景

凌晨 etcd 集群挂了导致 ApiServer 不可用，所有 kubectl 命令超时。需要排查 etcd 为什么挂但传统 `kubectl logs` 走不通。SSH 到 etcd 所在的控制面节点，`crictl ps -a | grep etcd` 拿到 etcd 容器 ID，`crictl logs <container-id> 2>&1 | tail -200` 发现 etcd 日志反复报 `failed to send out heartbeat; maybe a database compaction is running`——磁盘 IO 被定期 compaction 打满导致心跳超时。验证方式：`iostat -x 1` 观察到磁盘 await 飙升。根因是 etcd 数据目录在慢速磁盘上。临时解决了 IO 问题和集群启动后，再迁移 etcd 数据到 SSD。整个排查没用 kubectl logs 一次。

## 常见追问

### 追问 1：`/var/log/pods/` 下的日志什么时候会被清理？

kubelet 的日志轮转由 `containerLogMaxSize`（默认 10Mi）和 `containerLogMaxFiles`（默认 5）控制。单个容器的日志文件超过 10Mi 后轮转，保留 5 个历史文件。Pod 被删除后整个 `/var/log/pods/<ns>_<pod>_<uid>/` 目录被 kubelet 清理，时机取决于 Pod 删除后的垃圾回收策略。不同容器运行时的日志位置可能不同——containerd 的日志也可能在 `/var/log/containers/` 下以软链接形式存在。

### 追问 2：kubectl logs 流式输出断了怎么恢复？

`kubectl logs -f` 断开后重新执行即可。如果需要从头开始跟踪（包含断开期间产生的日志），用 `--since-time` 指定上次断开的时间点。但要注意 kubelet 和 ApiServer 之间的连接超时——长时间（比如几小时）的流式日志可能被 ApiServer 主动断开。生产建议用 Loki/ELK 等集中式日志系统而非依赖 kubectl logs -f 做长时间监控。

### 追问 3：容器日志输出到 stdout 和写入文件有什么区别？

K8s 只采集 stdout 和 stderr 作为容器日志（通过 CRI 的 logPath）。容器内写入文件系统的日志不会被 `kubectl logs` 看到，除非用 sidecar 或节点级日志采集 Agent 另行收集。生产上要么让应用只输出到 stdout，要么配合日志采集 sidecar。

## 易错点

- CrashLoopBackOff 时只看当前容器日志而忘记 `--previous`——真正的错误在上一个实例中。
- 看到 Exit Code 137 不理解含义——137 = 128 + 9（SIGKILL），通常是 OOMKilled 或 preStop 超时被 SIGKILL。
- ApiServer 不可用时还在尝试 kubectl logs 而不知道 `crictl logs` 这条节点侧路径。

## 相关命令 / 配置 / 示例

```bash
# CrashLoopBackOff 排查三部曲
kubectl describe pod <pod> | grep -A5 "Last State"
kubectl logs <pod> --previous --tail=200
kubectl logs <pod> -c <container> --previous 2>&1 | head -100

# 通过节点运行时直接查看日志（不经过 ApiServer）
ssh <node>
crictl ps -a | grep <pod-name>
crictl logs <container-id> --tail=200

# 本地日志文件路径
ls /var/log/pods/<ns>_<pod>_<uid>/<container>/
tail -200 /var/log/pods/<ns>_<pod>_<uid>/<container>/0.log

# 查看 kubelet 日志中 Pod 相关信息
journalctl -u kubelet --since "10 min ago" | grep -i <pod-name>
```
