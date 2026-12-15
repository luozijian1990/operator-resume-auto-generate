# Pod DNS 解析流程与集群内服务寻址应该怎么向面试官讲清楚？

# 题目：Pod DNS 解析流程与集群内服务寻址应该怎么向面试官讲清楚？

## 面试官考察点

- 能否画出 Pod 内 DNS 解析的完整流程：`/etc/resolv.conf` → CoreDNS Service → CoreDNS Pod → 返回结果。
- 是否理解 CoreDNS 的插件链（kubernetes、forward、cache、rewrite）各自的作用。
- 能否解释 Pod 的 `dnsPolicy` 四种值（ClusterFirst、Default、None、ClusterFirstWithHostNet）的行为差异。

## 回答思路

1. 从 Pod 内 `cat /etc/resolv.conf` 开始，逐跳追踪 DNS 请求。
2. 展开 CoreDNS 的核心插件：kubernetes 插件提供集群内服务发现，cache 插件加速，forward 插件转发外部域名。
3. 说明 Pod dnsPolicy 的选择和常见配置场景。

## 标准答案

Pod 内 DNS 解析的起点是 `/etc/resolv.conf`。这个文件由 kubelet 根据 Pod 的 `dnsPolicy` 和集群 DNS 配置自动生成。默认 `dnsPolicy: ClusterFirst` 时内容大致是：

```text
nameserver 10.96.0.10
search <ns>.svc.cluster.local svc.cluster.local cluster.local
options ndots:5
```

其中 `10.96.0.10` 是 kube-system namespace 中 `kube-dns` Service（CoreDNS）的 ClusterIP。search domain 让你可以用短名称（如 `my-svc`）解析到 `my-svc.<ns>.svc.cluster.local`。`ndots:5` 的含义：如果域名中点的数量少于 5，先按 search domain 依次拼接尝试；否则直接按绝对域名解析。

当一个 Pod 内进程发起 DNS 请求时（如 `getaddrinfo("my-svc")`），Linux resolver 根据 `/etc/resolv.conf` 向 `10.96.0.10:53` 发送 UDP DNS 查询。这个包通过 Pod veth → 节点网络栈 → iptables/IPVS 规则匹配 ClusterIP:53 → DNAT 到某个 CoreDNS Pod IP。

CoreDNS 收到查询后，经过插件链：
1. **errors**：记录错误日志。
2. **health**：提供 `/health` 端点给 kubelet 做健康检查。
3. **ready**：提供 `/ready` 端点给 readinessProbe。
4. **kubernetes**：核心插件。根据查询域名在集群 DNS 域内（`cluster.local`）匹配 Service 和 Pod 名称。通过 API Server 的 watch 维护本地 DNS 记录缓存。
5. **cache**：缓存解析结果（默认 TTL 30 秒）。同一个 Service 的查询在 TTL 内不经过 kubernetes 插件，直接返回缓存。
6. **forward**：对于不在集群域内的查询（如 `google.com`），转发到上游 DNS（`/etc/resolv.conf` 中配置的外部 DNS，如 8.8.8.8 或云厂商 DNS）。
7. **rewrite**：可选的域名改写（如将 `db.example.com` 重写为 `db.default.svc.cluster.local`）。
8. **loop**：检测 DNS 转发环路（如上游 DNS 又指回了 CoreDNS）。

Pod dnsPolicy：
- `ClusterFirst`（默认）：集群内域名用 CoreDNS，外部域名通过 CoreDNS 转发。
- `Default`：继承节点的 `/etc/resolv.conf`，不经过 CoreDNS。适合不需要集群内服务发现的工具 Pod。
- `ClusterFirstWithHostNet`：使用 hostNetwork 的 Pod 默认用 Default，设置这个强制用 CoreDNS。
- `None`：完全自定义 `dnsConfig`，适合需要特定 DNS 配置的场景（如指向私有 DNS 服务器）。

## 简短回答

