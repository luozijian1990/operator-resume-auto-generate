# NetworkPolicy 概念、默认连通性与流量控制对象应该怎么向面试官讲清楚？

# 题目：NetworkPolicy 概念、默认连通性与流量控制对象应该怎么向面试官讲清楚？

## 面试官考察点

- 能否讲清 NetworkPolicy 的核心模型：白名单而非黑名单、选中 Pod 后该方向才受限、多个策略是允许的并集。
- 是否理解 podSelector、namespaceSelector、ipBlock 三种选择器的组合逻辑（AND/OR）及典型场景。
- 能否说明 NetworkPolicy 生效的前提（CNI 支持）和常见 CNI 的支持情况。

## 回答思路

1. 先破除最大误区："K8s 默认拒绝"——默认是"全允许"，只有被 NetworkPolicy 选中后才变白名单。
2. 展开三种选择器的语义：podSelector AND namespaceSelector OR ipBlock。
3. 说明 CNI 支持要求，以及不支持 NetworkPolicy 的 CNI 创建策略会怎样（静默不生效）。

## 标准答案

NetworkPolicy 的核心模型必须理解清楚，否则越配越乱。

第一准则：Kubernetes 默认网络是全允许的——任何 Pod 可以和任何其他 Pod 通信（只要 IP 可达）。这不是安全设计，是简单性设计。NetworkPolicy 的作用不是"给你安全"，而是"给你一个工具来限制"。

第二准则：白名单模型。当某个 Pod 被至少一条 NetworkPolicy 选中后（通过 podSelector），该 Pod 在对应方向（ingress/egress）上的行为变为"默认拒绝，只允许策略中明确声明的流量"。注意：策略是按方向独立生效的——如果你对 Pod 只写了 ingress 策略，egress 方向仍然全允许。

第三准则：多条策略是并集（union）。三条策略都允许的流量集合是三条各自的"并"——只要有一条策略允许，流量就能通过。这和白名单语义一致，但常常被误解为"最严格策略生效"或"按顺序匹配"。

三种选择器的组合：
- `podSelector`：选中一组 Pod（通过 labels）。通常用于"允许这个 namespace 中 app=frontend 的 Pod 访问"。
- `namespaceSelector`：选中一个或一组 namespace（通过 labels）。必须和 podSelector 配合使用——两者是 AND 关系（选中"那个 namespace 中的那些 Pod"）。
- `ipBlock`：指定 CIDR 范围，但只能用于集群外部的 IP（因为集群内 Pod IP 会变）。ingress 策略中 ipBlock 没什么用（你无法预测外部客户端 IP），egress 策略中常用（限制 Pod 只能访问特定外部 CIDR）。
- 同一规则中 podSelector/namespaceSelector 和 ipBlock 是 OR 关系："允许选中的 Pod 或来自这个 CIDR 的流量"。

CNI 支持：这是 NetworkPolicy 最大的前置条件。如果你创建了 Policy 但 CNI 不支持，策略静默不生效——不报错、不告警、Pod 仍全通。支持 NetworkPolicy 的 CNI：Calico、Cilium、Weave Net、Kube-router、Antrea。不支持或有限支持：Flannel（需配合 Calico policy-only 模式）、Canal（Flannel + Calico policy 的组合方案）。

## 简短回答

NetworkPolicy 是白名单访问控制：K8s 默认全允许，Pod 被策略选中后该方向变默认拒绝+只允许规则中声明的流量。多策略是并集（有一条允许就通过）。podSelector、namespaceSelector（AND）、ipBlock（OR）三种选择器组合。前提是 CNI 支持（Calico/Cilium/Weave），Flannel 默认不支持。

## 实战场景

运维为支付 namespace 创建了一条 ingress deny-all 策略后，发现 Prometheus 监控采集也断了。根因：deny-all 策略选中了所有 Pod，阻止了所有 ingress 流量——包括监控的 metrics scrape。修复：在 deny-all 基础上添加允许监控的策略：`namespaceSelector: monitoring` + `podSelector: prometheus`，放行 `tcp/9090` 端口。教训：写 deny-all 前先把 DNS、监控、健康检查、Ingress Controller 的流量梳理出来并放行。

## 常见追问

### 追问 1：NetworkPolicy 的 podSelector 为空 `{}` 是什么意思？

选中该 namespace 中的所有 Pod。这是写 default-deny 策略的标准写法——ingress/egress 的 from/to 为空意味着不允许任何流量（因为没有规则声明任何允许）。K8s 文档中推荐的标准 default-deny 由此而来。

### 追问 2：namespaceSelector 必须配合 podSelector 吗？

是的。如果只写 namespaceSelector 不写 podSelector，语义是"选中该 namespace 中的任意 Pod（即使它们没有特定 label）"。等效于 podSelector: {}。但你不能让 namespaceSelector 和 podSelector 都不写——API Server 会拒绝（至少提供一个选择器）。

### 追问 3：NetworkPolicy 能限制 DNS 查询吗？

可以。NetworkPolicy egress 规则可以限制 Pod 向 CoreDNS（UDP/TCP 53）的访问。如果没有放行 DNS 端口的 egress 规则，且 Pod 被某条 egress 策略选中，则 Pod 发不出 DNS 查询——导致所有域名解析失败。生产里 default-deny egress 必须放行 `kube-system` namespace 的 UDP 53 端口。

## 易错点

- 创建了 NetworkPolicy 但 CNI 不支持——策略静默不生效，集群仍然是全通的。
- default-deny 策略写完后忘记放行 DNS（UDP 53），Pod 无法解析任何域名。
- 以为多条策略有优先级或顺序——它们只是并集，不存在"覆盖"或"顺序"。

## 相关命令 / 配置 / 示例

```bash
kubectl get networkpolicy -A
kubectl describe networkpolicy <name> -n <ns>
kubectl get pods -n <ns> --show-labels

# 测试策略是否生效
kubectl run test-src --rm -it --image=busybox --labels=app=test -- sh
# inside: wget -O- --timeout=3 http://<target-svc>:<port>
```

```yaml
# 标准 default-deny ingress
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
spec:
  podSelector: {}
  policyTypes:
    - Ingress

---
# 放行监控流量
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-monitoring
spec:
  podSelector: {}
  policyTypes:
    - Ingress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: monitoring
        - podSelector:
            matchLabels:
              app: prometheus
      ports:
        - port: 9090
          protocol: TCP
```
