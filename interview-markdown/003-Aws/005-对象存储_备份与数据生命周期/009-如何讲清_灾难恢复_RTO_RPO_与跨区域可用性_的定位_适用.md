# 如何讲清 灾难恢复、RTO/RPO 与跨区域可用性 的定位、适用场景和边界？

# 题目：如何讲清 灾难恢复、RTO/RPO 与跨区域可用性 的定位、适用场景和边界？

## 面试官考察点

- 能否用具体业务场景（如支付系统、CMS 后台、日志平台）说明四种 DR 模式的选型逻辑——不是背定义而是能讲清楚"这个场景为什么选 Warm Standby 而不是 Pilot Light"。
- 是否理解 RTO/RPO 不是两个独立数字——追求 RTO 更短通常意味着架构更复杂（Active-Active）、成本更高，而放宽 RPO 可能允许更简单的方案（如每日快照）。
- 能否说清跨 Region 恢复的隐藏成本：数据传输费、Region 间 KMS 密钥不可跨 Region（需在目标 Region 创建独立 CMK）、AMI 不跨 Region（需复制）、以及 Route 53 故障转移的 TTL 延迟对 RTO 的影响。

## 回答思路

1. 先定义 RPO（Recovery Point Objective）和 RTO（Recovery Time Objective）的精确含义，强调"O"代表"目标"而非"实际值"——实际恢复时间和数据丢失量需要通过演练来验证是否达到目标。
2. 以成本和技术复杂度为轴排列四种 DR 模式：Backup & Restore（最便宜、RTO/RPO 最差）< Pilot Light（核心服务常驻）< Warm Standby（缩减版全栈运行）< Multi-Site Active-Active（全冗余、最贵）。
3. 引入 AWS 多 Region 服务能力的实际限制：哪些服务天然跨 Region（IAM、Route 53、S3 CRR）、哪些需要手动配置跨 Region（Aurora Global Database、DynamoDB Global Tables）、哪些根本不跨 Region（EC2、EBS、标准 RDS 单 Region）。

## 标准答案

灾备设计的起点不是挑技术，而是和业务方坐下来把 RPO 和 RTO 这两个数字确定下来——因为差一个数量级对应完全不同的架构和成本。

Backup & Restore（冷备）是最基础的方案：定期做快照/备份（如每日 EBS Snapshot + S3 sync），故障时在新 Region 从备份恢复。RTO 通常以小时到天计，RPO 取决于备份频率（如果每天凌晨 2 点备份，RPO 最多 24 小时）。AWS 上最简单的实现是 AWS Backup 统一编排 EBS/RDS/EFS/DynamoDB 的定时备份，配合 S3 CRR 将备份复制到灾备 Region。成本最低，但恢复慢且依赖 IaC 模板能否在新 Region 快速拉起环境。

Pilot Light（指示灯）是在灾备 Region 保持最小核心组件运行——通常仅数据库复制（如 RDS 跨 Region Read Replica 或 Aurora Global Database）和少量关键服务节点。数据实时或准实时同步，RPO 在秒到分钟级，但 RTO 仍需要几十分钟到小时——因为应用层、前端、负载均衡都需要从 IaC 模板启动和扩容。适合"核心数据不能丢但允许较长的业务恢复时间"的场景。

Warm Standby（温备）运行一个缩减版的完整栈：灾备 Region 中已部署好应用服务（但用更小的实例规格），流量切换后先承载服务再逐步扩容。RTO 通常在分钟级——Route 53 故障转移切换流量，目标端因为已有运行中的服务接收。RPO 由数据复制的延迟决定（Aurora Global Database 通常 < 1 秒 lag，DynamoDB Global Tables 通常在 1 秒内）。

Multi-Site Active-Active（多活）是最理想的灾备架构：两个 Region 同时承载生产流量，每个 Region 都能独立服务全部用户。RTO 接近 0（故障转移在 Route 53 层面即时生效，受 DNS TTL 影响仍有客户端缓存延迟），RPO 接近 0（双向数据复制）。但代价巨大：数据层必须支持多主写入冲突解决（DynamoDB Global Tables 的 last-writer-wins 语义不一定适用所有业务），应用层必须无状态且能随时在不同 Region 运行，运维复杂度翻倍。

实际生产中，混合策略更常见——核心交易系统用 Warm Standby（数据库复制 + 缩减栈），非核心日志/分析系统用 Backup & Restore（每日备份）。

## 简短回答

RPO=最多丢多少数据，RTO=最长恢复多久。四种 DR 模式：Backup & Restore（小时/天级恢复）、Pilot Light（数据实时复制+最小栈）、Warm Standby（缩减栈运行中、分钟级切换）、Multi-Site（多活、秒级切换）。成本和技术复杂度随 RTO/RPO 要求指数上升。

