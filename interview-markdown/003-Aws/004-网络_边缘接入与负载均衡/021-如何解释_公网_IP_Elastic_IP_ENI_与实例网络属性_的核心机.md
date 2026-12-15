# 如何解释 公网 IP、Elastic IP、ENI 与实例网络属性 的核心机制和生产限制？

# 题目：如何解释 公网 IP、Elastic IP、ENI 与实例网络属性 的核心机制和生产限制？

## 面试官考察点

- 公网 IP 的生命周期与 EC2 实例状态的绑定关系（动态分配 vs 静态预留）
- Elastic IP 的"预留-关联"机制、跨实例迁移能力及闲置计费规则
- ENI 作为 VPC 网络核心抽象的关键属性：主/辅私有 IP、MAC、安全组关联、源/目标检查标志
- ENI 独立于实例生命周期的存活能力及其在生产高可用故障转移中的应用
- Fargate awsvpc 模式下 ENI 与任务的 1:1 映射及对子网 IP 消耗的规划影响

## 回答思路

1. 先区分三种资源的本质：Public IP 是实例网络接口的临时属性，随实例生命周期动态绑定；EIP 是账号级静态公网 IP 预留资源；ENI 是 VPC 内的虚拟网卡抽象对象
2. 说明三者关联关系：实例拥有至少一个主 ENI，每个 ENI 可带一个公网 IP 或绑定一个 EIP
3. 列举生产限制：EIP 每区域默认限额 5、停止实例上的 EIP 按小时收费、ENI 可在同 VPC 同 AZ 内迁移但不能跨 VPC
4. 补充 Fargate 场景中的 ENI 行为差异

## 标准答案

公有 IP 和弹性 IP（EIP）是两种生命周期完全不同的公网地址。公有 IP 在实例启动时从 AWS 地址池动态分配，绑定到实例的主 ENI 上。关键行为：实例停止或终止时公有 IP 立刻释放回地址池，重启（reboot）则保留。Stop/Start 后重新获得的公网 IP 大概率与之前不同——背后的原因是 EC2 在 stop 时释放底层计算资源及临时网络属性，start 时重新分配。如果你在 Route 53 中用 A 记录直接指向了公有 IP，stop/start 之后域名必然失效。

EIP 的设计解决的就是"我需要一个不会变的公网 IP"。其核心机制是两级操作：先在账号中 allocate（申请一个地址成为你的预留资源），再将地址 associate 到 ENI 或实例。关键生产细节：
- EIP 未关联任何资源时按小时收取闲置费用；关联到 running 实例不另收费（仅按实例费用计）；关联到 stopped 实例也会产生 EIP 闲置费
- 支持 reassociate：从一个实例解绑后立即绑到同 VPC 内另一个实例，实现 IP 不动、计算资源热切换
- 一个主 ENI 只能绑定一个 EIP，但可以通过辅助 ENI 让一个实例拥有多个 EIP
- reassociate 时如果想保留私有 IP 不变，需要连同 ENI 一起迁移（detach ENI -> attach 到新实例）而非仅迁移 EIP

ENI 是理解 VPC 网络的基石抽象。每个 ENI 拥有以下属性：
- 一个主私有 IP（创建后不可更改）和可选的辅助私有 IP（可动态添加/移除）
- 可选的公网 IPv4 地址（动态分配或 EIP 绑定）
- MAC 地址、关联的安全组列表、源/目标检查标志
- 主 ENI 伴随实例创建而产生、随实例终止而删除；辅助 ENI 可以独立于实例生命周期存在

生产中最经典的高可用模式之一就是 ENI 漂移：准备一个 standby 实例，在主实例故障时通过脚本或 Lambda 将辅助 ENI detach，再 attach 到 standby 实例。ENI 携带的私有 IP、EIP、安全组和 MAC 地址一起移动到新实例，全程无需修改 DNS，服务恢复时间在秒级。

Fargate 在 awsvpc 网络模式下为每个 Task 创建独立的 ENI，提供 Task 级网络隔离和安全组独立管理。这带来了很强的安全边界，但每个 Task 消耗子网一个私有 IP。大规模部署（例如 ECS Service 扩到数百个 Task）需提前规划 /23 以上子网或启用 ENI trunking（ECS 特性，单 ENI 承载多 Task 以减少 IP 消耗），并监控子网可用 IP 数量。

## 简短回答

公网 IP 动态分配随实例 stop 释放；EIP 是账号级静态预留资源可跨实例迁移；ENI 是虚拟网卡抽象承载 IP/EIP/安全组并可独立于实例生命周期——三者组合决定一个实例的网络可达性和高可用能力。

