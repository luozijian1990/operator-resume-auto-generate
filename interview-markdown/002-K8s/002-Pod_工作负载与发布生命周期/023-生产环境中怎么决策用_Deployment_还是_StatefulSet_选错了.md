# 生产环境中怎么决策用 Deployment 还是 StatefulSet？选错了怎么发现和纠正？

# 题目：生产环境中怎么决策用 Deployment 还是 StatefulSet？选错了怎么发现和纠正？

## 面试官考察点

- 能否用"三个问题决策法"（Pod 可互换吗？需要稳定网络身份吗？需要独立持久存储吗？）快速选型。
- 能否识别选错控制器后的症状——Pod 重建后数据丢失、IP 变化导致集群重平衡、DNS 解析中断。
- 是否知道在不丢数据的条件下从 Deployment 迁移到 StatefulSet 的步骤。

## 回答思路

1. 用三个问题形成决策树，每个答案导向对应的控制器。
2. 列举选错的三种典型症状和严重后果。
3. 给出迁移步骤：备份 → 创建 StatefulSet（不同名字）→ 数据迁移 → 切换流量 → 删 Deployment。

## 标准答案

选型决策可以归纳为三个问题，按顺序问。第一个问题："这个 Pod 挂了换一个新的，能否用同样的镜像顶替而不影响集群其他成员？"如果答案是"能"——比如 Web 服务器、API 网关、无状态微服务——用 Deployment。Pod 名称随机、IP 随机、重建后不需要保留任何本 Pod 独有的历史状态。如果答案是"不能"——比如数据库节点挂了后用新 Pod 顶替需要和集群成员重新达成共识、数据必须从持久卷恢复——继续问第二个问题。

第二个问题："每个 Pod 需要稳定不变的网络身份（DNS 名）吗？"StatefulSet 配合 Headless Service 为每个 Pod 提供稳定的 DNS 名（如 `kafka-2.kafka-headless.ns.svc.cluster.local`），Pod 重建后 DNS 名不变。如果不需要——比如 Redis 哨兵模式下哨兵自己通过配置文件管理拓扑，用 Deployment + PVC 也可以。如果需要——如 ZooKeeper、Etcd 集群依赖固定 DNS 做成员发现——必须 StatefulSet。

第三个问题："每个 Pod 需要独立的、不共享的持久卷吗？"StatefulSet 通过 volumeClaimTemplates 为每个 Pod 自动创建编号 PVC（如 `data-kafka-0`、`data-kafka-1`），Pod 重建后重新绑定到同一个 PVC，数据不丢。Deployment 的 PVC 要么共享（ReadWriteMany），要么需要手动管理多个 PVC 的对应关系——很脆弱。

选错控制器的典型症状。Deployment 跑数据库：Pod 被重建后名字和 IP 全变，集群 members 配置文件里旧的 IP 或名字失效，需要手动重新发现和加入。重建 Pod 时 PVC 对应关系丢失（如果为每个 Pod 手动创建了 PVC，但新 Pod 的名字变了，没法匹配旧 PVC），数据悬空。StatefulSet 多跑了无状态应用：创建和删除比 Deployment 慢（因为有序），且不需要独立 PVC 却自动创建了多个卷浪费存储。

从 Deployment 迁移到 StatefulSet 的步骤：第一步，备份数据（snapshot 或 dump）。第二步，写 StatefulSet YAML，注意 serviceName 指向一个新建的 Headless Service，volumeClaimTemplates 定义 PVC。第三步，对旧 Deployment 的数据做导出并导入到新 StatefulSet 各 Pod。第四步，切换客户端或上游指向新 Headless Service 的 DNS。第五步，验证流量和数据完整性后删除旧 Deployment。

## 简短回答

三问决策：Pod 可互换吗？→ 是（Deployment），否（继续）；需要稳定 DNS 身份吗？→ 是（StatefulSet）；需要独立持久卷吗？→ 是（StatefulSet）。选错症状：Deployment 跑有状态服务 → 重建后身份丢失/数据错乱/PVC 错配。迁移：备份 → 建 Sts + Headless Svc → 导数据 → 切流量 → 删旧 Deploy。

## 实战场景

一个团队用 Deployment 跑 MongoDB（1 主 2 从），某次节点故障后 Pod 被重建在新节点，PVC 挂载失败（因为旧 PVC 还关联着旧节点的 AZ，新节点在不同 AZ）。同时 Pod 的名字变了导致 MongoDB 集群配置中的主机名失效，副本集进入只读模式。团队花了 4 小时手动修复集群。后续改为 StatefulSet + volumeClaimTemplates，配合 topology spread constraints 控制跨 AZ 分布。

## 常见追问

### 追问 1：有些数据库（如 PostgreSQL）支持用 Deployment 跑单实例，这样行不行？

单实例 Postgres 用 Deployment 理论上可行——没有主从协调问题，Pod 重建后利用 PVC 的 Retain 策略重新挂载数据卷。风险在于重建时 Pod 名字变了，你需要确保 PVC 能被正确绑定到新 Pod——如果 PVC 是手动创建的不是自动供给的，Pod 重建后可能找不到"属于自己"的 PVC。更安全的方案即使是单实例也用 StatefulSet——它的 PVC 自动绑定机制让你完全不用操心。

### 追问 2：StatefulSet 的 Pod 被删了，PVC 会被自动删除吗？

默认不会。StatefulSet 的 PVC 独立于 Pod 生命周期存在——即使 Pod 删除重建，PVC 保留不变。删除 StatefulSet 时，PVC 也默认保留。从 1.27 起可以通过 `spec.persistentVolumeClaimRetentionPolicy` 显式控制 whenDeleted/whenScaled 时的行为。生产环境强烈建议保留默认行为（Retain），数据清理由人工确认后再做。

### 追问 3：能不能把 Deployment 的 Pod 改造成有状态行为？

有人尝试用 `hostname` 子字段或 `subdomain` 给 Deployment Pod 设固定主机名——但这只能影响 Pod 内的 hostname 命令输出，不影响 DNS 记录。K8s 内 DNS 解析是靠 Pod 名称 + Service 名称构建的，Deployment Pod 名称含随机 hash，无法形成固定记录。所以"改造"根本走不通——StatefulSet 的稳定 DNS 不是"配置出来的"，是其控制器设计和 Headless Service 配合的结果。

## 易错点

- 看到 StatefulSet 有"顺序启动"就以为是性能优化——实际上顺序是为了保证主从关系和数据一致性（如先启主再启从），不是优化。
- 迁移 Deployment 到 StatefulSet 时直接用 `kubectl edit` 改 kind——kind 是 immutable 字段，必须删除重建。
- 忘记 StatefulSet 需要 Headless Service（clusterIP: None）才能提供稳定 DNS——没配 Headless Service 的话每个 Pod 的 DNS 记录不会生成。

## 相关命令 / 配置 / 示例

```bash
# 快速对比 Deployment 和 StatefulSet Pod 的命名
kubectl get pods -l app=web     # Deployment: web-7d8f4c5b6-x9k3l
kubectl get pods -l app=mysql   # StatefulSet: mysql-0, mysql-1, mysql-2

# 验证 StatefulSet 的 PVC 绑定
kubectl get pvc -l app=mysql
kubectl get sts mysql -o jsonpath='{.spec.volumeClaimTemplates[*].metadata.name}'
```

```yaml
# Headless Service（StatefulSet 必要的配合）
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None            # Headless 的关键配置
  selector:
    app: mysql
  ports:
    - port: 3306
```
