# Jenkins 与 GitLab CI/CD 的架构和选型差异是什么？

# 题目：Jenkins 与 GitLab CI/CD 的架构和选型差异是什么？

## 面试官考察点

- 是否能从平台定位、配置方式、执行器、权限、生态和维护成本对比两者。
- 是否知道 GitLab CI/CD 与 GitLab 仓库、MR、Runner 和权限深度集成。
- 是否能根据异构系统、历史作业和团队治理能力给出选型，而不是简单判断谁更先进。

## 回答思路

1. 先说明两者都能做 CI/CD，但产品定位不同。
2. 对比 Jenkins Controller/Agent 与 GitLab Runner、Jenkinsfile 与 `.gitlab-ci.yml`。
3. 最后落到实际选型：标准 GitLab 生态、复杂异构系统、混合模式。

## 标准答案

GitLab CI/CD 是 GitLab 平台内置能力，流水线配置通常放在仓库里的 `.gitlab-ci.yml`，和项目、Merge Request、权限、环境、制品、Runner 状态天然打通。Jenkins 是独立自动化服务器，靠 Pipeline 和插件接入 GitLab、GitHub、Bitbucket、Nexus、Harbor、Kubernetes、Ansible、通知系统和内部平台，灵活性更强。

执行架构上，GitLab CI 由 GitLab 调度 Runner，Runner 使用 shell、Docker、Kubernetes 等 executor 执行 job。Jenkins 由 Controller 维护 UI、配置、队列和状态，再调度静态或动态 Agent 执行任务。Jenkins 的节点标签、插件步骤和共享库能支持很复杂的企业流程，但插件依赖、安全公告和升级兼容也需要专门维护。

选型时，如果团队代码都在 GitLab，流程标准，主要是测试、构建镜像和部署，GitLab CI 通常更轻量。如果要串联多个代码源、老系统、复杂审批、多云部署、Ansible 操作、历史 Jenkins Job 或大量企业插件，Jenkins 更适合做统一编排。很多公司会混用：GitLab 管代码和 MR，Jenkins 处理复杂发布并回写 commit status。

## 简短回答

GitLab CI 是 GitLab 内置流水线，和仓库、MR、权限、Runner 集成好；Jenkins 是独立编排平台，插件和异构系统接入强，但运维成本更高。标准 GitLab 生态优先 GitLab CI，复杂发布和历史 Jenkins 资产通常保留 Jenkins。

## 实战场景

普通前端项目只需 npm test、构建镜像和部署测试环境，用 GitLab CI 即可。核心后端发布要串联数据库变更审批、灰度发布、Ansible、企业微信通知和多集群回滚，继续由 Jenkins Pipeline 负责。

## 常见追问

### 追问 1：Jenkinsfile 和 `.gitlab-ci.yml` 最大差异是什么？

Jenkinsfile 基于 Jenkins Pipeline 和 Groovy 插件步骤，表达能力强；`.gitlab-ci.yml` 围绕 stages、jobs、rules、needs、cache、artifacts，更贴近 GitLab 平台模型。

### 追问 2：Jenkins 迁到 GitLab CI 最难的是什么？

不是复制 shell 命令，而是迁移插件能力、凭据、共享库、节点环境、审批、通知、制品归档、测试报告和历史审计。

### 追问 3：两者能同时使用吗？

可以。常见做法是 GitLab Webhook 或 API 触发 Jenkins，Jenkins 完成后回写 GitLab commit status 或 MR 检查结果。

## 易错点

- 用“Jenkins 老、GitLab CI 新”做简单结论。
- 忽略 Jenkins 插件治理成本和 GitLab Runner 资源隔离成本。
- 迁移时只迁构建命令，不迁凭据、权限、缓存、制品和通知链路。

## 相关命令 / 配置 / 示例

```yaml
# .gitlab-ci.yml 示例
stages: [test, build]
test:
  stage: test
  script:
    - mvn -B test
build:
  stage: build
  script:
    - docker build -t harbor.example.com/demo:$CI_COMMIT_SHORT_SHA .
```

```groovy
// Jenkinsfile 示例
pipeline {
  agent { label 'docker' }
  stages {
    stage('Test') { steps { sh 'mvn -B test' } }
    stage('Build') { steps { sh 'docker build -t harbor.example.com/demo:${GIT_COMMIT.take(8)} .' } }
  }
}
```
