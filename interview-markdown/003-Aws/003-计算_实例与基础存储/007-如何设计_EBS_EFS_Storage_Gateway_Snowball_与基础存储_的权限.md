# 如何设计 EBS、EFS、Storage Gateway、Snowball 与基础存储 的权限、安全和访问边界？

# 题目：如何设计 EBS、EFS、Storage Gateway、Snowball 与基础存储 的权限、安全和访问边界？

## 面试官考察点

- 是否清楚 EFS 不锁单 AZ（跨 AZ）这一与 EBS 的关键区别。
- 能否说清 EFS 免容量规划（自动伸缩）的特性。
- 是否了解 EFS 的性能模式与吞吐模式，以及它们如何影响访问与成本。

## 回答思路

1. 纠正「EFS 锁单 AZ」的错误判断，讲它跨 AZ 的访问模型。
2. 讲 EFS 自动扩缩、按用量计费、无需容量规划。
3. 梳理性能模式和吞吐模式两组开关及取舍。

## 标准答案

EFS 不锁定在单个 AZ，它是区域级的共享文件系统，跨多个 AZ 可用。访问方式是每个 AZ 创建一个挂载目标（mount target），同区不同 AZ 的实例都能挂载同一文件系统，这正是它和锁 AZ 的 EBS 的本质区别，也是它能给跨 AZ 集群做共享存储的前提。

EFS 不需要用户做容量规划，它会随写入自动扩容、删除自动缩容，按实际存储量和吞吐计费，不必预先分配空间——这点和 EBS「先定容量再扩」完全不同。

EFS 有两组性能开关。性能模式：General Purpose（默认）延迟最低，适合大多数延迟敏感场景；Max I/O 牺牲单操作延迟换取更高聚合吞吐和并发，适合大规模并行（如海量节点的媒体/大数据处理）。吞吐模式：Bursting 随存储量给基准吞吐并用积分支持突发；Provisioned 让你独立于存储量预置固定吞吐，适合数据量小但吞吐需求高的场景；Elastic 按需自动伸缩吞吐、无需预估。安全上，访问受挂载目标所在子网的安全组（放行 NFS 2049）、IAM 与 EFS 访问点、以及 POSIX 权限三层控制。

## 简短回答

EFS 不锁单 AZ，它是区域级共享文件系统，每个 AZ 一个挂载目标，跨 AZ 实例都能挂。它不用做容量规划，写多了自动扩、删了自动缩，按用量计费。性能模式有 General Purpose（默认低延迟）和 Max I/O（高并发），吞吐模式有 Bursting、Provisioned、Elastic。

## 实战场景

一个跨三个 AZ 的 Web 集群需要共享用户上传目录。用 EBS 做不到跨 AZ 共享，改用 EFS：每个 AZ 配挂载目标，所有实例挂同一文件系统，安全组放行 2049，配 EFS 访问点限定子目录和 POSIX 用户，集群任意节点都能读写同一份内容。

## 常见追问

### 追问 1：EFS 是锁定在单个 AZ 吗？

不是，EFS 是区域级共享文件系统，通过每个 AZ 的挂载目标对跨 AZ 的实例提供访问。

### 追问 2：EFS 需要用户做容量规划吗？

不需要，EFS 随数据写入自动扩容、删除自动缩容并按实际用量计费，无需预先分配空间。

### 追问 3：EFS 的性能模式有哪些，怎么选？

General Purpose 延迟最低适合大多数场景，Max I/O 牺牲单操作延迟换更高聚合吞吐和并发，适合大规模并行处理。

## 易错点

- 误判 EFS 锁单 AZ，按 EBS 思路只在一个 AZ 建挂载目标，导致其他 AZ 实例挂不上。
- 默认 Bursting 吞吐模式下数据量小、积分耗尽后吞吐骤降，没换 Provisioned/Elastic。
- 只配了安全组放行却没设 EFS 访问点和 POSIX 权限，多租户目录隔离失效。

## 相关命令 / 配置 / 示例

```bash
aws efs create-mount-target --file-system-id fs-12345678 --subnet-id subnet-az-a --security-groups sg-efs
aws efs put-account-preferences --resource-id-type LONG_ID
aws efs create-access-point --file-system-id fs-12345678 \
  --posix-user Uid=1000,Gid=1000 --root-directory 'Path=/team-a,CreationInfo={OwnerUid=1000,OwnerGid=1000,Permissions=750}'
```
