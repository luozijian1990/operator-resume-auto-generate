# 如何设计 VPC、子网、路由表、IGW、NAT 与默认 VPC 的高可用、备份和恢复方案？

# 题目：如何设计 VPC、子网、路由表、IGW、NAT 与默认 VPC 的高可用、备份和恢复方案？

## 面试官考察点

- 候选人能否区分 VPC 网络组件自身的高可用特性（IGW 托管式 HA 无需额外配置）与需要手动冗余设计的组件（NAT Gateway 是 AZ 级——每 AZ 部署一个并各自绑定路由表），以及 AZ 故障时出站流量如何自动或手动切换。
- 候选人能否给出 VPC 网络配置的备份与恢复方案——路由表、NACL、安全组的配置应如何备份（IaC 本身就是 DR、配置快照用 AWS Config）、灾难场景下如何在一个新区重建 VPC 网络拓扑。
- 候选人是否理解 VPC Interface Endpoint 与 VPC Gateway Endpoint 的高可用差异，以及是否可以为 Interface Endpoint 设置 Route 53 Alias 记录——VPC Interface Endpoint 在创建时会生成多个 AZ 特定的私有 DNS 名称，可以为每个 AZ 的 Endpoint 或整体的 Regional Endpoint 设置 Alias 记录实现智能解析。
- 候选人能否设计多 VPC 的高可用网络架构——Transit Gateway 跨 AZ 部署的 HA 原理、TGW 路由表与 VPC 路由表的双向路由传播策略、以及不同业务域之间的网络隔离和故障域设计。

## 回答思路

1. 从 AWS 共享责任模型切入：IGW、TGW 是 AWS 托管的高可用服务（底层跨多 AZ 冗余），但 NAT Gateway、VPN Connection 需要客户侧为每个 AZ 做冗余部署。
2. 解释 VPC 的核心 HA 设计原则——VPC 本身是区域性服务（跨该区域所有 AZ），子网是 AZ 级，因此网络层面的 HA 本质是在每个 AZ 部署独立实例的 NAT Gateway 并解耦各 AZ 的路由表。
3. 引入 VPC 网络配置的 IaC 备份策略：Terraform State 存储在 S3 + DynamoDB Locking 提供配置的版本化和状态管理，CloudFormation 用 StackSet 跨区域/账户部署网络基线，AWS Config 持续记录网络资源变更历史作为审计级备份。
4. 补充 VPC Endpoint 的高可用设计——Gateway Endpoint（S3/DynamoDB）不需要关心 AZ，它通过路由表条目在 VPC 全局生效并自动多 AZ；Interface Endpoint（其他 AWS 服务）在每个 AZ 创建独立 ENI，多 AZ 高可用需要至少两个 AZ 的端点，并可将 Route 53 Alias 记录指向 Interface Endpoint 的 Regional DNS Name 以实现智能路由。

## 标准答案

VPC 网络组件的高可用性可以分为 AWS 托管层和客户设计层两类。AWS 托管层：IGW、Virtual Private Gateway（VGW）、Transit Gateway（TGW）这些服务由 AWS 在底层跨多 AZ 做自动冗余。IGW 本身是水平扩展且高可用的——你附加到 VPC 后不需要为 IGW 做任何 HA 配置，AWS 负责保证其可用性。TGW 在底层跨 AZ 高可用，其 Attachments 也是跨 AZ 的——VPC 通过 TGW Attachment 连接到 TGW 时，该 VPC 的所有 AZ 都可以通过同一个 Attachment 与 TGW 通信。

客户设计层需要手动冗余的关键组件是 NAT Gateway。NAT Gateway 本质上是部署在特定 AZ 的公有子网中的托管 ENI，当一个 AZ 完全不可用时，该 AZ 内的 NAT Gateway 也随之不可用——此时该 AZ 的私有子网中所有实例的出站互联网流量全部中断，即使实例本身健康。解决方案是在每个 AZ 的公有子网中部署一个独立的 NAT Gateway，并将该 AZ 的私有子网路由表的 0.0.0.0/0 指向同 AZ 的 NAT Gateway ID，构建 AZ 级别的出站冗余。如果某个 AZ 的 NAT Gateway 故障或 AZ 本身故障，仅该 AZ 的出站中断，其余 AZ 不受影响。

