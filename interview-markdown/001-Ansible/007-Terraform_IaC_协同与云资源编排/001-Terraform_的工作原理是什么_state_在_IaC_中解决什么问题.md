# Terraform 的工作原理是什么，state 在 IaC 中解决什么问题？

# 题目：Terraform 的工作原理是什么，state 在 IaC 中解决什么问题？

## 面试官考察点

- 是否理解 provider、resource、state、plan、apply 的基本链路。
- 是否能说明 Terraform 和 Ansible 在资源状态管理上的差异。
- 是否知道 state 后端、锁、漂移和敏感数据风险。

## 回答思路

1. 先说明 Terraform 读取配置，通过 provider 调云 API 管理资源。
2. 再讲 state 记录资源映射，plan 对比期望和实际，apply 执行变更。
3. 最后补充远端后端、锁、漂移检测和与 Ansible 的分工。

## 标准答案

Terraform 是声明式 IaC 工具。用户用 HCL 描述 provider、resource、data source、variable、output 等，Terraform 通过 provider 调用云厂商或平台 API，管理资源生命周期。执行时先 `init` 安装 provider，再 `plan` 计算配置、state 和远端资源之间的差异，最后 `apply` 创建、修改或销毁资源。

state 是 Terraform 的核心。它记录配置中的资源地址和云上真实资源 ID 的映射、属性和依赖关系。没有 state，Terraform 很难知道一个 `alicloud_instance.web[0]` 对应云上的哪台 ECS，也难以计算变更和销毁顺序。团队协作时 state 应放远端后端并开启锁，避免多人同时 apply。

state 也带来风险。它可能包含敏感属性，必须限制访问和加密；云上手工改资源会造成 drift，需要通过 plan 发现并决定回写配置还是恢复资源。Ansible 不维护这类基础设施生命周期 state，所以更适合资源创建后的主机配置和批量执行。

## 简短回答

Terraform 通过 provider 按配置管理云资源，`plan` 计算差异，`apply` 执行变更。state 记录配置资源和真实资源的映射及属性，是生命周期管理、依赖计算和漂移检测的基础。

## 实战场景

团队用 Terraform 管 ECS、安全组和 SLB，state 放在远端对象存储并启用锁。每次 MR 先跑 plan 审查变更，apply 后输出 ECS IP 给 Ansible 做初始化。

## 常见追问

### 追问 1：state 能不能提交到 Git？

不建议。state 可能包含敏感信息且需要锁和并发控制，应使用远端后端并限制访问。

### 追问 2：手工改了云资源怎么办？

下一次 plan 会显示漂移。应决定把手工变更写回 Terraform 配置，或让 Terraform 恢复到配置期望状态。

### 追问 3：Terraform 和 Ansible 最大区别是什么？

Terraform 管资源生命周期并维护 state，Ansible 连接目标执行配置收敛和任务编排，通常不负责长期云资源 state。

## 易错点

- 把 Terraform 当成执行脚本工具，不理解 state。
- 多人本地维护 state，导致资源覆盖和漂移。
- state 权限过宽，泄露敏感属性。

## 相关命令 / 配置 / 示例

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
terraform state list
```
