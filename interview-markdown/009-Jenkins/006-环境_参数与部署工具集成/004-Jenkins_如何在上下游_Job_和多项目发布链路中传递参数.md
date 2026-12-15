# Jenkins 如何在上下游 Job 和多项目发布链路中传递参数、制品和状态？

# 题目：Jenkins 如何在上下游 Job 和多项目发布链路中传递参数、制品和状态？

## 面试官考察点

- 是否知道 Jenkins 可以通过 `build` step、参数化触发、Copy Artifact、制品库和 API 做跨项目编排。
- 是否能说明参数、制品、版本号和状态传递的边界。
- 是否能识别复杂上下游链路带来的可观测性和回滚风险。

## 回答思路

1. 先说明跨项目传递通常用于微服务联动、制品提升和发布编排。
2. 再讲参数传递、build step、propagate、wait、artifact 和外部制品库。
3. 最后补充建议：复杂链路优先单 Pipeline 或发布平台，制品用外部仓库。

## 标准答案

Jenkins 跨项目参数传递常见方式有几类。Pipeline 内可以使用 `build job: 'downstream', parameters: [...]` 触发下游 Job，并通过 `wait` 和 `propagate` 控制是否等待和是否传递失败状态。Freestyle 中可以用 Parameterized Trigger 插件。制品可以通过 Copy Artifact 插件拉取上游归档，也可以更推荐上传到 Nexus、Artifactory、Harbor 或对象存储，下游只传版本号或镜像 tag。

多项目发布链路中，最重要的是传递“不可变版本”和“明确状态”。比如构建 Job 生成镜像 `app:${BUILD_NUMBER}` 并推 Harbor，部署 Job 只接收这个 tag 或 digest；测试 Job 返回成功后，发布 Job 才允许继续。不要让下游重新拉最新代码重新构建，否则无法保证上游测试结果和下游部署对象一致。

复杂上下游链路要控制可观测性。大量 Job 串联会让日志分散、失败定位困难、权限边界模糊。能在一个 Pipeline 中表达的流程，优先用 stages 明确编排；跨项目必须拆分时，要记录 correlation id、上游 build URL、下游 build URL、制品版本和审批人，并设计失败重试和回滚。

## 简短回答

跨项目可用 Pipeline `build` step 或参数化触发传参数，用外部制品库传制品，用上游 build URL、版本号和返回状态串联链路。关键是传不可变版本，不让下游重新构建，并保留状态和日志关联。

## 实战场景

基础镜像构建 Job 完成后触发多个服务重建。上游推送 `base-image@sha256:...` 到 Harbor，下游 Job 只接收 digest 参数并记录上游 build URL，失败时能定位是基础镜像、服务构建还是部署阶段问题。

## 常见追问

### 追问 1：`propagate` 参数有什么作用？

`propagate: true` 时下游失败会让当前构建失败；设置为 false 时可以自行检查下游结果并做更复杂的处理。

### 追问 2：制品传递用 Copy Artifact 还是制品库？

小规模内部链路可以用 Copy Artifact，但生产发布更推荐制品库或镜像仓库，具备权限、保留、索引和审计能力。

### 追问 3：上下游 Job 太多怎么优化？

能合并到一个 Pipeline 的合并；公共逻辑抽共享库；跨系统发布用发布平台或编排层，并统一记录版本、状态和日志链接。

## 易错点

- 下游 Job 重新构建最新代码，破坏制品一致性。
- 只传参数不传版本和上游链接，失败后无法追溯。
- Job 链路过长，权限、日志和回滚都不可控。

## 相关命令 / 配置 / 示例

```groovy
pipeline {
  agent any
  stages {
    stage('Build App') {
      steps {
        sh 'docker build -t harbor.example.com/app/demo:${BUILD_NUMBER} .'
        sh 'docker push harbor.example.com/app/demo:${BUILD_NUMBER}'
      }
    }
    stage('Trigger Deploy') {
      steps {
        build job: 'deploy/demo',
          wait: true,
          propagate: true,
          parameters: [
            string(name: 'IMAGE_TAG', value: env.BUILD_NUMBER),
            string(name: 'UPSTREAM_BUILD_URL', value: env.BUILD_URL)
          ]
      }
    }
  }
}
```