Pod DNS：/etc/resolv.conf → CoreDNS ClusterIP:53 → kubernetes 插件查 Service/Pod → cache 缓存 → 外部域名 forward 到上游。search domain 支持短名解析；ndots:5 决定是先拼 search domain 还是直接绝对解析。dnsPolicy 选 ClusterFirst（默认，用 CoreDNS）、Default（继承节点 DNS）、None（自定义）。

## 实战场景

Pod 内 `nslookup google.com` 超时 5 秒。排查：CoreDNS Pod 正常。`nslookup kubernetes.default` 秒回。进一步看 `/etc/resolv.conf` 发现 ndots 配置为 5。应用代码里用了 `metrics-collector` 这个短域名，Linux resolver 先按 search domain 拼接成 3 个不同的长域名（每个都需要一次 DNS 查询），三次都失败（NXDOMAIN）后才当做绝对域名解析，共 4 次查询。解决：应用代码用 FQDN（`metrics-collector.ns.svc.cluster.local`），或在 Pod dnsConfig 中把 ndots 改为 1。

## 常见追问

### 追问 1：CoreDNS cache 的 TTL 30 秒和 Service 变更之间有什么影响？

当 Service 的 ClusterIP 或后端发生变化时，CoreDNS 中的记录会实时更新（通过 watch API Server）。但已经缓存的结果在 TTL 过期前不会被更新。这 30 秒内，客户端可能拿到旧的 DNS 记录。大部分客户端库（Go、Java）在 TTL 过期后才重新查询，所以在 Pod 删除的 30 秒窗口内可能有连接失败。

### 追问 2：CoreDNS 挂了或性能不够怎么办？

标配：至少 2 个 CoreDNS 副本 + PodAntiAffinity（不调度到同节点）+ HPA（基于 CPU/内存自动扩缩容）。还可以在节点上部署 node-local-dns（在每个节点上运行 DNS 缓存 DaemonSet），Pod 先查本节点缓存，缓存 miss 再转发到 CoreDNS，大幅降低 CoreDNS 压力。

### 追问 3：Pod dnsPolicy: None 时的 dnsConfig 怎么写？

```yaml
dnsPolicy: None
dnsConfig:
  nameservers:
    - 10.0.0.53
  searches:
    - myns.svc.cluster.local
  options:
    - name: ndots
      value: "2"
```
适合需要完全控制 DNS 行为的场景（如配合私有 DNS 或防止 DNS 泄漏）。

## 易错点

- 应用里用短域名不写 FQDN，触发 ndots 搜索导致多次 DNS 查询增加了延迟。
- CoreDNS 只有一个副本——挂了整个集群 DNS 瘫痪。
- 修改 CoreDNS ConfigMap 的 Corefile 后语法错误，CoreDNS 启动失败但 kubelet 可能不报明显错误。

## 相关命令 / 配置 / 示例

```bash
# Pod DNS 配置
kubectl exec <pod> -- cat /etc/resolv.conf

# CoreDNS 状态
kubectl get pods -n kube-system -l k8s-app=kube-dns
kubectl logs -n kube-system -l k8s-app=kube-dns --tail=20
kubectl get cm coredns -n kube-system -o yaml

# DNS 解析测试
kubectl run dns-test --rm -it --image=busybox -- nslookup kubernetes.default
kubectl run dns-test --rm -it --image=busybox -- nslookup <svc>.<ns>.svc.cluster.local
```

```yaml
# CoreDNS Corefile 关键配置
apiVersion: v1
kind: ConfigMap
metadata:
  name: coredns
  namespace: kube-system
data:
  Corefile: |
    .:53 {
        errors
        health
        ready
        kubernetes cluster.local in-addr.arpa ip6.arpa {
          pods insecure
          fallthrough in-addr.arpa ip6.arpa
          ttl 30
        }
        prometheus :9153
        forward . /etc/resolv.conf {
          max_concurrent 1000
        }
        cache 30
        loop
        reload
        loadbalance
    }
```
