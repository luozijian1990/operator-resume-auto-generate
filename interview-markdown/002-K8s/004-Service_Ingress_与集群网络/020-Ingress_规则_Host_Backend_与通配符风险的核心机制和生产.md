# Ingress 规则、Host、Backend 与通配符风险的核心机制和生产边界是什么？

# 题目：Ingress 规则、Host、Backend 与通配符风险的核心机制和生产边界是什么？

## 面试官考察点

- 能否解释 Ingress 规则中 host 的精确匹配、通配符匹配（`*.example.com`）和空 host 三种模式的语义和优先级。
- 是否理解 pathType 的三种值（Prefix、Exact、ImplementationSpecific）及它们在不同 Controller 中的行为差异。
- 能否说明通配符 host 和通配符 TLS 证书在生产中的安全风险。

## 回答思路

1. 先讲 host 匹配：精确匹配 > 通配符匹配 > 空 host（兜底），以及通配符只匹配一级子域名的限制。
2. 展开 pathType 的行为差异：Prefix 的 `/` 会匹配所有路径，Exact 严格匹配，ImplementationSpecific 看 Controller。
3. 讨论通配符在生产中的风险：通配符证书泄露影响面、通配符 DNS 和 host 的劫持可能。

## 标准答案

Ingress 规则的匹配语义需要精确理解，生产踩坑多由此来。

Host 匹配规则：如果 `spec.rules[].host` 填写了值，只有 HTTP Host header 匹配的请求才会被该规则处理。匹配支持三种形式：精确匹配（`api.example.com`）、通配符前缀匹配（`*.example.com`）、空 host。通配符 `*` 只能作为第一级子域名的前缀出现——`*.example.com` 匹配 `foo.example.com`，但不匹配 `foo.bar.example.com` 也不匹配 `example.com` 本身。优先级：精确匹配 > 通配符匹配。

当没有 Ingress 规则的 host 与请求匹配时，Controller 使用 defaultBackend（如果配了），或者返回 404。空 host 的规则（不写 host 字段）作为兜底——它匹配所有没有被其他规则匹配的请求（不管 Host header 是什么）。有经验的运维通常设置一条空 host 规则指向 defaultBackend 作为总兜底。

PathType 的三个值：
- `Prefix`：前缀匹配。`/api` 匹配 `/api`、`/api/v1`、`/api/docs`，但不匹配 `/apiv2`（必须是以 `/api` 作为一个完整路径段开始）。NGINX Ingress 会为 Prefix 创建 `location /api` 的 nginx 配置。
- `Exact`：精确匹配。`/api` 只匹配 `/api`，不匹配 `/api/` 或 `/api/v1`。
- `ImplementationSpecific`：取决于具体 Controller。NGINX Ingress 等同 Prefix。Traefik 有自己的路径匹配规则。生产尽量用 Prefix 或 Exact，避免 ImplementationSpecific 带来的不确定性。

通配符风险：如果 Ingress 配置了 `host: *.example.com` 配合通配符证书，那么任何 `xxx.example.com` 都能通过 HTTPS 访问后端——包括攻击者注册了 DNS 指向你 LB IP 的域名。建议：尽量为每个子域名单独配置 Ingress 规则和证书，不要用通配符 host。如果必须用，在 Ingress Controller 层加一个白名单中间件或 annotation 限制允许的域名。

## 简短回答

Host 匹配：精确 > 通配符（`*` 只匹配一级子域名）> 空 host（兜底）。PathType：Prefix（前缀匹配，含子路径）、Exact（精确匹配）、ImplementationSpecific（看 Controller）。通配符 host + 通配符证书有安全风险：攻击者注册子域名指向你 LB 就能通过 HTTPS 访问后端。生产尽量用精确 host。

## 实战场景

安全团队发现恶意流量通过 `attacker.example.com` 访问到了内网 API。排查发现 Ingress 配置了 `host: *.example.com` 并且配合了通配符 TLS 证书。攻击者在自己的 DNS 上把 `attacker.example.com` 解析到公司的 LB IP，HTTPS 握手成功（通配符证书），Ingress Controller 转发到了后端。修复：删除通配符 Ingress，为每个合法域名单独创建 Ingress，在 Ingress Controller 层配 annotation `nginx.ingress.kubernetes.io/whitelist-source-range` 限制来源。

## 常见追问

### 追问 1：多个 Ingress 规则指向同一个 host 和 path，哪个生效？

取决于 Ingress Controller 的实现。NGINX Ingress 按创建时间排序，后创建的覆盖先创建的。但这不是标准行为——Kubernetes API 规范没有定义这种情况。生产应避免这种未定义行为，用 Gateway API 的 HTTPRoute 可以显式控制优先级。

### 追问 2：Prefix path `/` 和空 path 有区别吗？

在 Ingress v1 API 中，path 是必填字段，没有"空"的概念。`/` 作为 Prefix 会匹配所有请求，相当于兜底。如果你的规则里有 `/` 和 `/api`，NGINX 会用最长前缀匹配——`/api` 优先于 `/`。

### 追问 3：通配符 host 和 TLS SNI 是怎么协作的？

TLS SNI 在 TLS 握手阶段就暴露了客户端要访问的域名。Ingress Controller 根据 SNI 选择对应的证书（TLS Secret），解密后再检查 HTTP Host header 匹配 Ingress rule。如果 SNI 和证书不匹配，TLS 握手阶段就失败了，请求不会到达 HTTP 层。所以即使 Ingress rule 配了通配符 host，TLS 证书的 CN/SAN 也必须覆盖这个域名。

## 易错点

- 以为 `*.example.com` 也匹配 `example.com`——不匹配，需要额外创建一条 host 为 `example.com` 的规则。
- Prefix pathType 写成了正则表达式（如 `/api/.*`）——Ingress 不支持正则，需要 Controller 的 annotation 或 CRD 扩展。
- 修改 Ingress 的 TLS 配置后没等 Controller reload（NGINX Ingress 默认 reload 有 debounce），就判定证书不生效。

## 相关命令 / 配置 / 示例

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: multi-host
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - api.example.com
      secretName: api-tls
    - hosts:
        - web.example.com
      secretName: web-tls
  rules:
    - host: api.example.com
      http:
        paths:
          - path: /v1
            pathType: Prefix
            backend:
              service:
                name: api-v1
                port:
                  number: 80
          - path: /v2
            pathType: Exact
            backend:
              service:
                name: api-v2
                port:
                  number: 80
    - host: web.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web-frontend
                port:
                  number: 80
```
