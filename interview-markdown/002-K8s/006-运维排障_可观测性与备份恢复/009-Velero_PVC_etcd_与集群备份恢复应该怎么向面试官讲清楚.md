# Velero、PVC、etcd 与集群备份恢复应该怎么向面试官讲清楚？

# 题目：Velero、PVC、etcd 与集群备份恢复应该怎么向面试官讲清楚？

## 面试官考察点

- 能否区分三层备份的职责和工具选型：控制面状态（etcd snapshot）→ K8s 对象与声明式配置（Velero / Git）→ 持久化数据（CSI VolumeSnapshot / Velero Restic / 存储层自身快照），以及每层的 RPO 和恢复步骤。
- 是否理解 etcd snapshot 的正确用法、局限和恢复陷阱：v2 vs v3 API、etcdctl snapshot save 时的 `--endpoints` 指定 leader 的必要性、恢复后必须重建 API Server 证书和 service network 的原因。
- 能否讲清 Velero 备份的工作机制：Backup CR → 收集 Kubernetes 对象（排除特定资源如 events/secrets 可选加密）→ 可选卷快照（CSI plugin 或 Restic file-level backup）→ 上传到对象存储（S3/MinIO/Azure Blob）；Restore CR 的完整流程和冲突解决策略。

## 回答思路

1. 先定 RPO/RTO 目标——这不是备份技术细节，是业务对话。RPO（能丢多少数据）决定备份频率，RTO（多久能恢复）决定恢复架构（热备 vs 冷备 vs 跨集群恢复演练的自动化程度）。
2. 再分层讲备份：etcd 快照备份控制面状态 → Velero 备份 K8s 资源和（可选）卷数据 → 外部系统（数据库、对象存储）有自身的备份机制，K8s 备份不覆盖它们。
3. 最后强调恢复演练——每月一次的"blind restore drill"（从备份恢复到空集群，验证应用能否正常启动、数据是否完整）比备份本身更重要。

## 标准答案

K8s 备份不是一个工具做完所有事，而是按数据层级拆分的组合策略。

第一层是 etcd 快照。etcd 存储了整个集群的状态——Namespace、Pod、Deployment、ConfigMap、Secret、Service 等所有资源对象的存在和 spec/status。用 `etcdctl snapshot save` 可以生成一个二进制快照文件。但这只覆盖"K8s 认为世界应该是什么样的"，不覆盖任何持久化数据。etcd 快照的关键限制：恢复时必须先停 API Server（因为 API Server 会写入 etcd，恢复过程不可同时有写入），恢复后 etcd 的 member ID 和 cluster ID 都变了，需要重新注册其他 etcd 成员、重建 API Server 证书和 service network。这也是为什么 etcd 快照只适合整集群灾难恢复——用来恢复某个 namespace 或某个应用则太重了。

第二层是 K8s 对象的声明式备份。这层有两条路：Git（GitOps 仓库里的 YAML/Helm/Kustomize 本身就是"期望状态"的备份，且天然带版本历史，这是最轻量的方案）和 Velero。Velero 的核心价值不是"备份 YAML"（YAML 本来就应该在 Git 里），而是备份"YAML + 运行态快照的一致性"——Velero 的 Backup CR 在同一个时间点备份 Kubernetes 对象和卷数据（通过 CSI snapshot 或 Restic），确保恢复时对象和数据是同一个时间点。Restic file-level backup 适合不支持 CSI snapshot 的存储后端或需要跨存储平台迁移的场景。

第三层是持久化数据。PV 的数据不活在 etcd 里，etcd 只知道 PV/PVC 这个对象存在。PV 的实际数据在底层存储系统里——Ceph RBD、AWS EBS、GCE Persistent Disk、NFS 等。CSI VolumeSnapshot 是 K8s 原生方案：给 PVC 创建 VolumeSnapshot 对象，底层 CSI driver 调用存储的快照能力。快照通常是增量且秒级完成（云盘的快照是改时复制），RPO 可以做到小时级甚至实时。但 VolumeSnapshot 是 namespace-scoped 的——集群级灾难（如 etcd 挂了）需要先恢复 etcd 再恢复 VolumeSnapshot 引用，而快照本身在存储层还存着。

Velero + VolumeSnapshot 的组合实践中有一个常见设计：Velero 负责全局调度备份任务、备份 K8s 对象和跨存储层的一致性，VolumeSnapshot 负责卷级的增量快照（高频，RPO 在分钟级），而 etcd snapshot 单独跑一个 CronJob 或由托管集群自带（eks/aks/gke 控制面自带 etcd 备份）。

恢复演练是面试里必须提到的点。没有做过 restore drill 的备份方案是不可信的——备份文件可能存在但格式损坏、版本兼容性不匹配、恢复步骤依赖的知识只有写 backup script 的人知道。标准演练做法：每月在 staging 或灾备集群执行一次"blind restore"——团队只看文档执行，不能找写备份的人问，计量恢复时间。发现的问题（文档不准、权限缺失、依赖顺序）回写到 runbook。

## 简短回答

