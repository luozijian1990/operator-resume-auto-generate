# StatefulSet、Job、CronJob 三者各自解决什么问题？它们的能力边界在哪里，什么场景下不能互相替代？

# 题目：StatefulSet、Job、CronJob 三者各自解决什么问题？它们的能力边界在哪里，什么场景下不能互相替代？

## 面试官考察点

- 能否用一句"业务形态"分别定义 StatefulSet、Job、CronJob 的核心价值。
- 是否理解 StatefulSet 的"有序"和"稳定身份"不是可选的特性，而是特定业务（如数据库集群）的硬需求。
- 能否说清如何从业务需求反推选型——什么时候用 Job 而不是 Deployment + Never restartPolicy。

## 回答思路

1. 分别定义三者：StatefulSet = 有身份 + 独立存储 + 有序；Job = 完成语义 + 重试 + 并行控制；CronJob = 定时触发 Job。
2. 用对比表说明能力边界：哪些能力是独有的、哪些看似重叠实际不同。
3. 给出选错的典型案例。

## 标准答案

StatefulSet 解决的是"每个 Pod 必须有独立且持久化的身份"。它的核心特性是三重稳定：网络身份稳定（DNS 名 `<pod>.<headless-svc>.<ns>.svc` 在 Pod 重建后不变）、存储身份稳定（每个 Pod 绑定独立 PVC，Pod 重建后重新挂相同的 PVC）、事件顺序稳定（创建 0→N-1 逐个来，删除 N-1→0 逐个走，滚动更新默认 N-1→0）。典型场景：ZooKeeper（需要固定的服务器 ID 和数据目录对应关系）、Kafka（broker ID 和数据分区绑定）、MySQL 主从复制（主节点必须先于从节点就绪）——这些场景如果把 Pod 随便替换、重命名，集群服务直接中断。

Job 解决的是"跑一次，要确保成功完成"。它的核心语义是"完成"而非"持续运行"。关键参数：`completions`（需要成功完成多少次）、`parallelism`（同时跑多少个 Pod）、`backoffLimit`（失败重试次数上限，默认 6）。Job 的 Pod exit 0 后不再重启（restartPolicy: OnFailure 或 Never），Pod 会保留在 Completed 状态供事后查看日志。Job 不支持滚动更新——如果你改了 Job template 想"更新"，需要创建新 Job。典型场景：数据库迁移、批量数据处理、报告生成。

CronJob 解决的是"按 crontab 定时触发 Job"。它在 Job 之上加了时间调度层。每到 cron 时间点，CronJob Controller 根据当前 JobTemplate 创建一个新的 Job 实例。关键配置：`schedule`（cron 五字段表达式，支持 `*/5 * * * *` 这类标准写法）、`concurrencyPolicy`（Allow=允许多 Job 并发、Forbid=如果上次没跑完跳过本次、Replace=取消上次跑新的）、`startingDeadlineSeconds`（到时间后多久没启动就放弃本次执行）、`successfulJobsHistoryLimit`/`failedJobsHistoryLimit`（保留历史数量，防 etcd 膨胀）。

三者不可互相替代的边界案例。StatefulSet 不能代替 Job——没有完成语义，Pod 会一直重跑。Job 不能代替 StatefulSet——Pod 没有固定身份和 PVC 绑定。CronJob 不能代替 Deployment + HPA——定时触发与按负载弹性扩缩是不同维度。Job 虽然可以用 `restartPolicy: OnFailure` 配合 `backoffLimit: 999` 近似"长期运行"，但它得不到滚动更新和副本管理能力。StatefulSet 配合 `restartPolicy: Always` 不能做"一次性数据库迁移"——它没有完成退出机制。

## 简短回答

StatefulSet：有身份（稳定 DNS+PVC+序号）、有序（逐个创建/删除），适合数据库/消息队列/Kafka/ZooKeeper。Job：完成语义（跑 N 次成功为止），支持并行和重试，Pod 完成即停，适合迁移/批处理。CronJob：定时触发 Job（cron 表达式），控制并发和历史保留，适合定时报表/清理任务。不可替代：StatefulSet 无完成语义、Job 无身份绑定、CronJob 无持续运行能力。

## 实战场景

团队用 Deployment 跑了一个数据库迁移任务——以 init container 执行 migration，业务容器 sleep infinity 维持 Pod 运行。问题是 restartPolicy: Always，每次 kubelet 认为容器"卡住了"就重启（实际上迁移只需要 5 分钟运行一次），导致迁移被重复执行。改为 Job，设置 `restartPolicy: OnFailure`，`completions: 1`，`backoffLimit: 3`，迁移成功一次后 Pod 变为 Completed 不再重启，问题解决。

## 常见追问

### 追问 1：StatefulSet 和 Deployment 都用 PVC 存储数据，为什么前者更合适？

Deployment 所有的 Pod 共用同一个 PVC（PVC template 不存在）。如果多个副本需要写同一个数据位置会产生冲突。StatefulSet 的 volumeClaimTemplates 为每个 Pod 自动创建独立 PVC——Pod-0 有 `data-mysql-0`，Pod-1 有 `data-mysql-1`——互不干扰。Deployment 无法做到"每个 Pod 一个独立的 PVC"，除非手工为每个 Pod 创建并手动维护对应关系。

### 追问 2：Job 的 `backoffLimit` 设为 0 和不设置有什么区别？

不设置默认值是 6。设为 0 意味着 Pod 失败一次后 Job 就停止重试，标记为 Failed。这是"不允许任何失败"的语义——适合"失败意味着数据有问题必须人工介入"的场景。默认 6 给了一定的自动重试容忍度。

### 追问 3：CronJob 的 `concurrencyPolicy: Replace` 有风险吗？

有。如果定时任务的执行时间不稳定——有时 5 分钟跑完有时 1 小时——Replace 策略可能在一个任务还在跑的时候中止它并启动新任务，导致不完整的数据处理或资源泄漏。生产上更安全的做法是 `Forbid`（跳过本次）或把 schedule 间隔设成大于最坏执行时间的 2 倍，配合 `startingDeadlineSeconds` 控制迟到任务的处理。

## 易错点

- Job 的 Pod exit 0 后 restartPolicy 为 OnFailure 不再重启——这是预期行为，不是 Pod 出了问题。
- CronJob 的 schedule 使用 UTC 时区，不是本地时区——定时比预期差 8 小时（中国）是时区问题。
- StatefulSet 删除时 PVC 不会自动清理——StS 删了但存储还在，长期积累产生计费。

## 相关命令 / 配置 / 示例

```yaml
# Job 数据库迁移示例
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migration
spec:
  completions: 1
  parallelism: 1
  backoffLimit: 3
  template:
    spec:
      restartPolicy: OnFailure
      containers:
        - name: migration
          image: myapp:migrate-v2
          command: ["./migrate", "--up"]

---
# CronJob 定时任务示例
apiVersion: batch/v1
kind: CronJob
metadata:
  name: daily-cleanup
spec:
  schedule: "0 3 * * *"         # 每天凌晨 3 点 UTC
  concurrencyPolicy: Forbid      # 上次没跑完就跳过
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: Never
          containers:
            - name: cleanup
              image: busybox:1.36
              command: ["sh", "-c", "echo cleaning up... && sleep 30"]
```

```bash
# Job 状态查看
kubectl get jobs -n <ns>
kubectl describe job <name> | grep -E "Completions|Parallelism|Backoff"
kubectl logs job/<name>                    # 看 Job Pod 日志
kubectl get pods -l job-name=<name>        # Job Pod 标签包含 job-name
```
