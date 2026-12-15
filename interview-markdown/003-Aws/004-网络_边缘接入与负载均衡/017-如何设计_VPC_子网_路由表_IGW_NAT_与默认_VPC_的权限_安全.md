# 如何设计 VPC、子网、路由表、IGW、NAT 与默认 VPC 的权限、安全和访问边界？

# 题目：如何设计 VPC、子网、路由表、IGW、NAT 与默认 VPC 的权限、安全和访问边界？

## 面试官考察点

- 候选人能否区分路由表、安全组、NACL 三者在允许/拒绝决策中的分工：路由表只做流量导向（去哪），不做允许/拒绝；安全组做有状态实例级允许（默认 Deny All Inbound）；NACL 做无状态子网级允许/拒绝——并能结合案例说明三者如何叠加形成纵深防御。
- 候选人能否设计 IAM 层面与网络资源的权限边界：哪些角色可以修改路由表、创建 NAT Gateway、分配 EIP——以及 SCP 和 Resource-based Policy 如何在组织层面对网络操作进行强制限制。
- 候选人是否理解 EIP 的成本模型细节：EIP 关联到运行中的 EC2 且该实例只绑定一个 EIP 时免费；但若 EIP 处于未关联状态、关联到已停止的实例、或实例绑定了多个 EIP，则按小时计费——这是面试中检验候选人「是否真正在生产中管过 AWS 成本」的区分性问题。
- 候选人能否讲清默认 VPC 的安全隐患和改造策略：默认 VPC 的所有子网均为公有、默认 NACL 全开、默认安全组开放所有出站——如果放任账号使用默认 VPC，等于所有实例暴露在公网。生产方案应包括 SCP 禁止使用默认 VPC 或通过 IaC 在账户 Provisioning 阶段删除默认 VPC。

## 回答思路

1. 先建立网络安全分层模型：从外层到内层依次是 IAM 权限（谁能改网络）-> NACL（子网级无状态过滤）-> 安全组（实例/ENI 级有状态过滤）-> 路由表（流量导向），修正「路由表允许或拒绝流量」这一常见认知错误。
2. 用默认 VPC 的安全缺陷作为反例：默认 VPC 自带 IGW + 公有子网 + 自动分配公有 IP，新手 EC2 Launch 如果选了默认 VPC 和开放的安全组（0.0.0.0/0:22），等于 SSH 端口直接面向公网——引出生产中的安全最小化设计。
3. 说明 EIP 的权限与成本边界：分配 EIP 需要 ec2:AllocateAddress 权限，关联 EIP 需要 ec2:AssociateAddress——这些权限应当在 IAM Policy 中精确限定到特定资源和 Condition（如 aws:RequestTag）。同时讲清 EIP 的计费规则——这是 IAM 权限设计和成本治理的交叉点。
4. 补充子网规划中的权限隐喻：公有/私有/数据三层不仅是路由策略的分层，也对应了 IAM 角色的最小化——例如 DevOps 工程师可能有权在应用子网启动 EC2 但不能在数据子网创建资源，这些可以通过 IAM Condition（ec2:Vpc 和 ec2:Subnet ARN）实现。

## 标准答案

路由表、安全组和 NACL 的分工是 AWS 网络安全设计中最重要的区分。先说最容易混淆的点：路由表只控制「流量应该去哪」，不做任何 Allow/Deny 决策。当路由表包含一条 0.0.0.0/0 -> igw-xxx 的条目时，它的含义是「目的地址不在 VPC CIDR 内的流量，下一跳走 IGW」——至于这个流量是否应该被放行，由安全组和 NACL 共同决定。安全组是实例/ENI 级别的有状态防火墙：只支持 Allow 规则，入站规则匹配后其返回流量自动允许，不需要额外写出站。NACL 是子网级别的无状态防火墙：支持 Allow 和 Deny 规则，且必须同时考虑入站和出站（因为无状态意味着返回流量也必须被明确的出站规则覆盖）。

生产环境的权限设计需要覆盖三个层面。第一层是网络管理员权限（ec2:CreateVpc、ec2:CreateSubnet、ec2:CreateRoute、ec2:CreateNatGateway 等），这些操作会改变网络拓扑，应限制到极少数经过审批的高级 SRE 或网络管理员角色，且通过 SCP 在组织级别阻止非授权主体执行。第二层是 EIP 管理权限——EIP 是稀缺资源（默认每个账户 5 个），其分配（AllocateAddress）和关联（AssociateAddress）应集中管控，同时配合 AWS Budgets 或 Cost Anomaly Detection 监控未关联 EIP 的持续计费。EIP 的成本规则细化为：(1) 绑在一个运行中的 EC2 且是该实例唯一的 EIP -> 免费；(2) 未绑定到任何实例 -> 按小时收费；(3) 绑在同一实例的第二个及以上 EIP -> 按小时收费；(4) 绑在已停止的实例上 -> 按小时收费。

