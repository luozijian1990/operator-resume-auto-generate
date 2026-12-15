# 如何排查 VPC、子网、路由表、IGW、NAT 与默认 VPC 的典型故障？

# 题目：如何排查 VPC、子网、路由表、IGW、NAT 与默认 VPC 的典型故障？

## 面试官考察点

- 候选人能否建立结构化的排查框架——从 OSI 模型分层逐级排查，而非「挨个点开 Console 看」——并能在面试中主动说出固定的排查顺序（DNS -> 路由表 -> NACL -> 安全组 -> 实例防火墙 -> 应用监听）。
- 候选人是否理解默认 VPC 与自定义 VPC 在初始资源上的差异，并能据此快速定位「明明不需要公网却能访问外网」或「明明配了 IGW 却上不了网」这类经典故障。
- 候选人能否将 VPC Flow Logs 作为排障的核心工具：读懂 ACCEPT/REJECT 字段的含义、识别因安全组 REJECT 和因 NACL REJECT 的不同日志特征、以及流量被路由表丢掉时 Flow Logs 的表现。
- 候选人能否排查 NAT Gateway 相关故障：NAT Gateway 所在子网路由表是否正确指向 IGW、NAT Gateway 绑定的 EIP 是否有效、NAT Gateway 是否有带宽饱和（BytesOutToDestination 指标）或并发连接耗尽（ActiveConnectionCount）的迹象。

## 回答思路

1. 先建立排障定式：分「实例出站故障」和「入站不可达」两条主线，每条主线都有固定的分层检查顺序。面试中主动说出顺序本身就是得分点。
2. 用默认 VPC 作为对比锚点：默认 VPC 自带 IGW + 自动分配公有 IP + 默认路由指向 IGW——如果候选人在排查时检查「该实例是否有公有 IP」而忽略了默认 VPC 直接分配 IP 的特性，说明对基础概念不透彻。
3. 引入 VPC Flow Logs 的定量排障：Flow Logs 是排查 NACL/安全组问题的裁判——ACCEPT 表示流量被允许、REJECT 表示被 NACL 或安全组（隐式 Deny）拒绝。但需要注意：路由表丢弃的流量不会出现在 Flow Logs 中，这是区分「路由不通」和「安全层拒绝」的关键信号。
4. 补充 NAT Gateway 专项排查：NAT Gateway 排障不仅看路由，还要看吞吐限制——每个 NAT Gateway 的带宽上限约 5 Gbps（可 burst 至 45 Gbps），如果私有子网的出站速度异常，需要检查 CloudWatch 指标中的 BytesOutToDestination 是否触顶。

## 标准答案

VPC 层面故障排查的第一步不是查安全组，而是确认流量是否「有路可走」——即路由表是否包含目的地对应的有效条目。以最经典的「私有子网 EC2 无法访问外网」为例，排查链为：(1) 检查私有子网的路由表是否包含 0.0.0.0/0 -> nat-xxx 的路由，且该 NAT Gateway 的 State 为 available；(2) 检查 NAT Gateway 所在的公有子网路由表是否包含 0.0.0.0/0 -> igw-xxx 的路由——NAT Gateway 自身也需要通过 IGW 出公网；(3) 检查 NAT Gateway 绑定的 EIP 是否处于 associated 状态且未被释放；(4) 检查私有实例的安全组出站规则是否允许目标端口（如 443）——安全组出站默认 Allow All，但如果被人工改为限制性规则则可能阻断出站。如果以上路由层和安全层都正常，排查进入 NAT Gateway 性能层：在 CloudWatch 中查看 BytesOutToDestination 是否长期接近 5 Gbps（饱和）、查看 ErrorPortAllocation 是否有增加（端口耗尽）、查看 ActiveConnectionCount 是否接近 55,000 的并发上限。

