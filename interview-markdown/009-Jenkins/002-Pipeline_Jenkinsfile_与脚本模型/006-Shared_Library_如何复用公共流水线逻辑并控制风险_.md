# Shared Library 如何复用公共流水线逻辑并控制风险？

# 题目：Shared Library 如何复用公共流水线逻辑并控制风险？

## 面试官考察点

- 是否知道 Shared Library 解决 Jenkinsfile 重复和标准化问题。
- 是否能说明 `vars/`、`src/`、`resources/` 的常见结构和调用方式。
- 是否关注共享库版本、代码评审、灰度升级和爆炸半径。

## 回答思路

1. 先说明共享库用于封装重复构建、扫描、部署和通知逻辑。
2. 再描述目录结构和 Jenkinsfile 调用方式。
3. 最后说明版本固定、测试、审批和分批升级。

## 标准答案

Shared Library 是 Jenkins Pipeline 的公共代码库，用来把多个项目重复的构建、镜像推送、质量门禁、Helm 部署、通知和回滚逻辑抽出来。业务 Jenkinsfile 只保留项目参数和流程骨架，通用能力由共享库统一维护，避免几十个仓库复制粘贴同一段脚本。

典型结构是 `vars/` 放全局步骤，例如 `mavenBuild.groovy`、`dockerBuildPush.groovy`；`src/` 放可复用 Groovy 类；`resources/` 放模板文件。Jenkinsfile 通过 `@Library('company-ci-lib@v1.2.0') _` 引入，然后调用 `mavenBuild(jdk: '17')` 或 `helmDeploy(env: 'staging')`。

风险控制很关键。共享库要像产品代码一样管理：代码评审、tag 发布、固定版本、兼容性说明、冒烟流水线和回滚路径。不要让所有项目永远引用主分支，否则共享库一次错误会影响大量流水线。生产部署、凭据 ID 和审批逻辑要清晰可审计，不应被库完全隐藏。

## 简短回答

Shared Library 用来复用 Jenkinsfile 中重复的构建、扫描、部署和通知逻辑。`vars/` 提供公共步骤，`src/` 放类，项目通过 `@Library` 引用。生产应固定库版本、走评审和冒烟测试，避免主分支变更影响所有项目。

## 实战场景

公司要求所有镜像发布前增加漏洞扫描。使用共享库后，只需在 `dockerBuildPush()` 中加入扫描和阈值判断，再通过库版本逐步升级各项目，而不是手工修改上百个 Jenkinsfile。

## 常见追问

### 追问 1：共享库和 Jenkinsfile 的边界怎么划？

Jenkinsfile 保留业务流程和关键阶段，共享库封装通用动作。不要把生产发布策略完全藏进库里，让审计人员看不到发布门禁。

### 追问 2：共享库如何版本化？

用 Git tag、release 分支或固定 commit 引用。关键项目先在测试环境验证新版本，再分批升级。

### 追问 3：共享库怎么测试？

可用 Groovy 单元测试、Jenkins Pipeline Unit、静态检查和测试 Jenkins 冒烟 Job。最终仍要跑真实插件步骤验证。

## 易错点

- 所有项目引用共享库主分支，库改动导致大面积失败。
- 共享库参数不校验，错误环境或凭据 ID 被传入生产发布。
- Jenkinsfile 只剩一个黑盒函数，流程不可读、不可审计。

## 相关命令 / 配置 / 示例

```groovy
@Library('company-ci-lib@v1.2.0') _

pipeline {
  agent any
  stages {
    stage('Build') { steps { mavenBuild(jdk: '17') } }
    stage('Image') { steps { dockerBuildPush(image: 'harbor.example.com/app/demo') } }
    stage('Deploy') { steps { helmDeploy(env: 'staging', chart: 'charts/demo') } }
  }
}
```

```groovy
// vars/mavenBuild.groovy
def call(Map args = [:]) {
  sh 'mvn -B clean test package'
  junit 'target/surefire-reports/*.xml'
  archiveArtifacts artifacts: 'target/*.jar', fingerprint: true
}
```
