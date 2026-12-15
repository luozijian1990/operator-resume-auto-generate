# Service 功能、公开类型与 Endpoint 复盘应该如何落地？

# 题目：Service 功能、公开类型与 Endpoint 复盘应该如何落地？

## 面试官考察点

- 能否从"复盘"角度审视 Service 配置：Service type 选择是否合理、端口映射是否清晰、selector 是否和生产 Deployment 对齐。
- 是否理解 Service 的多端口配置中 name 字段的必要性和最佳实践。
- 能否在复盘时利用 `kubectl describe` 和 `kubectl get -o yaml` 快速发现配置不一致。

## 回答思路

1. 建立 Service 复盘清单：type 合理性、selector 一致性、端口映射正确性、后端可达性。
2. 展开多端口配置场景的常见错误和修正方法。
3. 说明复盘时如何通过对比 Service selector 和 Pod labels 发现隐藏的失配。

## 标准答案

对已有 Service 做复盘评审，不是查问题，而是验证"这个 Service 的配置是否经得起生产考验"。以下是复盘清单。

一、type 是否合理。统计这个 namespace 里所有 Service 的 type 分布：如果每个微服务都是一个 LoadBalancer，就是入口膨胀，应该收敛到 Ingress Controller。如果有 NodePort 直接对公网，应评估安全风险。

二、selector 是否和 Deployment 的 labels 对齐。用 `kubectl get deploy <name> -o jsonpath='{.spec.selector.matchLabels}'` 和 `kubectl get svc <name> -o jsonpath='{.spec.selector}'` 对比。两者不一定完全相同——Deployment 的 selector 还用于 ReplicaSet 管理，而 Service 的 selector 只需要覆盖选中这批 Pod。但生产建议对齐以减少混淆。

三、端口映射。port（Service 暴露端口）、targetPort（转发到容器端口）、containerPort（容器声明端口，信息性）、nodePort（节点端口）四者关系是否清晰。常见问题：targetPort 写成了 containerPort 但容器实际监听的端口跟 containerPort 不一致（containerPort 只是文档声明，Dockerfile 的 EXPOSE 只是元数据，都不强制）。多端口 Service 每个端口的 name 必填，且 name 应符合协议语义（http、grpc、metrics、tcp-xxx）以便监控和 Istio 等服务网格识别。

四、后端可达性。`kubectl get endpointslice` 确认有后端，且后端数量等于 Deployment 的 Ready 副本数。数量不一致时排查 readinessProbe、readinessGate、资源不足导致 Pending。

五、监控和告警。复盘中要确认 Service 是否有对应的 Prometheus 监控（ServiceMonitor/PodMonitor），是否有 EndpointSlice 为空或后端数量变化的告警。

## 简短回答

Service 复盘清单：type 是否合理（收敛到 Ingress Controller 而非每个服务一个 LB）、selector 是否和 Deployment labels 对齐、端口映射是否清晰（port/targetPort/containerPort 三层含义正确）、后端是否可达（EndpointSlice 数量和 Ready 副本数一致）。多端口每个 port 必须 name。复盘后应输出修正建议和监控覆盖计划。

## 实战场景

Code review 时发现 YAML：Service 的 targetPort 写 3000，但 Deployment 的 containerPort 写 8080。同事说"3000 是 Express 测试端口，8080 才是生产端口"。Deployment 已经更新到用 8080，但 Service 还指向 3000，导致老版本 Pod 能提供服务，新版本 Pod 连不上。复盘发现这是一次上线回滚滞后的遗留问题。修正 targetPort 为 8080 后解决。

## 常见追问

### 追问 1：复盘时怎么快速比对 Service selector 和 Pod labels？

```bash
diff <(kubectl get svc <name> -o jsonpath='{.spec.selector}' | jq -S .) <(kubectl get pods -l <all-possible-labels> -o jsonpath='{.items[0].metadata.labels}' | jq -S '. | {app, version, tier}')
```
用 jq 提取公共标签键，手动比对即可。

### 追问 2：Service 的 targetPort 可以不写数字写名字吗？

可以。如果容器 spec 里定义了 `ports[].name`，targetPort 可以引用这个名字而非数字。好处是端口号变化时 Service 不用改。但前提是容器 spec 里确实定义了 port name，且 Pod 内所有容器的端口名不冲突。

### 追问 3：怎么在复盘时评估一个 Service 该不该保留？

看三个月内的流量统计（如果有 Istio/Prometheus）；看对应 Deployment 的副本数是否为 0（可能是僵尸 Service）；看 Ingress 规则是否指向这个 Service。三者都无信号的建议下线。

## 易错点

- 复盘只扫一眼 YAML，不用 `kubectl get` 验证实际运行时状态。
- 以为 containerPort 有约束力——它只是信息性字段，应用可以监听完全不同的端口而不报错。
- Service 端口 name 写 `http` 但实际协议是 gRPC，导致服务网格（Istio）按 HTTP/1.1 协议解析失败。

## 相关命令 / 配置 / 示例

```bash
# Service 复盘比对命令
kubectl get svc <name> -o yaml | yq '.spec'
kubectl get deploy <related-deploy> -o jsonpath='{.spec.selector.matchLabels}'
kubectl get pod -l <selector> -o jsonpath='{.items[0].spec.containers[*].ports}'
kubectl get endpointslice -l kubernetes.io/service-name=<name> -o json | jq '.items[].endpoints | length'
```

```yaml
# 规范的端口定义（容器内）
spec:
  containers:
    - name: app
      ports:
        - name: http
          containerPort: 8080
          protocol: TCP
        - name: grpc
          containerPort: 9090
          protocol: TCP
---
# Service 引用端口名而非数字
apiVersion: v1
kind: Service
spec:
  ports:
    - name: http
      port: 80
      targetPort: http    # 引用容器端口名
```