入站不可达的排查链以「公网用户无法访问 ALB 后端的 EC2」为例：(1) DNS——确认域名解析到的 IP 是否为 ALB 的 DNS Name（`nslookup api.example.com` 应返回 ALB 节点的 IP）；(2) ALB 安全组——确认 ALB 的安全组入站允许 443 且源 IP 范围正确；(3) ALB 目标组健康检查——确认健康实例数（HealthyHostCount）大于 0，如为零则检查健康检查路径和端口是否正确、后端安全组是否允许来自 ALB 安全组的流量；(4) 后端实例安全组——确认入站规则允许来自 ALB 安全组 ID（非 ALB IP）的流量到应用端口（如 8080）；(5) 后端子网 NACL——确认入站和出站的临时端口范围（1024-65535）均未被 Deny——因为 NACL 的无状态特性要求返回流量也必须有匹配的出站允许规则；(6) 后端实例操作系统防火墙——如有 iptables/Windows Firewall 配置，确认放行了目标端口。

默认 VPC 的相关故障有两个高频模式。模式一「误入默认 VPC」：开发人员在 Launch 时未指定 VPC，EC2 自动落入默认 VPC 的公有子网，自动获得公有 IP 和公网 DNS——如果安全组恰好开放了 22/3389，意味着该实例公网暴露。排查时使用 `aws ec2 describe-vpcs --filters Name=isDefault,Values=true` 确认默认 VPC 的 ID，再检查 `aws ec2 describe-instances --filters Name=vpc-id,Values=<default-vpc-id>` 列出所有误放入默认 VPC 的实例。模式二「默认 VPC 已被删除」：旧账户的默认 VPC 被删除后，新成员创建 EC2 时选择「默认 VPC」失败——解决方法是告诉新成员指定自定义 VPC，或通过 `aws ec2 create-default-vpc` 重建。

VPC Flow Logs 的排障信号解码：在 Flow Log 记录中，action=ACCEPT 表示流量穿透了 NACL 和安全组两层检查后被放行；action=REJECT 表示被 NACL 或安全组拒绝——可以通过 log-status 字段判断是否为 Skipped（日志记录丢失）。关键诊断技巧：如果某源 IP 到目标 IP 的流量在 Flow Logs 中没有任何记录，说明流量在到达 ENI 之前就被路由表丢弃了（路由表中不存在匹配该目标的条目或黑洞路由）——这一信号直接区分了「路由不通」和「安全层拒绝」。

## 简短回答

VPC 排障定式分两条主线：(1) 出站故障——路由表（是否有指向 IGW/NAT 的有效下一跳）-> NAT Gateway 状态（EIP 是否有效/带宽是否饱和/端口是否耗尽）-> 安全组出站 -> NACL 出站；(2) 入站故障——DNS -> 目标健康检查 -> 路由表 -> NACL 入站 -> 安全组入站 -> 实例防火墙 -> 应用监听。VPC Flow Logs 中 ACCEPT 表放行、REJECT 表被拒绝、无记录表路由表丢弃。默认 VPC 自带 IGW 和公网分配导致暴露风险，同时其存在与删除状态也是常见故障源。

## 实战场景

生产环境收到告警：监控系统中大量来自 ap-southeast-1c 的应用实例无法连接 RDS。流程：先打开 CloudWatch Dashboard——发现所有 ap-southeast-1c 的实例同时出现 RDS 连接超时，其余 AZ 正常，初步判断非应用代码问题。

排障过程：(1) 登录 ap-southeast-1c 的堡垒机，从同 AZ 应用实例 `telnet <rds-endpoint> 3306` 确认连接超时；(2) 在同 AZ 中启动一个临时 EC2（确保与 RDS 在相同安全组），同样无法 telnet——排除单个实例的 OS 层面问题；(3) `aws ec2 describe-route-tables --filters Name=association.subnet-id,Values=subnet-ap-southeast-1c-app` 查路由表，发现 0.0.0.0/0 的下一跳是一个 nat-xxx，但这不是去 RDS 的路径——RDS 的流量应该走本地路由（VPC CIDR）——路由表看起来没问题；(4) 启用该子网的 VPC Flow Logs 并发至 CloudWatch Logs，用 Logs Insights 查询 `filter (dstAddr like "RDS子网CIDR" and srcAddr like "应用子网CIDR")`——发现 flow log 中有 REJECT 记录，action 为 REJECT；(5) 检查该子网的 NACL 入站（从 RDS 子网回来方向的流量）——发现最近的某次 Terraform apply 中误加了临时端口范围 1024-65535 的 Deny 入站规则，导致 RDS 返回的 TCP ACK 包被 NACL 入站规则拒绝。

