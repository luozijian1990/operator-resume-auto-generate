# Jenkins Controller/Agent 分布式构建架构如何协同工作？

# 题目：Jenkins Controller/Agent 分布式构建架构如何协同工作？

## 面试官考察点

- 是否知道 Master/Slave 是旧称，现在更推荐 Controller/Agent。
- 是否理解 Controller 负责任务配置、队列、调度、状态和 UI，Agent 负责执行构建命令。
- 是否能说明节点标签、executor、workspace、连接方式和制品回传。

## 回答思路

1. 先说明 Controller 和 Agent 的职责边界。
2. 再描述任务从触发、入队、匹配 label、分配 executor 到执行的过程。
3. 最后补充生产最佳实践：Controller 不跑重构建，Agent 环境标准化和隔离。

## 标准答案

Jenkins 分布式构建的核心是让 Controller 管控制面，让 Agent 执行实际构建。Controller 负责 Web UI、Job 配置、构建队列、调度、凭据管理、插件和构建状态；Agent 负责在自己的 workspace 中执行 `sh`、`mvn`、`npm`、`docker build`、`kubectl` 等命令，并把日志、退出码和结果回传。

协同过程是：Webhook、定时或人工触发 Job 后，构建进入 Controller 队列；Controller 根据 Jenkinsfile 中的 `agent`、节点 label、executor 空闲情况、锁和节流策略选择合适 Agent；Agent checkout 代码并执行 stage；制品可以归档到 Jenkins，也可以推送到 Nexus、Harbor 或对象存储。

Agent 可以是固定 SSH 节点、inbound/JNLP 节点、Docker 容器、Kubernetes 动态 Pod 或云弹性节点。生产建议禁用或减少 Controller 上的 executor，让构建下沉到 Agent；通过 label 区分 `docker`、`java17`、`node20`、`arm64` 等能力；Agent 镜像和工具版本要标准化，否则同一流水线在不同节点上会出现偶发失败。

## 简短回答

Controller 负责配置、队列、调度、权限、凭据和状态，Agent 负责执行构建命令。任务触发后进入队列，Controller 按 label 和 executor 分配 Agent，Agent 在 workspace 运行步骤并回传日志和结果。生产中 Controller 尽量不跑重构建。

## 实战场景

某 Jenkins 经常 UI 卡死，排查发现大量 Maven 和 Docker 构建都跑在 built-in node。整改时禁用 Controller executor，把任务迁到带 `docker && java17` label 的 Agent 和 Kubernetes 动态 Agent，Controller 负载明显下降。

## 常见追问

### 追问 1：Agent 离线时构建会怎样？

新构建不会调度到离线 Agent；正在运行的构建可能失败、中断或等待重连，取决于连接方式和步骤类型。

### 追问 2：label 的作用是什么？

label 描述节点能力，Pipeline 可以指定 `agent { label 'docker && java17' }`，确保任务跑在具备所需工具和权限的节点。

### 追问 3：SSH Agent 和 inbound Agent 有什么区别？

SSH 是 Controller 主动连接 Agent；inbound 是 Agent 主动连 Controller，适合防火墙内或动态节点场景。

## 易错点

- Controller 上开大量 executor，构建和控制面互相抢资源。
- 所有 Agent label 混乱，任务调度到错误环境。
- Agent 工具版本不一致，导致同一代码偶发构建失败。

## 相关命令 / 配置 / 示例

```groovy
pipeline {
  agent { label 'docker && java17' }
  stages {
    stage('Build') {
      steps {
        sh 'hostname'
        sh 'java -version'
        sh 'mvn -B package'
      }
    }
  }
}
```

```bash
df -h
free -m
docker info
java -version
```
