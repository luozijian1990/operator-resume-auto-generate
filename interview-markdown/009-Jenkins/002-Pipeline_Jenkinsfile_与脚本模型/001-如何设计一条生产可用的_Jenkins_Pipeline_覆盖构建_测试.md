# 如何设计一条生产可用的 Jenkins Pipeline 覆盖构建、测试和部署？

# 题目：如何设计一条生产可用的 Jenkins Pipeline 覆盖构建、测试和部署？

## 面试官考察点

- 是否能设计完整 CI/CD 阶段，而不是只说 build、test、deploy。
- 是否能加入制品、质量门禁、凭据、环境隔离、审批、回滚和通知。
- 是否知道生产发布应构建一次、多环境提升同一不可变制品。

## 回答思路

1. 先按阶段拆流水线：checkout、依赖、测试、扫描、构建、制品、部署、验证、通知。
2. 再说明 Jenkinsfile、agent、credentials、parameters、post、timeout 和并发控制。
3. 最后补充多环境发布、审批和回滚策略。

## 标准答案

生产可用的 Jenkins Pipeline 应覆盖从代码变更到环境验证的闭环。典型阶段包括：Checkout 拉代码，Prepare 恢复依赖缓存和工具链，Lint/Static Scan 做规范和安全检查，Unit Test 跑测试并归档 JUnit，Build/Package 生成 jar、前端包或容器镜像，Quality Gate 等待 SonarQube 结果，Push Artifact 推送 Nexus/Harbor，Deploy Test 部署测试环境，Smoke Test 做健康验证，生产发布前人工审批，Deploy Prod 后检查 rollout 和监控，最后通知结果。

实现上推荐 Declarative Pipeline，Jenkinsfile 放在代码仓库，构建节点通过 `agent` 或 label 指定，敏感信息通过 `withCredentials` 注入。流水线要设置 `timeout`、`disableConcurrentBuilds`、必要的 `retry`，并将测试报告、覆盖率、镜像扫描结果和构建产物归档。部署生产时不要重新构建，要提升同一个镜像 digest 或明确 tag，否则测试通过的制品和生产运行的制品可能不一致。

发布策略要体现环境边界。测试环境可自动部署，生产环境应有分支或 tag 限制、人工审批、发布窗口和回滚入口。失败时通过 `post` 发送通知，并保留 console log、stage 状态、制品版本、变更记录和部署命令，方便复盘。

## 简短回答

Pipeline 应包含 checkout、依赖、lint、单测、构建、扫描、推制品、部署测试、冒烟、审批、部署生产、健康验证和通知。Jenkinsfile 版本化，凭据按环境隔离，生产发布同一不可变制品，并配置超时、并发控制、报告归档和回滚。

## 实战场景

Java 服务流水线先跑 Maven test 和 SonarQube，再构建镜像推 Harbor，部署测试环境并跑接口冒烟。生产阶段只在 `main` 或 tag 上开放，需要负责人审批，部署后检查 `kubectl rollout status` 和错误率，异常时回滚上一个镜像 tag。

## 常见追问

### 追问 1：为什么生产阶段不要重新构建？

因为测试验证的是某个具体制品。生产重新构建可能引入依赖漂移、时间戳差异或基础镜像变化，破坏“测试过什么就发布什么”的原则。

### 追问 2：如何控制不同分支发布不同环境？

用 Multibranch Pipeline、`when { branch 'main' }`、tag 判断、参数审批或发布分支规则；feature 分支跑 CI，develop 部署测试，main/tag 发布生产。

### 追问 3：流水线失败后应该保留什么信息？

保留失败 stage、Console Output、测试报告、制品版本、镜像 digest、部署命令、构建参数、Agent 节点和相关 commit，保证能复现和回滚。

## 易错点

- 生产环境重新构建，导致测试制品和生产制品不一致。
- 凭据全局暴露，任何分支都能部署生产。
- 没有测试报告、制品归档和 post 通知，失败后只能翻长日志。

## 相关命令 / 配置 / 示例

```groovy
pipeline {
  agent { label 'docker && java17' }
  options {
    timeout(time: 60, unit: 'MINUTES')
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '30'))
  }
  stages {
    stage('Test') {
      steps { sh 'mvn -B test' }
      post { always { junit 'target/surefire-reports/*.xml' } }
    }
    stage('Build Image') {
      steps { sh 'docker build -t harbor.example.com/app/demo:${BUILD_NUMBER} .' }
    }
    stage('Deploy Prod') {
      when { branch 'main' }
      steps {
        input message: 'Deploy to production?'
        sh './deploy.sh prod ${BUILD_NUMBER}'
      }
    }
  }
}
```
