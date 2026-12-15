# 无状态和有状态服务会如何影响 CI/CD 和部署架构？

# 题目：无状态和有状态服务会如何影响 CI/CD 和部署架构？

## 面试官考察点

- 能否准确区分无状态和有状态服务的本质差异，并说明在滚动更新、灰度发布和回滚策略上的不同处理方式。
- 是否知道有状态服务在 CI 测试中需要验证数据持久性、主从切换和扩容缩容后数据完整性，而不能只验证 API 响应。
- 能否说明有状态服务缩容或下线时 CI/CD 应该配合执行数据迁移、leader 转移等安全下线动作。

## 回答思路

1. 先明确区分标准：无状态服务把会话、文件和任务状态外置（Redis/DB/S3），实例可随时替换，适合 rolling/canary 零停机发布。有状态服务依赖本地数据、稳定网络身份或顺序（DB/消息队列/ES），需要 StatefulSet + PVC，不能直接用 Deployment 滚动。
2. 再讲有状态服务的 CI 测试差异：无状态只需验证 API 响应；有状态需要在 CI 中拉起真实存储引擎（临时 Postgres/etcd），验证数据持久性、主从切换、扩容后数据重平衡、备份恢复流程和磁盘故障场景——mock 存储会漏掉真实的数据一致性问题。
3. 最后讲部署编排差异：有状态服务发布前要检查集群健康状态和主从关系；K8s 中用 StatefulSet + podManagementPolicy: OrderedReady 保证顺序更新；下线必须触发 pre-stop hook 做数据排空、leader 转移和 graceful shutdown，不能简单 kubectl scale。

## 标准答案

无状态服务把会话、文件和任务状态放到外部存储或缓存，实例可随时替换，适合滚动、灰度和水平扩容。有状态服务依赖本地数据、稳定身份或顺序，例如数据库、消息队列和某些搜索节点，部署要考虑数据迁移、主从切换和备份。

描述项目架构时要讲入口流量、服务层、数据层、缓存、消息、配置、日志和监控，并说明哪些组件能自动扩容，哪些发布前需要维护窗口。

## 简短回答

围绕”无状态、有状态与服务架构表达”，重点说明它在交付链路中的位置、生产落地方式、风险控制和可验证结果。回答要落到具体工具、命令、配置或指标。

## 实战场景

某 SaaS 平台的无状态 API 服务用 K8s Deployment 做滚动更新，CI 构建镜像后 ArgoCD 自动同步——每次只替换 Pod，会话由 Redis 管理，更新过程中用户无感知。但其 Kafka 集群发布截然不同：CI 先检查各 broker 的 ISR 状态和 lag；用 StatefulSet 按序更新 broker，每台更新后等待 rebalance 完成再继续下一台；更新全程监控 topic under-replicated partitions，Fail 时自动回滚到上一镜像。

## 常见追问

### 追问 1：把一个有状态服务硬当成无状态部署会出什么问题？

典型事故：把 Kafka broker 或 Elasticsearch 节点当作无状态滚动更新，没有等数据再平衡就直接替换，导致副本丢失、索引损坏或消息中断。有状态服务部署前必须检查集群健康、主从关系和数据同步状态，需要 StatefulSet + PVC + podManagementPolicy 的配合，而不是 Deployment 滚动。发布过程中要做 leader 选举、数据重平衡和优雅退出。

### 追问 2：有状态服务的 CI 测试和无状态有什么不同？

有状态服务的测试需要验证数据持久性、主从切换、扩容缩容后数据再平衡、备份恢复流程和磁盘故障场景。CI 中要拉起真实存储（如临时 Postgres/etcd）而不是 mock，并测试多次部署后的数据完整性，而不仅是 API 响应。

### 追问 3：生产上有状态服务要缩容或下线，CI/CD 流水线需要配合做什么？

流水线不能直接减少副本数，要先触发数据迁移/重平衡流程：确保目标节点数据已同步、leader 已转移、消费者已 rebalance。通过 pre-stop hook 和 operator 实现安全下线，而不是简单 kubectl scale。下线后还要验证集群健康和数据完整性。

## 易错点

- 回答”无状态、有状态与服务架构表达”时只背定义，没有落到生产约束。
- 使用 latest 或覆盖 tag 发布。
- 依赖版本不固定导致不可复现。

## 相关命令 / 配置 / 示例

```yaml
# 无状态服务：Deployment 滚动更新
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-server
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0  # 零停机
  template:
    spec:
      containers:
      - name: api
        image: harbor.example.com/app/api:v2.4.1
        # 会话在 Redis，Pod 可任意重建
---
# 有状态服务：StatefulSet 顺序更新 + PVC
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: kafka
spec:
  podManagementPolicy: OrderedReady  # 按序更新，不能并行
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      partition: 2  # 灰度：只更新序号 >=2 的 Pod
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: [“ReadWriteOnce”]
      resources:
        requests:
          storage: 100Gi
```
```bash
# 有状态服务发布前检查集群健康
kubectl exec kafka-0 -- kafka-topics.sh --describe --under-replicated-partitions

# 缩容前触发数据迁移（通过 pre-stop hook 或 operator）
# StatefulSet 从 replica 5 缩到 3：kafka-4 -> kafka-3 依次迁移后下线
kubectl scale statefulset kafka --replicas 3
```