根本原因：NACL 无状态——出站规则允许了去 RDS 的 3306 入站规则没有匹配的返回流量规则，RDS 返回的数据包被入站 Deny 规则拦截。修复：在 NACL 入站中添加 Priority 更高的 Allow 规则覆盖临时端口范围。事后在 Terraform 中为 NACL 变更添加了 `terraform plan` 前自动检查脚本——检查是否有单一 Deny 规则覆盖了底层应用的依赖端口范围。

## 常见追问

### 追问 1：实例 A 和实例 B 在同一个 VPC 同一个子网，为什么 A 能 ping 通 B 但 B ping 不通 A？

这通常不是路由层面的问题——同子网通信在路由表中走 local 路由（VPC CIDR 条目），不经过 IGW 或 NAT。问题根源大概率在安全组或实例 OS 防火墙：(1) 实例 B 的安全组入站规则没有 Allow ICMP（ping 使用 ICMP Echo Request，需要独立放行，不在 TCP/UDP 规则覆盖范围内）；(2) 实例 A 的 OS 层面（iptables/Windows Firewall）配置了 ICMP 回显响应（Echo Reply），但实例 B 没有——这样 A->B 的 Echo Request 被 B 防火墙丢弃，而 B->A 的 Echo Request 被 A 接受但 Echo Reply 被 A 防火墙丢弃。还有一种边缘情况：如果实例 A 的外部安全组引用的是 A 的安全组 ID 作为源，而 B 的安全组入站只允许来自其自身 SG 的流量，则 B 无法接收 A 的 ICMP 入站。

### 追问 2：NAT Gateway 显示 available 但出站全部失败，流量日志中也看不到任何相关记录，怎么排查？

NAT Gateway available 只能说明它作为一个资源存在且运行中，但不代表路由环路闭合。排查路线：(1) 确认 NAT Gateway 所在公有子网的路由表中 0.0.0.0/0 -> igw-xxx 的路由条目存在且 Active——如果公有子网路由表缺少这条路由，NAT 自身就无法访问外网；(2) 确认 NAT Gateway 绑定的 EIP 仍然 attached 且公网可达——用外部机器 `ping <eip-public-ip>` 或 `telnet <eip> 443` 测试 EIP 本身是否可达，如果 ICMP 被拦可以理解，但 TCP 443 应该响应（NAT Gateway 默认不监听任何端口但 EIP 可达性反映 IGW 路径是否通畅）；(3) 检查 NAT Gateway 所在子网的 NACL——出站规则必须允许临时端口范围的 TCP 流量（端口 1024-65535），入站规则也必须允许对应的返回流量——这是最容易被忽视的，因为人们往往以为「NAT Gateway 没有安全组所以不用担心」，但 NACL 是在子网级别无差别应用于 NAT Gateway 的。

### 追问 3：如何用 VPC Reachability Analyzer 快速验证一个「跨 VPC 通过 Transit Gateway 走」的路径是否畅通？

Reachability Analyzer 是静态路径分析工具，不需要发送真实流量。步骤：(1) 指定源——可以是 EC2 实例 ID、ENI ID 或 IP 地址；(2) 指定目标——同样可以是实例/ENI/IP，并指定目标端口和协议；(3) 创建 Network Insights Path 并执行分析。分析结果会逐跳展示路径：源 ENI -> 安全组入站检查 -> 子网路由表 -> TGW Attachment -> TGW Route Table -> 目标 VPC TGW Attachment -> 目标子网路由表 -> 安全组入站检查 -> 目标 ENI。如果路径不通，分析结果会精确指出在哪个跃点（hop）被阻断以及原因（例如 TGW Route Table 中没有到目标 VPC 的传播路由）。生产最佳实践：在变更 TGW 路由或 VPC 路由传播后，对关键路径（如应用 VPC 到数据库 VPC 的 3306/5432 端口）执行 Reachability Analyzer 验证，并将验证结果作为变更验证环节的一部分。

## 易错点

