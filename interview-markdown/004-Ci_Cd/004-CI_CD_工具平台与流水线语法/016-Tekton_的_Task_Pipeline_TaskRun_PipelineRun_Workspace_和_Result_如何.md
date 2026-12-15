# Tekton 的 Task、Pipeline、TaskRun、PipelineRun、Workspace 和 Result 如何组成执行链？

# 题目：Tekton 的 Task、Pipeline、TaskRun、PipelineRun、Workspace 和 Result 如何组成执行链？

## 使用说明

回答重点是说明 Tekton 中“可复用定义”和“一次运行实例”的边界，并解释 DAG、参数、文件数据、小型结果、凭据和失败收尾如何组合。不要只背 CRD 名称，也不要把共享 PVC 当成所有数据传递的默认方案。

## 元信息

- 分类目录：ci-cd
- 技术主题：Tekton 执行模型与流水线数据契约
- 难度：中级
- 高频程度：中
- 适合岗位：DevOps / CI/CD 平台工程师 / Kubernetes 平台工程师 / SRE
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要把多个 CRD 的定义与运行实例、DAG 顺序、跨 Task 数据传递、运行时存储绑定、凭据隔离和失败收尾串成完整链路。

## 面试官考察点

- 是否能区分 `Task`/`Pipeline` 定义与 `TaskRun`/`PipelineRun` 运行实例。
- 是否理解 `Params`、`Results`、`Workspaces` 的适用数据类型和边界。
- 是否能说明 Pipeline DAG、`runAfter`、Result 引用和 `finally` 的关系。
- 是否具备运行隔离、最小权限、可审计和失败收尾意识。

## 回答思路

1. 先按“定义对象”和“运行对象”分组。
2. 从一次 `PipelineRun` 的解析、调度、TaskRun 创建和 Step 执行讲完整链路。
3. 分别说明 Params、Results、Workspaces 传递配置、小型值和文件的边界。
4. 最后补充依赖关系、失败处理、凭据隔离、并发隔离和可观测性。

## 标准答案

Tekton 把流水线描述与单次执行分开。`Task` 是可复用的步骤集合，描述 Params、Workspaces、Results 和顺序执行的 Steps；`TaskRun` 是某个 Task 的一次执行，记录实际参数、工作区绑定、Pod 执行状态和结果。`Pipeline` 把多个 Task 组织成 DAG；`PipelineRun` 为某次运行提供参数、ServiceAccount、Workspace 等实际绑定，并驱动控制器创建对应 TaskRun。

一次典型执行链是：触发系统创建 `PipelineRun`；控制器解析它引用的 `Pipeline`；根据显式 `runAfter`、Result 引用和 Workspace 等依赖建立执行图；满足条件的 Pipeline Task 被实例化为 TaskRun；TaskRun 再创建 Pod，Pod 中的 Steps 按顺序运行；TaskRun Results 被写回状态，供后续 Task 参数引用；最后执行适用的 `finally` Tasks，并汇总 PipelineRun 状态。

数据传递应按性质选择：

- `Params` 适合由调用方输入的字符串、数组或对象配置，例如 Git revision、目标环境和构建选项。它不是秘密存储，也不适合大文件。
- `Results` 适合 Task 产生的小型明确值，例如 commit SHA、镜像 digest、测试报告 URL。引用 Result 还能表达生产者到消费者的依赖。
- `Workspaces` 适合源码、构建上下文或多个 Task 需要访问的文件。它只是抽象挂载点，实际可以绑定 PVC、Secret、ConfigMap、emptyDir 等；持久性、访问模式和并发隔离由具体绑定决定。
- 凭据应通过专用 Secret、ServiceAccount 或工作区按最小权限挂载，不能混入普通 Params 或日志。

Pipeline 的 DAG 不应靠 Task 名称或 YAML 顺序猜测。没有依赖的 Task 可以并行；`runAfter` 表达控制依赖，Result 引用表达数据依赖。失败时，默认下游任务是否继续取决于依赖和条件；清理、通知、状态采集等收尾动作可放在 `finally`，但仍需考虑取消、超时以及收尾动作自身失败。