第三层是子网级别的权限隔离：通过 IAM Policy 的 Condition 可以限制特定角色只能在特定子网中启动 EC2。例如一个开发角色只允许在 dev 环境的私有子网中启动实例，其 Policy 包含 `"Condition": {"StringEquals": {"ec2:Subnet": "arn:aws:ec2:region:account:subnet/subnet-dev-private-*"}}`——这种设计可以防止开发人员意外在公有子网中暴露服务，也防止误操作数据层子网。

默认 VPC 的安全改造方案：默认 VPC 在每个区域都自动存在，包含 IGW、默认路由 0.0.0.0/0 -> IGW、各 AZ 的 /20 公有子网，且自动为实例分配公有 IP。安全改造的三级方案：(1) 最低级别——在默认 VPC 的安全组上限制入站规则（仅允许来自固定 IP 的 22 端口）；(2) 标准级别——通过 SCP 禁止 ec2:RunInstances 在默认 VPC 中创建实例，强制使用自定义 VPC；(3) 最高级别——在账户 Provisioning 阶段通过 IaC（如 AWS Control Tower Account Factory 或 Customizations for AWS Control Tower）主动删除默认 VPC，并重建符合组织规范的 VPC。

## 简短回答

网络安全分层（从外到内）：SCP/IAM 控制谁能改网络 -> NACL 做子网级无状态 Allow/Deny（默认全开）-> 安全组做实例级有状态 Allow Only（默认 Deny All Inbound）-> 路由表只做下一跳指向不做流量决策。EIP 只在绑到一个运行中的 EC2 且实例只有一个 EIP 时免费，其余情况均计费。默认 VPC 自带公网暴露风险，生产环境通过 SCP 禁止使用或直接删除。子网权限可通过 IAM Condition 按 VPC/Subnet ARN 精确限定。

## 实战场景

某 SaaS 公司在 3 个 AWS 区域运营多环境（dev/staging/prod）。问题：(1) 多个开发人员在自己账号中误在默认 VPC 启动 RDS 和 EC2，公网暴露了数据库端口；(2) 财务发现每月有大量 EIP 闲置计费，但无人认领这些 EIP。

整改方案：

安全侧：(1) 在 AWS Organizations 级别创建 SCP，Deny 所有主账户在默认 VPC（vpc-xxx/default）中 ec2:RunInstances、rds:CreateDBInstance 等操作——使用 Condition 匹配 ec2:Vpc ARN 为默认 VPC；(2) 为每个业务单元创建标准化 VPC（通过 Control Tower 或 Terraform），CIDR 从组织 IPAM 池自动分配，子网和路由表标准化为 Infrastructure as Code 模板；(3) NACL 在公有子网中添加显式 Deny 出站 SSH/RDP 到非企业 IP 的规则，防止实例被用作跳板。

成本侧：(1) 启用 AWS Config Rule `eip-attached` 检测未被关联的 EIP，配置自动修复（释放闲置超过 24 小时的 EIP）；(2) 使用 Resource Group & Tag Editor 扫描所有 EIP，为有业务标签的 EIP 保留，无标签且未关联的 EIP 自动释放；(3) 在 IAM 中创建 EIP 管理员角色，收拢 AllocateAddress 和 AssociateAddress 权限——普通开发者只能通过 Service Catalog 产品间接消费 EIP（与 ALB/NAT Gateway 绑定），不能直接分配。

最终效果：默认 VPC 使用率降至零，EIP 闲置数量从 47 降至 3（仅保留预分配的 NAT Gateway EIP 和故障切换备用 EIP）。

## 常见追问

### 追问 1：安全组只支持 Allow 规则，如果业务需要阻止某个特定 IP 访问实例怎么办？

安全组本身无法 Deny——这是 AWS 的安全模型设计（有状态 Allow Only）。如果需要 Deny 特定 IP，有两种路径：(1) 将 Deny 逻辑前推到 NACL——在子网 NACL 的入站规则中添加较低 Rule Number 的 Deny 规则（如 Rule 100 DENY 192.0.2.0/24），因为 NACL 按 Rule Number 从小到大评估，Deny 先于 Allow 生效；(2) 如果 NACL 粒度太粗（影响该子网所有实例），则在安全组前置 AWS WAF（通过 ALB）做 IP 黑名单——WAF 支持 IP Set 并可动态更新。注意 NACL 是无状态的，加了入站 Deny 后需确认返回流量不被出站规则误拦。

### 追问 2：如何设计跨账号的网络资源权限——例如让日志账号访问生产账号的 VPC Flow Logs？

