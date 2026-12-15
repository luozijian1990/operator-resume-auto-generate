# 生产环境中如何处理NetworkPolicy 原理、实现与使用场景复盘？

# 题目：生产环境中如何处理NetworkPolicy 原理、实现与使用场景复盘？

## 面试官考察点

- 能否复盘现有 NetworkPolicy 的覆盖度和有效性：是否存在未受保护的 namespace、策略是否真的如预期生效。
- 是否理解在 NetworkPolicy 实施过程中对应用行为的影响——尤其是长连接、DNS 缓存、服务网格 sidecar 的交互。
- 能否给出 NetworkPolicy 的灰度实施和生产推广方案。

## 回答思路

1. 建立 NetworkPolicy 审计框架：哪些 namespace 有策略、哪些没有、策略覆盖了什么流量、实际生效状态。
2. 展开推广方案：观察模式 → 告警模式 → 阻断模式，逐步收紧而不断业务。
3. 讨论 NetworkPolicy 与服务网格（Istio/Linkerd）的交互和分工。

## 标准答案

对已有集群做 NetworkPolicy 复盘，需要回答三个问题：谁被保护了、策略是否真的有效、有没有遗漏。

审计第一步：`kubectl get networkpolicy -A` 列出所有策略。计算覆盖率——有策略的 namespace 数 / 总 namespace 数。一个 namespace 完全没有 NetworkPolicy，意味着里面的 Pod 都是全通状态。

审计第二步：检查 default-deny 策略是否存在。仅仅有允许特定流量的策略是不够的——如果没有 default-deny 作为基线，未被策略选中的 Pod 仍然是全通。`kubectl get networkpolicy -A -o json | jq '.items[] | select(.spec.podSelector=={} and .spec.ingress==null)'` 查看是否有 default-deny ingress 策略（podSelector 为 {} 且 ingress 规则为空就是 default-deny）。

审计第三步：策略生效验证。用测试 Pod 在 namespace 内发起连接，确认允许的流量通、拒绝的流量不通。不要只靠代码审查——必须用实际的网络测试验证。脚本化这个验证过程，集成到 CI/CD 中。

灰度推广方案：
1. 观察阶段：部署 NetworkPolicy 但不做 default-deny，只配"允许"规则。用 Calico 的 flow log 或 Cilium Hubble 观察流量模式。
2. 告警阶段：在 staging 环境启用 default-deny，跑完整的集成测试，找出被阻断的合法流量并补策略。在 prod 环境用 dry-run 或日志模式记录被拒绝的流量。
3. 阻断阶段：在 prod 逐步启用 default-deny——先从不那么关键的 namespace 开始（如 dev、staging），最后到核心业务 namespace。每批启用后观察业务指标。

NetworkPolicy 与服务网格的分工：
- NetworkPolicy：工作在 L3/L4（IP:Port），由 CNI 在内核 iptables/eBPF 中执行。适合粗粒度的访问控制和出口限制。
- 服务网格（Istio/Linkerd）：工作在 L7（HTTP/gRPC），由 sidecar 代理（Envoy）执行。适合基于 JWT token、HTTP path、请求头、mTLS 的细粒度认证和授权。
- 两者互补：NetworkPolicy 做第一层"能不能通"的 L3/L4 防护；Service Mesh 做第二层"通了之后怎么处理"的 L7 认证授权。

## 简短回答

NetworkPolicy 审计：覆盖率（有策略的 namespace 比例）、default-deny 存在性、生效验证（实际测试而非代码审查）。推广：观察→告警→阻断，从非核心 namespace 逐步推进。NetworkPolicy（L3/L4 粗粒度）+ Service Mesh（L7 细粒度认证）互补。长连接不会被已建立的 NetworkPolicy 规则中断。

## 实战场景

审计发现 30 个 namespace 中只有 5 个有 NetworkPolicy，其中只有 2 个有 default-deny。在 staging 环境对其中一个 namespace 启用 default-deny 后，30% 的集成测试失败——发现大量跨 namespace 的"隐形依赖"（服务 A 调用了服务 B 的一个内部 API 之前没有被文档记录）。花了两周梳理所有合法流量、补齐策略后 staging 通过。prod 推广时采用分批次进行，每批 2-3 个 namespace，观察 3 天监控无异常再继续。

## 常见追问

### 追问 1：Service Mesh 的 AuthorizationPolicy 和 NetworkPolicy 谁更细？

AuthorizationPolicy（Istio）更细——可以基于 JWT claims、HTTP header、method、path 做决策。NetworkPolicy 只能看 IP、Port、Protocol。两者不冲突：建议先上 NetworkPolicy 做 L3/L4 隔离（防止最基础的横向移动），再用 AuthorizationPolicy 做 L7 认证授权。

### 追问 2：NetworkPolicy 怎么处理应用使用了随机端口或端口范围？

标准 NetworkPolicy 不支持端口范围。CiliumNetworkPolicy 的 `toPorts` 支持 `endPort` 字段做端口范围。Calico NetworkPolicy 也支持 `endPort`。如果必须在标准 K8s NetworkPolicy 上做——要么改应用固定端口，要么不限制端口（只做 IP/namespace 级控制）。

### 追问 3：怎么在 NetworkPolicy 中放行 kubelet 的健康检查和 readiness probe？

kubelet 执行探针时不经过 CNI 的网络策略路径（kubelet 直接通过 Pod IP 和端口访问容器），所以 NetworkPolicy 不会影响 kubelet 的探针。不需要专门放行 kubelet。但如果你用的不是 kubelet 探针而是外部监控（如 Prometheus Blackbox Exporter），那需要放行。

## 易错点

- 以为配了几条 allow 策略就有了安全——没有 default-deny 的话，未被策略盯上的 Pod 还是全通。
- default-deny 后忘记放行 CoreDNS egress（UDP 53），导致所有 Pod 的 DNS 查询失败。
- NetworkPolicy 测试只在 staging 做一次就在 prod 大规模启用——staging 和 prod 的调用关系可能有差异。

## 相关命令 / 配置 / 示例

```bash
# NetworkPolicy 审计
kubectl get networkpolicy -A -o custom-columns='NS:.metadata.namespace,NAME:.metadata.name,PODSELECTOR:.spec.podSelector,POLICYTYPES:.spec.policyTypes[*]'
kubectl get ns -o json | jq -r '.items[].metadata.name' | while read ns; do
  count=$(kubectl get networkpolicy -n $ns --no-headers 2>/dev/null | wc -l)
  echo "$ns: $count policies"
done

# Calico flow log 查看被拒绝的流量
calicoctl get felixconfiguration default -o yaml | grep -i log
kubectl logs -n kube-system <calico-node-pod> | grep -i "DROP"

# 网络策略生效验证
kubectl run nw-test --rm -it --image=busybox --labels=test=policy -- wget -O- --timeout=3 http://<target-svc>:<port>
```