生产设计还要保证可重放与隔离：Task 应声明清晰输入输出，不依赖全局固定目录；每次 PipelineRun 应使用独立目录或独立卷；缓存与源码分离；镜像以 digest 和 provenance 对账；为 TaskRun/PipelineRun 设置超时、资源、重试和观测；ServiceAccount 权限按 Task 收敛。这样才能把“YAML 能跑”提升为可复用、可审计、可并发的流水线。

## 简短回答

`Task` 和 `Pipeline` 是声明，`TaskRun` 和 `PipelineRun` 是一次实际运行。PipelineRun 绑定参数、工作区和身份，控制器按 Pipeline DAG 创建 TaskRun，TaskRun 再通过 Pod 执行 Steps。

Params 传调用输入，Results 传 commit SHA、digest 等小型结果，Workspaces 传源码或其他文件。依赖用 `runAfter` 或 Result 引用表达，清理与通知可放 `finally`。生产上要额外处理每次运行的目录隔离、Secret 最小权限、超时、结果审计和失败收尾。

## 实战场景

团队要把 clone、测试、构建、签名、推送和通知拆成 Tekton Tasks。设计时应让 revision 作为 Param 输入，源码通过每次运行独占的 Workspace 共享，commit SHA 与镜像 digest 通过 Results 传递，签名任务依赖构建结果，通知和证据归档放入 `finally`。如果多个 PipelineRun 共用 PVC，则必须为每次运行配置唯一目录，并把缓存与源码隔离，避免跨运行污染。

## 常见追问

### 追问 1：为什么不把所有内容都放到 Workspace？

Workspace 适合文件，但会引入存储生命周期、访问模式、并发和清理问题。commit SHA、digest 等小值用 Results 更清晰，还能形成数据依赖；配置输入用 Params 更易审计。按数据类型分层，契约更明确。

### 追问 2：`runAfter` 和 Result 引用有什么区别？

`runAfter` 只表达控制顺序；引用前序 Task 的 Result 既表达数据消费，也使后序 Task 必须等待结果产生。如果只是顺序要求，不应伪造 Result；如果需要数据，则应显式声明 Result 契约。

### 追问 3：`finally` 是否一定会成功执行？

它用于在主任务结束后安排收尾，但不能假设绝对成功。取消、整体超时、集群故障、权限或收尾 Task 自身错误都会影响结果，因此关键证据还应有外部持久化和告警兜底。

## 易错点

- 把 PipelineRun 当作静态模板，或认为 Task 自己就会创建长期服务。
- 用 Param 传 Secret，或用 Result 传大文件。
- 认为 YAML 书写顺序就是执行顺序。
- 多个运行挂载同一可写目录却没有运行级隔离。
- 只配置重试，不考虑非幂等 Step 重复执行的副作用。

## 相关命令 / 配置 / 示例

```bash
kubectl get pipelinerun,taskrun -n <namespace>
kubectl describe pipelinerun <run-name> -n <namespace>
kubectl get taskrun -n <namespace> -l tekton.dev/pipelineRun=<run-name>
```

```yaml
apiVersion: tekton.dev/v1
kind: Pipeline
metadata:
  name: build-image
spec:
  params:
    - name: revision
      type: string
  workspaces:
    - name: source
  tasks:
    - name: clone
      taskRef:
        name: git-clone
      workspaces:
        - name: output
          workspace: source
    - name: build
      runAfter: [clone]
      taskRef:
        name: build-image
      workspaces:
        - name: source
          workspace: source
  finally:
    - name: notify
      taskRef:
        name: notify
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：流程 / 状态变化 / 调度决策
- 动画说明：展示 PipelineRun 解析 Pipeline、按 DAG 创建多个 TaskRun、Pod Steps 顺序执行、Result 驱动后续 Task 以及 finally 收尾的状态链。
