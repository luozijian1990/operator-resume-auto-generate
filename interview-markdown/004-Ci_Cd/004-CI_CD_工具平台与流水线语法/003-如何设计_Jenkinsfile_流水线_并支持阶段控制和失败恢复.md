# 如何设计 Jenkinsfile 流水线，并支持阶段控制和失败恢复？

# 题目：如何设计 Jenkinsfile 流水线，并支持阶段控制和失败恢复？

## 面试官考察点

- 围绕“Jenkins CI/CD 流水线设计与阶段控制”，是否熟悉 Jenkins 的 Controller、Agent、Job、Pipeline、Credentials 和插件生态。
- 能否写出或解释 Jenkinsfile，并说明阶段、并发、通知和制品归档。
- 能否识别 Jenkins 安全、插件、脚本权限和大规模作业治理风险。

## 回答思路

1. 先拆解一条声明式 pipeline 的结构决策：agent 选哪个 label（按能力 + 信任等级），options 设超时、并发和重试，environment 注入哪些变量，stages 拆分到多细才算合理（太粗无法定位失败、太细编排复杂度大）。
2. 再讲阶段控制的核心手段：`when` 控制某阶段在什么条件执行（分支/tag/参数），`post` 在成功/失败/中止时做什么（归档、通知、清理），以及如何通过制品仓库在阶段间传递不可变产物，避免从中间阶段重跑时重建不一致制品。
3. 最后讲失败恢复策略：失败后先看日志和制品定位具体 stage，判断是环境波动还是代码缺陷；环境波动可重跑同一 stage（制品已存不变），代码缺陷必须修复后重新构建；生产部署阶段失败应自动回滚到上一版本并通知。

## 标准答案

Jenkinsfile 推荐声明式 pipeline：agent 选择节点，options 设置超时和并发，environment 注入变量，stages 拆 checkout/test/scan/build/push/deploy，post 做通知和归档。脚本式 pipeline 更灵活，但可读性和约束较弱。

从指定阶段恢复时不要重新构建不一致制品。应把镜像 tag、测试报告和制品地址作为阶段边界，部署阶段通过参数选择已验证制品，生产前再次校验分支、tag、审批和制品签名。

## 简短回答

围绕“Jenkins CI/CD 流水线设计与阶段控制”，重点说明它在交付链路中的位置、生产落地方式、风险控制和可验证结果。回答要落到具体工具、命令、配置或指标。

## 实战场景

某 Java 项目的 Jenkinsfile 在 MR 阶段跑单测和 SonarQube，在 main 分支构建镜像推送 Harbor。生产部署阶段使用独立 Agent 和凭据，失败通知包含 stage、commit 和日志链接。

## 常见追问

### 追问 1：流水线从中间阶段恢复重跑会有什么陷阱？

如果中间阶段的产物已被后续阶段消费或发布，重跑会生成不一致的新制品，导致线上版本和流水线记录对不上。应把制品构建和部署分离：构建阶段产出不可变制品，部署阶段只做部署动作；重跑部署时从制品仓库选取已验证版本，而非重新构建。

### 追问 2：Jenkinsfile 为什么要进仓库？

流水线和代码一起 review、版本化和回滚，避免 UI 配置漂移。

### 追问 3：声明式 pipeline 和脚本式怎么选？

默认用声明式（declarative）：结构清晰、有 `post`/`when`/`options` 等约束，可读性和可维护性好，大多数 CI/CD 流程够用。只有遇到声明式表达不了的复杂动态逻辑（运行时生成 stage、复杂循环和条件编排）才在 `script {}` 块里局部用脚本式，或整体用脚本式。不要为了少量灵活性整条用脚本式，否则团队协作和约束都会变差；优先把通用复杂逻辑下沉到共享库。

## 易错点

- 回答“Jenkins CI/CD 流水线设计与阶段控制”时只背定义，没有落到生产约束。
- UI 手工配置大量 job。
- 在 Controller 上跑重构建。

## 相关命令 / 配置 / 示例

```groovy
pipeline {
  agent { label 'docker && linux' }
  options { timestamps(); timeout(time: 30, unit: 'MINUTES') }
  stages {
    stage('test') { steps { sh 'mvn -B test' } }
    stage('image') { steps { sh 'docker build -t harbor.example.com/app:${GIT_COMMIT} .' } }
    stage('deploy') { when { branch 'main' }; steps { sh 'helm upgrade --install app chart/ --set image.tag=${GIT_COMMIT}' } }
  }
  post { failure { archiveArtifacts artifacts: 'target/surefire-reports/*.xml', allowEmptyArchive: true } }
}
```
