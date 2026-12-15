# 声明式和过程式自动化有什么区别，CI/CD 中如何选用？

# 题目：声明式和过程式自动化有什么区别，CI/CD 中如何选用？

## 面试官考察点

- 能否从四个维度对比：幂等性（声明式天然幂等，过程式需要自己处理）、可读性（声明式描述 what 易读，过程式描述 how 灵活但难审计）、错误处理（声明式由引擎收敛，过程式需人工写回滚逻辑）、适用场景（稳态 vs 过渡态）。
- 能否举例说明 Kubernetes YAML/ArgoCD Application/Terraform 是声明式的典型代表，而 Ansible Playbook/Jenkinsfile/shell 脚本是过程式的典型代表，并说明各自适合的工作负载。
- 能否给出混合策略：稳态用声明式管理、过渡态用过程式编排但保证幂等可重放、复杂状态机（如数据库 migration 顺序）用过程式但必须配 pre-check 和回滚方案。

## 回答思路

1. 先用一个具体例子对比：部署一个 Nginx 服务，声明式写法是写 Deployment YAML 提交给 Kubernetes 控制器，过程式写法是 shell 脚本先 kubectl create 再 kubectl expose 再 wait，说明同一件事两种思维模式的差异。
2. 再分析声明式工具的收敛机制：声明式不保证"一次执行成功"，但保证"最终状态收敛到期望"，这意味着声明式天然适合长期运行的稳态配置管理；过程式保证"按顺序执行每一步"但不保证"执行完后状态不变"，适合一次性编排任务。
3. 最后给出 CI/CD 中的分工建议：CI 流水线本身是过程式（按步骤构建、测试、扫描），CD 的部署部分尽量声明式（ArgoCD Application、Kubernetes YAML），数据库 migration 和跨系统协调用过程式但要保证幂等、可观测、可回滚。

## 标准答案

声明式描述期望状态，例如 Kubernetes YAML、Terraform、ArgoCD Application；系统负责把实际状态收敛到期望。过程式描述执行步骤，例如 shell 脚本先做 A 再做 B。声明式更适合长期配置、漂移检测和重复应用，过程式适合一次性编排和复杂迁移。

CI/CD 中部署和基础设施推荐尽量声明式，数据库迁移等有顺序副作用的场景则需要过程式脚本，但必须幂等、可观测、可回滚。

## 简短回答

声明式描述"世界应该长什么样"，系统负责把现实收敛到期望（Kubernetes YAML、Terraform、ArgoCD）；过程式描述"先做 A 再做 B 然后做 C"，执行引擎按步骤跑（shell 脚本、Ansible Playbook、Jenkinsfile）。声明式的优势在于幂等性和漂移检测——重复 apply 不会出错反而能修复漂移，适合部署和基础设施管理；过程式的优势在于灵活和顺序控制——适合 CI 构建、数据库迁移、跨系统编排。生产最佳实践是声明式管稳态（K8s 资源、基础设施）、过程式管过渡态（CI 步骤、migration），两者混合不是对立。

## 实战场景

某团队需要把数据库 migration 从手工 SQL 脚本迁移到自动化 CI。直接改成声明式不可行——migration 有严格顺序（先加列、再迁移数据、再删旧列），且每一步不能重复跑。方案是用过程式 Flyway 脚本管理 migration，CI 流水线中按顺序执行，但加了幂等守卫（每个 migration 文件有 version checksum，Flyway 自动跳过已跑过的版本）。部署部分仍用声明式 ArgoCD：CI 跑完 migration 后把新版本 image tag 写入环境仓，ArgoCD 负责同步 Deployment 到新版本。

## 常见追问

### 追问 1：一段过程式脚本改写成声明式后，发现部分逻辑无法声明式表达怎么办？

可以混用但不破坏整体声明模型。例如 ArgoCD 的 sync-wave + Job/PreSync hook 结合一次性脚本处理需要顺序的事务，或 Terraform 的 provisioner + null_resource 处理 API 调用。原则是稳态用声明式（期望状态描述），过渡态允许过程式（一次性迁移、初始化），但不能把过程式逻辑作为长期运行的日常操作。

### 追问 2：声明式收敛时如果实际状态无法直接变成期望状态（如中间需要扩容），工具会怎么处理，会不会误操作？

Terraform 会算出依赖图并按顺序操作（先创建新再删除旧），Kubernetes 控制器会逐步调谐。但如果期望状态和中间能力冲突（如直接声明从 1 副本变为 10 但集群资源不足），声明式工具的行为取决于实现：可能部分成功、超时或回滚。生产上要设置 resource quota、HPA 限制和 apply 超时，不要在资源临近上限时做大变更。

### 追问 3：选了声明式工具后，还有哪些场景可能需要写过程式逻辑？

数据库 schema 迁移（需要顺序和事务）、审批流程编排（人机交互）、多系统协调的复杂发布（先停 A 再改 B 再启 A 再启 C）、问题排查（诊断脚本是过程式的）。这些可以用声明式触发过程式任务，例如 Argo Workflows 或 Tekton Pipeline 编排步骤序列。

## 易错点

- 认为声明式工具一定比过程式好——声明式不适合所有场景：有顺序依赖的操作（数据库 migration）、需要人机交互的审批流程、一次性排查诊断脚本，这些用过程式更合适。
- 声明式的 YAML/配置写得太"过程式"——比如在 Terraform 里用 count 循环创建资源并通过 depends_on 严格控制顺序，不如利用 Terraform 的隐式依赖图让工具自己决定最优执行顺序。
- 过程式脚本不做幂等——跑两次效果不一样（第一次 create 成功第二次报已存在），这是运维脚本常见问题。任何过程式脚本都应加"检查当前状态再决定操作"的幂等守卫。

## 相关命令 / 配置 / 示例

```hcl
# Terraform（声明式）：只描述期望，不写怎么创建
resource "kubernetes_deployment" "api" {
  metadata {
    name      = "api-server"
    namespace = "prod"
  }
  spec {
    replicas = 3
    template {
      spec {
        container {
          image = "registry.example.com/api:v1.5.2"
          name  = "api"
        }
      }
    }
  }
}
```
```bash
# Ansible（过程式）：明确写步骤和执行顺序
# ansible-playbook deploy.yml
# 步骤: 1. 停旧服务 → 2. 部署新二进制 → 3. 更新配置 → 4. 启动服务
ansible-playbook -i inventory/prod deploy.yml --check --diff  # dry-run 检查
ansible-playbook -i inventory/prod deploy.yml --start-at-task="start service"
```
