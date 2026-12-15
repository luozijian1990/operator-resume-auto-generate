# 如何评估 EBS、EFS、Storage Gateway、Snowball 与基础存储 的容量、性能和成本？

# 题目：如何评估 EBS、EFS、Storage Gateway、Snowball 与基础存储 的容量、性能和成本？

## 面试官考察点

- 是否知道 Snowmobile 的定位（EB 级卡车迁移）及其与 Snowball 的量级差异。
- 能否定位「跨 AZ 用分离的 EBS 卷却失败」的根因。
- 能否给出跨 AZ 迁移 EBS 卷的标准操作步骤。

## 回答思路

1. 讲 Snowmobile 的极端规模定位。
2. 解释跨 AZ 挂卷失败的根因是 AZ 锁定。
3. 给出快照 + 目标 AZ 建卷的迁移流程。

## 标准答案

Snowmobile 是 AWS 的 EB（艾字节）级数据迁移方案，本质是一辆装着海量存储的集装箱卡车开到你的数据中心，把超大规模数据（最高约 100 PB 一车）拷走运回 AWS。它和 Snowball 是同一思路的不同量级：Snowball 是 TB～几十 TB 的箱子，Snowmobile 是 PB～EB 的卡车，只在数据中心整体上云、数据量大到 Snowball 都不够用时才会动用。

「在 us-east-1a 想用一块来自 us-east-1b 的分离 EBS 卷却失败」的根因就是 EBS 卷锁定在创建它的 AZ。卷物理上只存在于 us-east-1b，无论它是否处于分离（available）状态，都不可能被挂到 us-east-1a 的实例上，这是 AZ 级资源的硬约束，不是权限或状态问题。

跨 AZ 迁移 EBS 卷的标准流程：对源卷（最好先静默写入或停应用以保证一致性）创建快照；等快照变为 completed；用该快照在目标 AZ 创建新卷（可顺便改卷类型、IOPS、加密）；把新卷挂到目标 AZ 的实例；做文件系统检查和应用一致性验证；确认无误后清理旧卷。整个过程数据是经快照「绕」过去的，没有直接搬运卷这一说。

## 简短回答

Snowmobile 是卡车级 EB 数据迁移，一车最高约 100 PB，专门处理 Snowball 都装不下的整中心上云。跨 AZ 用分离 EBS 卷失败是因为卷锁 AZ，物理上只在原 AZ。跨 AZ 迁卷的正确做法：打快照、等完成、用快照在目标 AZ 建新卷、挂载、校验一致性。

## 实战场景

运维想把 us-east-1b 一块闲置数据卷接到 us-east-1a 的新实例上省钱，直接 attach 报错。意识到是 AZ 锁定后，改为对该卷打快照，在 us-east-1a 用快照建 gp3 新卷并顺手开启加密，挂上新实例，fsck 后挂载、校验数据完整。

## 常见追问

### 追问 1：Snowmobile 和 Snowball 的区别是什么？

二者都是离线迁移，Snowball 处理 TB 到几十 TB 的箱式设备，Snowmobile 是 PB 到 EB 级的集装箱卡车，一车最高约 100 PB，用于整数据中心上云。

### 追问 2：跨 AZ 使用一块分离的 EBS 卷为什么会失败？

EBS 卷锁定在创建它的可用区、物理上只存在于该 AZ，即使处于分离状态也无法挂到其他 AZ 的实例。

### 追问 3：跨 AZ 迁移 EBS 卷的标准步骤是什么？

对源卷打快照、等待快照完成、用快照在目标 AZ 创建新卷、挂到目标实例、做文件系统与应用一致性校验后清理旧卷。

## 易错点

- 看到卷处于 available 就以为能挂到任意 AZ，忽略 available 只表示未挂载、不改变 AZ 归属。
- 迁移前不静默应用就打快照，恢复出的数据是崩溃一致而非应用一致。
- 数据量其实只有几十 TB 却谈 Snowmobile，量级错配。

## 相关命令 / 配置 / 示例

```bash
aws ec2 create-snapshot --volume-id vol-source-1b --description "cross-az migrate"
aws ec2 wait snapshot-completed --snapshot-ids snap-0abc
aws ec2 create-volume --availability-zone us-east-1a --snapshot-id snap-0abc \
  --volume-type gp3 --encrypted --kms-key-id alias/ebs-key
aws ec2 attach-volume --volume-id vol-new-1a --instance-id i-target --device /dev/sdf
```
