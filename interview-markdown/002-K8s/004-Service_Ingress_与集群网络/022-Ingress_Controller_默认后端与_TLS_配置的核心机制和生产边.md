# Ingress Controller、默认后端与 TLS 配置的核心机制和生产边界是什么？

# 题目：Ingress Controller、默认后端与 TLS 配置的核心机制和生产边界是什么？

## 面试官考察点

- 能否解释 Ingress Controller 的默认后端（defaultBackend）的作用及配置方式。
- 是否理解 TLS 在 Ingress 中的配置方式：TLS Secret 格式、自动重定向、证书更新后的 reload。
- 能否说明 Ingress Controller 的部署模式（Deployment vs DaemonSet）和各自适用场景。

## 回答思路

1. 先定位 Ingress Controller 的本质：它是一个反向代理（NGINX/Traefik/HAProxy）+ K8s API watcher。
2. 展开 defaultBackend 的设计意图和配置方法。
3. 展开 TLS 的完整配置：Secret 创建、Ingress TLS section、证书更新、HTTP→HTTPS 重定向。

## 标准答案

Ingress Controller 是一个"监听 Kubernetes API 的智能反向代理"。它 watch Ingress/Service/Endpoints/Secret 的变化，实时生成并热加载代理配置。

默认后端（defaultBackend）是当没有任何 Ingress 规则与请求匹配时使用的兜底。配置方式：
1. 在 Ingress 对象中指定 `spec.defaultBackend`（v1 Ingress API 支持）。
2. 在 Ingress Controller 的启动参数中全局指定（如 NGINX Ingress 的 `--default-backend-service`）。

defaultBackend 通常运行一个返回 404 或自定义错误页面的 Service。不被匹配的请求能看到友好的错误信息而非 Controller 的默认服务器页面（NGINX 默认返回 "404 Not Found" 和 nginx 版本号，有信息泄露风险）。

TLS 配置的几个关键点：
1. Secret 必须是 `kubernetes.io/tls` 类型，包含 `tls.crt`（证书链，PEM 格式）和 `tls.key`（私钥，PEM 格式）。可以用 `kubectl create secret tls <name> --cert=<cert.pem> --key=<key.pem>` 创建。
2. Ingress 的 TLS section 中 `hosts` 列表必须和证书的 CN/SAN 匹配，`secretName` 必须在 Ingress 同一 namespace。
3. 证书更新后，Ingress Controller 需要 reload 才能加载新证书。NGINX Ingress 默认 watch Secret 变化自动 reload（延迟数秒），但有些 Controller 需要手动触发。
4. HTTP→HTTPS 重定向不是 Ingress 标准功能，需要通过 Controller 的 annotation 或 ConfigMap 配置。NGINX Ingress 用 `nginx.ingress.kubernetes.io/ssl-redirect: "true"`。

Ingress Controller 的部署模式：
- Deployment：Pod 可以调度到任意节点，适合规模可变的场景。前面需要 LoadBalancer Service 或 NodePort。
- DaemonSet：每个节点一个 Pod，配合 hostNetwork 可以直接绑定 80/443。适合需要最小延迟（省掉 LB→NodePort 一跳）或节点级网络策略的场景。缺点是端口资源固定不能共享。

## 简短回答

Ingress Controller 是 K8s API watcher + 反向代理。defaultBackend 处理无匹配规则的请求（避免信息泄露）。TLS：Secret 类型 kubernetes.io/tls、证书 CN/SAN 和 Ingress hosts 匹配、更新后 Controller 自动 reload。HTTP→HTTPS 重定向通过 annotation 配置。Deployment 模式灵活扩展，DaemonSet+hostNetwork 延迟最低。

## 实战场景

安全扫描发现 Ingress 返回了 "nginx/1.25.0" 的 server header。部署了一个简单的 defaultBackend（返回自定义 404 JSON），配在 Ingress 的 defaultBackend 字段，同时 NGINX Ingress ConfigMap 中设 `server-tokens: "false"` 隐藏版本号。这样即使请求没匹配到规则，也不会泄露基础设施信息。

## 常见追问

### 追问 1：TLS Secret 可以引用不同 namespace 的吗？

不可以。标准 Ingress 只能引用同一 namespace 的 Secret。如果证书由 cert-manager 在另一个 namespace 管理，你可以用 `kubectl get secret -n cert-manager <secret> -o yaml | sed 's/namespace: cert-manager/namespace: <target>/' | kubectl apply -f -` 复制过来，或使用 cert-manager 的 Certificate 对象在目标 namespace 生成。

### 追问 2：cert-manager 和 Ingress Controller 怎么配合？

创建 Certificate 对象指定域名和 Issuer → cert-manager 自动向 Let's Encrypt 申请证书 → 存入 Secret → Ingress 引用该 Secret。证书过期前 cert-manager 自动续期并更新 Secret → Ingress Controller 检测到 Secret 变化自动 reload。全流程自动化。

### 追问 3：Ingress Controller 的 health check 怎么配置？

NGINX Ingress Controller 默认监听 10254 端口的 `/healthz` 路径。LB 的健康检查应该指向这个端口而非 80 或 443——因为 10254 不受 Ingress 规则影响，能准确反映 Controller 进程是否健康而不是后端 Service 是否健康。

## 易错点

- TLS Secret 的 key 文件名写错——必须是 `tls.crt` 和 `tls.key`，不能是 `cert.pem` 和 `key.pem`（虽然内容一样但 key 名必须符合）。
- Ingress Controller 的 ConfigMap 改完没有 reload——有些参数需要重启 Pod 才能生效。
- 证书过期后 Ingress Controller 仍然缓存旧证书——虽然 Secret 更新了，但 Controller 可能没 reload 成功（因为新证书格式有问题导致配置解析失败）。

## 相关命令 / 配置 / 示例

```bash
# 创建 TLS Secret
kubectl create secret tls api-tls --cert=fullchain.pem --key=privkey.pem -n <ns>

# 查看证书信息
kubectl get secret api-tls -n <ns> -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -text -noout | grep -E 'Subject:|DNS:|Not Before|Not After'

# 验证 TLS 生效
curl -v --resolve api.example.com:443:<LB-IP> https://api.example.com/

# 测试 defaultBackend
curl http://<LB-IP>/ -H "Host: unknown.example.com"
```

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: secure-app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  defaultBackend:
    service:
      name: custom-404
      port:
        number: 80
  tls:
    - hosts:
        - api.example.com
      secretName: api-tls
  rules:
    - host: api.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: api
                port:
                  number: 80
```
