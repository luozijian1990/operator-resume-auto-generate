# Jenkins Pipeline 从触发到阶段执行的工作原理是什么？

# 题目：Jenkins Pipeline 从触发到阶段执行的工作原理是什么？

## 面试官考察点

- 是否理解 Pipeline 不是简单 shell 串行执行，而是由 Controller 调度、Agent 执行并记录状态。
- 是否能说明 SCM、队列、节点、workspace、stage 状态和构建记录的关系。
- 是否知道 Pipeline 可恢复性、日志和插件步骤对排障的影响。

## 回答思路

1. 先说明触发入口：Webhook、定时、手动、上游作业或 API。
2. 再描述 Controller 读取 Jenkinsfile、解析 Pipeline、进入队列并分配 Agent。
3. 最后说明 stage 执行、日志回传、状态持久化、post 收尾和排障入口。

## 标准答案

Jenkins Pipeline 的执行过程通常从触发开始。Webhook、手动参数、定时器、SCM 轮询、上游作业或远程 API 创建一次 build，Controller 根据 Job 配置拉取或定位 Jenkinsfile，解析 Pipeline 定义，生成执行计划并进入构建队列。

真正的构建命令一般在 Agent 上执行。Controller 根据 `agent`、节点 label、executor 空闲情况和队列顺序分配节点，Agent 在 workspace 中 checkout 代码并执行每个 stage 的 steps。Shell、Maven、Docker、kubectl 等命令在 Agent 本地运行，日志、状态和产物再回传 Controller 或上传外部制品库。

Pipeline 执行期间，Jenkins 会记录 stage 状态、耗时、环境变量、构建参数和日志。Declarative 的 `post` 会在阶段或流水线结束后按 success、failure、always 等条件执行。排障时要按“触发是否到达、是否入队、是否分配节点、是否 checkout、哪个 stage 失败、失败命令在哪个 Agent 上运行”逐层看。

## 简短回答

Pipeline 被 Webhook、定时或人工触发后，Controller 读取 Jenkinsfile，构建进入队列，按 agent/label 分配 Agent，在 workspace 执行 stages 和 steps。Agent 回传日志和状态，最后由 post 做归档、通知和清理。

## 实战场景

某流水线一直 pending，不是代码问题，而是 Jenkins 队列中没有满足 `docker && java17` label 的在线 Agent。修复节点标签或启动对应 Agent 后，任务正常进入 build stage。

## 常见追问

### 追问 1：Pipeline 中命令到底跑在哪里？

大多数 `sh`、`bat`、`checkout` 和构建命令运行在分配到的 Agent workspace 中；Controller 主要负责调度、状态和日志管理。

### 追问 2：为什么有时构建排队很久？

可能没有匹配 label 的在线节点、executor 已满、被锁或节流限制、上游任务占用资源，或者 Controller 队列压力过大。

### 追问 3：Pipeline 可恢复性是什么意思？

部分 Pipeline 步骤状态会被持久化，Controller 重启后可继续或显示明确中断；但外部 shell 命令、Agent 断连和非持久步骤不一定能恢复。

## 易错点

- 认为 Jenkinsfile 在 Controller 上直接执行所有命令。
- 只看 Console Output，不看队列、节点、label 和 workspace。
- 把 stage 失败都归因于 Jenkins，不区分代码、环境、依赖和 Agent 问题。

## 相关命令 / 配置 / 示例

```bash
# 在 Agent 上复现关键环境
pwd
whoami
env | sort
df -h
java -version
docker info
```

```groovy
pipeline {
  agent { label 'docker && java17' }
  stages {
    stage('Where') {
      steps {
        sh 'hostname && pwd && env | sort | head'
      }
    }
  }
}
```