VPC 网络配置的备份与灾难恢复（DR）有两条主线。第一条是 IaC 路线：所有 VPC、子网、路由表、NACL、安全组、IGW、NAT Gateway、EIP 等网络资源通过 Terraform 或 CDK 定义为代码，Terraform State 文件存储在 S3 Bucket 并启用 Versioning + Cross-Region Replication 作为跨区域 DR——在灾难场景下，只需要在目标区域执行 `terraform apply`（调整必要的 Region-specific 参数如 AZ 名称映射）即可在 10-15 分钟内重建整套网络拓扑。Terraform 中，路由表使用独立资源定义（`aws_route_table`）而非内联在 VPC 资源中，这样可以在 DR 重建时保留路由表的完整结构。第二条是 AWS Config 持续记录路线：启用 AWS Config Recorder 记录所有网络资源的配置历史——包括路由表的每次路由增删、NACL 的规则变更、安全组的入站/出站规则修改——这些历史记录提供时间点级别的配置恢复能力。

VPC Endpoint 的高可用设计：接口端点（Interface Endpoint，如 SSM、ECR、KMS 等）使用 AWS PrivateLink 技术，在每个可用区创建一个 ENI，自动分配该 AZ 的私有 IP。创建 Interface Endpoint 时应至少选择两个 AZ 以实现高可用——如果只选了一个 AZ，该 AZ 故障时整个 VPC 内的服务（包括其他 AZ 的实例）都无法访问该 Endpoint。Gateway Endpoint（S3 和 DynamoDB）不涉及 ENI，而是通过路由表前缀列表（pl-xxxx）在 VPC 全局层面生效——路由条目加入后，所有 AZ 自动生效，无需额外的 AZ 级别配置。关于 DNS：可以为 VPC Interface Endpoint 的 Regional DNS Name 创建 Route 53 Alias 记录——Alias 记录直接解析到 AWS 内部 Endpoint 的 DNS 名称，无需 TTL，且不产生额外的 DNS 查询费用。这一点在面试中常被考到：可以为 VPC Interface Endpoint 设置 Alias 记录（答案正确），且 Alias 记录可以指向 Endpoint 的 Regional DNS Name 实现跨 AZ 的智能解析——如果某个 AZ 的 Endpoint ENI 不可用，Route 53 自动将流量路由到其他健康 AZ 的 Endpoint ENI。

## 简短回答

VPC 网络 HA 分两层：AWS 托管层（IGW/TGW/VGW 自动多 AZ 冗余）客户无需操心；客户设计层（NAT Gateway）需要每 AZ 部署一个并绑定该 AZ 的私有子网路由表以实现出站 AZ 级冗余。配置备份通过 IaC（Terraform/CDK）+ S3 跨区域复制实现，DR 时在新区 terraform apply 重建整个拓扑。VPC Interface Endpoint 至少选 2 个 AZ，可为 Regional DNS Name 创建 Route 53 Alias 记录实现智能路由。AWS Config 提供网络配置的增量备份和时间点恢复能力。

## 实战场景

某游戏公司需要将一个区域的生产 VPC（ap-southeast-1）做跨区域灾备规划（ap-southeast-2 作为 DR 区域）。现有生产 VPC 使用 Terraform 管理，CIDR 为 10.200.0.0/16，3 AZ、9 个子网（公有/应用/数据各有 3 个 AZ 副本）、3 个 NAT Gateway、1 个 IGW、1 个 TGW Attachment 连接公司全球网络。

灾备设计方案：
1. Terraform 工作目录按环境分离：`environments/prod/singapore/` 和 `environments/prod/sydney/`，共享 Module（vpc、subnets、nat-gateways、routes 作为独立 Module）但 Provider 和 Region 变量不同。
2. Terraform State 存储在 `prod-terraform-state` S3 Bucket——启用 Cross-Region Replication 将 State 从 ap-southeast-1 复制到 ap-southeast-2。同时 DynamoDB Lock Table 使用 Global Table 跨区域复制——防止 DR 演练时多人同时 Apply 造成 State 竞争。
3. DR 区域 VPC 使用相同 CIDR 方案（10.200.0.0/16）但通过独立的 TGW Peering 连接到全球网络——CIDR 相同不影响，因为两个区域的 TGW 路由域是隔离的（不同 Region 的 TGW 不互通，除非加了 TGW Peering 并做好路由汇总）。
4. NAT Gateway 的 DR 方案：每个 AZ 部署 NAT Gateway 和 EIP——EIP 在 DR 区域独立分配（EIP 是区域性资源，不能跨区域共享），在 Terraform 中用 `count = length(var.availability_zones)` 动态生成。
5. Route 53 Private Hosted Zone 中为关键 Internal Endpoint（RDS Proxy、ElastiCache Configuration Endpoint）的 CNAME 记录同时创建 ap-southeast-2 的 Alias 记录——DR 演练时通过 Route 53 Resolver 将 DNS 查询从生产区域转发到 DR 区域的 Private Hosted Zone。

DR 演练执行：通过 Terraform Workspace 切换到 sydney，执行 `terraform plan` 验证无 Drift，`terraform apply` 在约 12 分钟内完成 DR 区域 VPC 网络拓扑重建。使用 `aws ec2 create-network-insights-path` 和 `start-network-insights-analysis` 批量验证 20 条关键网络路径（应用到 RDS、应用到 TGW、应用到外网等），全部通过后标记 DR 演练成功。

