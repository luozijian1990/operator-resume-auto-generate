# ELB、ALB、NLB、目标组与流量分发（第 4 组）在负载均衡场景下怎么串成生产级答案？

# 题目：ELB、ALB、NLB、目标组与流量分发（第 4 组）在负载均衡场景下怎么串成生产级答案？

## 面试官考察点
- 是否知道 ALB 可以路由到多个 Target Group（通过规则匹配），并理解 Listener 规则中多条件组合和优先级评估的机制。
- 能否解释 GWLB 的"流量分析"定位——不是对应用做 LB，而是把流量导入安全/分析设备做深度包检测（DPI）、入侵检测、日志等。
- 是否理解 NLB 延迟低于 ALB 的根本技术原因（四层 vs 七层的处理深度差异、连接模型、是否有缓冲解析），以及对应真实延迟数据。

## 回答思路
1. 先明确 ALB 规则引擎支持多个 Target Group——通过 Listener Rule 按 host/path/header 做条件匹配，每条规则指向不同的 Target Group。
2. 然后讲 GWLB 为什么是流量分析答案——因为它的透明模式不做 SNAT/DNAT，保留原始数据包，用 GENEVE 封装把完整包交给安全设备。
3. 最后对比 ALB vs NLB 延迟问题，从协议栈深度、处理路径、网络层差异解释为什么 NLB 延迟更低，以及什么时候即便是 HTTP 应用也可能考虑 NLB。

## 标准答案
题目"ALB 只能路由到单个路由组"是**错误**的。ALB 的 Listener 规则引擎是一套条件匹配+动作执行系统，每条规则按优先级依次评估，匹配到后执行预设的 action。一个 ALB 的单个 Listener 可以定义多条规则，每条规则指向不同的 Target Group。例如高优先级规则 host=`api.myapp.com` path=`/v2/*` → forward → `v2-tg`，次优先级规则 host=`api.myapp.com` path=`/v1/*` → forward → `v1-tg`，默认规则 forward → `default-tg`。这意味着一个 ALB 足以支撑多个微服务（按路径分割）、多版本 API 共存、甚至多个不同应用（按 Host 域名分割）。Listener 规则的上限为 100 条（可申请提升），每条规则最多 5 个条件（AND 逻辑），已足够覆盖绝大多数生产路由需求。另外，ALB 的加权转发（Weighted Forward Action）允许同一个规则 forward 到多个 Target Group 并按权重分配流量——这是实现金丝雀发布的原生能力，不是"只能路由到单个路由组"。

GWLB（Gateway Load Balancer）是"网络流量分析"的选择答案。它的核心机制是**透明转发**：GWLB 不修改数据包的源/目标 IP，不存在 NAT 转换，原始数据包通过 GENEVE 隧道封装后发送给第三方安全设备（如 Palo Alto NGFW、Fortinet FortiGate、Cisco Firepower 等）。设备可以在不改变 IP 头的情况下读取完整的 OSI 三层和四层数据包内容，做深度包检测、入侵防御、流量审计。GWLB 使用 GWLB Endpoint 集成到 VPC 路由表——路由将 `<目标子网>` 或 `<0.0.0.0/0>` 的下一跳设为 GWLB Endpoint，从而将流量引入安全设备链。这是大型企业安全架构（East-West 流量检查）和合规审计的基础设施组件。生产运维中需要注意：GWLB 支持 GENEVE 封装，安全设备必须拆解这个封装才能看到原始包；源/目标实例属于不同 AZ 时，GWLB 产生跨可用区流量费用；需要将 GWLB 端点部署在每个需要检查流量的 VPC 子网对应的路由表中。

NLB 的延迟低于 ALB，这是由它们在 OSI 模型中的不同工作层级决定的。NLB 工作在四层（传输层），处理的是 TCP/UDP 报文：当一个 TCP SYN 包到达 NLB，NLB 在三元组（源IP、源端口、目标端口）上建立流表项，选择后端目标并用流哈希把后续包转发到同一目标。整个处理在 Linux eBPF/XDP 层面以内核态极短路径完成，不需要拆包/重组/解析应用层协议。AWS 官方基准：NLB 增加延迟约 100 微秒（microseconds，不是 100 毫秒！源的"毫秒"是笔误）。ALB 工作在七层（应用层），需要完成 TLS 握手终止、HTTP 请求解析、Header 读取与匹配、Cookie 处理、规则评估，才能转发到后端。这些操作需要用户态代理进程完成，增加了多倍的延迟。AWS 官方基准：ALB 增加延迟约 400 微秒。但实际应用中，这个微秒级的差异只在极低延迟场景（高频交易、实时游戏、VoIP）才有意义——绝大多数 HTTP 应用的后端处理时间远大于 400 微秒，ALB 的七层能力价值远超这点延迟差异。

