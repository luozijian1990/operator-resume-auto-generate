# kube-proxy 代理模式、规则修改与性能差异在生产环境中如何落地和排查？

# 题目：kube-proxy 代理模式、规则修改与性能差异在生产环境中如何落地和排查？

## 面试官考察点

- 能否给出 kube-proxy 在生产中遇到性能问题（Service 访问延迟突增、规则同步慢）的排查流程。
- 是否理解 kube-proxy 和 conntrack 的交互及 conntrack 表满导致的故障模式。
- 能否制定 kube-proxy 生产运维 SOP：监控指标、常见告警、模式切换流程。

## 回答思路

1. 先给故障模式分类：规则同步慢、conntrack 表满、IPVS 无响应。
2. 每类给出监控指标和排查命令。
3. 最后给出生产切换 IPVS 的 SOP 和回滚方案。

## 标准答案

kube-proxy 的生产故障通常表现为三种模式。

故障模式一：Service 间歇性不可达或新 Pod 长时间未加入后端池。排查：`kubectl logs kube-proxy -n kube-system | grep -E "sync|error|timeout"`。iptables 模式下常见 "Failed to sync" 错误——规则太多来不及同步。解决：要么切换到 IPVS，要么调大 `minSyncPeriod` 先止血（代价是变更延迟增加）。同时用 `iptables-save | wc -l` 确认规则数量是否异常膨胀。

故障模式二：随机连接超时或 reset，但 Pod 本身正常。排查：`conntrack -C` 或 `cat /proc/sys/net/netfilter/nf_conntrack_count` 看 conntrack 表使用率。如果接近 `nf_conntrack_max`（`cat /proc/sys/net/netfilter/nf_conntrack_max`），说明 conntrack 表满。现象：新连接无法建立，已有连接正常。解决：调大 conntrack max（`sysctl -w net.netfilter.nf_conntrack_max=262144`）或在 kube-proxy 配置里设 `conntrack.maxPerCore`。根本原因是 Service 流量太大或后端太多导致 conntrack 条目激增。

故障模式三：切换到 IPVS 后 kube-proxy 启动失败或 Service 不通。常见原因：内核没加载 IPVS 模块（`lsmod | grep ip_vs`），kube-proxy DaemonSet 没给 privileged 权限或没挂载 `/lib/modules`。解决：确认内核模块已加载，确认 DaemonSet template 的 securityContext 配置正确。

生产运维 SOP：
1. 监控指标：kube-proxy 的 sync_proxy_rules_duration_seconds（规则同步耗时）、network_programming_duration_seconds（网络编程延迟）、conntrack 使用率。
2. 告警：sync_proxy_rules_duration_seconds > 10s（iptables 模式）、conntrack 使用率 > 80%。
3. 切换 SOP：先在测试节点改 kube-proxy ConfigMap → 滚动重启 kube-proxy DaemonSet → 在节点上验证 `ipvsadm -Ln` 有内容 → 观察 Service 延迟 → 推广到全集群。

## 简短回答

kube-proxy 故障三类：规则同步慢（iptables 规则太多，切换 IPVS 或调大 minSyncPeriod）、conntrack 表满（调大 nf_conntrack_max）、IPVS 模块缺失（确认内核模块和 DaemonSet 权限）。监控指标：sync_proxy_rules_duration_seconds、conntrack 使用率。切换 IPVS 要滚动重启 DaemonSet 并验证 ipvsadm 输出。

## 实战场景

集群中部分 Service 间歇性返回 connection refused。查 Pod 和 EndpointSlice 都正常，查 kube-proxy 日志无报错。最后 `conntrack -S` 发现 "table full, dropping packet"。当前 `nf_conntrack_max` 是默认的 65536，而集群 Service 流量高（每天数十亿请求）。调大到 524288 并重启 kube-proxy 后恢复。长期方案：切换到 IPVS 模式降低 conntrack 压力（IPVS 用内部连接表而不完全依赖 conntrack 做 NAT）。

## 常见追问

### 追问 1：kube-proxy 切换模式过程中是否有流量中断？

滚动更新 kube-proxy DaemonSet 时，正在更新的节点短暂没有 kube-proxy 在运行。已有的 conntrack 连接不中断，但新连接会失败。建议用 `updateStrategy: RollingUpdate` 加 `maxUnavailable: 1`，且最好在低峰期操作。

### 追问 2：怎么验证 kube-proxy 规则同步是否完成？

在节点上执行 `iptables-save -t nat | grep KUBE-SVC-<service-hash>` 或 `ipvsadm -Ln | grep <ClusterIP>`，确认规则存在且后端列表和 EndpointSlice 一致。用 `curl http://<ClusterIP>:<port>` 验证实际转发。

### 追问 3：kube-proxy 的 NFTables 模式是什么？

Kubernetes 1.29 引入的 nftables 模式是 iptables 的继任者，使用 Linux nftables 框架代替 legacy iptables。nftables 内核性能更好（单次事务提交而非逐条写入），API 更现代。目前（1.29+）是 beta 状态，适合测试和中小规模集群。生产大规模集群目前仍推荐 IPVS。

## 易错点

- 在 IPVS 模式下用 iptables 命令排查，看到没有 KUBE-SVC 链就以为规则丢失。
- conntrack 表满后只重启应用 Pod 不能解决问题——conntrack 条目是内核级资源，必须调大 max 或降低流量。
- DaemonSet 重启 kube-proxy 后忘记检查 IPVS 模块是否在新节点上加载（节点扩缩容时新节点可能没加载）。

## 相关命令 / 配置 / 示例

```bash
# kube-proxy 健康检查
kubectl get pods -n kube-system -l k8s-app=kube-proxy -o wide
kubectl logs -n kube-system <kube-proxy-pod> --tail=30 | grep -E 'error|warn|sync'

# conntrack 检查
conntrack -C
cat /proc/sys/net/netfilter/nf_conntrack_max
sysctl net.netfilter.nf_conntrack_max

# IPVS 模式验证
ipvsadm -Ln | head -20
lsmod | grep ip_vs
kubectl exec -n kube-system <kube-proxy-pod> -- ipvsadm -Ln
```

```yaml
# kube-proxy DaemonSet 必要配置（IPVS 模式）
apiVersion: apps/v1
kind: DaemonSet
spec:
  template:
    spec:
      hostNetwork: true
      containers:
        - name: kube-proxy
          securityContext:
            privileged: true
          volumeMounts:
            - name: lib-modules
              mountPath: /lib/modules
              readOnly: true
      volumes:
        - name: lib-modules
          hostPath:
            path: /lib/modules
```