## 常见追问

### 追问 1：NAT Gateway 跨 AZ 高可用的方案中，如果每个 AZ 都有独立的 NAT Gateway，如何实现出站流量在 AZ 间自动切换？

严格来说，NAT Gateway 的 AZ 级隔离是设计目标而非设计缺陷——它确保单个 AZ 的故障域受控。如果业务需要在单个 NAT Gateway 故障时自动切换到另一个 AZ 的 NAT Gateway，需要修改私有子网路由表中的 0.0.0.0/0 下一跳——这在 AWS 原生方案中没有自动机制。常用的自动化方案：(1) 使用 Lambda 函数基于 CloudWatch Alarm（NAT Gateway 的 ActiveConnectionCount 持续为 0 或 ErrorPortAllocation 突增）触发 `aws ec2 replace-route` 将该私有子网路由表的 0.0.0.0/0 指向另一个 AZ 的 NAT Gateway；(2) 更优雅的方案是在每个 AZ 有两个私有子网路由表——一个主路由表指向同 AZ NAT Gateway，一个备用路由表指向其他 AZ NAT Gateway——然后通过自动化将子网关联从主路由表切换到备用路由表。但必须提醒：在 AZ 级故障时切换 NAT Gateway 的路由给其他 AZ 会导致带宽竞争——被切换到的 NAT Gateway 需要承担原本两个 AZ 的出站流量，可能导致该 NAT Gateway 带宽饱和。

### 追问 2：VPC Interface Endpoint 的高可用和 Route 53 Alias 如何配合，单个 AZ 的 Endpoint ENI 故障时 DNS 解析行为是什么？

每个 VPC Interface Endpoint 在创建后会获得多个 DNS Name：(1) 一个 Regional DNS Name（如 `vpce-xxx-ssm.ap-southeast-1.vpce.amazonaws.com`），解析返回所有健康 AZ 的 ENI IP；(2) 每个 AZ 一个 AZ-specific DNS Name（如 `vpce-xxx-ssm.ap-southeast-1a.vpce.amazonaws.com`），只返回该 AZ 的 ENI IP。如果将 Route 53 Alias 记录指向 Regional DNS Name，Route 53 会根据底层 Endpoint ENI 的健康状态自动从解析结果中移除故障 AZ 的 IP——不涉及 TTL，因为 Alias 记录始终指向 AWS 内部资源。如果只指向单个 AZ-specific DNS Name，该 AZ 故障时 Alias 记录解析结果为空，导致服务中断。生产最佳实践：Alias 记录指向 Regional DNS Name，确保跨 AZ 弹性。

### 追问 3：如果生产 VPC 的 CIDR 与 DR 区域的 VPC CIDR 相同（例如都是 10.200.0.0/16），通过 TGW Peering 连接后如何避免路由冲突？

TGW Peering 连接两个区域的 TGW 后，路由传播是按 TGW Route Table 级别控制的，不是自动全局传播。核心原则：(1) 生产区域 TGW Route Table 中只传播 DR VPC 的 Summary Route（如果有重叠则通过更具体的路由条目做区分——但同 CIDR 无法通过路由区分）；(2) 实际上，两个区域 VPC 使用相同 CIDR 时不应将它们直接路由互通——因为 IP 地址空间重叠会导致路由混淆。正确做法是 DR 区域的 VPC 在生产环境正常运行时保持网络隔离（不建立 TGW Peering 或 Peering 后不传播 VPC 路由）；DR 演练时通过 TGW Route Table 的静态路由临时指向 DR VPC，且演练期间生产 VPC 与 DR VPC 的 TGW Attachment 不应同时处于同一 TGW Route Table 的传播范围内。长期建议：如果必须支持生产与 DR 网络互通（如实时数据同步），DR VPC 应使用不同的 CIDR 块以避免重叠。

## 易错点

- 以为 IGW 需要跨 AZ 冗余配置——IGW 是 AWS 全托管的高可用组件，一个 VPC 只能附加一个 IGW，附加后自动跨所有 AZ 生效，不需要也不能创建第二个 IGW 做冗余。
- 使用单个 NAT Gateway 并认为它跨 AZ 高可用——NAT Gateway 是 AZ-scoped，每个 AZ 必须独立部署。如果只在 us-east-1a 部署一个 NAT Gateway，us-east-1b 和 us-east-1c 的私有子网通过跨 AZ 路由指向它——us-east-1a 完全故障时所有 AZ 的出站全断，而且跨 AZ 的 NAT 流量还会增加数据传输费用。
- 混淆 VPC Interface Endpoint 与 Gateway Endpoint 的 DNS 行为——Gateway Endpoint 不产生 ENI，没有 DNS Name，不能创建 Alias 记录指向 Gateway Endpoint；只有 Interface Endpoint 才有 ENI 和 DNS Name，支持 Alias 记录。
- IaC 中把路由表定义为子网的 inline 属性而非独立资源——导致变更路由时需要重建子网（子网重建意味着所有内部资源受影响），正确做法是路由表独立定义并通过 `aws_route_table_association` 与子网关联。