NLB 在每个启用的可用区都有一个静态 IP（可以是 AWS 分配的或自己的 EIP），这道判断题是**正确**的。这个特性是 NLB 的核心架构优势：1) 客户端可以通过固定 IP 访问，满足企业防火墙白名单需求；2) 结合 DNS 故障转移，当某个 AZ 的 NLB 节点异常时，DNS 解析自动停止返回该 IP；3) 分配 EIP 后，业务 IP 地址不随负载均衡器的创建/删除而变化——这对大客户接入、VPN 对接等固定 IP 场景至关重要；4) ALB 不具备此能力——其 IP 地址动态变化，必须通过 DNS CNAME 访问。

## 简短回答
ALB 可以路由到多个 Target Group——通过 Listener 规则的 host/path/header 条件匹配到不同 TG，还支持权重转发实现金丝雀发布。GWLB 用于流量分析，透明模式用 GENEVE 封装把原始数据包交给安全设备做 DPI/ IDS。NLB 延迟约 100μs（四层，内核态快速路径）远低于 ALB 约 400μs（七层，需要拆包/ TLS/ 规则评估），但差异只在微秒级，绝大多数应用优先选 ALB 的七层能力。NLB 每 AZ 一个静态 IP（可挂 EIP），ALB 只有动态 IP 靠 DNS 访问。

## 实战场景
某 SaaS 平台需要向不同企业客户提供各自独立的 API 入口，同时要求对企业客户的出口 IP 做白名单。设计要求：1) 使用 NLB 挂 EIP，每个客户分配独立的 EIP+端口组合，企业客户在防火墙放行该 IP；2) NLB 后端挂 ALB（NLB Target Group 类型选 ALB），ALB 根据 Host Header 做应用路由分发；3) ALB 配置 ACM 证书做 TLS 终结，监听器规则根据 `Host` 头转发到不同 Tenant TG（多租户隔离）；4) 监控链路：VPC Flow Logs → CloudWatch Logs → Metric Filter 做异常流量告警 + GWLB Endpoint（用于镜像流量做旁路流量取证审计）。

## 常见追问
### 追问 1：NLB 如何实现跨可用区的静态 IP 高可用？支持客户自带 IP（BYOIP）吗？
NLB 在每个启用 AZ 自动分配一个 IP 地址（IPv4 或 Dual Stack）。当启用双栈模式或被分配 EIP 时，每个 AZ 一个固定的 IP。高可用由 AWS 底层实现——当一个 AZ 的 NLB 节点故障或 AZ 不可用时，该 AZ 的 IP 不再通过 DNS 解析到，但不影响同一 Accelerator 的其他 AZ 的节点继续工作。客户需要确保 DNS 客户端遵循 RFC，在 IP 不可达时尝试解析出的其他 IP（大多数 HTTP 客户端如 curl、浏览器都会自动 failover）。BYOIP：NLB 支持 BYOIP（Bring Your Own IP）——将你在 ARIN/RIPE/APNIC 注册的公共 IP 前缀迁移到 AWS，然后从中分配 EIP 挂到 NLB。前提是 ROA（Route Origination Authorization）记录指向 AWS，且 IP 范围未被列入黑名单。

### 追问 2：为什么 NLB 延迟更低？四层和七层处理的根本区别是什么？
根本区别在于**数据包处理深度和连接管理模型**。四层 NLB 是流级别转发——看到 TCP/UDP 五元组后建流表，后续包按流表转发，不需要重组 TCP 流、不需要解析 HTTP Method/Path/Header，甚至不需要完成 TCP 三次握手（NLB 可以配置为 pass-through 模式，SYN 直接送到后端完成握手）。七层 ALB 必须终止 TCP 连接、完成 TLS 卸加密、缓存并解析 HTTP 请求的全部头部、执行规则匹配、选择目标，然后新建一个到后端的 TCP 连接（连接复用可以减少但不能完全消除开销）。这个差异决定了 NLB 的处理路径短得多、吞吐量高得多（NLB 支持每秒数百万请求，ALB 则看规则复杂度）。用公式说：NLB latency = 包转发延迟（~100μs）；ALB latency = TLS 握手 + HTTP 解析 + 规则匹配 + 连接建立到后端（~400μs+）。

