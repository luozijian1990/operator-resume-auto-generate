# Jenkins 构建失败时如何按阶段、日志、环境和依赖逐层排查？

# 题目：Jenkins 构建失败时如何按阶段、日志、环境和依赖逐层排查？

## 面试官考察点

- 是否能按 stage 定位失败，而不是只看最后一行日志。
- 是否能区分 SCM、依赖、构建、测试、制品、部署、Agent 和 Jenkins 自身问题。
- 是否知道如何复现、修复、验证和固化防止复发。

## 回答思路

1. 先确认失败 stage、错误类型、触发人、commit、参数和 Agent。
2. 再按 SCM、依赖、构建、测试、制品、部署、Agent 分类排查。
3. 最后在 Agent 上复现关键命令，修复后清理污染并固化监控和版本。

## 标准答案

Jenkins 构建失败首先看失败发生在哪个 stage，是触发、checkout、依赖安装、编译、测试、打包、镜像构建、推制品、部署还是通知。Console Output 是第一入口，但不能只看最后一行，要从第一个 error、异常栈或非零退出码开始看，同时结合本次 commit、构建参数、环境变量、凭据、Agent 节点和最近配置变更。

常见原因可以分层：SCM 阶段可能是分支不存在、凭据过期、Webhook token 错误或 Git 网络不通；依赖阶段可能是 Maven/npm/pip 私服不可用、缓存损坏或版本漂移；构建阶段可能是代码编译错误、工具版本不一致或磁盘满；测试阶段可能是单测失败、环境依赖缺失或测试数据污染；制品阶段可能是 registry 登录失败、tag 冲突或权限不足；部署阶段可能是 kubeconfig、namespace、RBAC、Helm values 或目标环境异常；Agent 阶段可能是节点离线、workspace 权限、Docker daemon、CPU/内存/磁盘不足。

排查要尽量在失败 Agent 上复现关键命令，确认是代码问题还是环境问题。修复后要清理污染的 workspace/cache，锁定工具版本和依赖源，增加超时、重试、健康检查和更清晰的错误输出。最后通过重新构建、测试报告、部署状态和监控指标验证修复。

## 简短回答

先看失败 stage 和第一个错误，再结合 commit、参数、凭据和 Agent 信息，按 SCM、依赖、构建、测试、制品、部署、Agent 分类排查。能在 Agent 上复现最好，修复后清理 workspace/cache，锁定版本并补充监控和通知。

## 实战场景

某流水线日志最后显示 Maven build failed，往前看第一个错误是无法下载私服依赖。在失败 Agent 上 `curl` 私服超时，最终定位为 DNS 配置变更。恢复 DNS 后构建成功，并新增私服可用性探测。

## 常见追问

### 追问 1：偶发失败怎么排查？

看失败是否集中在某些 Agent、时间段、依赖源、网络路径或并发场景。偶发问题常见于资源不足、网络抖动、缓存污染和测试数据竞争。

### 追问 2：如何判断是代码问题还是环境问题？

同一 commit 在其他 Agent、本地或干净环境是否复现。如果所有环境都失败，多半是代码或依赖变更；只有特定 Agent 失败，多半是环境差异。

### 追问 3：构建失败是否应该自动重试？

只对网络拉取、临时 registry、短暂依赖源不可用等可恢复错误重试。编译错误、测试失败和配置错误不应盲目重试。

## 易错点

- 只看最后一行日志，忽略第一个错误。
- 不区分 Jenkins 问题、Agent 环境问题和业务代码问题。
- 用清 workspace 掩盖根因，缓存污染或依赖漂移反复出现。

## 相关命令 / 配置 / 示例

```bash
git ls-remote <repo>
mvn -v
npm config get registry
df -h
free -m
docker ps
docker info
kubectl config current-context
kubectl rollout status deploy/<name> -n <namespace>
```

```groovy
pipeline {
  agent any
  options {
    timestamps()
    timeout(time: 45, unit: 'MINUTES')
  }
  stages {
    stage('Diagnostics') {
      steps {
        sh 'hostname && pwd && df -h && env | sort | sed -E "s/(TOKEN|PASSWORD|SECRET)=.*/\\1=****/"'
      }
    }
  }
}
```
