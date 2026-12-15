# 公网访问、Service/Ingress 差异与控制器选型的核心机制和生产边界是什么？

# 题目：公网访问、Service/Ingress 差异与控制器选型的核心机制和生产边界是什么？

## 面试官考察点

- 能否对 Service NodePort / LoadBalancer / Ingress / Gateway API 四种外部暴露方式做出清晰对比。
- 是否理解在云厂商环境和裸金属环境下公网暴露的架构差异。
- 能否根据业务需求（协议类型、延迟要求、安全等级）选择合适的暴露方式和控制器。

## 回答思路

1. 先建立对比框架：七层 vs 四层、统一入口 vs 独立入口、云原生 vs 自建。
2. 展开不同环境下的方案组合：云厂商（ALB/NLB + Ingress）、裸金属（MetalLB + NodePort + 硬件 LB）。
3. 最后给出选型决策矩阵。

## 标准答案

把服务暴露到公网有四种方案，按层级递进：

1. NodePort：最原始的方案。每个节点开一个端口，直接对公网。没有任何七层功能、没有 TLS、端口管理混乱。生产唯一还用它的是作为外部 LB 的后端（LoadBalancer 类型的内部实现）或临时调试。

2. LoadBalancer Service：每个 Service 一个云 LB。优势是配置简单、四层直通延迟低、支持非 HTTP 协议。劣势是每个 LB 都要钱、TLS 要自己做或依赖云 LB 的 TLS、没有七层路由。适合 gRPC、WebSocket、数据库代理等非 HTTP 或需独立入口的场景。

3. Ingress + Ingress Controller：统一七层入口，一个 LB 承载所有 HTTP/HTTPS 流量。优势：TLS 统一管理、URL 路由、限流、认证、费用低（一个 LB）。劣势：只支持 HTTP/HTTPS（和有限的 TCP/UDP，通过 ConfigMap 扩展）、多一层七层处理增加延迟。是默认的标准选择。

4. Gateway API：Ingress 的继任者，面向角色分离（集群管理员定义 GatewayClass 和 Gateway，应用开发者定义 HTTPRoute）。表达能力远超 Ingress（header 路由、权重分流、跨 namespace 引用），是趋势但生态还在追赶。

控制器选型：
- NGINX Ingress Controller：生态最成熟、社区最大、性能稳定。annotation 多但配置碎片化。
- Traefik：配置支持 YAML/CRD/Docker labels，自动服务发现做得好，适合微服务多变的场景。
- AWS ALB Controller：本身就是一个 ALB，性能由 AWS 负责，不需要自己维护 NGINX Pod。但只能用在 AWS。
- Contour (Envoy-based)：基于 Envoy 的高性能方案，和 Gateway API 绑定紧密。

生产边界：一切公网入口的前面都要有 WAF 和 DDoS 防护。云厂商 LB 自带基础的 DDoS（如 AWS Shield Standard），但应用层攻击要靠 WAF。裸金属环境自建入口前面必须有硬件防火墙或云 WAF 服务。

## 简短回答

四种方案：NodePort 仅调试、LoadBalancer 四层直通（gRPC/WS/非 HTTP）、Ingress 七层统一入口（标准选择）、Gateway API 下一代角色分离。控制器：NGINX 最成熟、Traefik 自动发现好、AWS ALB 托管免运维、Contour+Envoy 高性能。公网入口必须有 WAF 和 DDoS 防护。

## 实战场景

某游戏公司后端：网关服需要 TCP 长连接（非 HTTP）+ 客户端 IP 透传。选择 LoadBalancer Service + NLB（Network Load Balancer）+ `externalTrafficPolicy: Local` 做四层直通，保证源 IP 不丢失。HTTP API 服则通过同一个 K8s 集群的 Ingress Controller 暴露，共享一个 ALB。两个入口互不干扰。

## 常见追问

### 追问 1：裸金属上怎么实现"LoadBalancer"？

MetalLB 是标准答案。Layer2 模式做 ARP 响应（小规模），BGP 模式宣告路由（大规模）。除此之外还有 kube-vip、PorterLB（BGP+ECMP）。如果不想引入额外组件，也可以用 NodePort + 外部硬件 LB（F5、HAProxy）。

### 追问 2：一个公网 IP 能同时暴露 TCP 和 HTTP 吗？

如果用的是云厂商的 ALB（Application Load Balancer，七层），只能 HTTP/HTTPS。如果用的是 NLB（Network Load Balancer，四层），可以同时 TCP + TLS + UDP。如果自建 NGINX，一个 IP 可以监听多端口，TCP stream 和 HTTP 可以共存（通过不同的监听端口）。

### 追问 3：自建 Ingress Controller 和云厂商 Ingress Controller 怎么选？

自建：更大的控制和自定义能力、避免厂商锁定、但需自己运维（升级、调优、排障）。云厂商：免运维、和云 WAF/监控集成好、但受限于厂商功能。混合方案：入口用云厂商 LB（DDoS + WAF），后端用自建 Ingress Controller 做复杂的七层路由。

## 易错点

- 公网暴露用 NodePort + 直接绑公网 IP，没有 TLS，等于明文传输 + 无安全防护。
- 在不需要七层功能时也上 Ingress Controller——增加了延迟和复杂度。
- 选型只看技术特性不看团队能力——复杂的方案团队维护不了等于给未来挖坑。

## 相关命令 / 配置 / 示例

```bash
# 审计公网暴露面
kubectl get svc -A -o json | jq -r '.items[] | select(.spec.type=="LoadBalancer" or .spec.type=="NodePort") | "\(.metadata.namespace)/\(.metadata.name) type=\(.spec.type) ports=\(.spec.ports[].port)"'

# 检查 IngressClass
kubectl get ingressclass -o custom-columns='NAME:.metadata.name,CONTROLLER:.spec.controller,DEFAULT:.metadata.annotations.ingressclass\.kubernetes\.io/is-default-class'

# 外部可达性测试
curl -v http://<public-ip> -H "Host: api.example.com"
```
