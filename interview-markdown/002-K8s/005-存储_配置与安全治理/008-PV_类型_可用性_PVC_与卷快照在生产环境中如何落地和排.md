# PV 类型、可用性、PVC 与卷快照在生产环境中如何落地和排查？

# 题目：PV 类型、可用性、PVC 与卷快照在生产环境中如何落地和排查？

## 面试官考察点

- 能否处理跨可用区（AZ）的存储绑定问题：PV 在 AZ-A，Pod 调度到 AZ-B，挂载失败。
- 是否理解 VolumeSnapshot 在实际排障中的用法：从快照恢复到排查 Pod 做数据取证和问题复现。
- 能否讲清大容量 PV（TB 级）的 provision 时间、扩容极限和删除时的清理顺序。

## 回答思路

1. 先用一个典型故障串：跨 AZ 挂载失败 -> 检查 PV 的 nodeAffinity/topology -> StorageClass 的 volumeBindingMode -> allowedTopologies。
2. 讲快照的实用场景：灾备恢复演练、CI 数据初始化、线上问题复现时的数据取证。
3. 讲大容量存储的生命周期管理：扩容需要的时间、删除 PVC 前确认 Reclaim Policy 和数据备份。

## 标准答案

跨可用区存储问题是云上 K8s 最高频的排障场景之一。大多数云厂商的块存储（EBS、Persistent Disk 等）是可用区级别资源——在 us-east-1a 创建的卷不能被 us-east-1b 的节点挂载。当你用动态供给创建 PVC 时，provisioner 通常根据 Pod 被调度到的节点所在可用区来创建底层卷。但如果 Pod 后来被重新调度到了另一个可用区（老节点挂了、集群缩容迁移等），挂载就会失败。怎么避免？StorageClass 设置 `volumeBindingMode: WaitForFirstConsumer` 和 `allowedTopologies` 来限定卷的可用区范围。同时，StatefulSet 的 Pod 要保持固定节点（通过 nodeSelector 或 nodeAffinity），或者在架构层面允许跨可用区的有状态服务自己做数据复制。

VolumeSnapshot 在生产中有三个实战用法。第一个是灾备和恢复演练：定期给关键 PVC 做快照，恢复时从快照创建新 PVC 挂到测试 Pod 上验证数据完整性。第二个是 CI/测试数据初始化：创建一个包含测试数据的快照，每个 CI job 从快照恢复出一个独立的 PVC 运行测试，测试完删 PVC，不用每次都灌数据。第三个是线上问题取证：某个时刻怀疑数据坏了或配置错了，打一个快照挂到诊断 Pod 里检查，不用影响线上正在运行的 Pod。

大容量 PV（几个 TB 甚至几十 TB）的管理要特别注意。Provision 时间可能很长——云厂商创建大型块存储卷需要几分钟到十几分钟，这段时间 PVC 会卡在 Pending，Pod 卡在 ContainerCreating。扩容大容量卷也需要时间，且文件系统在线扩容（resize2fs/xfs_growfs）在 TB 级卷上可能耗时数十分钟。删除 PVC 时如果有 Reclaim Policy 为 Delete，底层存储的删除也是异步的——在删除完成前 PV 一直显示 Terminating，如果底层存储删除失败会卡住。所以删除大容量 PVC 前务必先确认：数据是否已备份、是否还有快照可以恢复、Reclaim Policy 是什么。

## 简短回答

跨 AZ 存储问题通过 StorageClass 的 allowedTopologies + volumeBindingMode WaitForFirstConsumer 解决。VolumeSnapshot 用于灾备恢复、CI 数据初始化和线上数据取证。大容量 PV 注意 provision/扩容/删除的耗时——删除前确认备份和 Reclaim Policy。

## 实战场景

线上 Kafka 集群用 GP3 SSD，一个 broker 的 2TB 数据盘在凌晨自动扩容时，文件系统 resize 阶段卡住导致 Pod I/O hang。原因是 XFS 在线扩容需要冻结文件系统一小段时间，2TB 的元数据操作花了 8 分钟。临时解决：以后大容量扩容不在业务高峰期做，改为先打快照、恢复到一个更大的卷、再切流量。长期方案：用多个 500Gi 的卷替代一个 2TB 卷，扩容影响面更小。

## 常见追问

### 追问 1：怎么知道一个 PVC 的底层卷在哪个可用区？

`kubectl describe pv <pv-name>` 看 `NodeAffinity` 字段，或 `Labels` 里的 `topology.kubernetes.io/zone`。对于云厂商 CSI 创建的卷，PV 上会有 `topology.kubernetes.io/zone: us-east-1a` 的标签。

### 追问 2：从快照恢复的 PVC 性能一样吗？

不一定。比如 AWS EBS 从快照恢复卷时，初次读取会有较高的延迟，因为数据是 lazy loaded 的（边读边从 S3 拉），需要用 fast snapshot restore 或预热数据。其他云厂商的类似机制也存在。

### 追问 3：快照能做跨 region 灾备吗？

原生 VolumeSnapshot 不能跨 region，因为快照是存储系统的本地概念。跨 region 灾备用 Velero 这类工具，它读取 PVC 的内容写入目标 region 的对象存储，然后在目标集群恢复。

## 易错点

- 生产集群没有设 allowedTopologies，Pod 调度到另一个可用区后 PVC 挂载失败。
- 删除 PVC 前没检查是否有快照，删完后发现唯一的快照也依赖底层存储（如 EBS），导致快照也被清理。
- 大容量 PVC 扩容在业务高峰期执行，文件系统 resize 的短暂 frozen 影响在线服务。

## 相关命令 / 配置 / 示例

```bash
# 看 PV 所在可用区
kubectl get pv -o custom-columns=NAME:.metadata.name,ZONE:.metadata.labels.'topology\.kubernetes\.io/zone',STATUS:.status.phase

# 看哪些 Pod 跑在非预期的可用区
kubectl get pods -A -o wide | awk '{print $1,$2,$7,$8}'

# 恢复快照为 PVC
kubectl create -f - <<EOF
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: data-restore
spec:
  dataSource:
    name: data-snap-20240601
    kind: VolumeSnapshot
    apiGroup: snapshot.storage.k8s.io
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 500Gi
EOF
```
