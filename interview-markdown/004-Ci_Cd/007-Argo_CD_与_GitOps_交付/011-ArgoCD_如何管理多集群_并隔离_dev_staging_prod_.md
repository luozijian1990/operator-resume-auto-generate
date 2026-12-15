# ArgoCD 如何管理多集群，并隔离 dev、staging、prod？

# 题目：ArgoCD 如何管理多集群，并隔离 dev、staging、prod？

## 面试官考察点

- 能否说明 ArgoCD 多集群管理的架构选择：集中式（一套 ArgoCD 管所有集群，hub-spoke）vs 分布式（每集群独立部署 ArgoCD），以及各自的优缺点——集中式管理统一但 ArgoCD 自身成为单点和高价值攻击目标，分布式隔离性好但运维成本 N 倍。
- 能否设计环境隔离的完整方案：仓库目录按环境拆分 + Application 分别指向不同环境目录 + AppProject 约束 prod Application 只能引用 prod 目录 + 环境独立的目标集群/namespace + promotion PR 晋级变更，不是简单地说"分开就行"。
- 能否说明 argocd cluster add 的原理和凭据安全：在目标集群创建 ServiceAccount+ClusterRole+ClusterRoleBinding 并获取 bearer token 存到管理集群的 Secret 中，以及如何保护这些集群凭据不被泄露。

## 回答思路

1. 先讲集群注册机制：argocd cluster add 在目标集群创建 argocd-manager ServiceAccount 并授予 cluster-admin 或自定义 Role，把 SA token 存为管理集群中的 Secret，ArgoCD 通过这个 token 操作目标集群。
2. 再说环境隔离的三层方案：仓库层（按环境拆分目录或分支）、ArgoCD 层（不同 Application+Project）、集群层（dev/staging 可共用集群但 namespace 隔离，prod 独立集群），每层各司其职。
3. 最后讲变更晋级的安全路径：dev 验证 → staging 完整验证 → promotion PR 写入 prod 目录 → SRE 审批合并 → ArgoCD 同步到 prod 集群，晋级的只是 image digest 这一个变量，环境差异通过 Kustomize overlay/Helm values 管理。

## 标准答案

ArgoCD 可以集中管理多个集群，通过 argocd cluster add 注册外部集群凭据，再由 Application destination 选择目标 server。并不要求每个集群都安装一套 ArgoCD。

dev、staging、prod 应拆分 Application、目录、Project 和权限。更新 GitOps 仓库时三个集群同时变化是危险信号，应该用环境目录、分支、promotion PR 或 ApplicationSet 参数控制晋级顺序。

## 简短回答

多集群管理分架构和隔离两层。架构：集中式（一套 ArgoCD hub 管所有集群）vs 分布式（每集群独立 ArgoCD），集中式运维成本低但 ArgoCD 自身单点风险高，分布式隔离好但 N 倍运维，折中是按可靠性域分组（生产独立 ArgoCD，非生产共用）。环境隔离三层：仓库层目录按 env 拆分、ArgoCD 层不同 Application 指向不同目录+不同 AppProject 约束、集群层 dev/staging 同集群不同 ns 但 prod 独立集群。变更晋级走 promotion PR——dev 验证通过后生成 MR 把 same image digest 写入 prod 目录，审批后 ArgoCD 同步，晋级的只是镜像版本这单一变量。

## 实战场景

某团队集中式 ArgoCD 在生产集群故障时面临尴尬：ArgoCD 本身部署在 staging 集群中，而 staging 集群恰好在同一轮 AWS 区域故障中网络中断。ArgoCD 不可用意味着生产集群即使正常也无法通过 GitOps 同步新变更——虽然已运行服务不受影响，但无法发布热修复。事后改造为"按可靠性域分组"架构：生产集群独立部署一套 ArgoCD，管理集群内部的 Application；staging/dev 共用另一套。生产 ArgoCD 的 Git 仓库指向同一环境仓，但只 watch prod 目录。这样即使非生产 ArgoCD 所在集群故障，生产 GitOps 链路依然独立运行。

## 常见追问

### 追问 1：如何在 Git 仓库目录结构上做环境隔离，避免 staging 变更意外影响 prod？

按环境拆分目录（如 apps/web/staging 和 apps/web/prod），每个环境有独立的 Application，destination 指向不同集群或不同 namespace。通过 AppProject 限制 prod Application 只能引用 prod 目录下的清单。更严格的方案是用不同分支或独立仓库，通过 promotion PR 晋级变更。

### 追问 2：一套 ArgoCD 集中管理所有集群，和每个集群各装一套 ArgoCD，怎么取舍？

集中式（hub-spoke）管理统一、视图全、运维成本低，但管理集群是单点和高价值攻击目标，一旦它挂了或被攻破影响所有集群，且对外网集群有网络连通性要求。每集群独立部署隔离性最好、爆炸半径小，但 N 套 ArgoCD 升级、配置、监控都要重复维护。常见折中是按可靠性域分组：生产用独立或少数几套 ArgoCD，非生产共用一套。

### 追问 3：dev 验证通过的变更如何安全晋级到 prod，避免人工复制粘贴出错？

不要手工把 dev 的 YAML 拷到 prod 目录。推荐用 promotion PR：dev 验证通过后，由流水线或工具生成一个把同一 image digest 写入 prod 目录的 MR，经审批合并后由 ArgoCD 同步。环境差异（副本数、域名、资源）用 Kustomize overlay 或 Helm values 分层管理，晋级的只是镜像版本这一个变量，复制粘贴错误和环境串配的风险都降到最低。

## 易错点

- 回答"ArgoCD 多集群管理与环境隔离"时只背定义，没有落到生产约束。
- 把 ArgoCD 当构建工具。
- 手工改集群后不回写 Git。

## 相关命令 / 配置 / 示例

```bash
# 注册外部集群到 ArgoCD 管理
argocd cluster add prod-us-east --name prod-us-east
argocd cluster add prod-eu-west --name prod-eu-west

# 查看所有受管集群及其状态
argocd cluster list

# 创建 Application 指定目标为不同集群
argocd app create web-us-east \
  --repo https://git.example.com/platform/env.git \
  --path apps/web/prod \
  --dest-server https://prod-us-east.example.com \
  --dest-namespace web \
  --project prod
```
```yaml
# 环境仓目录结构体现环境隔离
# apps/web/
#   staging/
#     kustomization.yaml  → images: api:staging-latest
#   prod/
#     kustomization.yaml  → images: api@sha256:abc123
```