## 实战场景

某电商平台的 DR 策略——按服务分级：(1) Tier-1 支付和订单服务：Aurora Global Database 主 Region (Singapore) + 灾备 Region (Tokyo)，Warm Standby 模式下 Tokyo 运行缩减版服务（2 台 EC2 代替生产的 20 台），RPO < 1 秒，RTO < 15 分钟（含 Route 53 DNS 切换 + 目标 Auto Scaling 扩容）；(2) Tier-2 商品目录和搜索：DynamoDB Global Tables 多活，RPO/RTO 接近 0；(3) Tier-3 日志和用户行为分析：S3 CRR 复制原始日志，灾备 Region 的 EMR 集群仅在演练或真实故障时启动（Pilot Light），RPO 约 15 分钟（S3 CRR 异步延迟），RTO < 2 小时；(4) 每季度执行一次 DR 演练，轮流演练各 Tier 的恢复流程，记录实际 RTO/RPO 并与目标对比，偏差超过 20% 需写 RCA 并修 IaC/流程。

## 常见追问

### 追问 1：多 AZ 部署已经高可用了，为什么还需要跨 Region DR？

多 AZ 保护的是"区域内物理故障"——一个 AZ 的机房断电或网络中断，另一个 AZ 接管。但区域级故障是多 AZ 无法覆盖的：整个 Region 的 Control Plane 故障（如 API 不可用）、大规模网络中断、自然灾害导致 Region 内所有 AZ 同时受影响。历史上 AWS 发生过部分 Region 的 S3/DynamoDB Control Plane 中断，虽然 Data Plane 正常但用户无法创建新资源或修改配置——这种情况下跨 Region 是唯一恢复路径。

### 追问 2：跨 Region 恢复时 Route 53 DNS 切换的 TTL 会吃多少 RTO？

Route 53 故障转移（Failover Routing Policy）配合 Health Check 可以在检测到主站不可用后自动切换到灾备站的 DNS 记录。但 DNS TTL 是关键：如果主站 A 记录的 TTL 设为 300 秒（5 分钟），那么已经缓存了主站 IP 的客户端在 TTL 过期前不会重新查询 DNS——即使 Route 53 已经切换了记录。要缩短这个窗口，可以将 TTL 设得更低（如 60 秒），但也会增加 DNS 查询次数和延迟。更激进的方案是 Anycast IP + NLB 或 Global Accelerator，绕过 DNS TTL 的约束。

### 追问 3：DR 演练中"只读验证"够不够？要不要做真实写入？

只读验证（拉起灾备环境、确认数据可读、服务可启动）是 DR 演练的最低要求，但这无法验证写入路径是否完整——数据库权限、KMS 加密解密、应用写入逻辑、下游消息队列等都可能只在真实写入时才暴露出问题。理想情况下应该做"完全切换演练"：将部分生产流量（如 1%）切到灾备 Region，运行 1 小时后切回。但这风险很高，适合在业务低峰期（凌晨）进行操作，且必须有快速回滚方案。

## 易错点

- RPO 和 RTO 只写不测——文档里写着"RTO 1 小时"，实际从未演练过，恢复才发现 IaC 模板有依赖缺失、KMS 密钥未跨 Region 复制、或新 Region 的默认 VPC 配额不足。
- 灾备环境长期未更新——主站迭代了 10 个版本后灾备站还停留在最初部署时的 IaC 版本，切过去后发现 API 接口不兼容。
- 数据复制开了但没监控复制延迟——S3 CRR 失败静默积累数周，真的需要恢复时才发现灾备端数据缺失。

## 相关命令 / 配置 / 示例

```bash
# 查看 AWS Backup 作业状态
aws backup list-backup-jobs --by-state FAILED --max-results 20

# 查看 S3 CRR 复制状态
aws s3api head-object --bucket dr-bucket --key critical-data.json \
  --query 'ReplicationStatus'

# Aurora Global Database 切为主实例（Managed Planned Failover）
aws rds failover-global-cluster --global-cluster-identifier my-global-cluster \
  --target-db-cluster-identifier dr-cluster

# Route 53 故障转移健康检查配置
aws route53 create-health-check --caller-reference "$(date +%s)" \
  --health-check-config '{
    "Type":"HTTPS","ResourcePath":"/health",
    "FullyQualifiedDomainName":"api.example.com",
    "Port":443,"RequestInterval":30,"FailureThreshold":3
  }'

# 演练：恢复到新 Region（RDS 快照跨 Region 复制）
aws rds copy-db-snapshot \
  --source-db-snapshot-identifier arn:aws:rds:ap-southeast-1:123456789:snapshot:pre-dr \
  --target-db-snapshot-identifier dr-snapshot-copy \
  --source-region ap-southeast-1 --region ap-northeast-1
```
