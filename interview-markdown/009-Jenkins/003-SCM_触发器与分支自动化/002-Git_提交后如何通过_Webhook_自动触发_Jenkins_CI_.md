# Git 提交后如何通过 Webhook 自动触发 Jenkins CI？

# 题目：Git 提交后如何通过 Webhook 自动触发 Jenkins CI？

## 面试官考察点

- 是否能说明代码平台 Webhook 到 Jenkins Job 入队的完整链路。
- 是否知道 Jenkins 侧插件、触发器、仓库凭据、Webhook URL 和 secret token 的配置。
- 是否能排查自动触发失败、重复触发、403/404 和分支过滤问题。

## 回答思路

1. 先说明主流方案是 GitLab/GitHub Webhook 事件触发 Jenkins。
2. 再按 Jenkins 侧和代码仓库侧分别讲配置。
3. 最后给出排障路径：投递记录、Jenkins 日志、token、网络、分支和 Jenkinsfile。

## 标准答案

Git 提交自动触发 Jenkins 的主流方式是 Webhook。开发 push、创建 MR/PR 或推 tag 后，GitLab/GitHub 向 Jenkins 插件暴露的 Webhook URL 发送事件。Jenkins 插件校验 secret 或 token，匹配 Job 或 Multibranch Pipeline，拉取对应分支代码，读取 Jenkinsfile，然后创建构建进入队列。

配置要同时看两端。Jenkins 侧需要安装 Git/GitLab/GitHub 相关插件，Job 配置源码仓库 URL、Credentials、分支规则和触发器；代码平台侧配置 Webhook URL、Secret Token、事件类型和 SSL 校验。网络方向也不能搞反：Jenkins 能拉代码只是出站访问，Webhook 还要求代码平台能访问 Jenkins 的触发入口。

排查时先看代码平台 Webhook 投递记录，确认 HTTP 状态码、响应内容、TLS 和目标 URL；再看 Jenkins 系统日志、插件日志、Job 构建历史、分支过滤、token 和 SCM 凭据。重复触发通常是事件类型重叠或 Multibranch 分支构建与 MR 构建同时启用，需要在事件和 Pipeline 条件里收敛。

## 简短回答

GitLab/GitHub Webhook 在 push、MR/PR 或 tag 事件发生时请求 Jenkins，Jenkins 插件校验 token，匹配 Job 或 Multibranch，拉代码并读取 Jenkinsfile 构建。排查先看 Webhook 投递记录，再看 Jenkins 日志、凭据、分支过滤和 Jenkinsfile。

## 实战场景

某项目 push 后 Jenkins 没反应。GitLab Webhook 投递记录显示 403，Jenkins 日志提示 secret 不匹配。修正 Job 中的 trigger token 和 GitLab Webhook secret 后，测试投递返回 200，构建成功入队。

## 常见追问

### 追问 1：Jenkins 在内网，GitLab 访问不到怎么办？

优先打通内网访问或通过受控反向代理暴露 Webhook 地址。无法打通时可用 Poll SCM 兜底，但它有延迟和额外扫描成本。

### 追问 2：Webhook 返回 200 但没有构建怎么办？

看 Jenkins 是否匹配到正确 Job、分支过滤是否排除、Jenkinsfile 是否存在、Multibranch 是否完成索引，以及触发事件是否只是触发了扫描而不是具体构建。

### 追问 3：如何避免重复触发？

精简 Webhook 事件类型，区分 push、MR 和 tag 构建策略，用 `when`、分支过滤或取消旧构建控制重复执行。

## 易错点

- Webhook URL 配成 Jenkins 页面 URL，而不是插件要求的触发 URL。
- 只验证 Jenkins 能拉 Git，忽略 Git 平台能否访问 Jenkins。
- token、secret、分支规则和 Jenkinsfile 路径不一致，导致事件到达但不构建。

## 相关命令 / 配置 / 示例

```text
Webhook 配置检查：
1. Jenkins Job 已配置 SCM URL、Credentials、Branch specifier。
2. Jenkins 已启用对应 GitLab/GitHub trigger 或 Multibranch Branch Source。
3. GitLab/GitHub Webhook URL 指向插件要求的 Jenkins endpoint。
4. Secret Token 两端一致，SSL 校验通过。
5. Webhook 投递记录返回 200/201 或插件预期状态。
6. Jenkins 构建历史或 Scan Repository Log 能看到事件处理记录。
```

```groovy
pipeline {
  agent any
  stages {
    stage('CI') {
      when { not { buildingTag() } }
      steps {
        checkout scm
        sh 'mvn -B test'
      }
    }
  }
}
```
