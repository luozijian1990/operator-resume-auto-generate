# 声明式管理和 kubectl exec 的工作机制怎么解释？

# 题目：声明式管理和 kubectl exec 的工作机制怎么解释？

## 面试官考察点

- 能否区分命令式和声明式管理，并说明声明式为何更适合生产。
- 是否理解 exec 的请求链路（API Server→kubelet→CRI）。
- 能否解读 `kubectl get rs` 这类输出，结合声明式理解副本管理。

## 回答思路

1. 对比命令式（create/edit/delete）和声明式（apply）。
2. 讲 exec 的链路和它的子资源本质。
3. 用 ReplicaSet 输出说明声明式副本管理。

## 标准答案

声明式 vs 命令式是两种管理范式。命令式是"告诉系统怎么做"：`kubectl create`、`kubectl run`、`kubectl edit`、`kubectl scale`，每条命令是一次具体动作，简单直接但难复现、难追溯、重复执行可能报"已存在"。声明式是"告诉系统要什么"：把期望状态写进 YAML，用 `kubectl apply -f`，系统计算当前态和期望态的差异并对齐。声明式可重复执行（幂等）、可版本管理、可 diff，天然适配 GitOps，所以生产首选。apply 还会记录 last-applied 注解用于三方合并，能识别你删掉的字段。

exec 的机制要说清它走的是 Pod 的 exec 子资源。`kubectl exec` 请求 API Server 的 `pods/exec` 子资源，API Server 先做认证、鉴权（需要 pods/exec 权限）、审计，再把请求转发到运行该 Pod 的节点 kubelet；连接用 SPDY/WebSocket 这类流式协议承载 stdin/stdout/stderr；kubelet 通过 CRI 让运行时在指定容器内执行命令，输出沿 kubelet→API Server→kubectl 原路返回。所以 exec 不需要 SSH 到节点，全程走 K8s API，且因为能进容器读密钥、改现场，权限很敏感，要用 RBAC 严格限制并开审计。

`kubectl get rs` 的输出体现声明式副本管理。它有 DESIRED（期望副本数）、CURRENT（当前已创建）、READY（已就绪）三列。三者一致说明状态收敛；DESIRED=3 但 READY=1 说明有副本起不来，要顺着去看 Pod 和 Events。ReplicaSet 通常由 Deployment 管理，你改 Deployment 的期望，它创建新 RS、调整新旧 RS 的副本数完成滚动，正是声明式调谐的体现。

## 简短回答

命令式（create/run/edit）告诉系统"怎么做"，难复现难追溯；声明式（apply）告诉系统"要什么"，幂等、可版本管理、适配 GitOps，生产首选。exec 走 Pod 的 pods/exec 子资源：API Server 认证鉴权审计后转发到节点 kubelet，kubelet 经 CRI 在容器内执行，流式返回，不依赖 SSH，权限敏感需 RBAC 限制。`kubectl get rs` 的 DESIRED/CURRENT/READY 三列体现声明式副本调谐是否收敛。

## 实战场景

团队把所有 manifest 放进 Git，用 `kubectl apply -f`（或 Argo CD）部署。某次有人手动 `kubectl edit` 改了线上 Deployment 的副本数，下次 apply 又被拉回 Git 里的值。这暴露了命令式临时改和声明式真相源的冲突——正确做法是改 Git 再 apply，让声明式期望保持唯一可信。

## 常见追问

### 追问 1：apply 和 create 的本质区别？

create 是命令式创建，对象已存在会报错，不维护期望差异。apply 是声明式对齐，不存在则创建、存在则按 YAML 做三方合并更新，幂等可重复跑，并通过 last-applied 注解识别字段增删。生产用 apply，一次性临时创建可用 create。

### 追问 2：exec 需要登录节点吗？为什么权限敏感？

不需要登节点，全程走 API Server 和 kubelet。敏感是因为它等价于"进容器执行任意命令"，能读环境变量、挂载的 Secret、配置文件甚至做破坏性操作。所以要用 RBAC 精确控制 pods/exec、开启审计，生产慎发给开发。

### 追问 3：`kubectl get rs` 看到旧 RS 副本数为 0 是怎么回事？

Deployment 滚动更新时会创建新 RS 并逐步把副本从旧 RS 挪到新 RS，结束后旧 RS 副本数变 0 但保留（用于回滚）。看到多个 RS、旧的为 0、新的为期望值，是正常的滚动历史，`kubectl rollout history` 可看版本。

## 易错点

- 生产用命令式临时改，绕过可追溯的声明式真相源。
- 以为 exec 要 SSH 节点，或忽略它需要独立的 pods/exec 权限。
- 看 `kubectl get rs` 只看 DESIRED，不对照 READY 判断是否收敛。

## 相关命令 / 配置 / 示例

```bash
kubectl apply -f deploy.yaml                  # 声明式：对齐到期望
kubectl diff -f deploy.yaml                    # 应用前看差异
kubectl get rs -l app=web                      # DESIRED/CURRENT/READY
kubectl auth can-i create pods/exec -n prod    # exec 权限校验
kubectl exec -it <pod> -- sh
```
