# Ingress 故障、客户端 IP 与上传限制处理应该如何排查和验证？

# 题目：Ingress 故障、客户端 IP 与上传限制处理应该如何排查和验证？

## 面试官考察点

- 能否排查 Ingress 层面的三类高频故障：客户端 IP 丢失（后端日志全是 LB/Controller IP）、413 上传过大、502/504 超时。
- 是否理解 X-Forwarded-For 头的链路传递机制以及何时会丢失/被伪造。
- 能否根据 5xx 错误码分布快速判断故障在 Ingress 层还是后端应用层。

## 回答思路

1. 三类问题分别展开：客户端 IP → 源 IP 保留链；413 → proxy-body-size；502/504 → upstream 不可达。
2. 每类给出从现象到 root cause 到修复的完整链路。
3. 最后给出 5xx 错误码的"分层诊断表"。

## 标准答案

Ingress 层面的故障有些特征是固定的，掌握之后排查很快。

客户端 IP 丢失：后端 Pod 日志里看到的来源 IP 全是 10.x.x.x（集群内部 IP）或 Ingress Controller Pod IP，而不是真实用户 IP。原因链：用户 → LB → Ingress Controller → Service → Pod，每层都可能把源 IP 替换掉。修复链：
1. LB 层：确认 LB 把真实 IP 写入 X-Forwarded-For header（云厂商 LB 通常自动做）。
2. Ingress Controller 层：ConfigMap 中 `use-forwarded-headers: "true"`（信任 LB 传来的 X-Forwarded-For）。NGINX Ingress 默认把 X-Forwarded-For 传给后端但需要确认 `compute-full-forwarded-for` 配置。
3. Service 层：如果 Service 用的是 `externalTrafficPolicy: Cluster`（默认），从 LB 到 Ingress Controller 时源 IP 已经被 SNAT 成节点 IP。所以 Ingress Controller 的 Service 必须配 `externalTrafficPolicy: Local` 才能拿到真实 IP。
4. 后端应用层：应用应该从 X-Forwarded-For 的最左边（原始客户端 IP）取，不要信 TCP 连接的对端 IP。

413 故障：用户上传文件失败，Ingress Controller 返回 413。这是 `proxy-body-size` 参数限制的，默认 1MB。解决方案：ConfigMap 调大 `proxy-body-size`，同时检查应用层是否有自己的 body size 限制。

502/504 故障诊断表：
- 502 Bad Gateway：Ingress Controller 能解析 backend Service → 但连接被拒绝或 reset。通常原因是 backend Pod 挂了、端口写错了、或者 readiness 没过但 Pod 还在 EndpointSlice 中（短暂窗口）。
- 503 Service Unavailable：Ingress Controller 无法解析 backend Service（DNS 失败）或所有后端都被标记为不健康。通常原因是 Service selector 不匹配导致无 Endpoint，或者 Pod 全挂了。
- 504 Gateway Timeout：Ingress Controller 连接上了 backend Service，但等待响应超时。后端应用处理太慢或 hung 住。调大 `proxy-read-timeout` 或 `proxy-send-timeout` 可以临时缓解，根因在应用性能。

## 简短回答

客户端 IP 丢失：LB → X-Forwarded-For → Ingress Controller（use-forwarded-headers: true）→ Service（externalTrafficPolicy: Local）→ 应用读 XFF 头。413：调大 proxy-body-size。502：后端拒绝连接（端口错/Pod 挂/readiness 窗口）。504：后端响应超时（调 timeout 或优化应用）。

## 实战场景

用户反馈上传 5MB 图片返回 413。查 Ingress Controller access log 确认是 413。修改 ConfigMap `proxy-body-size: "20m"` 后用户仍报同样的错。进一步排查发现：用户 → Cloudflare CDN → LB → Ingress Controller。Cloudflare 免费版也有 body size 限制（100MB，够用但排查时要知道有多层）。最终是应用的 Node.js Express 中间件 `body-parser` 也有 limit 设置没改，同时找到 Ingress Controller ConfigMap 中还有 `client_max_body_size` 也被改了——需要统一改所有层。

## 常见追问

### 追问 1：怎么区分 502 是 Ingress 问题还是后端应用问题？

直接绕过 Ingress，在集群内 curl Service ClusterIP。如果 ClusterIP 直连也 502——后端应用问题。如果直连通但走 Ingress 不通——Ingress 层问题（端口、路径、TLS）。Service 直连的命令：`kubectl run tmp --rm -it --image=curlimages/curl -- curl -v http://<svc>.<ns>:<port>/path`

### 追问 2：X-Forwarded-For 可以被伪造吗？

可以。客户端可以在 HTTP 请求中带一个 X-Forwarded-For 头。如果 Ingress Controller 的配置是"信任所有传来的 XFF"，攻击者可以伪造 IP。正确做法：LB 应该把客户端原始 XFF 头剥离后加上真实 IP；Ingress Controller 只信任来自 LB IP 的 XFF（`proxy-real-ip-cidr` annotation）。

### 追问 3：Ingress Controller access log 能看到真实客户端 IP 吗？

如果 `use-forwarded-headers: true` 且 LB 正确传了 XFF，access log 的 `$remote_addr` 可能会被替换为真实 IP（取决于 `use-proxy-protocol` 和 `proxy-real-ip-cidr` 配置）。如果没配好，access log 里只能看到 LB IP 或节点 IP。

## 易错点

- 只顾调 Ingress Controller 的 body-size，忘记后面 CDN 和应用也有 body size 限制。
- `use-forwarded-headers: "true"` 开了但 upstream Service 没配 `externalTrafficPolicy: Local`——Ingress Controller 拿不到真实 IP 传给后端。
- 504 timeout 调大后不解决根因——应用可能需要 scale up 或优化慢查询。

## 相关命令 / 配置 / 示例

```bash
# 查看 Ingress 返回的 HTTP 状态码分布
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --tail=1000 | awk '{print $NF}' | sort | uniq -c | sort -rn

# 绕过 Ingress 直接测试 Service
kubectl run tmp --rm -it --image=curlimages/curl -- curl -v -w '\nhttp_code=%{http_code}' http://<svc>.<ns>:<port>/path

# 查看 access log 中的客户端 IP
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --tail=5 | awk '{print $1, $7, $9}'
```

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: ingress-nginx-controller
  namespace: ingress-nginx
data:
  proxy-body-size: "20m"
  proxy-read-timeout: "120"
  use-forwarded-headers: "true"
  compute-full-forwarded-for: "true"
  use-proxy-protocol: "false"
```