## 相关命令 / 配置 / 示例

```bash
# 一、网络配置备份与导出

# 导出 VPC 所有路由表（JSON 格式，可用于 IaC 导入）
aws ec2 describe-route-tables --filters Name=vpc-id,Values=vpc-xxx > vpc-routes-backup.json

# 导出自定义 NACL 规则
aws ec2 describe-network-acls --filters Name=vpc-id,Values=vpc-xxx \
  --query 'NetworkAcls[?IsDefault==`false`]' > nacl-backup.json

# 导出所有安全组规则（按 VPC 过滤）
aws ec2 describe-security-groups --filters Name=vpc-id,Values=vpc-xxx > sg-backup.json

# 二、高可用验证

# 检查每个 AZ 是否都有独立的 NAT Gateway
aws ec2 describe-nat-gateways --filter Name=vpc-id,Values=vpc-xxx \
  --query 'NatGateways[*].[NatGatewayId,SubnetId,State]' --output table

# 验证各 AZ 私有子网路由表指向同 AZ NAT Gateway
for az in ap-southeast-1a ap-southeast-1b ap-southeast-1c; do
  echo "=== AZ: $az ==="
  subnet=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=vpc-xxx Name=availability-zone,Values=$az Name=tag:Tier,Values=private \
    --query 'Subnets[0].SubnetId' --output text)
  aws ec2 describe-route-tables --filters Name=association.subnet-id,Values=$subnet \
    --query 'RouteTables[*].Routes[?DestinationCidrBlock==`0.0.0.0/0`].[NatGatewayId]' --output text
done

# 三、VPC Endpoint 与 Route 53 Alias 配置

# 创建 VPC Interface Endpoint（至少 2 个 AZ）
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-xxx \
  --service-name com.amazonaws.ap-southeast-1.ssm \
  --vpc-endpoint-type Interface \
  --subnet-ids subnet-private-1a subnet-private-1b \
  --security-group-ids sg-vpce-xxx

# 获取 Endpoint 的 Regional DNS Name
aws ec2 describe-vpc-endpoints --vpc-endpoint-ids vpce-xxx \
  --query 'VpcEndpoints[0].DnsEntries[?DnsName==`vpce-xxx-ssm.ap-southeast-1.vpce.amazonaws.com`].DnsName' --output text

# 在 Route 53 Private Hosted Zone 中创建 Alias 记录指向 VPC Endpoint
aws route53 change-resource-record-sets \
  --hosted-zone-id Z1234567890 \
  --change-batch '{
    "Changes": [{
      "Action": "CREATE",
      "ResourceRecordSet": {
        "Name": "ssm.internal.example.com",
        "Type": "A",
        "AliasTarget": {
          "HostedZoneId": "Z1C1234567890",
          "DNSName": "vpce-xxx-ssm.ap-southeast-1.vpce.amazonaws.com",
          "EvaluateTargetHealth": true
        }
      }
    }]
  }'

# 四、VPC Endpoint AZ 级健康检查

# 列出 Endpoint 每个 AZ 的 ENI 及状态
aws ec2 describe-vpc-endpoints --vpc-endpoint-ids vpce-xxx \
  --query 'VpcEndpoints[0].SubnetIds[*]' --output text | tr '\t' '\n' | while read subnet; do
  az=$(aws ec2 describe-subnets --subnet-ids $subnet --query 'Subnets[0].AvailabilityZone' --output text)
  eni=$(aws ec2 describe-network-interfaces --filters Name=subnet-id,Values=$subnet Name=description,Values="*VPCE*" --query 'NetworkInterfaces[0].NetworkInterfaceId' --output text)
  status=$(aws ec2 describe-network-interfaces --network-interface-ids $eni --query 'NetworkInterfaces[0].Status' --output text)
  echo "AZ: $az | ENI: $eni | Status: $status"
done

# 五、多 AZ 故障演练——模拟某 AZ NAT Gateway 不可用

# 手动将某 AZ 私有子网路由表的 0.0.0.0/0 指向另一个 AZ 的 NAT Gateway
aws ec2 replace-route \
  --route-table-id rtb-private-ap-southeast-1a \
  --destination-cidr-block 0.0.0.0/0 \
  --nat-gateway-id nat-ap-southeast-1b
```
