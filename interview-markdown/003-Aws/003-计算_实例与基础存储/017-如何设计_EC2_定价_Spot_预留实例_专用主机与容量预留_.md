# 如何设计 EC2 定价、Spot、预留实例、专用主机与容量预留 的权限、安全和访问边界？

# 题目：如何设计 EC2 定价、Spot、预留实例、专用主机与容量预留 的权限、安全和访问边界？

## 面试官考察点

- 能否解释 Spot Fleet（竞价队列）的作用和分配策略。
- 是否理解容量预留（On-Demand Capacity Reservation）与 RI 的区别。
- 能否说清挑 RI vs 按需的决策工具，以及 EC2 的计费维度。

## 回答思路

1. 讲 Spot Fleet 如何用多实例池维持目标容量。
2. 讲容量预留只保容量不一定有折扣，与 RI 解耦。
3. 给出用 Cost Explorer 等做 RI 决策，并梳理 EC2 计费维度。

## 标准答案

Spot Fleet（竞价队列）是按目标容量自动从多个 Spot 容量池拉起并维持一组实例的机制。你声明想要的总容量（按实例数或 vCPU）和一组可用的实例类型/AZ（启动规格），Fleet 按分配策略选池子：lowestPrice 选最便宜、capacityOptimized 选最不易被回收的池（生产更推荐，降低中断率）、diversified 分散到多池抗回收。被回收时它自动从其他池补容量，把「单一 Spot 池易断」的风险摊薄。

按需容量预留（On-Demand Capacity Reservation）解决的是「确保某 AZ 一定有容量可用」的问题。它在指定 AZ 为特定实例类型预留容量，无论你当下是否在跑实例都按该容量计费（按按需价）。它和 RI 是正交的：RI 是计费折扣承诺，容量预留是容量保证；二者可叠加——把 RI/Savings Plans 折扣应用到容量预留上，既保容量又拿折扣。容量预留不像 RI 有长期承诺，可随时创建/取消。

挑 RI 还是按需，用 AWS Cost Explorer 的预留实例推荐（以及 Savings Plans 推荐）来分析历史用量、给出覆盖率和节省建议，避免拍脑袋。EC2 的计费维度主要是：实例运行时长（Linux/部分系统按秒、最少 60 秒，Windows 等按小时）、实例类型/规格、区域、附加的 EBS、数据传出流量、弹性 IP 闲置等附加项；定价模型（按需/RI/Spot/SP）决定单价。

## 简短回答

Spot Fleet 按目标容量从多个 Spot 池自动拉起并维持实例，capacityOptimized 策略最抗回收。按需容量预留是保某 AZ 有容量、按容量计费，和 RI 的折扣承诺正交、可叠加。选 RI 还是按需用 Cost Explorer 的推荐分析历史用量。EC2 计费看运行时长、规格、区域、EBS、流量等。

## 实战场景

一个大规模渲染农场要省钱又怕 Spot 集中回收导致进度大跌。用 Spot Fleet 声明目标 vCPU、列十几种实例类型跨多 AZ，分配策略选 capacityOptimized，某个池被回收时 Fleet 自动从其他池补齐，整体中断率和成本都显著优于单一类型 Spot。

## 常见追问

### 追问 1：Spot Fleet 怎么降低被回收的影响？

它从多个实例类型/AZ 的容量池按分配策略（如 capacityOptimized）维持目标容量，某池被回收时自动从其他池补足，摊薄单池中断风险。

### 追问 2：按需容量预留和预留实例有什么区别？

容量预留只保证指定 AZ 有容量可用、按容量计费、无长期承诺；RI 是计费折扣承诺、不一定保容量；二者正交可叠加。

### 追问 3：用什么工具决定买 RI 还是用按需？

用 AWS Cost Explorer 的预留实例/Savings Plans 推荐，基于历史用量分析覆盖率与节省额给出建议。

## 易错点

- 把按需容量预留当成省钱手段，它不打折，只保容量，要省钱得叠加 RI/SP。
- Spot Fleet 用 lowestPrice 策略导致都挤在易回收的便宜池，中断率高。
- 估算 EC2 成本只算实例本身，漏掉 EBS、数据传出、闲置弹性 IP 等附加费用。

## 相关命令 / 配置 / 示例

```bash
aws ec2 request-spot-fleet --spot-fleet-request-config file://fleet-config.json
aws ec2 create-capacity-reservation --instance-type m5.large --instance-platform Linux/UNIX \
  --availability-zone us-east-1a --instance-count 10
aws ce get-reservation-purchase-recommendation --service "Amazon Elastic Compute Cloud - Compute"
```
