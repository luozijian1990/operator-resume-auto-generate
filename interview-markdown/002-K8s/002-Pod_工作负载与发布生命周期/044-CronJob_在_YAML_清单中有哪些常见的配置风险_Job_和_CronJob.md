# CronJob 在 YAML 清单中有哪些常见的配置风险？Job 和 CronJob 的差异如何指导批处理工作负载的选型？

# 题目：CronJob 在 YAML 清单中有哪些常见的配置风险？Job 和 CronJob 的差异如何指导批处理工作负载的选型？

## 面试官考察点

- 能否识别 CronJob YAML 中的高风险配置：`concurrencyPolicy: Allow` 导致并行堆积、`failedJobsHistoryLimit: 0` 丢失故障记录、schedule 格式错误。
- 是否理解 Job 和 CronJob 的"运行模式"差异：Job 手动触发一次、CronJob 定时自动触发。
- 能否给出一套选择流程：任务需要运行几次？是否需要定时？是否需要手动参数？

## 回答思路

1. CronJob 常见配置风险四则，每则配一个真实事故案例。
2. Job vs CronJob 的选型决策树。
3. 批处理工作负载的通用配置规范。

## 标准答案

CronJob YAML 中有四个常见的配置风险点，每个都曾在生产环境中引发事故。

风险一：`concurrencyPolicy: Allow` 配合执行时间不稳定的任务。默认值是 Allow——如果定时任务有时候 1 分钟跑完有时候 30 分钟，Allow 策略会造成多个 Job 实例同时运行。这些并行实例可能争抢数据库锁、写重复数据、耗尽连接池。修复：对执行时间不可预测的任务用 `Forbid` 或调大 schedule 间隔。

风险二：`failedJobsHistoryLimit` 和 `successfulJobsHistoryLimit` 设太大。默认 successfulJobsHistoryLimit=3、failedJobsHistoryLimit=1 是比较合理的。有人设为 0 想"保持整洁"——但这会导致 Job 和 Pod 完成后立即被清理，无法查看日志和排查历史故障。有人设太大（如 1000）——高频 CronJob（`*/1 * * * *`）一天产生 1440 个 Job，保留 1000 个很快占满 etcd 存储。建议高频任务设 1-3，低频任务设 3-10。

风险三：schedule 不合法或语义误解。`* * * * *` 每分钟一次——如果你以为"每分钟一次"很轻松，但实际上高频 CronJob 对 CronJob Controller 和 etcd 有持续压力。CronJob 不支持秒级精度。`0 0 31 2 *` 这个只在 2 月 31 日触发……永远不会触发。schedule 字段写错不会报错——CronJob Controller 解析不了时会静默不调度。

风险四：`startingDeadlineSeconds` 没设置。如果 CronJob Controller 挂了 30 分钟，恢复后所有错过的调度时间点的 Job 会集中爆发（除非设置 startingDeadlineSeconds 限制"超过多久就放弃"）。没设 deadline 的结果是 Controller 恢复后密集创建积压 Job——打爆集群。

Job vs CronJob 选型：如果任务是"跑一次就完"→ Job；如果任务是"每天/每小时/每分钟重复跑"→ CronJob。需要手动传参数或触发时机不固定（比如人工触发数据导出）→ Job 配合 CI/CD 或手动 `kubectl create job --from=cronjob/<name>`。需要长时间运行但支持中断恢复的批处理 → 考虑 Job 的 parallelism 分片而非 CronJob 重复触发。

## 简短回答

四个风险：concurrencyPolicy=Allow 且任务执行时间不定导致并行堆积；jobHistoryLimit 设太大（etcd 膨胀）或太小（丢日志）；schedule 格式错误静默失败（0 0 31 2 * 永不触发）；startingDeadlineSeconds 未设导致 Controller 恢复后积压任务爆发。选型：一次跑完 → Job；定时重复 → CronJob；手动触发 → Job（或 `kubectl create job --from=cronjob`）。

## 实战场景

一个数据清洗 CronJob 设了 `concurrencyPolicy: Allow`，正常情况下 3 分钟跑完，但某天数据量突然大了 10 倍跑了 30 分钟。在它还没跑完的期间，schedule 又触发了 4 次新 Job（每 5 分钟一次），5 个清洗实例同时运行，在数据库里产生了大量死锁且重复写入了脏数据。修复：concurrencyPolicy 改为 Forbid，同时给 schedule 加了 `startingDeadlineSeconds: 240`，超过 4 分钟还没启动的 Job 自动跳过。另外给 Job 加了 activeDeadlineSeconds=600，一个实例跑超过 10 分钟自动终止。

## 常见追问

### 追问 1：怎么让 CronJob 只跑一次（临时触发）？

`kubectl create job <manual-name> --from=cronjob/<cronjob-name> -n <ns>` 会根据 CronJob 的 jobTemplate 创建一个独立的 Job 实例，不受 CronJob schedule 控制。跑完后这个 Job 独立存在，不会被 CronJob 的 history limit 清理影响。

### 追问 2：CronJob 的 Pod 怎么查看日志？

CronJob 创建的 Job 创建的 Pod 命名格式为 `<cronjob-name>-<job-timestamp>-<random>`。`kubectl get jobs -l cronjob=<name>` 找到 Job → `kubectl get pods -l job-name=<job>` 找到 Pod → `kubectl logs <pod>`。如果 Job 和 Pod 已被 history limit 清理，日志丢失。

### 追问 3：Job 的 Parallelism 和 Completions 是什么关系？

Completions 是需要成功完成的 Pod 总数，Parallelism 是同时运行的 Pod 数上限。例如 completions=10、parallelism=3——同时最多跑 3 个 Pod，当一个成功退出后释放一个槽位跑下一个，直到 10 个全部成功。completions 不设（为 0）且 parallelism 设了值——除了没有完成上限外基本就是"并发跑着玩"的语义。

## 易错点

- schedule 写 UTC 时间但以为是自己本地时间——中国时区 UTC+8。
- `concurrencyPolicy` 不设以为默认是 Forbid——实际是 Allow。
- 高频 CronJob 忘了限 history limit——导致 etcd 中堆积数千个已完成的 Job 和 Pod。

## 相关命令 / 配置 / 示例

```yaml
# 生产安全的 CronJob 配置
apiVersion: batch/v1
kind: CronJob
metadata:
  name: report-gen
spec:
  schedule: "0 2 * * *"
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 300
  successfulJobsHistoryLimit: 5
  failedJobsHistoryLimit: 3
  jobTemplate:
    spec:
      activeDeadlineSeconds: 900
      backoffLimit: 3
      template:
        spec:
          restartPolicy: OnFailure
          containers:
            - name: reporter
              image: myapp:latest
```

```bash
# CronJob 排障
kubectl get cronjob -A
kubectl describe cronjob <name> -n <ns> | grep -E "Schedule|Suspend|Last"
kubectl get jobs -n <ns> --sort-by=.metadata.creationTimestamp | grep <cronjob-name>

# 手动触发
kubectl create job manual-run --from=cronjob/<name> -n <ns>
```
