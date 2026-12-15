# Pod 删除不是瞬时的——优雅终止窗口内发生了什么？Init Container 如何改变启动语义？

# 题目：Pod 删除不是瞬时的——优雅终止窗口内发生了什么？Init Container 如何改变启动语义？

## 面试官考察点

- 能否按时间顺序描述 Pod 优雅终止的完整序列，包括 preStop hook、SIGTERM 到 SIGKILL 每一步及其时间约束。
- 是否理解 Init Container 与普通容器的三大语义差异：顺序执行、必须成功退出、失败阻断整个 Pod。
- 能否结合两者解释"Pod 进入 Terminating 后还能执行 Init Container 吗"这类边界问题。

## 回答思路

1. 先拆解优雅终止的时间线：API delete → deletionTimestamp → preStop → SIGTERM → gracePeriod → SIGKILL。
2. 再拆解启动链的改造：Init Container 按序执行，任何一个非零退出 → Pod 失败，restartPolicy 决定后续行为。
3. 收束到边界：终止阶段 Init Container 不再参与，只影响启动语义。

## 标准答案

Pod 删除不是瞬时的，整个过程由 kubelet 在每个节点上按固定序列执行。第一步，ApiServer 收到 delete 请求后给 Pod 打上 `deletionTimestamp` 和 `deletionGracePeriodSeconds`（默认 30 秒），Pod phase 变为 Terminating，但 Pod 仍然在 etcd 中存在。第二步，kubelet 的 syncPod 循环检测到这个时间戳，如果 Pod 定义了 preStop hook，先同步执行它——kubelet 会等待 preStop 完成，这个等待挤占了后续步骤可用的时间预算。第三步，preStop 结束后（或没有 preStop），kubelet 通过 CRI 向容器主进程（PID 1）发送 SIGTERM。第四步，应用收到 SIGTERM 后开始优雅关闭：不再接受新连接、排空已有请求、flush 缓冲区、关闭数据库连接。kubelet 等待剩余宽限期。第五步，`terminationGracePeriodSeconds` 总宽限期耗尽，kubelet 发 SIGKILL 强制终止容器。第六步，容器退出后 kubelet 清理 sandbox、回收 IP、通知 ApiServer 更新状态为已删除。

Init Container 改变的是 Pod 的启动语义，它与普通容器有三大根本差异。第一，执行顺序——Init Container 按 spec 中定义顺序逐个执行，前一个成功退出（exit 0）后一个才开始；普通容器是并发启动的，没有顺序保证。第二，失败语义——Init Container 非零退出意味着 Pod 启动失败，kubelet 按 restartPolicy 决定是否重试整个 init 序列；普通容器退出后只影响自身，不阻断其他容器。第三，生命周期——Init Container 只在 Pod 启动阶段运行，Pod 进入 Running 后就不再存在；Pod 终止时也不会再跑 Init Container。

两个机制的组合边界：Pod 进入 Terminating 阶段后不会再启动任何 Init Container——即使 Pod 之前因为 Init Container 失败处于 Init:N/M 的 Pending 状态，delete 请求到来后 kubelet 会立即停止 init 流程，进入终止序列。反过来，如果 Pod 正在 Terminating 时被控制器重建，新的 Pod 仍然会从 Init Container 开始完整走一遍。

## 简短回答

Pod 优雅终止序列：设 deletionTimestamp → preStop hook（同步等待）→ SIGTERM 给 PID 1 → 等剩余宽限期 → SIGKILL 强制终止。Init Container 三大差异：顺序执行（逐个来）、失败阻断（非零退出 Pod 失败）、只在启动阶段存在（进入 Running 即消失，终止时不参与）。terminationGracePeriodSeconds 默认 30 秒，是 preStop + SIGTERM 等待的总预算。

## 实战场景

一个 Java 应用在 Pod 删除时频繁报连接超时。排查发现 terminationGracePeriodSeconds 调成了 60 秒，但 preStop hook 执行了 `sleep 30` 等待负载均衡摘除 Pod，然后只剩 30 秒给应用做优雅关闭。Java 的 Spring Boot 应用默认优雅关闭需要 30 秒，刚好卡在边界上。解决：把 terminationGracePeriodSeconds 调为 90 秒，preStop sleep 15 秒（给 kube-proxy 更新 iptables 的时间），剩下 75 秒给应用优雅关闭，问题消失。

## 常见追问

### 追问 1：Init Container 中能用 readinessProbe 吗？

不能。Init Container 没有探针能力——探针（liveness/readiness/startup）只在普通容器上生效。Init Container 的成功判定只有一种：进程退出码为 0。如果需要对外部依赖做 readiness 检查（如等待数据库就绪），Init Container 里用 shell 脚本循环 curl 或 nc，成功后退出 0，失败后退出非零让 kubelet 重试。

### 追问 2：Pod 的 terminationGracePeriodSeconds 在 Deployment 滚动更新里起什么作用？

Deployment 的滚动更新在终止旧 Pod 之前，会先等新的 Pod Ready。旧 Pod 进入 Terminating 后，terminationGracePeriodSeconds 给它时间处理完进行中的请求。如果这个时间太短，旧 Pod 的请求可能被截断，客户端收到 502。通常建议把 terminationGracePeriodSeconds 设为 application drain time + 10 秒缓冲。

### 追问 3：preStop hook 里做了什么操作会导致 Pod 永远删不掉？

如果 preStop hook 执行一个永不返回的命令（如 `tail -f /dev/null` 或 curl 一个不存在的端点且没设超时），它会一直阻塞，直到 terminationGracePeriodSeconds 耗尽。宽限期一到，kubelet 发 SIGKILL。所以 Pod 最终还是会删掉，只是会卡在 Terminating 最多一个宽限期的时间。真正的问题出在 hook 本身的设计——preStop 逻辑应该轻量且有超时保护。

## 易错点

- 以为 SIGTERM 是即刻生效——应用如果没有注册信号处理器，默认行为取决于进程的 PID 1 实现，shell 作为 PID 1 不转发信号给子进程。
- 忘记 terminationGracePeriodSeconds 的预算包含 preStop 执行时间——preStop 耗时越长，留给应用的优雅关闭时间越短。
- 在 Init Container 里挂载 readiness 的概念——Init Container 只有"成功退出"一种成功标准。

## 相关命令 / 配置 / 示例

```yaml
# Init Container + 优雅终止完整示例
apiVersion: v1
kind: Pod
metadata:
  name: lifecycle-demo
spec:
  terminationGracePeriodSeconds: 90
  initContainers:
    - name: init-db
      image: busybox:1.36
      command:
        - sh
        - -c
        - |
          echo "Waiting for database..."
          until nc -z db-svc 5432; do sleep 1; done
          echo "Database is ready"
    - name: init-migration
      image: myapp:latest
      command: ["./migrate", "--up"]
  containers:
    - name: app
      image: myapp:latest
      ports:
        - containerPort: 8080
      lifecycle:
        preStop:
          exec:
            command: ["/bin/sh", "-c", "sleep 15"]  # 等待 iptables 更新
```

```bash
# 观察 Pod 删除过程
kubectl delete pod lifecycle-demo &
kubectl get pod lifecycle-demo -w   # 在另一个终端实时 watch

# 查看容器退出状态
kubectl describe pod lifecycle-demo | grep -A10 "Last State"
```
