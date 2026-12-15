# CrashLoopBackOff、Terminating 与频繁重启排查应该如何排查和验证？

# 题目：CrashLoopBackOff、Terminating 与频繁重启排查应该如何排查和验证？

## 面试官考察点

- 能否从容器退出码（exit code）快速推断根因：137 = SIGKILL（大概率 OOMKilled 或 liveness 探针超杀）、143 = SIGTERM（正常终止）、1/2/126/127 对应应用自身错误。
- 是否掌握 CrashLoopBackOff 的完整排查链：previous logs → exit code → describe 的 lastState.terminated → 节点 dmesg/OOM killer 日志 → 资源 limits 和 liveness 探针的参数合理性。
- 能否讲清 Terminating 状态卡住的五个根因层：finalizer、preStop hook 执行超时、grace period 不足、kubelet 与 API server 网络断开、以及 umount 操作被阻塞（如 NFS 服务端不响应）。

## 回答思路

1. 先用 `kubectl logs <pod> --previous` 看上一次崩溃前的输出，同时用 `kubectl get pod -o json` 取 `lastState.terminated` 的 `exitCode` 和 `reason`，这两者结合起来通常就能定位到 80% 的问题。
2. 如果退出码是 137 且 reason 是 OOMKilled，排查方向不是"加大内存"，而是先确认是真实内存不够（working set 超 limit）、还是内存快速 spike（需要看应用内存曲线）——前者加 limits，后者需要应用侧修复泄漏或 goroutine 爆炸。
3. Terminating 卡住时先 `kubectl get pod -o json | jq '.metadata.finalizers'` 看是否有自定义 finalizer 未移除，然后 `kubectl get pod -o json | jq '.spec.terminationGracePeriodSeconds'` 看宽限期，再 `journalctl -u kubelet | grep <pod-uid>` 在节点上找 kubelet 终止日志。

## 标准答案

CrashLoopBackOff 的核心语义是：容器启动后很快退出（退出码非零或为零但 restartPolicy 触发），kubelet 反复重启，退避时间逐渐拉长（10s → 20s → 40s → ... 上限 5 分钟）。这和 ImagePullBackOff 的退避机制类似，但触发条件完全不同——一个是拉不到镜像没法启动，一个是启动了又挂了。

排查 CrashLoop 最关键的三个信息源：退出码、previous logs、退出原因。退出码 137 在 K8s 语境下几乎等同 OOMKilled——容器使用的内存超过了 limits 设定值，内核 OOM killer 发送 SIGKILL 杀进程。但要注意，137 也可能是 liveness probe 的锅：如果 liveness 探针连续失败阈值 `failureThreshold * periodSeconds` 内都没成功，kubelet 也会发送 SIGKILL 终止容器。此时的 describe 会显示 `Last State: Terminated with Reason: Error, Exit Code: 137`，和 OOM 的 `Reason: OOMKilled` 有明显区别。区分这两者直接影响修复方向：OOM 要调 limits 或修内存泄漏；liveness 误杀要调探针阈值或修复应用启动慢/健康检查端点 bug。

退出码 1 通常表示应用自身异常退出（panic、配置解析失败、端口被占用等），previous logs 是唯一线索。退出码 126/127 说明启动命令或解释器不存在——比如容器里没有 bash 但 command 写了 `/bin/bash`，或可执行文件没有执行权限。这是 Dockerfile 和 Pod spec 没有对齐的经典错误。

Terminating 的卡死要复杂得多。Pod 被删除后，API Server 先把 `deletionTimestamp` 写到 Pod 对象，然后进入优雅终止流程：(1) 如果有 preStop hook，先执行它——preStop 在 SIGTERM 之前执行，如果它阻塞或死循环，整个终止流程卡在第一关；(2) 发送 SIGTERM 给所有容器，等待 `terminationGracePeriodSeconds`（默认 30 秒）；(3) 超时后 SIGKILL 强杀；(4) kubelet 卸载 volume；(5) 移除 finalizer，API Server 正式清对象。步骤 (1) 到 (4) 任何一环阻塞，Pod 就留在 Terminating。

finalizer 是保护机制——常见的 `kubernetes.io/pvc-protection` 阻止了正在使用的 PVC 被删除，Pod 因持有 PVC 也无法删除；或者自定义 Operator 注册的清理逻辑没完成。排查时 `kubectl get pod -o json | jq '.metadata.finalizers'` 看到非空就知道是 finalizer 阻塞。如果是存储引起的，`/proc/mounts` 上可能有僵死的 NFS mount，`umount -f` 会卡住，此时需要重启 kubelet 或运行时才能清理。

## 简短回答

