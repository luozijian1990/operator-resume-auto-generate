# ArgoCD 应用状态异常或命名空间未创建时如何排障？

# 题目：ArgoCD 应用状态异常或命名空间未创建时如何排障？

## 面试官考察点

- 能否给出从外到内的排查链路：argocd app get 看整体状态和错误摘要 → argocd app diff 看期望与实际差异 → argocd app manifests 看渲染结果是否正确 → kubectl describe 看资源事件 → argocd-repo-server 和 argocd-application-controller 组件日志，每一步排查什么和怎么判断。
- 能否识别 namespace 未创建的三种常见原因和解决方案：destination namespace 不存在且没配 CreateNamespace=true；namespace 名拼写错误或与项目约束不匹配；目标集群上缺少创建 namespace 的 RBAC 权限。
- 能否排查应用卡在 Progressing 不变 Healthy 的典型场景：镜像拉取失败（ImagePullBackOff）、探针不通过（CrashLoopBackOff/readiness probe failing）、资源不足无法调度、CRD 未配自定义健康检查一直 Unknown 拖累整体。

## 回答思路

1. 先讲排查原则：从状态到错误、从聚合到明细。argocd app get 给出的是汇总状态（某个 resource 不 Healthy），argocd app diff 给出的是配置差异（为什么 OutOfSync），kubectl describe/logs 给出的是 Kubernetes 层面的实际故障原因（为什么 Pod 起不来）。
2. 再按典型故障模式分类：Unknown 状态→检查 repo 可达性和凭据；OutOfSync→看 diff 确认差异源；Degraded/Progressing→kubectl describe 找根因；Missing→资源被手动删除或从未成功创建。
3. 最后补充 namespace 创建的坑：CreateNamespace=true 只创建裸 namespace，不带你期望的 label/annotation（Istio 注入标签、PodSecurity 等级、ResourceQuota 绑定），更可控的做法是把 Namespace 对象显式写进 Git 清单。

## 标准答案

Application 指定 destination namespace 不代表 ArgoCD 一定会自动创建 namespace。若 Git 中没有 Namespace 对象，也没有 syncOptions: CreateNamespace=true，同步资源可能失败或 namespace 不存在。排障先看 app diff、sync events、controller 日志和资源事件。

应用异常时按层排查：仓库访问、revision、路径、渲染、目标集群凭据、namespace、RBAC、资源冲突、健康检查和 admission webhook。

## 简短回答

ArgoCD 应用异常的标准排查链：`argocd app get` 看状态和错误摘要 → `argocd app diff` 看配置差异 → `argocd app manifests` 看渲染结果 → `kubectl describe` 看资源事件 → `kubectl logs` 查 argo-repo-server/application-controller 组件日志。常见根因：repo 凭据过期、路径不存在或拼写错误、namespace 没创建且没配 CreateNamespace=true、RBAC 权限不足、webhook 注入失败或阻塞。应用卡 Progressing 通常是因为某个资源未变 Healthy——Deployment 副本不足、Job 未完成、或 CRD 没配健康检查一直 Unknown。

## 实战场景

某次新服务上线：开发建好环境仓目录并 push，ArgoCD 应用显示 Missing。排查过程：`argocd app get new-service` 显示 "namespace 'new-svc' not found"；检查 Application YAML 发现 syncOptions 没配 `CreateNamespace=true`，且 Git 中也没有 Namespace YAML。解决：在环境仓 `apps/new-service/` 下添加 `namespace.yaml` 显式声明 Namespace（带 Istio injection label 和 PodSecurity admission label），提交后 ArgoCD 自动同步创建 namespace 并部署所有资源。这个案例说明：依赖 CreateNamespace=true 虽然省事但 namespace 缺少必要 label 可能在后续引发其他问题，显式管理更安全。

## 常见追问

### 追问 1：ArgoCD 排障的常用命令和推荐排查顺序是什么？

推荐从外到内：argocd app get 看整体状态和错误信息 → argocd app diff 看期望与实际差异 → argocd app manifests 看渲染结果 → kubectl describe 看资源事件 → argocd-repo-server / argocd-application-controller 组件日志。常见根因是 repo 凭据过期、路径不存在、namespace 未创建、RBAC 不足或 webhook 阻塞。

### 追问 2：用 syncOptions: CreateNamespace=true 自动建 namespace，有什么副作用要注意？

自动创建的 namespace 不带你期望的 label/annotation——比如 Istio 注入标签、PodSecurity 等级、配额绑定可能都缺失，导致 Pod 起不来或不受策略约束。而且这个 namespace 由该 Application 隐式管理，删应用时行为容易混淆。更可控的做法是把 Namespace 对象显式写进 Git 清单，连同需要的 label 一起声明，让命名空间也是声明式、可审计的。

### 追问 3：应用一直卡在 Progressing 不变 Healthy，但资源看起来都创建了，怎么定位？

Progressing 卡住通常是某个资源始终没达到健康条件：Deployment 可用副本不足（镜像拉不动、探针失败、资源不够调度）、Job 没跑完、或自定义 CRD 没配健康检查一直 Unknown 拖住整体。定位顺序是 argocd app get 看是哪个资源不 Healthy → kubectl describe/logs 看该资源事件和 Pod 原因 → 若是 CRD 则补自定义 health check，否则 ArgoCD 会一直等下去。

## 易错点

- 回答"Namespace 创建问题与 ArgoCD 异常排障"时只背定义，没有落到生产约束。
- 把 ArgoCD 当构建工具。
- 手工改集群后不回写 Git。

## 相关命令 / 配置 / 示例

```yaml
# 显式管理 Namespace（带必要的 label）
apiVersion: v1
kind: Namespace
metadata:
  name: new-service
  labels:
    istio-injection: enabled
    pod-security.kubernetes.io/enforce: restricted
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: new-service
  namespace: new-service
  # ... 资源与 namespace 放在同一目录，ArgoCD 一次性创建
```
```bash
# ArgoCD 排障命令链
argocd app get new-service --show-params      # 状态 + 参数
argocd app diff new-service                    # 差异对比
argocd app manifests new-service | head -50    # 看渲染结果
kubectl -n new-service describe deploy         # K8s 层面事件
kubectl -n new-service get events --sort-by='.lastTimestamp'
```
