# 生产环境下如何排查控制器链路——从 RS 状态异常到 Deployment 命令链的完整排障路径？

# 题目：生产环境下如何排查控制器链路——从 RS 状态异常到 Deployment 命令链的完整排障路径？

## 面试官考察点

- 能否从 RS 状态异常（如 Pods Status 为 0）反推到 Deployment 或 kubelet 层面的根因。
- 是否知道如何用 describe 和 jsonpath 提取 RS 的 Pod 数量、镜像和就绪状态。
- 能否展示一条"从 deploy 到 rs 到 pod 到 events"的垂直排查链。

## 回答思路

1. 从 Deployment 的 UP-TO-DATE / AVAILABLE 列入手，向下钻取 RS。
2. 从 RS 的 Pods Status 和 Events 判断问题是"Pod 没创建"还是"Pod 创建了但不 Ready"。
3. 串一条从 Deployment 到 kubelet 的完整排查链。

## 标准答案

控制器链路的排查遵循"从上往下钻取"的原则。

第一层：Deployment。`kubectl get deploy <name>` 看四列——DESIRED 是目标副本数，CURRENT 是 RS 已创建的 Pod 数（正在跑或正在创建），UP-TO-DATE 是更新到最新 template 的 Pod 数，AVAILABLE 是 ready 且过了 minReadySeconds 的 Pod 数。AVAILABLE < DESIRED 说明有 Pod 不可用。`kubectl describe deploy <name>` 看 Conditions 部分——`Available: False` 带 Reason 会说明为什么（MinimumReplicasUnavailable 通常因为 Pod 启动失败或滚动更新中）。

第二层：RS。`kubectl get rs -l app=<name> --sort-by=.metadata.creationTimestamp` 看新旧 RS 的副本分布。`kubectl describe rs <name>` 看三部分：Pods Status（当前管理的 Pod 数/Ready 数）、Replicas（Desired/Current/Ready）、Events（控制器操作日志）。如果 Pods Status 显示 0 Running，说明 Pod 根本没起来——问题在 Pod 创建阶段。如果 Running 数量对但 Ready 少，问题在 readiness。

第三层：Pod。`kubectl get pods -l app=<name>` 看每个 Pod 的 STATUS。取一个不正常 Pod 的 name，`kubectl describe pod <name>` 看 Events、State、Conditions。如果是 ImagePullBackOff → 镜像问题；CrashLoopBackOff → 应用启动失败（看 logs --previous）；Pending → 调度/资源问题。

第四层：集群事件流。`kubectl get events --sort-by='.lastTimestamp' -n <ns> | head -50` 能跨对象看到全局事件——比如 ResourceQuota 拒绝创建 Pod 会在事件流中出现。

RS 特定信息提取：`kubectl describe rs <name> | grep -i image` 看镜像版本；`kubectl describe rs <name> | grep -i "Pods Status"` 看 Pod 就绪情况；`kubectl get rs <name> -o jsonpath='{.status.conditions}'` 看 RS 级别的 conditions（如 ReplicaFailure——如果为 True 说明有副本创建失败）。

## 简短回答

从上往下钻取：Deploy（DESIRED/CURRENT/UP-TO-DATE/AVAILABLE，看哪些列不一致）→ RS（Pods Status 看 Pod 是否创建，Events 看控制器动作）→ Pod（describe + events + logs 看具体失败原因）→ 集群 events 全局视角。RS 特定提取：`describe rs | grep -i image` 看镜像，`grep "Pods Status"` 看 Pod 就绪情况，`{.status.conditions}` 看 RS 级故障标记。

## 实战场景

告警显示 Deployment 的 AVAILABLE 为 0 但 DESIRED 是 5。排查链路：`kubectl get deploy` → AVAILABLE=0, UP-TO-DATE=5（新 Pod template 已全部下发）。`kubectl get rs` → 只有一个 RS，DESIRED=5, CURRENT=5, READY=0。说明 RS 创建了 5 个 Pod 但没一个 readiness 通过。`kubectl get pods -l app=api` → 5 个 Pod STATUS 全是 Running 但 READY=0/1。`kubectl describe pod <name>` → Events: `Readiness probe failed: connection refused`。exec 进容器 curl localhost:8080/ready 也拒绝连接——原来是新版本把 readiness 端口从 8080 改成了 9090 但 YAML 没更新。修复 Deployment template 中 readiness 端口后 Pod 重新滚动，全部 Ready。

## 常见追问

### 追问 1：RS 的 `status.conditions` 中 ReplicaFailure 为 True 意味着什么？

意味着 RS Controller 在尝试创建或删除 Pod 时失败了——可能是 ApiServer 拒绝（如配额耗尽、RBAC 不足）、CRI 错误、或控制器本身异常。ReplicaFailure 是一个聚合信号，具体原因要去 RS Events 看。ReplicaFailure 出现时 RS 不会停止工作——它会在下一轮调谐中继续尝试。

### 追问 2：怎么快速判断 RS 的 Pod 是新创建的是否存在未解决的故障？

`kubectl describe rs <name> | grep -A50 "Events"` 如果看到大量 `(combined from similar events): Error creating: ...` 说明持续出错。对比创建时间戳判断是偶发还是持续。配合 `kubectl get rs <name> -o yaml | grep -A20 status` 看 Replicas/Conditions 字段。

### 追问 3：Deployment 删除后旧 RS 为什么还在？

Deployment 的 `spec.revisionHistoryLimit` 设为非 0——旧 RS（replicas=0 的）被保留作为回滚历史。如果 revisionHistoryLimit=10，最多保留 10 个旧 RS。这些 replicas=0 的 RS 不消耗 Pod 资源但占用 etcd 存储。可以用 `kubectl delete rs <old-rs>` 手动清除非历史需要的 RS。

## 易错点

- 只看 Deployment 的 AVAILABLE 而忽略 RS 层面的 READY 计数——两者有延时，RS 的 READY 更即时。
- RS 的 CURRENT 包含所有状态的 Pod——Running、Pending、甚至 Terminating 的都算。不要以为 CURRENT=5 就有 5 个可用 Pod。
- 忽略 RS conditions 的 ReplicaFailure 信号——这是"有东西出错了"的明确标志。

## 相关命令 / 配置 / 示例

```bash
# 垂直排查链（Deploy → RS → Pod → Events）
echo "=== Deployment ==="
kubectl get deploy api -n prod && kubectl describe deploy api -n prod | grep -A10 "Conditions"
echo "=== ReplicaSets ==="
kubectl get rs -l app=api -n prod --sort-by=.metadata.creationTimestamp
echo "=== RS Pods Status ==="
kubectl describe rs <rs-name> -n prod | grep -E "Pods Status|Image|Replicas|Conditions"
echo "=== Pods ==="
kubectl get pods -l app=api -n prod -o wide
echo "=== Bad Pod Details ==="
kubectl describe pod <bad-pod> -n prod | tail -30
echo "=== Recent Events ==="
kubectl get events -n prod --sort-by='.lastTimestamp' | head -20
```