CrashLoop 先看退出码：137 分 OOMKilled（调 limits 或修泄漏）和 liveness 误杀（调探针），143 是正常 SIGTERM，1 是应用自身崩盘查 previous logs，126/127 是启动命令问题。Terminating 卡住按五个层次排查：finalizer → preStop 阻塞 → grace period 不足 → kubelet 断连 → volume umount 僵死（常见 NFS 故障）。previous logs 是 CrashLoop 排查的黄金线索，不先看它就下手调参数属于盲操作。

## 实战场景

线上 Java 应用反复 CrashLoopBackOff，kubectl describe 显示 exitCode=137 reason=OOMKilled，运维第一反应是把 memory limits 从 1Gi 提到 2Gi。提到 2Gi 后依然 OOM。后来看 previous logs 发现是启动阶段 JVM 加载大量类时的内存尖峰——按 limits 2Gi 算 JVM heap max 只有约 1.4Gi（-Xmx），启动阶段 metaspace + heap 叠加超过 2Gi 被 OOM。最终修复不是继续加 limits，而是调低 -Xmx 并增大 MetaspaceSize 的上限，同时加入 startup probe 给 JVM 更长的预热窗口，避免 liveness 在还没完全加载完时就杀。

## 常见追问

### 追问 1：liveness 和 readiness 探针参数怎么设置才合理？

业内经验公式：`initialDelaySeconds` = 应用最大启动时间（压测得出）加 20% buffer；`periodSeconds` 不要太短（5-10 秒合理），太短会导致控制面吃大量 liveness 探测的 kubelet 负载；`failureThreshold` 通常 3，意味着在 `initialDelaySeconds + (failureThreshold * periodSeconds)` 的时间内没成功就会重启。重启动态语言或 JVM 应用一定要配 startup probe（1.16+），让 liveness 在 startup probe 成功后才生效，否则每启动一次刚快起来就被 liveness 杀了。

### 追问 2：terminationGracePeriodSeconds 设多久合适？

取决于应用需要多长时间优雅退出。对关闭空闲连接的 Web 服务，默认 30 秒够用；对需要 flush 写入、关闭数据库连接的批处理任务，可能需要 60-120 秒。关键是应用必须在收到 SIGTERM 后真正开始做退出动作（停止接受新请求、等待现有任务完成、关闭连接），不能无视信号。如果应用不做退出处理，设 10 分钟也没用——到时还是被 SIGKILL 强杀。

### 追问 3：finalizer 导致的 Terminating 卡死，能直接 patch 删 finalizer 吗？

技术上可以——`kubectl patch pod <pod> -p '{"metadata":{"finalizers":[]}}' --type=merge`——但这相当于跳过保护逻辑。如果 Pod 持有 PVC 而 PVC 还有数据未落盘，直接清 finalizer 可能丢数据；如果是 Operator 注册的 finalizer，跳过意味着 Operator 不知道 Pod 已被删，可能留下孤儿资源。正确做法是先排查是哪个 controller 注册的 finalizer，把相应的外部资源（卷、网络、DNS 记录）先清理，finalizer 自然会被移除。

## 易错点

- 不看 `--previous` 日志直接改 limits 或重启 Pod，丢失唯一线索。
- 把 137 退出码所有的 OOM 归因于 limits 不够，忽略 liveness 误杀和 JVM/Runtime 内存配置问题。
- 在 Pod Terminating 卡死时直接 `kubectl delete pod --force --grace-period=0`，绕过优雅退出导致数据库连接不释放、写未 flush。

## 相关命令 / 配置 / 示例

```bash
# CrashLoop 核心排查命令
kubectl logs <pod> -n <ns> --previous --tail=200
kubectl get pod <pod> -n <ns> -o json | jq '.status.containerStatuses[].lastState.terminated'
kubectl get pod <pod> -n <ns> -o json | jq '.status.containerStatuses[].state'

# 在节点上确认 OOM 的 kernel 日志
dmesg | grep -i "out of memory" | tail -20
# 或者
grep -i "oom" /var/log/syslog | tail -20

# Terminating 排查
kubectl get pod <pod> -n <ns> -o json | jq '.metadata | {deletionTimestamp, finalizers}'
kubectl get pod <pod> -n <ns> -o json | jq '.spec.terminationGracePeriodSeconds'
# 在节点上看 kubelet 对特定 pod UID 的操作日志
journalctl -u kubelet | grep -i "<pod-uid>" | tail -20
```

```yaml
# 合理的探针配置示例
spec:
  containers:
    - name: java-app
      startupProbe:
        httpGet:
          path: /actuator/health
          port: 8080
        failureThreshold: 30      # 给足启动时间：30 * 10s = 300s
        periodSeconds: 10
      livenessProbe:
        httpGet:
          path: /actuator/health/liveness
          port: 8080
        periodSeconds: 10
        failureThreshold: 3
      readinessProbe:
        httpGet:
          path: /actuator/health/readiness
          port: 8080
        periodSeconds: 5
        failureThreshold: 2
```
