# StorageClass、动态供给与访问模式在生产环境中如何落地和排查？

# 题目：StorageClass、动态供给与访问模式在生产环境中如何落地和排查？

## 面试官考察点

- 能否设计一个多 StorageClass 的分层存储架构：按性能、成本、用途分为不同 tier，并通过 annotation/label 控制 PVC 使用哪个 tier。
- 是否理解 provision 失败的排查链路：kubectl describe pvc -> provisioner logs -> 云厂商 API 返回错误。
- 能否讲清 StorageClass 参数变更（如改 type）对已绑定 PV 的影响——没影响，只影响新 provision 的卷。

## 回答思路

1. 先讲分层存储架构的设计：至少分 fast tier（SSD、数据库）、standard tier（通用）、shared tier（RWX 场景）三个 StorageClass。
2. 排查 provision 失败：PVC Pending -> describe PVC Events -> 如果有 `failed to provision volume`，去看 CSI provisioner 的 Pod 日志，通常是云 API 的 quota/权限/参数错误。
3. 讲清楚 StorageClass 是 immutable template 的含义——改了 SC 不影响已存在的 PV。

## 标准答案

多 StorageClass 的分层存储架构是生产集群的基本要求。典型设计：fast-ssd-sc 用高性能 SSD，provisioner 参数配高 IOPS 或预配吞吐，reclaimPolicy 为 Delete（便于回收），给数据库、消息队列、搜索引擎用。standard-hdd-sc 用普通 HDD 或低规格 SSD，成本低，给日志存储、备份、不太关键的持久化需求用。shared-nfs-sc 或 shared-efs-sc 提供 RWX 能力，给多个 Pod 共享读写的场景（如共享上传目录、WordPress 的 wp-content）。这个分层不是"做不做"的问题，是成本控制的基础——如果你把日志塞在高 IOPS SSD 上，月底云账单会很难看。

Provision 失败的排查要形成肌肉记忆。步骤一：`kubectl get pvc -n xxx` 看到 Pending，先 `kubectl describe pvc` 看 Events。如果是 `storageclass.storage.k8s.io "xxx" not found`，说明 PVC 引用了不存在的 SC 或者名字拼错。如果是 `failed to provision volume with StorageClass "xxx"`，那要看具体错误——可能是云 API 的 quota 不够、权限不足（CSI 驱动的 ServiceAccount/IAM Role 没有创建卷的权限）、parameters 不合法（比如 gp3 设了 50000 IOPS 超过了该容量档位上限）。步骤二：查 CSI provisioner 的 Pod 日志，通常在 kube-system 命名空间，`kubectl logs -n kube-system deploy/ebs-csi-controller -c csi-provisioner`。步骤三：如果 CSI 日志没有有用信息，直接在云控制台尝试用相同参数手动创建卷，判断是 K8s 侧问题还是云侧问题。

StorageClass 的不可变性容易误解。你改了 StorageClass 的 type 从 gp2 到 gp3，已经绑定到 PVC 的 PV 不会变——PV 在创建时就已经固化参数了。只有新创建的 PVC 用新参数。这意味着如果你想把所有存量卷从 gp2 升级到 gp3，不能靠改 StorageClass，得逐个处理：要么迁移数据到新卷，要么用云厂商提供的卷类型转换功能（如 AWS 的 modify-volume）。

## 简短回答

分层存储按性能和成本分 fast-ssd/standard-hdd/shared-rwx 三个 SC。Provision 失败从 describe PVC Events -> CSI provisioner logs -> 云 API 逐层排查。改 StorageClass 参数不影响已绑定的 PV，只影响新创建的卷——存量卷升级需要迁移或利用云厂商类型转换。

## 实战场景

生产上发现 GP2 的卷月度费用很高，决定新建 GP3 的 StorageClass。改了 SC 的 type 参数后，发现已有 PVC 还是用 GP2。排查后理解：StorageClass 是创建卷的模板，改模板不影响已创建的成品。解决方案：对关键数据库，用云厂商的 modify-volume 功能在线转换卷类型；对非关键服务，新部署自然用 GP3，旧卷随自然淘汰逐步替换。

## 常见追问

### 追问 1：怎么控制不同团队用不同 StorageClass？

通过 RBAC + ResourceQuota。创建 StorageClass 后，用 RBAC 控制哪些 namespace 的 ServiceAccount 能使用（use verb on storageclasses resource）。再配合 ResourceQuota 限制每个 namespace 能申请的 PVC 总容量（`requests.storage`），防止某个团队把存储池吃完。

### 追问 2：provisioner 挂了怎么办？

CSI provisioner 通常以 Deployment 部署，挂了 PVC 就 provision 不出来。但已经绑定 PV 的 Pod 不受影响——卷已经创建好了，挂载工作由节点上的 kubelet 和 CSI node plugin 完成，不需要 provisioner。所以 provisioner 挂了只影响"新增"，不影响"存量"。恢复后它会检查 pending 的 PVC 重新尝试 provision。

### 追问 3：为什么我改了 PVC 的 storageClassName 不生效？

PVC 的 storageClassName 是 immutable 的——创建后不能修改。这是为了防止你换一个 StorageClass 来绕过资源管控。如果必须"换"StorageClass，只能删除 PVC（确认 Reclaim Policy 和数据备份），重新创建 PVC 指定新的 SC。

## 易错点

- 以为改了 StorageClass 参数，已有 PV 也会跟着变——SC 是创建模板，不是配置管理。
- 生产只设一个 default StorageClass，所有 PVC 都用同一类存储，没做成本和性能分层。
- PVC 的 storageClassName 设为空字符串 `""` 表示用静态 PV，设为不填才用 default SC——这两个行为常被混淆。

## 相关命令 / 配置 / 示例

```bash
# 排查 provision 失败
kubectl describe pvc stuck-pvc -n prod | tail -20
kubectl logs -n kube-system -l app=ebs-csi-controller -c csi-provisioner --tail=50

# 看各 SC 下有多少 PVC
kubectl get pvc -A -o custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,SC:.spec.storageClassName,CAPACITY:.spec.resources.requests.storage

# 限制 namespace 的存储配额
kubectl create quota storage-limit --hard=requests.storage=500Gi -n team-a
kubectl get resourcequota -n team-a
```
