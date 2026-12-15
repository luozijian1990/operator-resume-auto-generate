# Pod WSS/RSS、kubectl top 和 Linux free 的内存口径为什么会不一致？

# 题目：Pod WSS/RSS、kubectl top 和 Linux free 的内存口径为什么会不一致？

## 面试官考察点

- 是否理解容器内存指标来自 cgroup，主机 free 来自整机内存视角。
- 是否能区分 RSS、working set、cache、inactive_file 等口径。
- 是否能用 Prometheus/cAdvisor 指标解释 OOM 与容量判断。

## 回答思路

1. 先说明主机和容器统计边界不同。
2. 再解释 RSS、WSS 和 cache 是否计入。
3. 最后给出排查和告警建议。

## 标准答案

`kubectl top` 通常来自 Metrics Server，对容器内存更接近 working set 口径；Prometheus/cAdvisor 中常见 `container_memory_working_set_bytes` 会排除部分可回收 inactive_file，而 RSS 更接近进程实际常驻内存。Linux `free` 是节点视角，会把 page cache、buffer、available 等统一展示，不能直接与某个 Pod 的 cgroup 口径相加比较。

生产排障要同时看容器 limit、working set、RSS、cache、OOM kill、节点可用内存和 kubelet eviction。判断 Pod 是否有 OOM 风险时，不能只看主机 free，也不能只看 RSS；要看 `container_memory_working_set_bytes / container_spec_memory_limit_bytes`、重启原因和节点内存压力。

## 简短回答

Pod 内存来自 cgroup，主机 free 来自整机；WSS 通常排除部分可回收缓存，RSS 更接近常驻页。kubectl top、Prometheus 和 free 口径不同，排障要结合 limit、OOM、节点压力和 cAdvisor 指标。

## 实战场景

某 Pod kubectl top 显示 1.5Gi，但进容器看 free 似乎很多，这是因为容器看到的命名空间和主机缓存口径不同，应回到 cgroup 和 kubelet 指标判断。

## 常见追问

### 追问 1：WSS 比 RSS 更适合做容器告警吗？

多数场景 WSS 更接近不可轻易回收的工作集，适合容量告警；但内存泄漏分析仍要结合 RSS、堆内存和进程指标。

### 追问 2：kubectl top 和 Prometheus 数字不一样一定是谁错了吗？

不一定。采集源、统计窗口、口径、刷新延迟和 Metrics Server 聚合都会造成差异。

### 追问 3：节点 free 很少是否一定要扩容？

不一定。Linux 会使用空闲内存做缓存，要看 available、eviction、Pod limit 使用率和业务延迟。

## 易错点

- 把主机 free 与 Pod 内存直接对齐。
- 只用 RSS 或只用 WSS 判断所有问题。
- 忽略 memory limit、OOMKilled 和 kubelet eviction 信号。

## 相关命令 / 配置 / 示例

```bash
kubectl top pod -A
kubectl describe pod <pod> | grep -A3 -i oom
container_memory_working_set_bytes
container_memory_rss
```
