# Service 概念、创建方式与基础暴露能力的核心机制和生产边界是什么？

# 题目：Service 概念、创建方式与基础暴露能力的核心机制和生产边界是什么？

## 面试官考察点

- 能否说清 Service 的本质是"为一组动态变化的 Pod 提供稳定的网络入口"，而不仅仅是"负载均衡"。
- 是否理解 Service 通过 label selector 关联 Pod、通过 EndpointSlice 记录后端地址、通过 kube-proxy 实现转发的完整链路。
- 能否区分四种创建方式（`kubectl expose`、`kubectl create service`、声明式 YAML、`kubectl run --expose`）及其适用边界。

## 回答思路

1. 先定义问题域：Pod IP 是临时的，Pod 会被替换，上游调用方不能依赖 Pod IP。
2. 展开 selector → EndpointSlice → kube-proxy 这条数据流。
3. 对比四种创建方式，强调生产只用 YAML 声明的原因。

## 标准答案

Service 是 Kubernetes 里四层网络抽象的核心。它解决的根本问题是"Pod IP 会变"——扩缩容、滚动更新、节点故障都会导致 Pod 重建并更换 IP。Service 通过 label selector 盯住一组 Pod，然后 endpoint-controller 把当前就绪 Pod 的 IP:Port 写入 EndpointSlice。最后 kube-proxy 在每个节点上维护 iptables 或 IPVS 规则，把访问 Service ClusterIP 的流量 DNAT 到后端 Pod。

创建方式有四种，但生产只推荐一种。`kubectl expose` 适合临时测试，一行命令把 Deployment 暴露出去，但所有字段都是默认值。`kubectl create service` 可以脚本化创建，但参数有限。`kubectl run --expose` 连 Pod 带 Service 一起创建，仅适合入门演示。生产环境必须用 YAML 声明，因为你需要精确控制 sessionAffinity、internalTrafficPolicy、端口命名和协议，这些其他方式做不到。

关于"边界"：Service 是四层转发，不做 TLS 终结、不做 URL 路由、不做 Header 匹配。你的需求如果是"按 /api 和 /web 分发到不同后端"，那是 Ingress 或 Gateway API 的事。此外，ClusterIP 只在集群内可达，外部访问必须经过 NodePort、LoadBalancer 或 Ingress Controller。

## 简短回答

Service 为动态变化的 Pod 提供稳定访问入口。endpoint-controller 通过 selector 发现 Pod 并写入 EndpointSlice，kube-proxy 在节点上创建 iptables/IPVS 规则做 DNAT。创建方式有 expose、create service、run --expose 和 YAML 四种，生产只用 YAML。Service 是四层组件，七层路由需求请用 Ingress。

## 实战场景

同事用 `kubectl expose deploy nginx --port=80` 给应用创建了 Service，内网 curl 通就认为搞定了。上线后发现 WebSocket 频繁断开。排查发现 `kubectl expose` 创建的 Service 默认 `sessionAffinity: None`，每个 HTTP 升级请求可能落到不同后端 Pod。WebSocket 需要 `sessionAffinity: ClientIP` 让同一客户端始终路由到同一个 Pod。改用 YAML 重建后解决。

## 常见追问

### 追问 1：Service 创建后到流量真正可达需要多久？

通常一秒内。endpoint-controller 是 list-watch 模式，延迟很低。但 kube-proxy 同步 iptables 规则在大规模集群（几千 Service）可能耗时数秒。如果创建后一直不通，先看 EndpointSlice 是否有地址。

### 追问 2：ClusterIP 在节点网卡上能看到吗？

不能。它只是 iptables/IPVS 规则中的匹配条件，不是真实网络接口。`iptables-save -t nat | grep <ClusterIP>` 能看到 DNAT 规则。

### 追问 3：同一个 Service 能同时暴露 TCP 和 UDP 吗？

Kubernetes 1.20+ 支持多端口不同协议。在 `spec.ports` 中不同端口分别指定 `protocol: TCP` 和 `protocol: UDP` 即可。但 LoadBalancer 类型的混合协议支持取决于云厂商 LB 实现。

## 易错点

- 以为 `kubectl expose` 创建的 Service 可以直接用于生产，忽略了 sessionAffinity 和 externalTrafficPolicy 等关键字段。
- 混淆 containerPort（声明性质）、targetPort（Service 转发目的端口）和 port（Service 暴露端口）三层含义。
- 修改 Pod labels 后忘记检查 Service selector 是否仍匹配，导致后端静默丢失。

## 相关命令 / 配置 / 示例

```bash
kubectl expose deploy nginx --port=80 --target-port=8080 --dry-run=client -o yaml
kubectl get svc,ep,endpointslice -l app=nginx -n default
kubectl describe svc nginx | grep -E 'Selector|Endpoints|Type'
```

```yaml
apiVersion: v1
kind: Service
metadata:
  name: app-svc
spec:
  type: ClusterIP
  selector:
    app: myapp
  ports:
    - name: http
      port: 80
      targetPort: 8080
      protocol: TCP
  sessionAffinity: ClientIP
  internalTrafficPolicy: Local
```