- 诊断出站故障时先查安全组再查路由表——安全组默认出站 Allow All，绝大多数出站问题在路由层（缺 0.0.0.0/0 路由或 NAT Gateway 故障），先查安全组是方向错误。
- 使用 ping/ICMP 来测试 NAT Gateway 连通性——NAT Gateway 不响应 ICMP（ping 不通是正常的），正确的测试方式是从私有实例发起出站 TCP 连接：`curl -v https://api.ipify.org` 或 `nc -zv 8.8.8.8 443`。
- 认为默认 VPC 没有互联网连接——这是本批 Q136 的直接考察点：默认 VPC 拥有完整的互联网连接能力，所有在默认 VPC 公有子网中启动的实例会自动获得公有 IP 和公有 DNS 名称。
- VPC Flow Logs 无法记录被路由表丢弃的流量——如果路由表中不存在匹配该流的条目，数据包在进入 ENI 之前就被丢弃，Flow Logs 不会有任何记录。这成为区分「路由不通」和「安全层拒绝」的关键判据。

## 相关命令 / 配置 / 示例

```bash
# 一、基础状态排查

# 查看所有 VPC 及默认 VPC 标记
aws ec2 describe-vpcs --query 'Vpcs[*].[VpcId,CidrBlock,IsDefault,State]' --output table

# 列出某 VPC 的所有子网及其路由表关联
aws ec2 describe-subnets --filters Name=vpc-id,Values=vpc-xxx --query 'Subnets[*].[SubnetId,CidrBlock,AvailabilityZone,MapPublicIpOnLaunch]' --output table

# 查看子网关联的路由表及其所有路由条目
aws ec2 describe-route-tables --filters Name=association.subnet-id,Values=subnet-xxx --query 'RouteTables[*].Routes[*].[DestinationCidrBlock,GatewayId,NatGatewayId,State]' --output table

# 检查 NAT Gateway 状态和绑定的 EIP
aws ec2 describe-nat-gateways --filter Name=vpc-id,Values=vpc-xxx --query 'NatGateways[*].[NatGatewayId,State,SubnetId,NatGatewayAddresses[0].PublicIp]' --output table

# 二、Flow Logs 深度排障

# 为 VPC 启用 Flow Logs 发至 CloudWatch Logs
aws ec2 create-flow-logs \
  --resource-type VPC --resource-ids vpc-xxx \
  --traffic-type ALL \
  --log-destination-type cloud-watch-logs \
  --log-group-name vpc-flow-logs-prod \
  --deliver-logs-permission-arn arn:aws:iam::123456789012:role/flow-logs-role

# CloudWatch Logs Insights 查询被 REJECT 的流量（近 1 小时）
# filter action = "REJECT" | stats count() by srcAddr, dstAddr, dstPort | sort count() desc | limit 20

# 查询某源 IP 的所有流量记录（区分 ACCEPT/REJECT）
# filter srcAddr = "10.200.2.15" | stats count() by action, dstAddr, dstPort | sort count() desc

# 三、NAT Gateway 性能监控

# NAT Gateway 核心 CloudWatch 指标
aws cloudwatch get-metric-statistics \
  --namespace AWS/NATGateway --metric-name BytesOutToDestination \
  --dimensions Name=NatGatewayId,Value=nat-xxx \
  --start-time 2026-06-23T12:00:00Z --end-time 2026-06-24T12:00:00Z \
  --period 300 --statistics Average

aws cloudwatch get-metric-statistics \
  --namespace AWS/NATGateway --metric-name ActiveConnectionCount \
  --dimensions Name=NatGatewayId,Value=nat-xxx \
  --start-time 2026-06-23T12:00:00Z --end-time 2026-06-24T12:00:00Z \
  --period 300 --statistics Maximum

# 四、Reachability Analyzer 路径验证

# 创建 Network Insights Path（应用子网到 RDS 子网）
aws ec2 create-network-insights-path \
  --source <source-eni-id> --destination <destination-eni-id> \
  --destination-port 3306 --protocol tcp

# 执行路径分析
aws ec2 start-network-insights-analysis --network-insights-path-id nip-xxx

# 查看分析结果
aws ec2 describe-network-insights-analyses --network-insights-analysis-ids nia-xxx \
  --query 'NetworkInsightsAnalyses[*].ForwardPathComponents[*].[SequenceNumber,Component.AclRule,Component.SecurityGroupRule]'

# 五、快速重建默认 VPC
aws ec2 create-default-vpc
```
