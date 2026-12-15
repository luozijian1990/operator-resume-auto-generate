# 如何解释 灾难恢复、RTO/RPO 与跨区域可用性 的核心机制和生产限制？

# 题目：如何解释 灾难恢复、RTO/RPO 与跨区域可用性 的核心机制和生产限制？

## 面试官考察点

- 是否理解 AWS Backup 的底层机制（Backup Vault + Recovery Point + Backup Plan 的三层模型），以及其关键限制（不支持跨 Region 的 Backup Vault 复制、某些服务如 Neptune 不支持）。
- 能否解释 S3 CRR 的三种复制模式（CRR/SRR、S3 Replication Time Control S3 RTC、S3 Batch Replication）的延迟 SLA 和适用场景差异。
- 是否能在回答中体现"灾备不等于备份"——灾备需要 IaC 模板/AMI 的跨 Region 同步、网络/VPC/安全组的预置、DNS 切换流程、应用依赖顺序和服务启动健康检查。

## 回答思路

1. 先拆"备份"和"灾备"的概念区别：备份解决"数据不丢"，灾备解决"业务不中断"——两者缺一不可，但有备份不等于有灾备。
2. 然后解释 AWS Backup 作为中央备份编排服务的优点（跨服务统一策略、跨账户管理、WORM 合规支持）和现实限制（Region 锁定、恢复依赖目标环境就绪）。
3. 最后以一次真实的故障场景（源 Region 的 S3 和 EC2 同时不可用）为例，展示从"触发故障 -> 决策切换 -> 执行切换 -> 验证业务"的完整恢复流程，强调每一步可能遇到的坑。

## 标准答案

备份和灾备之间的鸿沟往往被低估——一个有定期备份的系统不能自动称为"有灾备能力"。AWS Backup 解决的是"数据可恢复"问题：它通过 Backup Plan（定义备份频率、保留期、备份窗口）-> Backup Vault（存储 Recovery Point、配置 WORM）-> IAM Role（授权 Backup 服务操作资源）三层模型统一管理跨服务的备份。支持 EBS、RDS、Aurora、DynamoDB、EFS、S3、FSx、EC2（AMI 备份）等，但不支持 Neptune、DocumentDB、Redshift（这几类需用各自的原生备份 API）。

AWS Backup 的两个关键限制：(1) Backup Vault 和其中的 Recovery Points 是 Region 级的——它们不会自动跨 Region 复制。如果源 Region 彻底不可用且 Backup Vault 只在源 Region，那些 Recovery Points 也无从访问。解决方案是配合 AWS Backup 的跨 Region 复制功能（Backup Vault 的 Copy Action）或直接在灾备 Region 创建独立的 Backup Plan。(2) Recovery Point 的有效性完全依赖恢复演练——一个从未被恢复过的 Backup 不能视为可恢复的备份。"恢复失败"是 DR 演练中最常见的发现，原因包括：快照不完整、KMS 密钥缺失、目标 Region 的实例类型配额不足、安全组规则与新 VPC 不匹配等。

S3 CRR 的三种模式应对不同场景：(a) 标准 CRR/SRR —— 异步复制，S3 保证 99.99% 的对象在 15 分钟内完成复制（但不是 SLA），大多数情况下在数秒到数分钟内完成。需要版本控制开启。复制的是对象的当前版本。(b) S3 Replication Time Control (S3 RTC) —— 在 CRR/SRR 基础上提供了 15 分钟的复制 SLA 和复制指标（CloudWatch），适合合规或 RPO 要求严格的场景(99.99% 的对象在 15 分钟内复制完毕，大部分远低于此)。额外收取每 GB 复制数据的 RTC 费用。(c) S3 Batch Replication —— 用于回填已在 Bucket 中但创建在 CRR 规则之前（或曾复制失败）的对象。通常用于在已有 Bucket 上事后开启 CRR 时补齐存量数据。

恢复时的 IaC 和环境准备是灾备中最容易被忽略的环节。一个完整的恢复计划需要：(a) IaC 模板（Terraform/CloudFormation）已预先在灾备 Region 测试通过——不是"理论上应该能跑"；(b) AMI 和容器镜像已同步到灾备 Region 的 ECR/AMI 注册表；(c) VPC CIDR 不会与源 Region 或其他环境的 CIDR 冲突（如果涉及 VPN/Peering）；（d) 数据加密的 KMS Key 在灾备 Region 有独立创建并已授权恢复角色；(e) Route 53 DNS 故障转移记录和 Health Check 已预配置；(f) 恢复顺序有明确依赖文档——先数据库、再缓存、再应用、再负载均衡、再 DNS 切换，最后验证健康检查全部通过。

## 简短回答

AWS Backup 统一管理跨服务备份（EBS/RDS/DynamoDB/EFS/S3），但 Recovery Point 在 Region 内不会自动跨 Region。S3 CRR 异步复制（大多秒到分钟级），RTC 提供 15 分钟 SLA。灾备不等于备份——需要 IaC 预验证、AMI 同步、KMS 预授权、DNS 切换流程、恢复顺序依赖、和定期演练。

## 实战场景

