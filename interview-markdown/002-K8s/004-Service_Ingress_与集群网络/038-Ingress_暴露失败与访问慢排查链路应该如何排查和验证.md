# Ingress 暴露失败与访问慢排查链路应该如何排查和验证？

# 题目：Ingress 暴露失败与访问慢排查链路应该如何排查和验证？

## 面试官考察点

- 能否给出一套可操作的 Ingress 访问慢排查方法论：不是看 CPU/内存，而是从延迟发生的位置切入。
- 是否理解 Ingress Controller access log 的各个字段（upstream_response_time、request_time、upstream_connect_time）在定位慢请求中的作用。
- 能否区分"网络慢"和"应用慢"——同一组延迟数据，根因完全不同。

## 回答思路

1. 建立"慢在哪一段"的二分法：客户端到 LB、LB 到 Ingress Controller、Controller 到 backend、backend 处理、返回路径。
2. 展开 Ingress Controller access log 的字段解析——每个字段对应哪一段延迟。
3. 最后给"慢在生产中突然发生"的排查 checklist。

## 标准答案

"域名访问慢"的排查要从外到内分段计时，定位延迟落在哪一段。

分段方法（以 NGINX Ingress Controller 为例）：

1. 客户端到 LB/Controller：`curl -w 'time_namelookup: %{time_namelookup}\ntime_connect: %{time_connect}\ntime_appconnect: %{time_appconnect}\ntime_starttransfer: %{time_starttransfer}\ntime_total: %{time_total}\n' -o /dev/null -s https://<domain>/path`
   - `time_namelookup` 长 → DNS 解析慢（CoreDNS 或上游 DNS 问题）。
   - `time_connect` 长 → TCP 握手慢（LB 延迟或节点间路由问题）。
   - `time_appconnect` 长 → TLS 握手慢（证书链长、OCSP stapling 慢、cipher 协商慢）。

2. Ingress Controller 到 backend：看 Ingress Controller 的 access log。
   NGINX Ingress 的 log format 中关键字段：
   - `$request_time`：从收到客户端第一个字节到发送完响应的全部时间。
   - `$upstream_connect_time`：Ingress Controller 连接 backend 的时间（TCP 握手）。这个值高 → Controller 和 backend 之间的网络问题，或 backend 的 SYN backlog 满。
   - `$upstream_header_time`：backend 返回响应头的耗时。这个值高 → backend 处理慢。
   - `$upstream_response_time`：backend 返回完整响应的总耗时。
   - 如果 `$request_time` 和 `$upstream_response_time` 接近 → 延迟在 backend。如果 `$request_time` 远大于 `$upstream_response_time` → 延迟在 Controller 本身或客户端。

3. Backend 内部处理：用 APM（如 Datadog/Jaeger）追踪应用内部调用链。没有 APM 的话，在应用里打 access log 记录每个请求的处理时间，和 Ingress Controller log 的 upstream time 对比。

"慢在生产中突然发生"的排查 checklist：
- 最近有发布吗？对比发布前后的 access log timing 分布。
- Ingress Controller 的副本数够吗？DaemonSet/Deployment 有没有 Pod 被驱逐导致余下的过载？
- Backend Pod 的副本数够吗？HPA 是否在正常扩？
- 有没有某个 backend Pod 特别慢（hotspot）？在 Ingress Controller 按 upstream_addr group 统计 upstream_response_time。
- 是否有一类请求（如某个 path）特别慢？按 request_uri group 统计。
- NetworkPolicy 有没有最近变更？新增的策略可能增加了 iptables 规则匹配延迟。
- conntrack 表接近满了？`conntrack -C` 确认。

## 简短回答

Ingress 慢排查分段计时：客户端端（curl -w 的 time_*）→ Ingress Controller access log（upstream_connect_time/header_time/response_time）→ backend APM。upstream_connect_time 高 = Controller→backend 网络问题；upstream_header_time 高 = backend 处理慢。利用 Ingress Controller 的 access log 做按 upstream_addr 和 request_uri 的分组统计可以快速定位热点 Pod 或慢接口。