K8s 备份分三层：etcd 快照（控制面状态恢复，仅整集群灾难用）→ Velero（K8s 对象 + 卷数据一致性备份，支持选择性恢复 namespace）→ CSI VolumeSnapshot（持久化数据的高频增量快照）。etcd 快照恢复要重建证书和 service network，不适合粒度恢复。Velero + Restic/CSI 能按 namespace 粒度恢复。备份方案必须有月度恢复演练来验证可用。RPO/RTO 要按业务分层定义而非一刀切。

## 实战场景

运维人员误执行 `kubectl delete namespace production`（设了 namespace 的 finalizer 但被有权限的人 force 清），所有生产资源一起消失。恢复流程：(1) 确认 Velero 最近一次备份的 Backup CR 在对象存储中完好——`velero backup describe <backup> --details`；(2) 执行 `velero restore create --from-backup <backup> --include-namespaces production`；(3) Velero 按顺序重建 Namespace → RBAC → ConfigMap/Secret → Deployment → Service → Ingress；(4) CSI VolumeSnapshot 的数据由 Velero 的 CSI plugin 自动关联到重建的 PVC 上；(5) 应用 Pod 启动后验证数据完整性（检查数据库最新记录时间戳确认 RPO 确实在备份窗口内）。如果不依赖 Velero 而只用 etcd 快照恢复——恢复的是整个集群到快照时间点，把其他 namespace 的变更也回滚了，粒度太粗。

## 常见追问

### 追问 1：etcd snapshot restore 后为什么 API Server 可能起不来？

恢复 etcd 快照后，API Server 启动时需要连接 etcd 和验证证书。如果快照是旧版本 etcd 生成的（如 3.4 的快照恢复到 3.5），存储格式可能不兼容——etcd 在 3.5 版本有 schema 变更。另外，恢复后的 etcd 集群 member ID 变了，但 API Server 的 `--etcd-servers` 仍指向旧的 member list——需要重建 etcd 集群的 member 注册。还有 kubeadm 部署的集群，etcd 的证书 SAN 里包含节点 hostname，恢复后如果节点变了，证书验证不过。最佳实践是先在一个隔离环境做恢复测试，验证 API Server 能正常启动、`kubectl get nodes` 能看到节点，再在生产执行。

### 追问 2：Velero 的 Restic backup 和 CSI snapshot 什么时候分别用？

CSI snapshot 依赖底层存储提供商实现 CSI snapshot API，云盘（EBS/PD/Azure Disk）基本都支持，性能好（秒级）、增量小。但它绑定在特定存储后端——EBS 的快照只能在同 region 恢复，不能跨云迁移。Restic backup 是文件级备份——Velero 把 PV 挂到一个 sidecar 里，逐文件读取上传到对象存储，性能比 CSI snapshot 慢（尤其是大卷），但不依赖存储后端的 snapshot 能力，且生成的备份文件是通用的——可以跨存储类型、跨云甚至跨 K8s 发行版恢复。多数生产方案是默认用 CSI snapshot，对不支持 CSI 的存储降级到 Restic，关键应用同时做两种备份。

### 追问 3：Velero 能不能备份 etcd？

不能。Velero 只在 K8s API 层面工作——它备份的是 Kubernetes 对象（通过 API Server 的 GET/LIST 请求），不备份 etcd 的底层二进制数据。Velero 恢复的是 K8s 对象列表而非 etcd 的 raft log 和 snapshot。所以 Velero 不能替代 etcd snapshot。两者的分工是：日常 namespace 级恢复用 Velero，整集群灾难（etcd 数据损坏、所有 control plane node 丢失）用 etcd snapshot。

## 易错点

- 只做 etcd 快照以为能恢复 PVC 里的数据——etcd 只存 PV/PVC 元数据，不存实际数据，误删 PVC 后 etcd 恢复没用。
- Velero 备份成功了但从不做恢复演练——备份文件可能因对象存储 bucket policy 变更、Velero 版本升级不兼容而无法恢复。
- restore 时不检查数据一致性——备份时间点的应用可能正在写入（没有做 quiesce/flush），恢复后的数据库可能需要 crash recovery。

## 相关命令 / 配置 / 示例

```bash
# etcd snapshot
ETCDCTL_API=3 etcdctl --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /backup/etcd-$(date +%Y%m%d-%H%M).db
# 查看快照状态
ETCDCTL_API=3 etcdctl snapshot status /backup/etcd-20260622-0300.db --write-out=table

# Velero 备份
velero backup create prod-daily --include-namespaces production \
  --snapshot-volumes --storage-location default --ttl 720h
velero backup describe prod-daily --details
velero backup logs prod-daily

# 恢复（dry-run 先预览将创建哪些资源）
velero restore create --from-backup prod-daily --include-namespaces production --dry-run
velero restore create --from-backup prod-daily --include-namespaces production

# CSI VolumeSnapshot
kubectl get volumesnapshot -A
kubectl get volumesnapshotcontents
```

```yaml
# Velero Backup CR 示例 (timed schedule)
apiVersion: velero.io/v1
kind: Schedule
metadata:
  name: prod-hourly
  namespace: velero
spec:
  schedule: "0 * * * *"
  template:
    includedNamespaces:
      - production
    snapshotVolumes: true
    ttl: 168h                    # 7 天保留
    storageLocation: default
    volumeSnapshotLocations:
      - default
```
