# DevOps 工具和 CI/CD 平台应该如何选型或迁移？

# 题目：DevOps 工具和 CI/CD 平台应该如何选型或迁移？

## 面试官考察点

- 能否给出选型的决策维度矩阵（权限模型、审计日志、Runner 隔离、云原生集成、插件生态、团队技能匹配度、迁移成本）而非凭个人偏好推荐某工具。
- 能否说明平台迁移的正确路径：PoC 单条代表性流水线→迁移变量和凭据→双跑老平台+新平台一段时间→分批切生产→老平台降级为只读—而非"新平台流行就直接全量换"。
- 能否在迁移过程中保证生产路径安全：紧急 hotfix 仍走老平台（已验证的 production path），新平台在积累足够生产记录和稳定时长后才可成为唯一发布路径。

## 回答思路

1. 先列出当前平台的痛点清单（例如插件不可控、审计不足、K8s CD 弱），按对业务的影响程度排序，确认迁移目标是解决前三项痛点而非"换新"。
2. 再给选型矩阵：列 5-7 个维度（权限、审计、Runner、集成、团队技能、成本、迁移量），每个备选方案打分，但强调"团队维护能力"加权最高——功能再多无人维护等于零。
3. 最后给出迁移三阶段：PoC（一条代表性流水线）→双跑（新老平台同跑，老平台为 production path）→切换（新平台积累稳定时长后切 hotfix 路径，老平台降为只读备份）。

## 标准答案

工具选型从场景出发：源码和 MR 用 GitLab/GitHub，CI 可选 Jenkins/GitLab CI/GitHub Actions，制品用 Nexus/Harbor/JFrog，部署用 Helm/ArgoCD/Flux，IaC 用 Terraform/Ansible，观测用 Prometheus/Grafana/ELK/Jaeger。选型维度包括权限、审计、插件、Runner 隔离、云原生支持、维护成本和团队熟悉度。

替换平台要谨慎。先列出现平台痛点，例如插件不可控、扩展差、审计不足或 Kubernetes CD 能力弱；再做一条代表性流水线 PoC，迁移变量、凭据、制品、通知和权限；双跑一段时间，最后分批迁移。不能因为新平台流行就全量替换。

## 简短回答

选型先列痛点（插件不可控/审计不足/K8s CD 弱），再建维度矩阵打分：权限、审计、Runner 隔离、团队技能匹配——"团队维护能力"权重最高，功能再多没人维护等于零。迁移三阶段：先 PoC 一条代表性流水线→再双跑（老平台为 production path，新平台验证）→积累足够生产记录后切换。特别要紧的 hotfix 走老平台，新平台稳定足够长时间才能成为唯一发布路径。别因为新平台流行就全量换。

## 实战场景

一个团队从 Jenkins 迁到 GitLab CI 时，200 多条流水线需要迁移，直接全量迁风险很高。团队选了一条核心支付服务做 PoC——复刻所有 stage、迁移凭据、在 staging 双跑 2 周对比结果。确认通过率一致后，将支付服务的生产路径切到 GitLab CI，再按服务风险分批迁移，3 个月完成 80%，剩余 20% 低风险服务留到 Q4。

## 常见追问

### 追问 1：团队决定从 Jenkins 迁到 GitHub Actions，迁移做到一半时生产出了紧急 hotfix。你怎么处理才能既不影响修故障又不搞乱迁移进度？

紧急 hotfix 一律走老平台（Jenkins）发布，因为老平台的流程、权限和回滚方案都是经过生产验证的。新平台（GitHub Actions）只处理非紧急的常规发布和预发验证。关键原则：迁移期间老平台是 production path，新平台在验证通过之前不能成为唯一发布路径。等新平台积累足够的生产发布记录和无事故时长后，再切换 hotfix 路径。

### 追问 2：团队想用一个很火的新 CI 工具，但你知道它缺少合规团队要求的审计日志。你怎么跟团队沟通而不被当成"守旧的拦路虎"？

不要直接说"不行"，说"行但需要满足这些前提"。把合规要求列成具体的验收标准（操作审计保留多久、谁可以查看、不可篡改如何保证），让团队或新工具供应商去证明能否满足。如果不能满足，这不是你拦着，是工具本身没通过验收。同时帮团队分析为什么他们想要新工具——如果老工具确实有痛点（比如配置复杂），承诺在老工具上做对应的改进。

### 追问 3：接手的 Jenkins 有 200+ 个散乱 job、没有 shared library、插件最后更新是 2022 年。你选择原地重构还是迁移到新平台？决策因子有哪些？

关键决策因子：① 团队规模和技能——如果团队只有 3 个人且都会 Jenkins，迁移的学习成本可能超过重构；② 业务发布节奏——如果每月只发布一次，重构 200 job 的收益可能不如新建一个模板以后的新服务都用新平台；③ 集成深度——如果 Jenkins 和自研系统有深层集成（审批、告警、权限），迁移意味着重做这些集成。通常的建议：新服务用新平台，老 Jenkins 只做安全补丁和关键流水线的渐进式重构，不追求一次性全迁。

## 易错点

- 选型时只列功能对比表，没有加入"团队维护能力"和"与现有系统集成成本"这两个决定性维度。
- 迁移方案里没有说明紧急 hotfix 走哪个平台——面试官一定会追问"迁一半线上出事了怎么办"。
- 忽略迁移中的审计和合规连续性——新平台没有老平台的审计记录会导致合规断层。

## 相关命令 / 配置 / 示例

```yaml
# .gitlab-ci.yml: 迁移双跑期的生产路径控制
# 老平台（Jenkins）保留为 production path，新平台在 staging 验证
stages:
  - deploy-staging          # 新平台：staging 验证
  - deploy-prod-canary      # 新平台：生产灰度（双跑期只发 canary）
  # 生产全量仍走 Jenkins，等新平台积累稳定记录后再切

deploy_staging:
  stage: deploy-staging
  script:
    - helm upgrade --install app ./chart -n staging
      --set image.tag=${CI_COMMIT_SHORT_SHA}
  environment:
    name: staging

deploy_prod_canary:
  stage: deploy-prod-canary
  script:
    # 新平台仅部署 5% 流量的 canary，主力仍在 Jenkins 发布的 stable
    - helm upgrade --install app-canary ./chart -n prod
      --set image.tag=${CI_COMMIT_SHORT_SHA}
      --set replicaCount=1
      --set canary.weight=5
  when: manual
  environment:
    name: prod
```
```bash
# 凭据和变量迁移脚本：从 Jenkins 导出到 GitLab CI
# 导出 Jenkins 凭据（需结合 Jenkins CLI）
java -jar jenkins-cli.jar -s https://jenkins.example.com \
  list-credentials-as-xml system::system::jenkins \
  > jenkins_creds.xml

# 用脚本将凭据转为 GitLab CI 变量导入
# 注意：生产凭据导入后先在 staging 验证，确认可用再切
cat jenkins_creds.xml | python3 migrate-to-gitlab.py \
  --group ci-cd-migration \
  --env staging \
  --dry-run true   # 先 dry-run 看会导入什么，确认无误再关掉
```
