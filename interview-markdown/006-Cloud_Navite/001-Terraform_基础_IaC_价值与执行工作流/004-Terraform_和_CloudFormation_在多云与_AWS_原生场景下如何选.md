# Terraform 和 CloudFormation 在多云与 AWS 原生场景下如何选型？

# 题目：Terraform 和 CloudFormation 在多云与 AWS 原生场景下如何选型？

## 面试官考察点

- 是否理解 Terraform 多云能力和 CloudFormation AWS 原生集成的差异。
- 是否能比较状态管理、审计、变更计划、模板语言和生态复用。
- 是否能根据团队云平台范围、合规要求和运维能力做选型。

## 回答思路

1. 先说明两者都是声明式 IaC，但控制面和生态不同。
2. 再比较多云支持、AWS 集成、状态治理、变更体验和模块复用。
3. 最后给出不同组织场景下的取舍和风险控制。

## 标准答案

Terraform 和 CloudFormation 都能用声明式模板管理基础设施，但适用重心不同。Terraform 使用 HCL 和 Provider 生态，能统一管理 AWS、Azure、GCP、Kubernetes、Helm、DNS、监控和 SaaS 等多类资源，适合混合云、多云或平台工程团队沉淀通用模块。CloudFormation 是 AWS 原生服务，模板用 YAML/JSON，状态由 AWS 托管，和 IAM、CloudTrail、Config、Stack、Change Set、控制台审计集成更深。

从运维角度看，Terraform 的优势是跨平台表达一致、模块化能力强、plan 体验清晰、生态覆盖广；代价是 state、远程后端、锁、Provider 版本和权限边界需要团队自己设计。CloudFormation 的优势是 AWS 控制面原生托管、审计链路清晰、对 AWS 新特性的原生支持通常更直接；代价是只服务 AWS，模板表达较重，跨云和第三方系统治理能力有限。

选型要看组织约束。如果公司只用 AWS，合规审计依赖 CloudTrail/Config，并希望减少自管 state，CloudFormation 或 CDK 可能更稳。如果团队有多云、Kubernetes、DNS、监控、SaaS 统一编排需求，或者要沉淀跨云模块，Terraform 更合适。现实中也可以混用：AWS 核心账号基线用 CloudFormation StackSets，业务跨云资源用 Terraform，但要清晰划分资源所有权，避免同一个资源被两套 IaC 同时管理。

## 简短回答

纯 AWS 且重视原生审计和托管状态，可以优先 CloudFormation；多云、跨系统编排和模块复用更频繁，Terraform 更合适。混用时必须划清资源归属。

## 实战场景

一家企业 AWS 账号基线由安全团队用 CloudFormation StackSets 下发 CloudTrail、Config 和 IAM guardrail；业务平台团队用 Terraform 管 AWS、GCP、Kubernetes、Cloudflare DNS 和监控告警，避免重复建设多套模块。

## 常见追问

### 追问 1：Terraform state 自管是不是一定比 CloudFormation 差？

不是。远程后端、加密、锁、版本控制和严格权限做好后，Terraform state 可以支撑团队协作；只是治理责任在团队自己。

### 追问 2：CloudFormation 有变更预览吗？

有 Change Set，可以预览栈变更。Terraform plan 的跨 Provider 一致体验更突出，但不代表 CloudFormation 没有变更计划能力。

### 追问 3：混用两套工具最怕什么？

最怕同一资源被两套工具同时创建或修改。必须用目录、账号、标签、命名和所有权文档划边界，并用漂移检测确认归属。

## 易错点

- 简单说 Terraform 一定优于 CloudFormation，忽略 AWS 原生审计和托管状态优势。
- 只看模板语法，不比较 state、权限、审计、变更集和团队能力。
- 混用时不划资源边界，导致 Terraform plan 和 CloudFormation drift 同时争抢资源。

## 相关命令 / 配置 / 示例

```bash
terraform plan -out=tfplan
terraform show tfplan
aws cloudformation create-change-set \
  --stack-name network-baseline \
  --change-set-name review-001 \
  --template-body file://template.yaml
```
