# 如何在生产环境落地 EBS、EFS、实例存储、快照与存储性能 的配置和变更？

# 题目：如何在生产环境落地 EBS、EFS、实例存储、快照与存储性能 的配置和变更？

## 面试官考察点

- 是否知道 EFS 是否仅兼容 Linux（实为 Linux NFS，Windows 通常用 FSx）。
- 能否定位「在 EC2 上挂 EFS 卡住（挂起）」的根因排查链路。
- 能否给出把未加密 EBS 卷转成加密卷的标准操作。

## 回答思路

1. 澄清 EFS 的 OS 兼容性边界，引出 FSx 的对位。
2. 给 EFS 挂载挂起的逐层排查：安全组、挂载目标、DNS、客户端。
3. 给出经快照加密把未加密卷变加密的流程。

## 标准答案

EFS 是基于 NFSv4 的文件系统，面向 Linux 客户端，它确实不适合作为 Windows 的原生文件共享——需要 SMB/Windows 文件共享时 AWS 的对位服务是 Amazon FSx（FSx for Windows File Server）。所以「EFS 仅与 Linux AMI 兼容」这个说法在实践层面成立：Linux 用 EFS，Windows 用 FSx。

在 EC2 上挂 EFS 卡住、命令挂起不返回，最典型的原因是网络层不通。排查链路：第一查安全组——EFS 挂载目标关联的安全组必须放行来自客户端的 TCP 2049（NFS）入站，这是最高频的坑；第二查挂载目标——客户端所在 AZ 是否有对应的 mount target，没有就连不上；第三查 DNS 与路由——是否能解析 fs-xxx.efs.region.amazonaws.com、VPC 是否开了 DNS 解析、子网路由是否可达；第四查客户端——是否装了 amazon-efs-utils、是否用了正确挂载参数。挂起而非报错通常指向连不上端口（被安全组/NACL 静默丢弃）。

把未加密 EBS 卷转成加密卷不能原地加密，标准流程是经快照中转：对未加密卷创建快照；用 KMS 密钥复制（copy-snapshot）这个快照并开启加密，得到一个加密快照；用加密快照创建新卷（新卷即为加密）；停应用、卸载旧卷、挂上新的加密卷、验证后清理旧卷。整个过程数据通过加密快照「过」一遍即完成加密。

## 简短回答

EFS 面向 Linux NFS，Windows 文件共享要用 FSx。EFS 挂载挂起一般是网络不通：先查安全组放没放行 2049，再查客户端 AZ 有没有挂载目标，然后 DNS/路由，最后客户端有没装 efs-utils。未加密 EBS 转加密不能原地：打快照、copy-snapshot 时带 KMS 加密、用加密快照建新卷、换上去验证。

## 实战场景

应用挂 EFS 时 mount 命令一直卡住没报错。逐层排查发现 EFS 挂载目标的安全组只放行了出站、没放行来自应用子网的 2049 入站，TCP 握手被静默丢弃所以表现为挂起。补上入站规则后挂载秒成功。

## 常见追问

### 追问 1：EFS 只兼容 Linux 吗，Windows 怎么办？

EFS 面向 Linux NFS 客户端，Windows 的 SMB 文件共享应使用 Amazon FSx（FSx for Windows File Server）。

### 追问 2：在 EC2 上挂 EFS 一直挂起，最先查什么？

先查 EFS 挂载目标的安全组是否放行客户端来源的 TCP 2049 入站，这是最常见的静默丢包原因。

### 追问 3：怎么把一块未加密的 EBS 卷变成加密的？

对未加密卷打快照，用 KMS 密钥 copy-snapshot 时开启加密生成加密快照，再用加密快照创建新卷替换原卷。

## 易错点

- 误以为 EFS 能直接给 Windows 做原生共享，结果该用 FSx。
- 排查 EFS 挂载只看客户端出站和路由，漏掉挂载目标安全组的 2049 入站。
- 以为能给运行中的卷「原地开加密」，实际必须经加密快照重建新卷。

## 相关命令 / 配置 / 示例

```bash
aws ec2 copy-snapshot --source-region us-east-1 --source-snapshot-id snap-plain \
  --encrypted --kms-key-id alias/ebs-key --description "encrypted copy"
aws ec2 create-volume --availability-zone us-east-1a --snapshot-id snap-encrypted --volume-type gp3
telnet fs-12345678.efs.us-east-1.amazonaws.com 2049
sudo mount -t efs -o tls fs-12345678:/ /mnt/efs
```
