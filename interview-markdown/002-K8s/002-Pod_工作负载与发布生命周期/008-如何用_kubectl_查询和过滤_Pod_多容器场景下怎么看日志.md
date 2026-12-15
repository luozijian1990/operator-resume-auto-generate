# 如何用 kubectl 查询和过滤 Pod，多容器场景下怎么看日志？

# 题目：如何用 kubectl 查询和过滤 Pod，多容器场景下怎么看日志？

## 面试官考察点

- 能否熟练组合标签选择器、字段选择器和 jsonpath 做精准过滤。
- 是否知道多容器 Pod 的 kubectl logs 必须加 `-c`。
- 能否给出实用的分页、follow 和 multi-container 日志查看策略。

## 回答思路

1. 先覆盖标签过滤（`-l`）和字段过滤（`--field-selector`）的组合用法。
2. 展开 jsonpath 和 go-template 做自定义输出。
3. 多容器日志：`-c` 指定、`--all-containers` 全量、`--previous` 看历史。

## 标准答案

kubectl 查询 Pod 有三个层次的过滤能力。第一层，标签选择器 `-l`：支持等式（`app=nginx`）和集合式（`app in (nginx,apache)`、`env notin (prod)`、`tier` 存在性检查）。第二层，字段选择器 `--field-selector`：按字段精确过滤——`status.phase=Running`、`spec.nodeName=worker-1`、`metadata.namespace=prod`。字段选择器的缺点是支持的字段有限（由 ApiServer 的字段索引配置决定），不如标签灵活。第三层，jsonpath 输出后再用外部工具（jq、awk）做二次过滤：`kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name}{"\\t"}{.status.phase}{"\\n"}{end}'`。

高级过滤组合示例：找出所有非 Running 的 Pod 并按重启次数排序——`kubectl get pods -A --field-selector status.phase!=Running -o json | jq -r '.items[] | "\(.metadata.namespace)/\(.metadata.name) \(.status.containerStatuses[0].restartCount)"' | sort -k2 -nr`。

多容器 Pod 的日志查看有三个关键规则。一，Pod 内只有一个容器时 `-c` 可选，kubectl logs 自动取唯一的容器。二，Pod 内有多个容器时 `-c` 必选，不指定直接报错 `a container name must be specified`，不会自动猜测。三，容器有重启历史时用 `--previous`（简写 `-p`）查看上一个退出实例的日志——这是 CrashLoopBackOff 排障的关键命令，当前运行的容器可能还没来得及输出错误信息就退出了，真正的错误在 previous 里。`--all-containers=true` 可以一次性输出 Pod 内所有容器的日志（带容器名前缀），适合快速扫一遍，但深排时还是逐个细看更清晰。

`--tail` 和 `--since` 控制时间范围，`-f`（follow）做实时跟踪。生产排查的常见模式：先用 `--tail=200` 看最近日志快速判断，再 `--since=5m` 限定时窗找出事发时的日志，最后 `-f` 实时观察复现。

## 简短回答

标签过滤 `-l app=nginx` 或 `app in (a,b)`；字段过滤 `--field-selector status.phase=Running`；jsonpath `-o jsonpath='{.items[*].metadata.name}'`。多容器日志：单容器省略 `-c`，多容器必须 `kubectl logs <pod> -c <container>`。查崩溃原因用 `--previous` 看上一个容器实例的日志。组合 `--tail`/`--since`/`-f` 做时间窗控制。

## 实战场景

生产告警：某 Deployment 的三个 Pod 中有一个反复重启（RESTARTS=15）。`kubectl logs <pod>` 显示当前容器刚启动没有错误日志。`kubectl logs <pod> --previous` 拿到上一个实例退出的日志，发现是 OOMKilled——应用处理某个大数据请求时内存超限。`kubectl describe pod` 确认 Last State 的 Reason 是 OOMKilled，Exit Code 是 137。根因是 memory limit 太小。修复：调大 limit 并加了 HPA 预热策略。

## 常见追问

### 追问 1：`kubectl logs --all-containers` 和逐个 `-c` 查有什么区别？

`--all-containers` 方便但信息混杂——所有容器的日志混在一起，只有容器名前缀区分。适合快速扫确认"有没有哪个容器报错"。深排还是逐个 `-c` 好，因为日志量不同时一个容器的日志可能淹没另一个，且 `-f` 跟踪时 `--all-containers` 交错输出很难读。`--all-containers` 也不能和 `--previous` 同时用。

### 追问 2：怎么查已删除 Pod 的日志？

如果 Pod 已经删除，日志就没了——日志存储跟随容器的 stdout/stderr，Pod 删除后容器被清理，日志随之消失。除非部署了集中式日志系统（ELK/Loki）。如果日志还在节点上（取决于 kubelet 的日志轮转配置），可以通过 `journalctl -u kubelet | grep <pod-uid>` 或 `/var/log/pods/` 路径下按 Pod UID 查找残留文件，但不能依赖。

### 追问 3：标签过滤和字段过滤的性能有区别吗？

字段过滤走 ApiServer 的索引，通常比标签过滤更快（尤其是在大量对象时），但支持的字段有限。标签过滤走 etcd 的范围查询，支持任意标签但最终一致性下可能略有延迟。生产里优先用标签过滤因为它灵活，需要精确过滤（如按节点名）时用字段过滤最直接。

## 易错点

- 多容器 Pod 直接 `kubectl logs` 报错就以为 Pod 有问题——实际只是需要 `-c`，先 `kubectl get pod -o jsonpath='{.spec.containers[*].name}'` 拿到容器名。
- 忘记 `--previous` 的存在，盯着 Running 容器的空日志迷惑——崩溃错误在上一个实例里。
- 忽略 `--tail` 的参数行为：`--tail=0` 输出 0 行，`--tail=-1` 输出全部（有些版本可能报错）。

## 相关命令 / 配置 / 示例

```bash
# 标签过滤：多种姿势
kubectl get pods -l 'app in (nginx,apache),env!=prod'
kubectl get pods -l 'tier' # 有 tier 标签的所有 Pod

# 字段过滤：按状态、节点
kubectl get pods -A --field-selector status.phase=Running
kubectl get pods -A --field-selector spec.nodeName=worker-1

# jsonpath 自定义输出
kubectl get pods -o jsonpath='{range .items[?(@.status.phase!="Running")]}{.metadata.name}{" "}{.status.phase}{"\n"}{end}'

# 多容器日志
kubectl logs <pod> -c <container> --tail=200
kubectl logs <pod> --all-containers --since=5m
kubectl logs <pod> -c <container> --previous  # 上一个崩溃实例

# 交互式选择容器
kubectl logs <pod> -c $(kubectl get pod <pod> -o jsonpath='{.spec.containers[0].name}')
```