### 追问 3：ALB 的加权目标组（Weighted Target Groups）如何用来做灰度发布？有没有更精细的控制方式？
ALB Listener 规则支持 `forward` action 的体重配置，填写目标组数量和各自权重（0-999），总流量按权重分配。灰度策略：1) `stable-tg` weight=90, `canary-tg` weight=10——10% 的用户请求打到新版本；2) 观察 `canary-tg` 的 5XX 错误率和响应延迟；3) 逐步增加权重（90→70, 70→50, 50→0, 0→100）；4) 完成后把 `stable-tg` 替换为新版本作为下一轮基线。这是服务端无感知的流量切分，客户端不需要任何改动。更精细的控制方式：1) 配合 Route53 的加权 DNS 路由按地理或客户端维度做更粗粒度的分流；2) ALB Listener Rule 支持 http-header 条件——可以让灰度用户通过携带 `x-canary: true` 头访问 ALB，规则优先匹配命中 canary-tg，实现"白名单用户先验证"的内部灰度；3) 结合 AWS App Mesh 或 Cloud Map 做服务网格层级流量控制，但复杂度更高。

## 易错点
- 误以为 ALB 每个 Target Group 只能对一个微服务，实际 ALB 的一条规则可以 forward 到多个 Target Group（加权），一个 Target Group 可以包含多个微服务的实例（通过端口区分）。
- 搞错 NLB 延迟数据——NLB 延迟是约 100 **微秒**（μs），不是毫秒（ms）——很多资料写成"100 毫秒"是笔误，100 毫秒对四层转发来说太慢，实际网络往返时间（RTT）都可能是几十毫秒量级。
- NLB 静态 IP 混淆——NLB 是每个可用区一个静态 IP，不是全局一个 IP；如果 NLB 跨 3 个 AZ，就有 3 个不同的静态 IP。客户端 DNS 解析到的是这 3 个 IP 的轮转——客户端必须能处理连接到不同 IP 的情况。

## 相关命令 / 配置 / 示例
```bash
# 查看 NLB 每个 AZ 的静态 IP
aws elbv2 describe-load-balancers --load-balancer-arns arn:aws:elasticloadbalancing:REGION:ACCT:net/MYNLB/... \
  --query "LoadBalancers[0].AvailabilityZones[*].[ZoneName,LoadBalancerAddresses[*].IpAddress]" --output table

# 分配 EIP 到 NLB
aws elbv2 set-subnets --load-balancer-arn arn:...:net/MYNLB/... \
  --subnet-mappings SubnetId=subnet-xxx,AllocationId=eipalloc-yyy SubnetId=subnet-zzz,AllocationId=eipalloc-www

# 创建 ALB 加权转发规则（金丝雀）
aws elbv2 create-rule \
  --listener-arn arn:aws:elasticloadbalancing:REGION:ACCT:listener/app/MYALB/LISTENERID \
  --priority 10 \
  --conditions Field=path-pattern,Values=/api/* \
  --actions Type=forward,ForwardConfig='{TargetGroups=[{TargetGroupArn=arn:...:stable-tg/...,Weight=90},{TargetGroupArn=arn:...:canary-tg/...,Weight=10}]}'

# 查看规则（确认权重生效）
aws elbv2 describe-rules --rule-arns arn:...:rule/app/MYALB/LISTENERID/RULEID
```

```bash
# 压测 ALB vs NLB 延迟快照——在实例内部用 tcpdump 抓包对比
# NLB 场景：SYN 包从客户端到 NLB 再到实例，几乎不增加额外 RTT
# ALB 场景：在实例端用 curl -w "time_total: %{time_total}\n" 检查从连接到响应的总时间
curl -w "time_namelookup: %{time_namelookup}\ntime_connect: %{time_connect}\ntime_starttransfer: %{time_starttransfer}\ntime_total: %{time_total}\n" -o /dev/null -s https://your-alb.example.com/health
```

```yaml
# CloudFormation 片段: NLB + EIP 配置
NLB:
  Type: AWS::ElasticLoadBalancingV2::LoadBalancer
  Properties:
    Type: network
    Scheme: internet-facing
    SubnetMappings:
      - SubnetId: !Ref PublicSubnet1
        AllocationId: !GetAtt EIP1.AllocationId
      - SubnetId: !Ref PublicSubnet2
        AllocationId: !GetAtt EIP2.AllocationId
```
