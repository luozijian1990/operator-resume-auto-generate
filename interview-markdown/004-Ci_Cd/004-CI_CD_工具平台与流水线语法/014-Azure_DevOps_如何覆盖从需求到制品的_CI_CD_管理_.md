# Azure DevOps 如何覆盖从需求到制品的 CI/CD 管理？

# 题目：Azure DevOps 如何覆盖从需求到制品的 CI/CD 管理？

## 面试官考察点

- 围绕“Azure DevOps 的 CI/CD 管理能力”，是否知道 Azure DevOps 的 Boards、Repos、Pipelines、Artifacts、Environments 之间如何串联。
- 能否说明 Service Connection、审批、制品 feed 和企业身份权限治理。
- 能否用 YAML stage/job/deployment 描述交付链路。

## 回答思路

1. 先讲 Azure DevOps 如何用一个平台串起交付全链路：Boards 记录需求→ Repos 管理代码→ Pipelines 执行 CI/CD→ Artifacts 存储制品→ Environments 记录部署历史和审批。这五环的关联就是”一个需求 → 一个 commit → 一次构建 → 一个制品 → 一次部署”的端到端追踪。
2. 再讲 YAML pipeline 的编排模型：`stages → jobs → steps` 三层嵌套，`deployment job`（区别于普通 job）可以绑定 `environment` 并指定部署策略（runOnce/rolling/canary）。Service Connection 是连通 Azure/外部的凭证通道，其权限应严格控制——最小化所需订阅和集群权限。
3. 最后讲端到端追溯的落地难点：断链常发生在人工步骤——有人跳过 Pipeline 直接手动打包上线、审批通过但未记录理由、部署后运行版本和制品不一致。可以用策略强制制品必须通过 Pipeline 产生、环境只接受 Pipeline 推送，人工操作必须有审计日志。

## 标准答案

Azure DevOps 覆盖 Boards、Repos、Pipelines、Artifacts 和 Environments，适合企业把需求、代码、构建、制品、审批和部署审计串在一起。YAML pipeline 用 stages/jobs/steps 描述流程，deployment job 绑定 environment，Service Connection 连接 Azure、Kubernetes 或外部资源。

价值在于端到端追踪：工作项关联 commit，commit 触发 build，build 产出 artifact，release 部署到 environment 并保留审批记录。权限要控制 Service Connection 和生产 environment。

## 简短回答

围绕“Azure DevOps 的 CI/CD 管理能力”，重点说明它在交付链路中的位置、生产落地方式、风险控制和可验证结果。回答要落到具体工具、命令、配置或指标。

## 实战场景

团队把“Azure DevOps 的 CI/CD 管理能力”纳入标准流水线，明确触发条件、质量门禁、制品版本、审批和回滚路径，避免靠个人经验临场操作。

## 常见追问

### 追问 1：Azure DevOps 端到端可追溯听起来理想，实际断链常发生在哪？

常发生在手动步骤。比如工作项关联了 commit，但有人手工打包跳过 Pipeline 上传；或审批人通过了但未记录审批理由；跨系统集成时（如 Service Connection 连接外部 K8s），制品部署到集群后的运行版本和 Azure DevOps 记录可能不一致。

### 追问 2：Service Connection 要注意什么？

权限最小化、审批和审计，避免一个连接拥有过大的订阅或集群权限。

### 追问 3：environment 的价值是什么？

把审批、检查和部署历史绑定到具体环境。

## 易错点

- 回答“Azure DevOps 的 CI/CD 管理能力”时只背定义，没有落到生产约束。
- 只当脚本执行器，不关联工作项和制品。
- Service Connection 权限过大。

## 相关命令 / 配置 / 示例

```yaml
trigger: [main]
stages:
- stage: Build
  jobs:
  - job: test
    steps:
    - script: npm ci && npm test
- stage: DeployProd
  dependsOn: Build
  jobs:
  - deployment: prod
    environment: production
    strategy:
      runOnce:
        deploy:
          steps:
          - script: ./deploy.sh
```
