# Jenkins 高可用应该如何设计，Controller 故障恢复的边界是什么？

# 题目：Jenkins 高可用应该如何设计，Controller 故障恢复的边界是什么？

## 面试官考察点

- 是否知道开源 Jenkins Controller 通常不是简单多实例共享 `$JENKINS_HOME` 的多活架构。
- 是否能区分 Agent 横向扩展、Controller 可恢复性和真正容灾。
- 是否能提出备份、主备、持久化、JCasC、恢复演练和插件治理方案。

## 回答思路

1. 先明确 Jenkins HA 的现实边界：Controller 单主为主。
2. 再说明构建能力通过 Agent 横向扩展，控制器通过持久化和恢复保证可用。
3. 最后给出备份恢复、主备切换、配置代码化和演练要求。

## 标准答案

Jenkins 高可用要先讲边界：开源 Jenkins Controller 通常不建议多个实例同时读写同一个 `$JENKINS_HOME` 做多活。多个 Controller 同写会造成队列、配置、构建记录、插件状态和凭据文件不一致，甚至损坏数据。实际生产更常见的是 Controller 单主 + 可靠持久化 + 快速恢复。

构建执行能力通过 Agent 横向扩展，包括固定 Agent、Kubernetes 动态 Agent 和云弹性 Agent。Controller 尽量只做调度和状态管理，不跑重型构建。Controller 自身可以放在虚拟机、容器或 Kubernetes 中，`$JENKINS_HOME` 使用可靠存储，并通过备份、快照或主备节点实现故障后快速拉起。

更稳的方案是减少手工状态：Jenkinsfile 管流水线，Shared Library 管公共逻辑，JCasC/Job DSL 管系统和 Job 配置，插件版本清单固定。备份必须覆盖 jobs、credentials、secrets、plugins、users、nodes 等关键数据，并定期在测试 Jenkins 做恢复演练。LB 可以指向当前主实例，但不能把“有负载均衡入口”误认为 Controller 多活。

## 简短回答

Jenkins HA 不能简单多个 Controller 共享一个 `$JENKINS_HOME` 多活。常见做法是 Controller 单主、可靠持久化、备份恢复、主备/快速拉起，构建能力靠 Agent 扩展。配置尽量 Jenkinsfile、JCasC、Job DSL 代码化，并定期恢复演练。

## 实战场景

某 Jenkins Controller 磁盘故障，Agent 都正常但无法调度任务。整改后把 `$JENKINS_HOME` 放可靠存储，每日备份到对象存储，Kubernetes 动态 Agent 承载构建，并定期从备份恢复测试实例验证凭据和插件。

## 常见追问

### 追问 1：Agent 多是不是等于 Jenkins 高可用？

不是。Agent 多只提升执行层容量和部分可用性，Controller 挂了仍然无法调度、展示和管理构建。

### 追问 2：为什么不建议共享目录多活？

多个 Controller 同时写 `$JENKINS_HOME` 可能导致配置、队列、构建记录和插件状态损坏，Jenkins 核心也不是为这种多写模型设计的。

### 追问 3：JCasC 在 HA 中解决什么？

JCasC 能把系统配置代码化，减少恢复时对手工 UI 配置的依赖，但它不替代数据备份，凭据密钥和历史记录仍要按需备份。

## 易错点

- 把 LB + 多个 Jenkins 进程误认为可安全多活。
- 只备份 jobs，不备份 `secrets/`，恢复后凭据无法解密。
- 插件随意升级，Controller 重启后无法加载核心 Job。

## 相关命令 / 配置 / 示例

```bash
# 备份前建议停机或使用一致性快照
tar czf jenkins-home-$(date +%F).tgz "$JENKINS_HOME"
java -jar jenkins-cli.jar -s https://jenkins.example.com/ list-jobs
```

```yaml
# Kubernetes 中常见思路：Controller 单主，Agent 动态扩展
controller:
  persistence:
    enabled: true
agent:
  enabled: true
```
