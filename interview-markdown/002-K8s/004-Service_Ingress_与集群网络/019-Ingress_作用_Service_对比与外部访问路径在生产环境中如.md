# Ingress 作用、Service 对比与外部访问路径在生产环境中如何落地和排查？

# 题目：Ingress 作用、Service 对比与外部访问路径在生产环境中如何落地和排查？

## 面试官考察点

- 能否给出 Ingress 相关的完整排查链路：从 Ingress Controller Pod 到 Ingress 规则到 backend Service 到 Pod。
- 是否理解 IngressClass 的作用及多 Ingress Controller 并存时的选择机制。
- 能否在生产中做出"Ingress vs LoadBalancer Service"的合理选型。

## 回答思路

1. 建立 Ingress 排查六步：Controller 存活 → IngressClass 匹配 → 规则解析 → TLS 配置 → 后端可达 → 回包路由。
2. 展开 IngressClass 的机制：为什么需要它，多个 Controller 时如何指定。
3. 给出 Ingress vs LoadBalancer 的选型决策表。

## 标准答案

Ingress 排查必须按数据流方向走。

第一步：Ingress Controller 是否在运行。`kubectl get pods -A | grep ingress`。如果 Pod 在 CrashLoopBackOff，看日志——通常是配置错误（比如 TLS Secret 不存在但 annotation 引用了）或 RBAC 权限不足。

第二步：IngressClass 是否匹配。`kubectl get ingressclass` 列出所有可用的 Ingress 类。每个 Ingress 通过 `spec.ingressClassName` 指定使用哪个 Controller。如果不写且集群有默认 IngressClass（annotation `ingressclass.kubernetes.io/is-default-class: "true"`），则自动使用默认的。如果既没写也没有默认的，则该 Ingress 不被任何 Controller 处理——最常见的新手坑。

第三步：规则是否正确解析。`kubectl describe ingress` 查看 Rules 部分。注意：host 匹配时 `*.example.com` 通配符只匹配一级子域名（如 `foo.example.com`），不匹配 `foo.bar.example.com`。path 匹配时 pathType: Prefix 也会匹配子路径。如果有多条规则指向同一个 host，匹配顺序按最长 prefix 优先（不同 Controller 实现可能不同）。

第四步：TLS 配置。TLS section 必须指定 hosts 和 secretName，Secret 必须在 Ingress 同一 namespace，类型必须是 `kubernetes.io/tls`，且包含 `tls.crt` 和 `tls.key` 两个 key。`kubectl describe secret <tls-secret>` 确认。证书过期是常见原因。

第五步：后端 Service 可达。`kubectl get endpoints <backend-svc>` 非空。如果后端 Service 的 port name 或 number 写错，Ingress Controller 会报 "no live upstreams" 或 "connection refused"。

第六步：回包路由。Pod 到 Ingress Controller 的返回路径通畅。检查 CNI 路由和 NetworkPolicy egress 规则是否允许 Pod 向 Ingress Controller 回包。

## 简短回答

Ingress 排查六步：Controller 在跑否 → IngressClass 匹配否 → 规则解析（host/path）→ TLS Secret 有效否 → 后端 Service 可达否 → 回包路由通否。最常见的坑：IngressClass 未指定且无默认值、host 不匹配（大小写/wildcard 限制）、TLS Secret 跨 namespace。

## 实战场景

配置了 TLS Ingress 后浏览器显示证书错误。排查：`kubectl get secret api-tls -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -text -noout` 发现证书的 CN 是 `*.example.com`，但 Ingress 的 host 配置的是 `api.staging.example.com`（三级域名）。通配符证书只匹配一级通配，不匹配多级子域名。修正：更改 host 为 `api-staging.example.com`，或换用能覆盖多级的证书。

## 常见追问

### 追问 1：一个集群能跑多个 Ingress Controller 吗？

可以。每个 Controller 对应一个 IngressClass。Ingress 通过 `spec.ingressClassName` 指定使用哪个。例如内网用 nginx-internal（LoadBalancer 内网 IP），公网用 nginx-external（LoadBalancer 公网 IP）。两个 Controller 可以共存，互不干扰。

### 追问 2：Ingress 的 defaultBackend 有什么用？

当所有规则都不匹配时（host + path 都对应不上），Ingress Controller 返回 defaultBackend 的内容。通常配置一个返回 404 的 Service 作为 defaultBackend，避免暴露 Ingress Controller 的默认页面。生产建议始终配 defaultBackend 或至少配一个 catch-all 规则。

### 追问 3：什么时候用 Ingress 什么时候用 LoadBalancer Service？

七层需求（域名路由、路径分发、TLS 终结、限流、认证）→ Ingress。四层需求（gRPC streaming、WebSocket、数据库协议、非 HTTP 协议）→ LoadBalancer Service。或者有非常高的吞吐要求且不想经过七层代理的开销，选 LoadBalancer Service 做四层直通。

## 易错点

- 多集群共享同一个域名但不同 Ingress Controller，DNS 层面做了多 IP 轮询但 Ingress 规则不一致——部分请求 404。
- Ingress defaultBackend 指向了一个外部 URL（Service 的 ExternalName）——Ingress Controller 可能不支持这个用法。
- 修改 Ingress rules 后没等 Controller 重新加载配置就去验证——NGINX Ingress 默认 reload 延迟可达数秒。

## 相关命令 / 配置 / 示例

```bash
# 完整排查
kubectl get pods -A | grep ingress
kubectl get ingressclass
kubectl describe ingress <name> -n <ns>
kubectl get secret <tls-secret> -n <ns> -o jsonpath='{.type}'
kubectl get svc,endpointslice -n <ns> -l <label>
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --tail=30

# 查看 Ingress Controller 的 nginx.conf
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller -- cat /etc/nginx/nginx.conf | grep -A10 "<server-name>"
```