## 实战场景

- 场景一：自建 NAT/代理实例 HA——主实例故障时 Lambda 调用 `ec2:DetachNetworkInterface` 后 `ec2:AttachNetworkInterface` 将 ENI+EIP 漂移到 standby，整个切换 5-10 秒完成，DNS 完全无需改动
- 场景二：Fargate 大规模任务因子网 IP 耗尽导致 Service 扩容卡住——提前用 CloudWatch 监控 `SubnetAvailableIpAddressCount`，告警阈值设为 `< 子网总 IP 的 20%`，必要时拆分 Service 到多个子网或切换 ENI trunking
- 场景三：老实例 stop/start 后 DNS 解析失败——因为公网 IP 变了但 Route 53 A 记录还是老地址，解决方案是给该实例绑定 EIP 并更新 Route 53 指向 EIP（或用 ALB CNAME 避免直接暴露 IP）

## 常见追问

### 追问 1：EIP 的计费陷阱有哪些？如何自动化治理？

EIP 关联到 stopped 实例或完全不关联任何资源时都会按小时收取闲置费，这点常被忽略——有人以为实例停了就不花钱了。另外每账号每区域默认 5 个 EIP 限额，团队之间容易争抢。治理方案：用 AWS Config 托管规则 `eip-attached` 检测未关联的 EIP；用 Lambda + EventBridge 定时扫描并自动 release 超过 24 小时未关联的 EIP（带 Slack 通知）；IaC 中 EIP 必须声明 `depends_on` 实例，销毁栈时一并 release。

### 追问 2：ENI 的源/目标检查在生产中什么场景必须关闭？

所有需要转发不属于自身流量的场景——典型的自建 NAT 实例、透明代理、VPN 软件终止点（如 StrongSwan/Pritunl 跑在 EC2 上）、自建 WAF/IDS 做 inline 检测——都必须关闭源/目标检查。关闭后实例网卡接收目标地址不是自身 IP 的数据包并交给上层转发逻辑。排查网络不通时常被忽略：路由表指向了该实例但流量就是不通，往往是源/目标检查在默默丢包。

### 追问 3：Fargate 任务如何用安全组做细粒度控制而不需要为每类任务各建一个安全组？

结合安全组引用机制——在规则中填入另一个安全组 ID 而非 CIDR。例如 `sg-api` 的入站规则 `TCP:8080 source: sg-frontend`，`sg-db` 的入站规则 `TCP:5432 source: sg-api`。这种模式里安全组引用自动包含所有关联了来源安全组的 Task/实例，Task 增减不需要更新任何 IP 规则。再加上 ECS Service Connect（服务网格层 mTLS）做应用层补充，可以大幅减少安全组数量和复杂度。

## 易错点

- 混淆 reboot 与 stop/start：reboot 保留公网 IP 和实例商店数据，stop/start 会释放公有 IP（且数据在实例商店盘上的数据丢失）
- 以为 EIP 绑定到 stopped 实例不计费——实际上 AWS 从 2024 年起对未运行实例上的 EIP 和未关联 EIP 均收取闲置费
- 以为 ENI 可以在不同 VPC 之间迁移——ENI 只能在同 VPC、同 AZ 内的实例间迁移
- Fargate 任务数增加前不做子网 IP 容量规划，导致 ENI 分配失败后任务 forever PENDING

## 相关命令 / 配置 / 示例

```bash
# 查看实例公网 IP 和关联 ENI
aws ec2 describe-instances --instance-ids i-xxx \
  --query 'Reservations[].Instances[].{InstanceId:InstanceId,PublicIp:PublicIpAddress,Enis:NetworkInterfaces[].NetworkInterfaceId}'

# 分配 EIP 并关联到实例
eip_allocation=$(aws ec2 allocate-address --domain vpc --query 'AllocationId' --output text)
aws ec2 associate-address --allocation-id "$eip_allocation" --instance-id i-xxx

# 查看子网可用 IP 数量（Fargate 容量规划）
aws ec2 describe-subnets --subnet-ids subnet-xxx \
  --query 'Subnets[].{SubnetId:SubnetId,AvailableIps:AvailableIpAddressCount,Cidr:CidrBlock}'

# ENI 漂移——detach 辅助 ENI 后 attach 到新实例
aws ec2 detach-network-interface --attachment-id eni-attach-xxx
aws ec2 attach-network-interface --network-interface-id eni-xxx \
  --instance-id i-standby --device-index 1

# 关闭源/目标检查
aws ec2 modify-network-interface-attribute --network-interface-id eni-xxx \
  --no-source-dest-check
```
