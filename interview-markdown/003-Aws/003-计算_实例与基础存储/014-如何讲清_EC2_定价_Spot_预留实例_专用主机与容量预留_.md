# 如何讲清 EC2 定价、Spot、预留实例、专用主机与容量预留 的定位、适用场景和边界？

# 题目：如何讲清 EC2 定价、Spot、预留实例、专用主机与容量预留 的定位、适用场景和边界？

## 面试官考察点

- 能否完整列出 EC2 的几种定价模型并说清各自定位。
- 是否知道预留实例的最短期限（1 年）这一硬性条件。
- 预留实例的 Standard 与 Convertible 两类的区别。

## 回答思路

1. 列出按需、预留、Savings Plans、Spot、专用主机/实例等定价模型。
2. 讲预留实例的承诺期（1 年或 3 年）。
3. 辨析 Standard RI 与 Convertible RI 的灵活性差异，及短期不可中断负载选按需。

## 标准答案

EC2 主要定价模型有：按需（On-Demand，按用量付、最灵活、单价最高，适合不可预测或短期负载）；预留实例（Reserved Instance，承诺 1 年或 3 年用量换大幅折扣，适合稳定长期负载）；Savings Plans（按承诺的每小时消费金额换折扣，比 RI 更灵活，可跨实例族/区域）；Spot（用 AWS 闲置容量、折扣最大但可能被回收，适合可中断的容错负载）；专用主机/专用实例（物理隔离，满足合规和 BYOL 许可需求）。

预留实例的承诺期至少 1 年，可选 1 年或 3 年，期限越长、预付越多，折扣越大。它不是一种特殊的实例，而是一种计费承诺，绑定到匹配条件的运行实例上自动抵扣。

预留实例分两类。Standard RI 折扣最高，但只能在同一实例族内调整规格（normalization），不能换实例族，灵活性低，适合非常确定的长期负载。Convertible RI 折扣略低，但允许在期限内更换实例族、操作系统、租约类型等，适合长期但可能演进的负载。如果是短期、且工作负载不能被中断的需求，正确选择是按需——它不像 Spot 会被回收，也不需要像 RI 那样长期承诺。

## 简短回答

EC2 定价有按需（灵活贵）、预留实例（承诺 1 或 3 年换折扣）、Savings Plans（承诺消费额、更灵活）、Spot（用闲置容量最便宜但会被回收）、专用主机/实例（物理隔离合规）。RI 最短 1 年，分 Standard（折扣高不可换族）和 Convertible（折扣略低可换族）。短期且不可中断的负载选按需。

## 实战场景

一个促销活动需要额外算力跑两周，且任务一旦失败会影响交易，不能被打断。Spot 会被回收不合适，RI 又要承诺一年太长，最终选按需实例：即开即用、不会被回收、活动结束即停，单价高但总成本可控。

## 常见追问

### 追问 1：EC2 有哪些主要定价模型？

按需、预留实例、Savings Plans、Spot、专用主机/专用实例，分别对应灵活短期、稳定长期、承诺消费、可中断容错和合规隔离等场景。

### 追问 2：预留实例最短要承诺多久？

至少 1 年，可选 1 年或 3 年，期限和预付越高折扣越大。

### 追问 3：Standard RI 和 Convertible RI 有什么区别？

Standard RI 折扣最高但只能在同族内调规格、不可换实例族；Convertible RI 折扣略低但可在期限内更换实例族、OS 等属性。

## 易错点

- 把短期不可中断负载放 Spot，被回收导致任务失败。
- 给可能换实例族的长期负载买了 Standard RI，后续想换才发现不能跨族。
- 混淆 RI 和 Savings Plans，前者绑实例属性、后者绑每小时消费额。

## 相关命令 / 配置 / 示例

```bash
aws ec2 describe-reserved-instances-offerings --instance-type m5.large \
  --offering-class convertible --product-description "Linux/UNIX" --max-results 5
aws ec2 purchase-reserved-instances-offering --reserved-instances-offering-id offer-0abc --instance-count 2
aws savingsplans describe-savings-plans-offerings --product-types EC2 --max-results 5
```
