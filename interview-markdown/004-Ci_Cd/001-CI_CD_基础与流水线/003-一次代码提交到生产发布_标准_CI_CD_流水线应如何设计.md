# 一次代码提交到生产发布，标准 CI/CD 流水线应如何设计？

# 题目：一次代码提交到生产发布，标准 CI/CD 流水线应如何设计？

## 面试官考察点

- 能否画出从 commit 到生产的完整阶段链路（checkout→lint→单测→SAST→构建→推制品→staging→冒烟→灰度→生产），并说明每一步的输入、输出和失败阻断规则。
- 能否解释"构建一次、多环境晋级"在生产中的落地——Helm values/Kustomize overlay 注入环境差异，而非每个环境重构建——并说明为什么破坏制品一致性的代价。
- 能否识别流水线设计中的常见遗漏：缺少 pre-deploy 环境就绪检查（校验 Secret/ConfigMap 是否存在）、缺少数据库 migration 独立编排、缺少失败回写 MR 的机制。

## 回答思路

1. 先画出提交到生产的标准九步链路，标明每个步骤的执行环境（容器/裸机/受保护 Runner）、预期时长和失败后的阻断策略。
2. 再展开"构建一次、多环境晋级"的具体实现：同一镜像 digest 从 dev 到 staging 到 prod，环境差异通过 Helm values 文件或 Kustomize overlay 注入，CI 变量区分环境但不动制品。
3. 最后补充流水线的可恢复性设计：每个环境部署前加就绪检查 step（校验 Secret、ConfigMap、PV 是否存在），数据库 migration 作为独立 stage 在应用部署前执行，所有失败阶段的日志、报告和责任人自动回写到 MR。

## 标准答案

标准流水线从 MR 或提交触发开始：checkout 后固定依赖版本，执行 lint、单测、SAST、依赖漏洞扫描；通过后构建不可变制品，例如镜像、jar、rpm 或 Helm chart；用 commit SHA、构建号、语义化版本和镜像 digest 标识；推送到 Harbor/Nexus/JFrog；再部署到 dev/staging，执行冒烟和集成测试；生产阶段结合审批、灰度、监控和回滚。

关键是"构建一次，多环境晋级"。不要 dev、staging、prod 各构建一次，也不要生产机器临时打包。环境差异通过 Helm values、Kustomize overlay、环境变量或 Secret 注入。流水线失败要回写 MR，说明失败阶段、日志、测试报告和责任人。

## 简短回答

标准流水线九步：checkout、lint、单测、SAST 扫描、构建不可变制品（镜像+digest）、推 Harbor/Nexus、部署 staging、冒烟测试、灰度到生产。核心原则是"构建一次、多环境晋级"——同一镜像从 dev 到 prod，环境差异用 Helm values 注入，不要重构建。失败要回写 MR：哪个 stage 挂了、日志链接、谁提交的，别让人翻流水线页面。部署前加环境就绪检查，确认 Secret/ConfigMap 都在，别假定环境没变。

## 实战场景

团队把"从提交到发布的标准 CI/CD 流水线"纳入标准流水线，明确触发条件、质量门禁、制品版本、审批和回滚路径，避免靠个人经验临场操作。

## 常见追问

### 追问 1：有人主张 dev、staging、prod 各构建一次镜像，理由是"各环境基础镜像版本不同"。这个设计会引入什么问题？你怎么说服团队改掉？

会在三个环境产生三个不同 SHA256 的镜像，staging 通过的制品和 prod 实际运行的不是同一个东西，发布验证完全失效。说服方式：用 helm values 或 Kustomize overlay 注入环境差异而非重新构建，并用实际案例演示"staging 通过 prod 挂了"的根因就是制品不一致。

### 追问 2："构建一次，多处晋级"的原则在处理数据库 migration 时还能成立吗？如果不能，流水线应该怎么调整？

不能完全成立。数据库 migration 是状态变更而非制品替换，且必须向后兼容。流水线应拆为两阶段：先执行向前兼容的 schema 变更（加字段、双写），验证通过后再部署新版本应用代码，最后清理旧字段。migration 脚本本身作为独立制品版本化，但执行时机由流水线编排控制而非随应用制品一同部署。

### 追问 3：流水线在 staging 全部通过，但部署生产时因为缺少一个 K8s Secret 而失败。这个问题的根因是流水线设计缺了什么？

缺少"部署前环境就绪检查"门禁。流水线应在部署前校验目标环境的 Secret、ConfigMap、PV、Service Account 等资源是否存在且版本匹配，而非假定环境状态与上一次部署时一致。这个校验可以作为 pre-deploy stage 的一部分，失败则阻断发布并告警。

## 易错点

- 回答"从提交到发布的标准 CI/CD 流水线"时只背定义，没有落到生产约束。
- 把 CI/CD 等同于某个工具 job。
- 每个环境重新构建，破坏制品一致性。

## 相关命令 / 配置 / 示例

```yaml
# .gitlab-ci.yml: 从 MR 到生产的完整流水线
stages:
  - verify          # 快速门禁
  - build           # 构建一次
  - deploy-staging  # 预发验证
  - deploy-prod     # 生产发布

# ===== verify: MR 阶段的快速反馈 =====
lint_unit_sast:
  stage: verify
  script:
    - npm ci --prefer-offline
    - npx eslint .
    - npx jest --ci --coverage --coverageThreshold='{"global":{"lines":80}}'
    - trivy fs --severity HIGH,CRITICAL .
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"

# ===== build: 构建一次，产出唯一不可变制品 =====
build_push:
  stage: build
  script:
    - docker build -t ${CI_REGISTRY_IMAGE}:${CI_COMMIT_SHORT_SHA} .
    - docker push ${CI_REGISTRY_IMAGE}:${CI_COMMIT_SHORT_SHA}
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"

# ===== deploy-staging: 预发环境验证 =====
deploy_staging:
  stage: deploy-staging
  script:
    - kubectl get secret app-secret -n staging || exit 1     # 环境就绪检查
    - helm upgrade --install app ./chart -n staging \
        --set image.tag=${CI_COMMIT_SHORT_SHA} \
        --values values-staging.yaml
    - kubectl rollout status deploy/app -n staging --timeout=120s
    - curl -f http://app.staging.internal/health || exit 1
  environment:
    name: staging

# ===== deploy-prod: 灰度为生产 =====
deploy_prod_canary:
  stage: deploy-prod
  script:
    - helm upgrade --install app-canary ./chart -n prod \
        --set image.tag=${CI_COMMIT_SHORT_SHA} \
        --set replicaCount=1 \
        --values values-prod.yaml
  when: manual
  environment:
    name: prod
```