某 SaaS 平台从单 Region 升级为多 Region DR：(1) 使用 AWS Backup 对所有 RDS 实例配置每日自动备份 + 跨 Region 复制到灾备 Region 的 Backup Vault；(2) S3 存储桶全部开启 CRR with RTC，复制到灾备 Region；(3) ECS 服务的容器镜像通过 ECR 跨 Region Replication 同步；(4) 所有基础设施用 Terraform 管理，灾备 Region 的 Terraform Workspace 保持与生产相同的模板但使用灾备 Region 的 Provider 和变量；(5) 恢复流程脚本化：一个 `dr-failover.sh` 脚本串联 RDS 恢复、ECS Service 拉起、Route 53 DNS 权重调整；(6) 每月自动执行一次"沙箱恢复演练"——在隔离的灾备 VPC 内从最新 Backup 恢复，运行集成测试套件后自动销毁，报告恢复耗时、数据完整性和失败项。

## 常见追问

### 追问 1：AWS Backup 跨账户/跨 Region 备份的权限模型要注意什么？

跨账户备份架构通常是一个中央管理账户的 AWS Backup 管理所有工作负载账户的备份策略（通过 AWS Organizations 集成）。权限要点：(a) 管理账户的 Backup Role 需要目标账户资源（RDS/EBS 等）的操作权限——通过目标账户的 IAM Role（被管理账户的 Backup Role trust 管理账户）；(b) 跨 Region 复制时，Backup 服务会在目标 Region 创建一个复制好的 Recovery Point，但原始的 Backup Vault Lock 配置（WORM）不会自动复制到目标——需要单独在目标 Backup Vault 配置；(c) 跨账户恢复时，被恢复的资源（如 RDS 实例）创建在哪个账户取决于恢复操作的发起账户，需要预先规划恢复后的资源归属和网络连通性。

### 追问 2：S3 CRR 复制失败了怎么排查和修复？

CRR 复制失败的原因通常有三类：(1) 权限不足——源 Bucket 的复制角色缺少目标 Bucket 的 `s3:ReplicateObject` 或目标 KMS Key 的 `kms:Encrypt`；(2) 对象所有者不一致——如果源对象的所有者不是源 Bucket 所有者（如跨账户上传），CRR 默认不复制这类对象；(3) 目标 Bucket 版本控制未开启。排查步骤：先看 `aws s3api head-object` 返回的 `ReplicationStatus`（PENDING/COMPLETED/FAILED），再检查源 Bucket 的复制角色 S3 权限和 KMS 权限，最后用 S3 Inventory Report 对比源和目标的对象差异。修复存量失败对象用 S3 Batch Replication。

### 追问 3：有没有比 Warm Standby 更便宜但比 Pilot Light 恢复更快的折中方案？

有，可以考虑"Infrastructure-as-Code Pre-provisioned"方案（即"基础设施预置但缩容到零"的模式）：用 Terraform/CDK 在灾备 Region 预先创建好 VPC、子网、安全组、IAM Role、RDS Subnet Group 等零成本或低成本的基础设施资源。应用层（ECS Tasks/EC2）缩容到 0 或停止状态。故障时只需：(a) 从最新的 RDS Snapshot 或 Aurora 跨 Region Read Replica 恢复数据库；(b) 用 Auto Scaling 或 ECS Service 快速拉起应用实例（已有 AMI 和镜像在目标 Region）；(c) Route 53 DNS 切换。这种方式占用资源费用极低（仅有 VPC/子网不收费、RDS 无运行实例不收费），而恢复时间可以控制在 30~60 分钟内——介于 Pilot Light（数据就绪、应用需部署）和 Warm Standby（全栈运行）之间。

## 易错点

- 生产 RDS 开了自动备份就认为"有灾备"——备份在同一个 Region，Region 级故障时备份也访问不到。
- S3 CRR 开启后没有验证目标对象的 `ReplicationStatus`，直到需要恢复时才发现大量 FAILED。
- 恢复演练只测"数据能恢复"，不测"恢复了能不能跑"——应用启动依赖（Config/Secrets/下游服务）的可用性没有纳入演练范围。

## 相关命令 / 配置 / 示例

```bash
# 查看 AWS Backup 保护计划的资源列表
aws backup list-protected-resources --query 'Results[].ResourceArn'

# 手动触发按需备份（RDS）
aws backup start-backup-job \
  --backup-vault-name prod-vault \
  --resource-arn arn:aws:rds:ap-southeast-1:123456789:db:prod-mysql \
  --iam-role-arn arn:aws:iam::123456789:role/AWSBackupDefaultServiceRole \
  --lifecycle '{"DeleteAfterDays":90}'

# 查看 S3 CRR 复制失败的详细原因（通过 S3 Inventory 或 CloudWatch Metric）
aws cloudwatch get-metric-statistics \
  --namespace AWS/S3 --metric-name ReplicationLatency \
  --dimensions Name=SourceBucket,Value=source-bucket Name=DestinationBucket,Value=dest-bucket \
  --start-time 2026-06-23T00:00:00Z --end-time 2026-06-24T00:00:00Z \
  --period 3600 --statistics Average

# 将 EC2 AMI 复制到灾备 Region
aws ec2 copy-image --source-region ap-southeast-1 --region ap-northeast-1 \
  --source-image-id ami-xxxxx --name "dr-app-server-$(date +%Y%m%d)"

# 启动恢复演练（RDS 从快照恢复到灾备 Region 的隔离 VPC）
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier dr-test-restore \
  --db-snapshot-identifier arn:aws:rds:ap-southeast-1:123456789:snapshot:prod-snapshot \
  --db-subnet-group-name dr-subnet-group \
  --vpc-security-group-ids sg-dr-isolated
```
