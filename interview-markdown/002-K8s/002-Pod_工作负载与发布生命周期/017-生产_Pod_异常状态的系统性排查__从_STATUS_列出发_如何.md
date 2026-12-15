# 生产 Pod 异常状态的系统性排查——从 STATUS 列出发，如何形成可复用的排障决策树？

# 题目：生产 Pod 异常状态的系统性排查——从 STATUS 列出发，如何形成可复用的排障决策树？

## 面试官考察点

- 能否将 Pod STATUS 的常见取值（Pending、ContainerCreating、Running、CrashLoopBackOff、Error、Completed、Terminating）映射到对应的排障入口。
- 是否有系统性的决策树：每个 STATUS → 第一个命令是什么 → 看哪个关键字段 → 下一步分支是什么。
- 能否认识到某些 STATUS 是过渡态（ContainerCreating）而另一些是终态（CrashLoopBackOff），处理策略不同。

## 回答思路

1. 按 STATUS 值建决策树，给出每种状态的第一手诊断命令和关键查看点。
2. 区分过渡态（正常但慢）和故障态（需要干预）。
3. 强调 describe 的 Events 是排障的核心入口，结合 node 侧命令做深层诊断。

## 标准答案

排障效率取决于第一手信息获取的准确性。Pod STATUS 是 kubectl 从 Pod status 字段聚合出的概要显示，每种取值都对应一个标准的排查入口。

Pending（过渡态/故障态）。如果是新创建的 Pod 短暂 Pending，是正常的——scheduler 在选节点。如果长时间 Pending，第一步 `kubectl describe pod` 看 Events：`0/N nodes are available` 说明没有节点能满足 Pod 的调度要求（资源不足、nodeSelector/affinity 不匹配、污点未容忍）。`FailedScheduling` 事件会详细列出拒绝原因。如果 Events 为空（`<none>`），说明 scheduler 还没处理它——可能是 scheduler 挂了，或者 Pod 还没被 scheduler watch 到。

ContainerCreating（过渡态）。通常是正在拉镜像或挂载卷。`kubectl describe pod` 的 Events 会显示 `Pulling image`、`Mounting volumes` 等。如果长时间卡住，常见原因：镜像名错了或私有仓库没配 imagePullSecrets → Events 显示 `Failed to pull image` 或 `ImagePullBackOff`；PV/PVC 绑定失败 → Events 显示 `FailedMount`；CNI 分配 IP 失败 → Events 显示 `FailedCreatePodSandBox`。关键：ContainerCreating 超过 5 分钟基本就是故障。

Running 但 NotReady（0/1）。容器在跑但 readiness 不通过。`kubectl describe pod` 看 Conditions 中 ContainersReady 的 Reason，同时看 Events 里 readiness probe 的失败记录。`kubectl logs` 看应用输出，`kubectl exec` 手工跑探针命令做端到端验证。

CrashLoopBackOff（故障态）。容器反复崩溃进入退避。三条命令：`kubectl describe pod` 看 Last State Exit Code——137=OOMKilled/SIGKILL，1/255=应用错误；`kubectl logs <pod> --previous` 看上一轮的日志获取崩溃时的错误输出；`kubectl get events` 看有没有 image pull 相关的错误。如果 exit code 和日志都没有明确信息，考虑容器 ENTRYPOINT 有问题——`kubectl get pod -o yaml` 查看 command/args 是否正确。

Error/Completed（终态）。Error 说明容器非零退出且 restartPolicy 不允许重启。Completed 说明容器正常退出且 restartPolicy 为 Never 或 OnFailure。这两种通常是 Job/CronJob 的 Pod，排查方向和长期服务不同——Completed 是正常状态，Error 要按应用错误码排查。

Terminating（过渡/故障态）。正常删除时会短暂 Terminating。长时间卡住说明 preStop 阻塞、finalizer 未清理或 kubelet 失联。`kubectl get pod -o jsonpath='{.metadata.finalizers}'` 先看 finalizer，如果是 preStop 阻塞，describe 会有 hook 相关错误。

在节点侧面补充诊断：SSH 到节点后 `crictl ps -a | grep <pod-uid>` 看容器实际状态（running/stopped/created），`journalctl -u kubelet | grep <pod-name>` 看 kubelet 层面的错误日志。有些错误（如 CNI 失败、CRI 超时）不会回传到 ApiServer Events，只在 kubelet 日志里有。

## 简短回答