## 实战场景

用户反馈某个 API 偶尔响应 5 秒。Ingress Controller access log 显示：`upstream_response_time: 5.001`，`upstream_connect_time: 0.002`。连接很快但响应很慢——延迟在 backend。按 upstream_addr 分组统计，发现所有 5 秒请求都发往 backend Pod `10.244.3.42:8080`。`kubectl top pod` 显示那个 Pod 的 CPU 是其他 Pod 的 3 倍。原来那个 Pod 上的一个后台定时任务卡住了，占满了 CPU。HPA 没触发因为 CPU 确实高但只有这个 Pod。解决：liveness probe 没配好导致 hang 住的 Pod 没被 kill。加了 liveness probe 并 killing 那个 Pod 后恢复。

## 常见追问

### 追问 1：Ingress access log 里 `upstream_response_time` 是 ms 还是秒？

NGINX 默认格式是秒（带 3 位小数，如 0.052 = 52ms）。不同 Ingress Controller 格式不同——Traefik、Contour 的日志格式要注意单位。不管用哪个 Controller，先在测试环境确认单位再建告警。

### 追问 2：如何对 Ingress 日志做实时监控和告警？

将 Ingress Controller 的 access log 输出到 stdout（JSON 格式更好解析），用 Promtail/Fluent Bit 采集到 Loki/Grafana。在 Grafana 里按 upstream_response_time 的 P95/P99 建面板，按 path 和 upstream 做分组，设置 P99 > 1s 告警。

### 追问 3：Ingress Controller 自己的 CPU 高了怎么办？

先确认是不是真的高——Ingress Controller 是反向代理，CPU 和 QPS、TLS 握手量、connection 数正相关。应对方案：增加 Controller 副本数（横向扩展）、启用 HTTP/2（减少连接数）、启用 TLS session resumption（减少完整握手）、如果有 Keep-Alive 开启 upstream keepalive（减少到 backend 的连接建立）。如果 QPS 特别高（数万），考虑用 Envoy（C++）或 Traefik（Go）替代 NGINX。

## 易错点

- 不看 access log 就在 Ingress Controller 上增加副本——复制的是慢请求不是瓶颈。
- `$request_time` 包含了客户端慢（慢速客户端）的情况，`$upstream_response_time` 才真实反映后端处理时间。
- 按平均值统计延迟——P99 远大于平均值时才说明有热点 Pod/慢接口。

## 相关命令 / 配置 / 示例

```bash
# 客户端侧分段计时
curl -w '\nDNS: %{time_namelookup}s\nTCP: %{time_connect}s\nTLS: %{time_appconnect}s\nTTFB: %{time_starttransfer}s\nTotal: %{time_total}s\n' -o /dev/null -s https://<domain>/path

# Ingress access log 分析（NGINX Ingress JSON 格式）
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --tail=1000 | jq -r '[.upstream_response_time | tonumber] | {p50: (sort | .[length/2]), p99: (sort | .[length*0.99|floor]), max: max}'

# 按 upstream 分组统计慢请求
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --tail=5000 | grep "upstream_response_time" | awk '{print $NF, $(NF-1)}' | sort -rn | head -10

# conntrack 检查
conntrack -C
conntrack -S
```

```yaml
# NGINX Ingress JSON access log 配置
apiVersion: v1
kind: ConfigMap
metadata:
  name: ingress-nginx-controller
  namespace: ingress-nginx
data:
  log-format-upstream: '{"time": "$time_iso8601", "remote_addr": "$remote_addr", "host": "$host",
    "method": "$request_method", "path": "$uri", "status": $status,
    "request_time": $request_time, "upstream_connect_time": $upstream_connect_time,
    "upstream_header_time": $upstream_header_time, "upstream_response_time": $upstream_response_time,
    "upstream_addr": "$upstream_addr", "upstream_status": $upstream_status,
    "body_bytes_sent": $body_bytes_sent}'
```