跨账号 VPC Flow Logs 权限使用 IAM Role 信任链实现。步骤：(1) 在生产账号的 CloudWatch Logs 或 S3 Bucket 上配置 Resource-based Policy，授予日志账号的 IAM Role 读取权限——Flow Logs 发至 S3 时，Bucket Policy 添加日志账号的 Role ARN 的 GetObject 权限；(2) 如果 Flow Logs 发至 CloudWatch Logs，则通过 CloudWatch Logs 的 Resource Policy 或通过 CloudWatch Cross-Account Observability 功能授权。对于 S3 方案，额外的安全加固是使用 KMS 加密日志——需要在 KMS Key Policy 中授予日志账号的解密权限。如果使用 Transit Gateway Flow Logs 需要跨账号共享，建议使用 AWS Resource Access Manager (RAM) 共享 TGW，然后各账户在各自的子网/ENI 上启用 Flow Logs。

### 追问 3：EIP 的默认 5 个配额不够，提额后如何避免配额被某个团队悄悄消耗殆尽？

多层防线设计：(1) IAM Policy 使用 Condition `"StringEqualsIfExists": {"aws:RequestTag/Team": "infrastructure"}` 将 AllocateAddress 限制为只有附带特定 Tag 的请求才能通过，并拒绝 DeleteTags 操作防止标签被篡改后释放；(2) 使用 AWS Service Quotas 的 CloudWatch 告警——在配额消耗到 80% 时自动通知网络管理员并触发 Lambda 审计当前所有 EIP 归属；(3) SCP 层面禁止在特定 OU（如 sandbox OU）的成员账户中分配 EIP——开发测试账户只能通过共享的 NAT Gateway 出站，没有独立 EIP 需求；(4) 长期方案是将所有 EIP 分配纳入 IaC 的 Pull Request 流程，由平台团队 Review 后统一 Apply——杜绝个人通过 Console 或 CLI 手动分配 EIP。

## 易错点

- 认为 NACL 默认 Deny——实际上 NACL 的默认规则是 ALLOW 所有入站和出站流量（Rule 100 ALLOW 0.0.0.0/0 + Rule * DENY），自定义 NACL 的默认规则才是 ALLOW 来自 VPC CIDR 的流量且出站全开，面试时混淆这两个会导致实际的 NACL 评估顺序判断错误。
- 将路由表视为安全控制点：路由表不拒绝流量——如果路由表中有一条 0.0.0.0/0 -> igw-xxx 的条目，该子网内的实例就可以尝试通信公网，真正的 Allow/Deny 决策发生在安全组和 NACL 层。不理解这一点的候选人在排查「为什么无法访问公网」时容易绕弯路。
- EIP 成本认知停留在「不用就免费」：有大量闲置场景——EIP 关联到停止的实例仍然计费、一个实例绑 2 个 EIP 则第二个按小时计费、EIP 重新映射次数过多（每月超过 100 次 Remap）也会产生费用。

## 相关命令 / 配置 / 示例

```bash
# 列出所有 EIP 及其关联状态——审计闲置 EIP
aws ec2 describe-addresses --query 'Addresses[?AssociationId==`null`].[PublicIp,AllocationId]' --output table

# 释放闲置 EIP
aws ec2 release-address --allocation-id eipalloc-xxx

# 查看默认 VPC 的安全组——通常默认 SG 过于宽松
aws ec2 describe-security-groups --filters Name=vpc-id,Values=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text) --query 'SecurityGroups[*].[GroupName,IpPermissions]'

# NACL 添加显式 Deny 规则（优先级 10）
aws ec2 create-network-acl-entry --network-acl-id acl-xxx --ingress --rule-number 10 --protocol tcp --port-range From=22,To=22 --cidr-block 0.0.0.0/0 --rule-action deny

# 启用 VPC Flow Logs 到 S3（含 KMS 加密）
aws ec2 create-flow-logs --resource-type VPC --resource-ids vpc-xxx --traffic-type ALL --log-destination-type s3 --log-destination arn:aws:s3:::vpc-flow-logs-bucket --log-format '${version} ${account-id} ${interface-id} ${srcaddr} ${dstaddr} ${srcport} ${dstport} ${protocol} ${packets} ${bytes} ${start} ${end} ${action} ${log-status}'

# 使用 IAM Policy Condition 限制子网——示例：只允许在特定子网中 RunInstances
# Condition: {"StringEquals": {"ec2:Subnet": "arn:aws:ec2:ap-southeast-1:123456789012:subnet/subnet-dev-private-*"}}

# 检测不符合安全组最小化原则的「全开放」规则
aws ec2 describe-security-groups --filters Name=ip-permission.cidr,Values=0.0.0.0/0 --query 'SecurityGroups[?GroupName!=`default`].[GroupId,GroupName]' --output table
```