决策树：Pending → describe 看 Events（调度拒绝原因）；ContainerCreating → 看镜像拉取/volume 挂载/CNI 错误；Running 0/1 → 看 readiness conditions + exec 手工验证；CrashLoopBackOff → describe 看 Exit Code + logs --previous 看崩溃日志；Error/Completed → 看 Exit Code + restartPolicy；Terminating → 查 finalizers + preStop hook。Events 是排障第一入口，节点侧 crictl + journalctl 是深层补充。

## 实战场景

凌晨告警：多个服务 Pod STATUS 显示 `CrashLoopBackOff`。运维 `kubectl describe pod` 看所有 Pod 的 Last State Exit Code 都是 `137 (OOMKilled)`。`kubectl top pods` 看到这些 Pod 的内存使用都接近 limit。排查发现有问题的 Pod 都在同一节点上，`kubectl describe node` 发现该节点 MemoryPressure 为 True——系统内存不足，OOM Killer 在按 cgroup 杀容器。但正常情况下 Pod 不会集体超限。再查发现这些 Pod 的内存 limit 在最近一次配置变更中被人减半了（git blame 看到的）。临时修 limit 回原值，重新部署后恢复。教训：Exit Code 137 优先查看是"Pod 自身超限"还是"节点级内存压力"。

## 常见追问

### 追问 1：为什么有些 Pod 的 STATUS 不直接显示 CrashLoopBackOff 而显示 `RunContainerError`？

`RunContainerError` 表示容器在启动阶段就失败了（创建容器或启动命令出错），还没到"运行+崩溃+重启"的循环阶段。常见原因：command 写错了（如二进制路径不对）、entrypoint 脚本语法错误、挂载的 volume 缺少关键文件。CrashLoopBackOff 指的是"容器成功启动、运行了一会儿、崩溃、又启动、又崩溃"的循环。排查时 RunContainerError → 看 Events 里的 `Failed to start container` 具体错误；CrashLoopBackOff → 看 `--previous` 日志。

### 追问 2：Pod 一直 `ContainerCreating` 但 Events 里只有 `<none>`？

说明这个 Pod 当前的 phase 是 ApiServer 写的，但 kubelet 还没有对它做任何操作——kubelet 可能挂了、与 ApiServer 失联了或还没 watch 到。检查对应节点 kubelet 的状态（`systemctl status kubelet` 或 `journalctl`）。也可能是 kubelet 在处理一个很慢的操作（如拉取超大镜像）并且还没产生 Event 反映进度。

### 追问 3：什么情况下 Pod 会进入 `Unknown` 状态？

kubelet 的心跳上报（默认每 10 秒）超过 `node-monitor-grace-period`（默认 40 秒）未到达 ApiServer，Node 被标记为 NotReady，其上的所有 Pod 的 phase 被 ApiServer 设为 Unknown。可能是节点宕机、kubelet 进程 crash、或网络分区。这是 ApiServer 侧的保护行为——ApiServer 告诉外部系统"我不知道这些 Pod 的真实状态"，防止给已死的 Pod 发流量。

## 易错点

- 看到 Pending 就重启 Pod——Pending 可能是 scheduler 正在决策的正常过渡态，短暂的 Pending（几秒到几十秒）是正常的。
- CrashLoopBackOff 时看当前容器日志而不加 `--previous`——当前容器是刚启动的新实例，日志可能是空的或只有启动信息。
- 忘记节点侧排查——ApiServer Events 只包含部分错误信息，CNI 失败、CRI 超时等常只在 kubelet 日志有。

## 相关命令 / 配置 / 示例

```bash
# 决策树第一手命令（按 STATUS 分类）
# Pending
kubectl describe pod <name> | sed -n '/Events/,/^$/p'

# ContainerCreating
kubectl get events --sort-by='.lastTimestamp' | grep <pod-name>

# CrashLoopBackOff
kubectl describe pod <name> | grep -A10 "Last State"
kubectl logs <pod> --previous --tail=100

# Running but NotReady
kubectl get pod <name> -o json | jq '.status.conditions[] | select(.status=="False")'
kubectl exec <pod> -- curl -s localhost:<probe-port>/<probe-path>

# Terminating
kubectl get pod <name> -o jsonpath='{.metadata.deletionTimestamp}{" "}{.metadata.finalizers}'

# 节点侧深层诊断
ssh <node>
crictl ps -a | grep <pod-uid>
crictl logs <container-id> --tail=100
journalctl -u kubelet --since "5 min ago" | grep -i error
```
