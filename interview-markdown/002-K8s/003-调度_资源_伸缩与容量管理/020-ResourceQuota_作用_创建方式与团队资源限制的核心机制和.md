# ResourceQuota 作用、创建方式与团队资源限制的核心机制和生产边界是什么？

# 题目：ResourceQuota 作用、创建方式与团队资源限制的核心机制和生产边界是什么？

## 面试官考察点

- 能否区分 ResourceQuota 的计算对象类型（compute resources 如 cpu/memory vs object count 如 pods/services/secrets vs 扩展资源如 nvidia.com/gpu）。
- 是否理解 ResourceQuota 和 LimitRange 的配合关系——前者给 namespace 设总天花板，后者给每个容器设默认和边界。
- 能否讲清 ResourceQuota 的 scope 机制（NotBestEffort / Terminating 等）及 quota 对 requests 和 limits 的分别限制能力。

## 回答思路

1. 先讲 ResourceQuota 的种类——它不是只能限制 CPU/内存，对象数量配额在多租户里更重要。
2. 再展开 quota scope 的四种类型和它们的实际用途。
3. 最后把 ResourceQuota + LimitRange + namespace 三个对象串成多租户治理的框架。

## 标准答案

ResourceQuota 能限制的远不止 CPU 和内存。它分三大类。第一类计算资源：`requests.cpu`、`requests.memory`、`limits.cpu`、`limits.memory`——分别限制该 namespace 下所有 Pod 的总 requests 和总 limits。注意 requests 和 limits 可以分开设 quota 上限——`limits.cpu: 100` 和 `requests.cpu: 50` 意味着该 namespace 总 limits 不超 100 核、总 requests 不超 50 核（鼓励 requests < limits，允许一定的 overcommit）。第二类对象数量：`count/pods`、`count/services`、`count/secrets`、`count/configmaps`、`count/persistentvolumeclaims` 等——限制该 namespace 下某类对象的总数，防止某个应用泄露式创建导致 etcd 过大、API Server 过载。第三类扩展资源：`requests.nvidia.com/gpu`、`requests.hugepages-2Mi` 等——限制特殊硬件的使用。

Quota scope 提供了更精细的筛选。四个内置 scope：`Terminating`（匹配 `activeDeadlineSeconds` 非空的 Pod，即"有期限的"）——通常给 Job/CronJob 单独设 quota；`NotTerminating`（无期限的 Pod）——常规服务和 Deployment；`BestEffort`（QoS 为 BestEffort 的 Pod）——通常给这个 scope 设 quota 为 0，禁止 BestEffort Pod；`NotBestEffort`（QoS 非 BestEffort）——只统计有 requests/limits 的 Pod。一个 ResourceQuota 可以同时设多个 scope（AND 关系）。

ResourceQuota 和 LimitRange 的配合是 namespace 治理的基础框架。ResourceQuota 画了"整个 namespace 最多用多少"的总线，LimitRange 画了"每个容器至少/至多设多少"的边界。两者结合：一个团队 namespace 配 `ResourceQuota: {requests.cpu: 20, requests.memory: 40Gi}` + `LimitRange: {default: {cpu:500m, memory:256Mi}, max: {cpu:2, memory:4Gi}}`——这个团队最多申请 20 核、40Gi，且单个容器不能超过 2 核、4Gi。既防单个应用吃光团队配额，又保证了全团队不超总预算。加上 `LimitRange: {maxLimitRequestRatio: {cpu: "2", memory: "1.5"}}` 还能限制 claims/limits 的比例——防止有人 request 1Gi 但 limit 64Gi 的风险敞口。

## 简短回答

ResourceQuota 限制 namespace 的总量：计算资源（requests/limits 的 cpu/memory）、对象数量（count/pods, secrets, configmaps 等）、扩展资源（GPU）。Scope 按 Pod QoS 和生命周期分类限制。ResourceQuota + LimitRange = namespace 治理双保险——前者画总天花板，后者设每容器边界。

## 实战场景

开发团队一个测试 namespace 里 Secrets 数量暴涨到 5000+，导致 etcd 写入速度下降影响全集群性能。根因是 CI 流水线每次部署都创建新 Secret 且不清理旧的。解决：给该 namespace 设 `ResourceQuota: {count/secrets: 200}` 硬限制 → CI 部署超出即失败→团队被迫清理旧 Secrets。同时加 `count/configmaps: 500` 和 `count/pods: 100` 全面限制对象数量。

## 常见追问

### 追问 1：ResourceQuota 对已存在的对象生效吗？

只对新建/更新操作生效。已有的超额对象不会被自动删除——所以应用 quota 之前最好先清理，或在低谷期窗口操作。`kubectl describe quota` 可以看当前使用量和剩余量。

### 追问 2：多个 ResourceQuota 同在一个 namespace 怎么处理？

K8s 会把它们的效果"加"起来——取最严格的限制。比如 Quota-A 设 `requests.cpu: 10`，Quota-B 设 `requests.cpu: 5`，实际操作时 5 的限制先生效。这不是推荐做法——一个 namespace 一个 quota 最清晰。

### 追问 3：ResourceQuota 怎么和 RBAC 配合做多租户？

RBAC 用 RoleBinding 把一个 user/group 限制到特定 namespace，ResourceQuota 限制了该 namespace 的总用量。两件事分别做：RBAC 控制"谁能访问"，ResourceQuota 控制"能用多少"。这是多租户治理的基础层。更高级的用 project/tenant CRD（如 KubePlus、Hierarchical Namespace Controller）来做层级嵌套。

## 易错点

- 设了 ResourceQuota 的 requests.cpu 忘了设 limits.cpu——Pod 创建时如果不设 limits，且 LimitRange 的 defaults 也不存在，Pod 可以无限用 CPU，突破了最初的限制意图。
- `count/secrets` 配额写 0 以为会禁止创建——实际上 0 表示"不限制"，要真正禁止需用准入控制器（如 OPA）或在 LimitRange 层次处理。
- 扩展资源的 quota 名称拼错——`nvidia.com/gpu` vs `nvidia.com/gpus` vs `gpu` 取决于设备插件注册的名称，在 `kubectl describe node` 的 Capacity 段确认准确名称。

## 相关命令 / 配置 / 示例

```yaml
# ResourceQuota 示例
apiVersion: v1
kind: ResourceQuota
metadata:
  name: team-quota
  namespace: team-ml
spec:
  hard:
    requests.cpu: "20"
    requests.memory: "40Gi"
    limits.cpu: "40"
    limits.memory: "80Gi"
    requests.nvidia.com/gpu: "4"
    count/pods: "50"
    count/services: "10"
    count/secrets: "200"
    count/configmaps: "500"
    persistentvolumeclaims: "20"
```

```bash
# 检查配额使用情况
kubectl describe resourcequota -n team-ml

# 列出所有 namespace 的 ResourceQuota
kubectl get resourcequota -A
```
