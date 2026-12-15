# 如何设计 EBS、EFS、Storage Gateway、Snowball 与基础存储 的高可用、备份和恢复方案？

# 题目：如何设计 EBS、EFS、Storage Gateway、Snowball 与基础存储 的高可用、备份和恢复方案？

## 面试官考察点

- 能否准确说清 Storage Gateway 的定位：连接本地与 AWS 云存储的混合存储桥。
- 是否了解 Storage Gateway 的主要部署类型及各自用途。
- 是否知道 Snowball 是离线大数据迁移设备及其适用条件。

## 回答思路

1. 给 Storage Gateway 的定位：本地应用无缝用云存储。
2. 梳理 File / Volume / Tape Gateway 三种类型。
3. 讲 Snowball 解决「网络传不动」的离线迁移问题。

## 标准答案

Storage Gateway 是混合云存储的桥梁，它在本地（物理机或虚机）跑一个网关，让本地应用用熟悉的协议（NFS/SMB、iSCSI、VTL）访问数据，而数据实际落在 AWS 的 S3、Glacier、EBS 快照里。它解决的是「本地系统不改造也能用上云存储和近乎无限容量」的问题，常用于备份上云、本地缓存 + 云端主存。

主要部署类型有三种。File Gateway 把 S3 暴露成 NFS/SMB 文件共享，本地写文件就同步成 S3 对象，适合文件归档和混合文件存储。Volume Gateway 把云存储暴露成 iSCSI 块卷，又分缓存卷模式（主数据在 S3、本地只缓存热数据）和存储卷模式（主数据在本地、异步快照到云）。Tape Gateway（VTL）把云模拟成虚拟磁带库，让现有磁带备份软件不改造就把磁带备份送上云，替代物理磁带。

Snowball 是 AWS 寄给你的物理设备，用于网络带宽不足以在合理时间内完成的大规模数据迁移。你把数据拷进设备再寄回 AWS 导入 S3。它适合 TB 到 PB 级、专线昂贵或耗时过长的场景；更大规模有 Snowmobile 这类卡车级方案。判断要不要用 Snowball 的核心是：在线传输的时间和成本是否已经不可接受。

## 简短回答

Storage Gateway 是混合存储桥，本地应用用 NFS/SMB、iSCSI、VTL 访问，数据实际落在 S3、Glacier、EBS 快照。三种类型：File Gateway 把 S3 当文件共享、Volume Gateway 当 iSCSI 块卷、Tape Gateway 当虚拟磁带库。Snowball 是寄来的物理设备，专治网络传不动的大规模离线迁移。

## 实战场景

一家公司有几十 TB 的历史录像要上云做长期归档，专线上传估算要几个月。改用 Snowball：申请设备、本地拷数据、寄回 AWS 导入 S3 后再设生命周期转 Glacier，几天内完成迁移；后续增量数据用 File Gateway 持续同步。

## 常见追问

### 追问 1：Storage Gateway 解决什么问题？

让本地应用不改造就能用熟悉协议访问 AWS 云存储，实现备份上云、本地缓存加云端主存的混合存储。

### 追问 2：Storage Gateway 有哪些部署类型？

File Gateway（S3 当 NFS/SMB 文件共享）、Volume Gateway（云存储当 iSCSI 块卷，含缓存卷与存储卷模式）、Tape Gateway（云模拟虚拟磁带库）。

### 追问 3：什么时候该用 Snowball 而不是在线传输？

当数据量达到 TB/PB 级、在线传输的时间或成本已不可接受（专线慢或贵）时，用 Snowball 离线迁移更划算。

## 易错点

- 把 Storage Gateway 当成纯云服务，忽略它需要在本地部署网关设备/虚机。
- 选 Volume Gateway 时混淆缓存卷和存储卷模式，把主数据放错位置导致容量或恢复假设错误。
- 数据量其实不大却上 Snowball，反而比在线传输更慢更繁琐。

## 相关命令 / 配置 / 示例

```bash
aws storagegateway list-gateways --query 'Gateways[].{Id:GatewayId,Type:GatewayType}'
aws snowball create-job --job-type IMPORT --resources file://resources.json \
  --address-id ADID-1234 --snowball-type EDGE --shipping-option SECOND_DAY --role-arn arn:aws:iam::111:role/snowball
aws snowball describe-job --job-id JID-1234
```
