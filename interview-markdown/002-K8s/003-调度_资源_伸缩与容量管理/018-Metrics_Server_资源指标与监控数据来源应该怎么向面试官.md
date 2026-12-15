# Metrics Server、资源指标与监控数据来源应该怎么向面试官讲清楚？

# 题目：Metrics Server、资源指标与监控数据来源应该怎么向面试官讲清楚？

## 面试官考察点

- 能否画出完整的数据采集链路：cAdvisor（kubelet 内嵌）→ kubelet metrics/resource endpoint → metrics-server aggregation → API Server metrics API → kubectl top / HPA。
- 是否理解 metrics-server 和 Prometheus Adapter 的分工——一个提供 Resource Metrics API（CPU/内存），一个提供 Custom Metrics API（自定义指标和外部指标）。
- 能否讲清 `kubectl top` 的数据为什么不"实时"——metrics-server 默认 60s 采集间隔 + kubelet 的 cAdvisor 也有自己的采集间隔。

## 回答思路

1. 先画清楚 `kubectl top` 的数据是怎么从内核到 kubectl 终端的——这条链路是理解整个 metrics 体系的基础。
2. 再区分三个 Metrics API（Resource / Custom / External）以及各自的提供者和用途。
3. 最后讲 metrics-server 部署和调优的常见参数。

## 标准答案

`kubectl top pod/node` 的数据链路如下：最底层是每个节点 kubelet 内嵌的 cAdvisor——它从 cgroup 文件系统和内核统计中采集每个容器的 CPU、内存、磁盘、网络指标。kubelet 将 cAdvisor 的数据通过内置的 `/metrics/resource` 和 `/stats/summary` endpoint 暴露。metrics-server（作为集群内聚合 API 服务部署）周期性从每个节点的 kubelet `/metrics/resource` 端点拉取数据（默认 60s 间隔），聚合后通过 `metrics.k8s.io` API 注册到 K8s API 的聚合层。kubectl top 向 API Server 发 Metrics API 请求，由 API Server 转发给 metrics-server 返回结果。整个链路有多级聚合和缓存，所以 `kubectl top` 的数据不是实时的——有 60s 到 90s 的滞后。

K8s 有三个级别的 Metrics API。Resource Metrics API（`metrics.k8s.io`）：由 metrics-server 提供，只包含 CPU 和内存的当前瞬时使用量——这是 kubectl top 和 HPA（Resource 类型指标）的数据来源。Custom Metrics API（`custom.metrics.k8s.io`）：由 Prometheus Adapter（或类似适配器）提供，包含任何 Prometheus 里的自定义指标——如 `http_requests_per_second`、`queue_length`。HPA v2 的 Pods/Object 类型指标用这个 API。External Metrics API（`external.metrics.k8s.io`）：也由 Prometheus Adapter 提供，但用于来自集群外部的指标——如云厂商的队列长度（SQS）、CDN 流量等。从 Resource → Custom → External，抽象层级越来越高、通用性越来越差但灵活性越来越强。

metrics-server 的常见部署调优：`--metric-resolution` 控制采集和聚合粒度（默认 60s，生产可调 30s 但要考虑内存开销）；`--kubelet-insecure-tls` 用于测试环境跳过 kubelet TLS 验证（生产应用 CA 证书）；`--kubelet-preferred-address-types` 控制访问 kubelet 时用 NodeIP 还是 InternalDNS（网络策略严格的集群可能需要指定）；`--requestheader-*` 系列参数配置与 API Server 的认证代理。

## 简短回答

指标从 cAdvisor → kubelet /metrics/resource → metrics-server 聚合（每 60s）→ metrics.k8s.io API → kubectl top。三个 Metrics API：Resource（metrics-server, CPU/内存瞬时值）、Custom（Prometheus Adapter, 集群内自定义指标）、External（Prometheus Adapter, 集群外指标）。kubectl top 有 60-90s 延迟，不实时。

## 实战场景

HPA 突然全部 Unknown，kubectl top 也报 `error: metrics not available yet`。排查步骤：`kubectl get apiservices | grep metrics` 看 metrics.k8s.io 是否 Available → `kubectl get pods -n kube-system | grep metrics-server` 看 metrics-server Pod 是否 Running → `kubectl logs -n kube-system <metrics-server-pod>` 看有没有 `unable to fetch metrics from kubelet` 之类的错误。常见原因：某节点 kubelet 证书过期导致 metrics-server 采集失败后全局拒绝服务（v0.5.x 之前版本有此行为，v0.6+ 增加了部分节点的容错）。

## 常见追问

### 追问 1：metrics-server 挂了 HPA 还能工作吗？

HPA 会进入 Unknown 状态，不扩不缩——这是"安全失败"策略（宁可不变也不要误扩误缩）。所以 metrics-server 是 HPA 核心依赖，生产需要高可用部署（多副本 + PDB）。

### 追问 2：Prometheus Adapter 和 metrics-server 能相互替代吗？

不能。metrics-server 只提供 CPU/内存的瞬时值，Prometheus Adapter 提供任意 PromQL 查询结果。但 metrics-server 是 kubelet cAdvisor 数据的简单聚合，Prometheus 需要部署整套 Prometheus + adapter 链路。实际生产通常两者并存：metrics-server 支撑 kubectl top 和基本 CPU/内存 HPA，Prometheus Adapter 支撑自定义指标 HPA。

### 追问 3：为什么不用 Prometheus 直接做 HPA 的数据源而要多一层 adapter？

HPA 通过 Metrics API 读取数据（K8s 标准），Prometheus 通过自己的 API 暴露数据（非 K8s 标准）。adapter 的作用是把 PromQL 查询结果转换成 K8s Metrics API 的格式，这样 HPA 无需知道底层是什么——这就叫"统一抽象"。好处是不绑定特定监控系统。

## 易错点

- metrics-server 没装就配了 HPA——HPA 状态 Unknown，新人查半天不知道为什么不扩容。
- kubectl top 看到的数据用来做容量规划——它是瞬时值，应看长期趋势（Prometheus 的 range query）做规划。
- 在不需要自定义指标的简单场景部署 Prometheus + adapter 全套——重量级方案推高了运维成本，简单场景 metrics-server 就够了。

## 相关命令 / 配置 / 示例

```bash
# 验证 metrics API 可用性
kubectl get apiservices v1beta1.metrics.k8s.io

# kubectl top 的原始 API 输出
kubectl get --raw /apis/metrics.k8s.io/v1beta1/pods | jq .

# 查看 metrics-server 日志（排查采集失败）
kubectl logs -n kube-system deploy/metrics-server --tail=50

# 安装 metrics-server（生产需配置 CA 证书和 kubelet TLS）
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```
