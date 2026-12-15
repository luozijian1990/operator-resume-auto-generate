# 如何在生产环境落地 EC2 定价、Spot、预留实例、专用主机与容量预留 的配置和变更？

# 题目：如何在生产环境落地 EC2 定价、Spot、预留实例、专用主机与容量预留 的配置和变更？

## 面试官考察点

- 专用主机的典型用例（BYOL、合规、按物理核授权）能否说清。
- 是否清楚预留实例的类型维度（Standard/Convertible、Zonal/Regional）和承诺期长度。
- 是否知道取消 Spot 请求不等于终止已运行的 Spot 实例。

## 回答思路

1. 给专用主机的实际落地用例。
2. 梳理 RI 的分类维度与期限选项。
3. 澄清取消 Spot 请求与终止实例的关系。

## 标准答案

专用主机最典型的用例是软件许可绑定：很多商业软件（Windows Server、SQL Server、Oracle）按物理插槽/核心授权，或要求 BYOL（自带许可）到固定物理机。专用主机给你整台物理服务器并暴露物理核信息，能把许可固定到主机、控制实例放置，从而满足这类授权与合规审计需求；此外强隔离、监管要求物理独占的场景也用它。

预留实例有几个维度。类型上分 Standard（折扣高、不可换族）和 Convertible（折扣略低、可换族）。作用域上分 Regional RI（应用到整个区域、可自动跨 AZ 抵扣、提供计费灵活性但不预留容量）和 Zonal RI（绑定具体 AZ、既给折扣又预留该 AZ 容量）。期限是 1 年或 3 年，支付方式有全预付、部分预付、无预付，预付越多折扣越大。

取消 Spot 实例请求并不会自动终止已经在运行的 Spot 实例。请求（spot request）和实例是两回事：取消请求只是停止它再去申请新实例，已起来的实例继续运行，要停得另行 terminate。反过来，实例被 AWS 因容量回收而终止时，one-time 请求随之结束，persistent 请求则会再次尝试拉起。理解这层关系能避免「以为取消请求就关了机」的误操作和账单意外。

## 简短回答

专用主机主要用于 BYOL 和按物理核授权的商业软件（Windows/SQL Server/Oracle）及合规隔离。RI 分 Standard/Convertible 两类、Regional/Zonal 两种作用域（Zonal 才预留容量），期限 1 或 3 年、可全/部分/无预付。取消 Spot 请求不会终止已运行的 Spot 实例，二者要分别操作。

## 实战场景

公司有一批按物理核授权的 Oracle 许可要上云。普通按需实例无法满足 BYOL 落机要求，改用专用主机：把许可绑定到主机的物理核、控制 Oracle 实例只落在这些主机上，通过合规审计；同时用主机资源利用率指标避免买多。

## 常见追问

### 追问 1：专用主机适合哪些用例？

按物理插槽/核心授权或要求 BYOL 的商业软件（Windows Server、SQL Server、Oracle）以及监管要求物理独占的合规场景。

### 追问 2：预留实例有哪些类型和作用域？

类型分 Standard 和 Convertible，作用域分 Regional（跨 AZ 抵扣、不预留容量）和 Zonal（绑 AZ 且预留容量），期限 1 或 3 年。

### 追问 3：取消一个 Spot 请求会终止已经在运行的 Spot 实例吗？

不会，取消请求只阻止继续申请新实例，已运行的实例需另行手动终止。

## 易错点

- 以为买了 Regional RI 就预留了容量，实际只有 Zonal RI 才预留 AZ 容量。
- 取消 Spot 请求后以为机器停了，账单照走才发现实例还在运行。
- 给只需逻辑隔离的负载上专用主机，成本过高，专用实例或普通实例就够。

## 相关命令 / 配置 / 示例

```bash
aws ec2 describe-reserved-instances --query 'ReservedInstances[].{Scope:Scope,Class:OfferingClass,Term:Duration}'
aws ec2 cancel-spot-instance-requests --spot-instance-request-ids sir-0abc
aws ec2 describe-hosts --query 'Hosts[].{Id:HostId,Cores:HostProperties.Cores,Avail:AvailableCapacity}'
```
