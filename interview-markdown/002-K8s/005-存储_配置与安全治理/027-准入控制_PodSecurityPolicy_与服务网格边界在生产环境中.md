# 准入控制、PodSecurityPolicy 与服务网格边界在生产环境中怎么区分？

# 题目：准入控制、PodSecurityPolicy 与服务网格边界在生产环境中怎么区分？

## 面试官考察点

- 能否讲清 K8s 准入控制链的完整流程：认证 -> 鉴权 -> Mutating Admission -> Schema Validation -> Validating Admission -> 持久化。
- 是否理解 Mutating Webhook 和 Validating Webhook 的区别和使用场景，以及它们为什么按这个顺序执行。
- 能否准确区分准入控制（K8s 原生资源校验）和服务网格（应用层流量管理）的技术边界——它们不冲突但解决不同问题。

## 回答思路

1. 先画 API请求的完整准入链——从认证到持久化的顺序，说明每个阶段做什么。
2. 用 sidecar 注入这个典型场景讲 Mutating Webhook：Istio 的 sidecar injector 怎么在 Pod 创建前修改 Pod spec。
3. 用 PSP/PSA 的演进讲准入控制在安全合规中的角色，然后明确区分"安全准入"和"流量治理"不是一回事。

## 标准答案

K8s API Server 处理每个请求时都经过一条固定的准入链。第一步：认证（Authentication）——你是谁？证书、Token、OIDC 等方式确定请求者身份。第二步：鉴权（Authorization）——你能做什么？RBAC 检查请求者对目标资源的操作权限。第三步：Mutating Admission——准入变更阶段。注册的 MutatingWebhook 按顺序被调用，它们可以修改请求对象。经典的例子：Istio sidecar injector 在 Pod spec 中注入 envoy proxy sidecar 容器；Kyverno 自动给 Pod 加 resource limits；cert-manager 自动给 Ingress 加 TLS 配置。第四步：Schema Validation——API Server 验证对象是否合法（必填字段、类型检查等）。第五步：Validating Admission——准入校验阶段。注册的 ValidatingWebhook 被调用，它们可以拒绝请求但不能修改对象。Gatekeeper 的 Constraints、PSA 的策略检查、自定义准入规则都在这个环节。第六步：持久化——通过所有检查后写入 etcd。

顺序很重要：Mutating 在 Validating 之前，这样 Validating 看到的是"最终版本"——所有注入、补全、默认值设置都已完成。如果顺序反了，Validating 可能通过了一个没有 sidecar 的 Pod，然后 Mutating 又注入 sidecar 改变了它——这会导致 Validating 的校验可能失效。

准入控制和服务网格是不同层次的技术。准入控制关注的是"资源对象在创建/更新时是否符合规范"——是 K8s API 层的门禁。服务网格（Istio/Linkerd/Consul Connect）关注的是"服务间通信的安全和可观测"——通过 sidecar proxy 做 mTLS、流量路由、熔断、遥测。两者的交叉点：服务网格的 sidecar 注入通常通过 MutatingWebhook 实现（这是准入控制），注入后 Pod 的流量就经过 sidecar 代理（这是服务网格）。但它们的职责有清楚边界——准入控制不管理网络流量，服务网格不校验 YAML 合规性。

PodSecurityPolicy 已经废弃，它的角色被 Pod Security Admission（PSA）和外部策略引擎（Gatekeeper、Kyverno）取代。PSP 的问题在于：它是全集群的、权限检查模型复杂、在 1.25 中被完全移除。PSA 内置于 API Server 中，通过 namespace 标签配置，更简单但不够灵活。需要更细粒度策略时用 ValidatingAdmissionPolicy（1.26+ beta）或者 Gatekeeper/Kyverno。

## 简短回答

准入链顺序：认证 -> 鉴权 -> Mutating Webhook（修改对象，如 sidecar 注入） -> Schema 校验 -> Validating Webhook（拒绝不合规对象，如 Gatekeeper） -> 持久化。准入控制是 API 层的资源合规门禁，服务网格是应用层流量管理——不同层次。PSP 已废弃，由 PSA + 外部策略引擎替代。

## 实战场景

Istio 升级后所有新部署的 Pod 都启动失败——sidecar 注入成功但 Pod 起不来。排查发现 MutatingWebhook（Istio sidecar injector）注入了新版本的 envoy，但 ValidatingWebhook（一个自写的安全策略）拒绝了它——因为新 envoy 镜像的 tag 不是安全白名单里的。问题在于 ValidatingWebhook 看到的已经是注入后的完整 Pod spec（包含 envoy 容器），而安全策略的白名单没有及时更新新 envoy 的镜像 tag。教训：运维人员需要理解准入链的顺序——你在 ValidatingWebhook 里看到的是 MutatingWebhook 修改后的对象。

## 常见追问

### 追问 1：多个 Mutating Webhook 的执行顺序怎么控制？

通过 Webhook 注册时的 `reinvocationPolicy` 和 API Server 的 `--mutating-webhook-config-file` 中的顺序。多个 Mutating Webhook 按字母序调用，如果一个修改了对象可能触发其他 webhook 重新执行（reinvocationPolicy: IfNeeded）。不建议依赖顺序做复杂逻辑——容易变成调试噩梦。

### 追问 2：怎么排查 Webhook 导致的部署失败？

`kubectl describe deployment` 通常看不到 Webhook 的详细错误。用 `kubectl create -f pod.yaml --dry-run=server -v=8 2>&1 | grep -i webhook` 看详细日志。如果 Pod 创建后立即消失，看 API Server 的日志里有没有 webhook 调用失败的记录。也可以临时禁用可疑 Webhook（`kubectl delete validatingwebhookconfiguration xxx`）来隔离问题——但要非常小心这会让所有策略保护失效。

### 追问 3：准入控制和服务网格的 mTLS 有什么区别？

准入控制在 Pod 创建时做静态检查——"这个 Pod 的 YAML 配置合法吗"。服务网格的 mTLS 在运行时做加密通信——"服务 A 到服务 B 的流量被加密了吗、被授权了吗"。准入控制不能替代 mTLS——即使你通过准入策略限制了哪些 Pod 可以创建，Pod 之间的网络通信可能仍然是明文且无认证的。反过来也一样——mTLS 不能阻止你用 kubectl apply 部署一个不安全的 Pod。

## 易错点

- 写 ValidatingWebhook 时没考虑到 MutatingWebhook 已经修改过对象——看到的 schema 可能和原始 YAML 完全不同。
- 排查问题用 `kubectl delete validatingwebhookconfiguration` 禁用准入校验排障——事后忘了恢复，集群裸奔。
- 把"准入控制做了"等同于"安全做完了"——准入控制只覆盖配置安全，不覆盖运行时安全、网络安全、供应链安全。

## 相关命令 / 配置 / 示例

```bash
# 查看所有注册的 Webhook
kubectl get mutatingwebhookconfigurations
kubectl get validatingwebhookconfigurations

# 关注特定 Webhook 的详细配置
kubectl describe mutatingwebhookconfiguration istio-sidecar-injector

# 带 verbose 日志创建资源以观察 Webhook 调用
kubectl apply -f pod.yaml --dry-run=server -v=8

# 查看 PSA 的 namespace 标签
kubectl get ns -o json | jq '.items[] | {name:.metadata.name, psa:.metadata.labels | with_entries(select(.key | startswith("pod-security")))}'
```
