# 如何查询和切换 Namespace，并理解它不等于网络隔离？

# 题目：如何查询和切换 Namespace，并理解它不等于网络隔离？

## 面试官考察点

- 是否掌握查询命名空间、切换默认命名空间的操作。
- 能否再次明确"命名空间有作用域但不隔离"这一要点。
- 能否说出 -n、--all-namespaces 等查询用法的差别。

## 回答思路

1. 给出查询和切换命名空间的命令。
2. 强调"提供范围但不隔离"的官方表述含义。
3. 讲跨命名空间查询的实操技巧。

## 标准答案

操作层面，查询命名空间用 `kubectl get namespaces`（简写 `kubectl get ns`）。看某命名空间的资源用 `-n <ns>`，看全集群所有命名空间用 `-A`/`--all-namespaces`。每条命令都带 `-n` 很烦，可以把当前 context 的默认命名空间切过去：`kubectl config set-context --current --namespace=<ns>`，之后不带 `-n` 就默认操作这个命名空间。确认当前默认命名空间可以看 `kubectl config view --minify | grep namespace`，或用 kubens 这类工具快速切换。

官方对命名空间有一句精准表述："namespace 为资源提供范围（scope），但不隔离它们（don't isolate）。"这正是这道题的核心：命名空间给资源一个作用域——名字在命名空间内唯一、可作为 RBAC 和配额的边界——但它不提供网络隔离，也不是安全沙箱。不同命名空间的 Pod 默认仍能互相通信（K8s 扁平网络模型要求 Pod 全互通），要切断必须用 NetworkPolicy。把"有作用域"误读成"被隔离"，是最常见的认知错误。

跨命名空间查询的实操技巧：`kubectl get pods -A` 看全局；`kubectl get pods -A -l app=web` 全局按标签筛；定位某资源属于哪个命名空间用 `kubectl get <resource> -A | grep <name>`。访问其他命名空间的服务要用带命名空间的 DNS（`svc.ns.svc.cluster.local`），不能只用服务名。理解"范围而非隔离"，才能既正确地组织资源，又不至于误以为隔离已经做到位。

## 简短回答

查询：`kubectl get ns`；看某命名空间加 `-n`，看全部加 `-A`。切默认命名空间：`kubectl config set-context --current --namespace=<ns>`。核心认知是官方那句"命名空间提供范围但不隔离"——它让名字在范围内唯一、可作 RBAC/配额边界，但默认不隔离网络，跨命名空间 Pod 仍互通，要隔离得用 NetworkPolicy。跨命名空间访问服务要用带命名空间的完整 DNS。

## 实战场景

新接手一个集群，想快速摸清有哪些命名空间、各自跑了什么。先 `kubectl get ns` 看分区，再 `kubectl get pods -A -o wide` 总览全局工作负载分布，最后把默认命名空间切到自己负责的那个，避免后续命令误打到别处。这套查询+切换是上手任何集群的第一步。

## 常见追问

### 追问 1：-n 和 -A 不写会默认查哪？

不写命名空间参数时，namespaced 资源默认查当前 context 设定的命名空间（通常是 default，除非你切过）。所以"我明明创建了 Pod 却 get 不到"常常是当前默认命名空间和资源所在命名空间不一致。

### 追问 2：怎么列出所有非命名空间（集群级）资源？

`kubectl api-resources --namespaced=false` 列出所有集群级资源类型（Node、PV、ClusterRole、Namespace 本身、CRD 等）。这类资源不受 `-n` 影响，`-A` 对它们也无意义。

### 追问 3：切了默认命名空间会影响别的终端吗？

会影响共享同一 kubeconfig 的所有 kubectl 调用，因为它改的是 kubeconfig 里 context 的 namespace 字段。如果想只对当前会话生效，可用工具或临时 `--namespace` 参数，避免改全局配置影响其他窗口。

## 易错点

- 把"提供范围"误读成"网络隔离"。
- get 不到资源不检查当前默认命名空间是否对。
- 跨命名空间访问服务只写服务名，不带命名空间 DNS。

## 相关命令 / 配置 / 示例

```bash
kubectl get ns
kubectl get pods -A -o wide                   # 全集群总览
kubectl config set-context --current --namespace=team-a
kubectl config view --minify | grep namespace # 确认当前默认命名空间
kubectl api-resources --namespaced=false      # 集群级资源
```
