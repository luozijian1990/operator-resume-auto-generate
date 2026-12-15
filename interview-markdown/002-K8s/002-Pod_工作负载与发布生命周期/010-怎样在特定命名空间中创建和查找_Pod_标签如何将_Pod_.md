# 怎样在特定命名空间中创建和查找 Pod，标签如何将 Pod 和 Service 联动？

# 题目：怎样在特定命名空间中创建和查找 Pod，标签如何将 Pod 和 Service 联动？

## 面试官考察点

- 能否在创建 Pod 前确认命名空间存在、如何创建命名空间、如何在特定命名空间操作。
- 是否理解 Service 的标签选择器是"反向查找"Pod 的机制，以及 label 的 key-value 必须是精确匹配。
- 能否用 `--show-labels`、`-l` 和 `--expose` 把 Pod 创建到 Service 联动的全链条操作出来。

## 回答思路

1. 先确认命名空间存在或创建，然后在该命名空间中创建 Pod。
2. 讲 Service selector 的工作原理：selector 里的每个 key=value 必须都在 Pod labels 中存在且匹配。
3. 完整操作链：创建 ns → 创建 Pod 带特定 labels → 创建 Service 或 expose → 验证 endpoints。

## 标准答案

命名空间是 K8s 中资源隔离的基本单位。创建前应先确认：`kubectl get ns <name>`。如果不存在，`kubectl create ns <name>`。在特定命名空间操作的所有 kubectl 命令都需要加 `-n <name>`，或者先 `kubectl config set-context --current --namespace=<name>` 切换默认命名空间——要注意切换影响的是所有后续命令，排查时如果忘记切换可能导致"创建了但找不到"的困惑。

在指定命名空间中创建 Pod 有多种方式。最简洁的：`kubectl run <pod> --image=<img> -n <ns>`，这会同时设置 Pod 的 `run=<pod>` 标签（在 v1.18+ 中行为是创建 Pod，老版本可能创建 Deployment，取决于 kubectl 版本——生产应明确用 `kubectl create deployment` 或 YAML）。用 YAML 创建时：`kubectl apply -f pod.yaml -n <ns>`，YAML 中的 metadata.namespace 和命令行的 -n 参数冲突时以后者为准。

标签将 Pod 和 Service 联动的机制是"选择器匹配"，不是"名称绑定"。Service 的 spec.selector 定义了一个 label query，kube-proxy（或 endpoints controller）持续扫描所有 Pod，把 labels 匹配 selector 的 Pod IP + port 填入 Service 的 Endpoints 对象。匹配规则是 AND——selector 中所有 key=value 对都必须出现在 Pod labels 中。例如 Service selector 写 `{app: web, tier: frontend}`，Pod 必须有 `app=web` 和 `tier=frontend` 两个标签才被纳入后端。

全链条操作：`kubectl create ns demo` → `kubectl run nginx --image=nginx --labels="app=web,tier=frontend" -n demo` → `kubectl expose pod nginx --port=80 --target-port=80 -n demo` 或 `kubectl create service clusterip nginx-svc --tcp=80:80 -n demo` 后手动编辑 selector。验证：`kubectl get endpoints nginx-svc -n demo` 应该有一个 IP 在列表中。如果为空，三步排查：`kubectl get pod --show-labels -n demo` 确认标签、`kubectl describe svc nginx-svc -n demo` 确认 selector、对比两者是否匹配。

## 简短回答

先确认命名空间 `kubectl get ns`，不存在则 `kubectl create ns`。创建 Pod 用 `kubectl run <name> --image=<img> -n <ns>` 或 `apply -f pod.yaml -n <ns>`。Service 通过 selector 匹配 Pod labels（AND 逻辑），匹配的 Pod IP 填入 Endpoints。验证联动看 `kubectl get endpoints <svc> -n <ns>`——为空说明 selector 和 labels 不匹配或 readiness 没通过。

## 实战场景

新服务上线后执行 `kubectl get endpoints api-svc -n prod` 发现为空。排查：`kubectl get pods -n prod --show-labels` 看到 Pod 有 `app: api-server`，但 `kubectl describe svc api-svc -n prod` 显示 selector 是 `app: api`。原因是 YAML 复制粘贴后只改了 Service 名字忘记改 selector。修改 Service selector 为 `app: api-server`，重新 apply 后 Endpoints 立即出现，流量恢复。

## 常见追问

### 追问 1：标签选择器的大小写敏感吗？

区分。`app=Web` 和 `app=web` 是两个不同的标签值。标签的 key 和 value 都大小写敏感。生产上建议统一用小写，避免大小写不一致导致的匹配失败。

### 追问 2：Service 能跨命名空间选择 Pod 吗？

不能。Service 只能选择同命名空间内的 Pod。这是有意设计的安全边界——防止一个命名空间的服务意外将流量路由到另一个命名空间的 Pod。如果需要跨命名空间访问，在调用方的 Pod 中使用 `<service>.<namespace>.svc.cluster.local` 格式的 DNS 名。

### 追问 3：一个 Pod 可以被多个 Service 选中吗？

可以。Pod 的 labels 可以同时匹配多个 Service 的 selector，一个 Pod 可以同时是多个 Service 的后端。例如一个 Pod 既有 `app=web` 标签匹配面向外部的 LoadBalancer Service，也有 `version=v2` 标签匹配面向金丝雀流量的 Service。只要 labels 对上就能被选中。

## 易错点

- 创建资源时忘记指定 `-n`，资源跑到 default 命名空间——排查时在目标 namespace 找不到，怀疑创建失败。
- 先切换 context namespace 后忘记切回来，后续操作全部跑错命名空间——排查时以为资源丢了。
- Service selector 写错但 `kubectl get svc` 显示正常（因为 Service 创建不要求 selector 匹配即有结果），直到发现无流量才去查 endpoints。

## 相关命令 / 配置 / 示例

```bash
# 命名空间操作
kubectl create ns dev
kubectl get ns
kubectl config set-context --current --namespace=dev  # 切换默认 ns（注意全局影响）

# 在特定命名空间创建带标签的 Pod
kubectl run web --image=nginx --labels="app=web,tier=frontend" -n dev

# Service 与 Pod 联动验证全链条
kubectl expose pod web --port=80 --target-port=80 --name=web-svc -n dev
kubectl get endpoints web-svc -n dev                        # 应有 IP
kubectl get pod web -n dev --show-labels                    # 看 Pod 标签
kubectl describe svc web-svc -n dev | grep Selector          # 看 Service selector

# 如果 Endpoints 为空，检查 selector 和 labels 对齐
diff <(kubectl get pod web -n dev -o jsonpath='{.metadata.labels}') \
     <(kubectl get svc web-svc -n dev -o jsonpath='{.spec.selector}')
```
