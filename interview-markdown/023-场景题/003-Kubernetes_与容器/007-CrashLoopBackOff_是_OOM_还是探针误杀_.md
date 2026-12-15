# CrashLoopBackOff 是 OOM 还是探针误杀？

# 题目：CrashLoopBackOff 是 OOM 还是探针误杀？

## 使用说明

一个 Java 服务的 Pod 内存 limit 为 1.5GiB，启动探针和 liveness 探针共用一个会访问数据库的端点。Pod 每 4 分钟重启一次，部分实例退出码为 137，部分实例的日志在探针失败后中断。已知数据库偶发延迟 3 秒，容器 memory working set 高峰 1.45GiB，节点没有系统 OOM。回答重点不是罗列 CrashLoopBackOff 的原因，而是用退出码、OOM 证据和探针时间线区分 cgroup OOM 与探针误杀两类杀死路径，再在不能一概调大 limit、不能关闭探针的约束下分别修复。

题目中的重启周期、内存值、延迟与失败副本数是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：K8s CrashLoopBackOff 与 OOM/探针误杀判定
- 难度：中级
- 高频程度：高
- 适合岗位：Kubernetes 平台工程师 / SRE / 运维工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"cgroup OOM、liveness 依赖过重、启动预算不足、GC/冷启动放大"等多个假设，用退出码、OOM 记录与探针时间线交叉验证，并在"不能一概调大 limit 或关闭探针、需保持故障检测"的约束下完成止损与恢复验证。

## 面试官考察点

- 是否知道退出码 137（128+9）只是 SIGKILL 的编码，cgroup OOM 杀进程与 liveness 探针失败触发 kubelet 杀死容器都会得到 137，不能只凭退出码定性。
- 是否能区分 cgroup OOM（内核 OOM killer，与 memory limit 有关）与探针误杀（kubelet 按探针语义重启），并用 kubelet/节点事件、OOMKilled 原因和日志中断位置做交叉验证。
- 是否具备在保持故障检测能力的约束下，先稳定实例、再分别修内存与探针语义的处置顺序与恢复验证能力。

## 回答思路

1. 先确认影响面和紧急程度：5/12 个失败副本的分布与重启周期，判断是实例级问题还是发布相关。
2. 建立多个可证伪假设：cgroup OOM、liveness 依赖过重（探针端点访问数据库）、启动预算不足、GC/冷启动放大内存峰值。
3. 按"低成本且高解释力"优先取证：先看 lastState 的 terminated reason 与节点 OOM 记录，再对齐探针失败事件与日志中断点。
4. 在线止损：暂停继续发布，先把内存余量波动造成的 OOM 与探针误杀分离开。
5. 定向处置：内存侧校准 limit 与 JVM 堆配置；探针侧拆分依赖、设置启动预算。
6. 验证恢复并给出防复发措施：观察一个完整高峰窗口，无 137、无探针重启，业务成功率恢复。

## 标准答案

结论：这两类现象极可能同时存在——部分副本是被 cgroup OOM 杀死（memory working set 1.45GiB 距 1.5GiB limit 仅约 50MiB 余量，波动即触发内核 OOM killer），部分副本是被 liveness 探针误杀（探针端点访问数据库，数据库偶发慢 3 秒，超过探针超时预算即判定失败，kubelet 连续失败后重启容器）。两者都会产生退出码 137，所以必须先取证分流，再分别处置，不能统一"调大 limit"或统一"关探针"。

### 1. 原理：两条杀死路径为什么都表现为 137

退出码 137 = 128 + 9（SIGKILL），它只说明进程被强杀，不说明谁杀的：

- cgroup OOM：容器内存用量超过 limit 时，内核 OOM killer 选择该 cgroup 内进程直接 SIGKILL。判定证据是 Pod `lastState.terminated.reason == OOMKilled`、节点 kubelet 日志或系统日志里的 `Killed container`/oom-killer 记录，以及内存时序曲线在重启前触及 limit。
- 探针误杀：liveness 探针连续失败达到 failureThreshold 后，kubelet 对容器执行 SIGKILL 并重启。判定证据是探针失败事件发生在日志中断之前、重启前无内存触顶、lastState 的 exitCode 同样为 137 但 reason 不是 OOMKilled。

本题的关键陷阱：启动探针和 liveness 共用同一个访问数据库的端点。这意味着探针健康度与数据库延迟耦合：DB 偶发慢 3 秒期间，探针超时，kubelet 在"应用其实还活着"的情况下把它杀了。这属于 liveness 依赖过重，不是应用故障。

### 2. 取证：按优先级分流

第一优先：按 Pod 分组看 `kubectl describe pod` 的 `lastState.terminated`：`reason: OOMKilled` 的实例归入 OOM 假设，`exitCode: 137` 但 reason 为 Error/ContainerCannotRun 且前面有探针失败事件的归入探针假设。

第二优先：验证 OOM 时间线：把 `memory working set`（1.45GiB）与 limit（1.5GiB）曲线对齐重启时刻；若重启前内存贴近 limit 且随后中断，指向 OOM；若重启前内存平稳但探针事件在先，指向探针。

第三优先：验证探针时间线：查看探针失败事件（Events 里的 Unhealthy）与容器日志中断点的先后顺序；确认 DB 慢查询时段与探针失败时段重叠；核对探针参数（timeoutSeconds、periodSeconds、failureThreshold、initialDelaySeconds/startupProbe 是否存在）。

### 3. 止损：先稳定实例

在"不能一概调大 limit、不能关闭探针，需保持故障检测"的约束下：

- 暂停继续滚动发布，控制失败副本不再扩散；
- 将 liveness 临时切到本地轻量端点（如进程存活检查），readiness 保留依赖数据库的端点——先恢复"探针误杀"这个可直接止血的因素，同时不丢失故障检测；
- 对 OOM 侧，若确认 5/12 中某几个实例接近 limit，先评估节点容量与 JVM 配置再决定是否调 limit，而不是一概调大。

### 4. 处置：按证据分两条线修

内存侧：

- 核对 JVM 的 `-Xmx`、元空间与直接内存之和是否与 1.5GiB limit 匹配；1.45GiB working set 说明 JVM 配置与 cgroup limit 没有留出合理余量；
- 校准 limit 前先确认节点剩余容量和调度余量；若 limit 合理而峰值波动来自 GC/冷启动，优先修 GC 参数、堆配置和启动预热，而不是放大 limit；
- 为启动期突发内存设置合理的 startupProbe 与启动窗口，避免冷启动阶段被 OOM 或探针双重打击。

探针侧：

- 拆分语义：readiness 可以检查依赖（数据库/缓存），liveness 必须只检查进程自身存活，避免把下游抖动放大成实例重启；
- 为启动阶段单独配置 startupProbe（如 60 秒起步预算，需按冷启动实测设置），在 startup 成功前 liveness 不生效；
- 数据库偶发慢 3 秒属于依赖性能抖动，不应通过无限调大探针 timeout 掩盖，应治理 DB 侧慢查询或让探针解耦。

### 5. 恢复验证与防复发

验证：重启周期从 4 分钟恢复到基线（无重启）；12 个副本全部 Ready 且稳定；退出码 137 与探针失败事件归零；业务成功率与依赖健康度恢复；至少观察一个完整高峰窗口（覆盖内存峰值与 DB 慢时段）。

防复发：把 liveness/readiness/startup 探针的语义基线化并纳入发布评审；为内存使用率（相对 limit 的余量）建立告警；JVM 与容器 limit 对齐检查纳入镜像构建检查；DB 慢查询与探针失败事件做关联告警。

直接原因/根因/放大因素：直接原因对 OOM 副本是 cgroup 内存触顶被杀，对探针副本是 liveness 依赖 DB 导致的误杀；根因是 JVM 内存配置与 limit 不匹配 + 探针语义设计错误（liveness 依赖过重）；放大因素是两类问题共用同一个探针端点，使两个独立故障互相干扰排查。

## 简短回答

137 只说明进程被 SIGKILL，OOM 杀和探针误杀都会是 137，所以先分流证据。我按实例分组看 `kubectl describe pod` 的 lastState：`reason: OOMKilled` 且重启前 memory working set 贴近 1.5GiB limit 的归 OOM；有探针 Unhealthy 事件在先、日志随后中断、内存平稳的归探针误杀。

这个场景里两个因素可能都存在：working set 1.45/1.5GiB 余量太小，波动即 OOM；而启动探针和 liveness 共用访问数据库的端点，DB 偶发慢 3 秒就会让探针超时误杀。止损先把 liveness 切到本地轻量端点、暂停发布；处置上内存侧核对 JVM 堆与 limit 匹配，探针侧把 liveness 与依赖解耦并加 startupProbe。不能一概调大 limit 或关探针。验证以重启归零、12 副本稳定、观察一个完整高峰窗口为准。

## 实战场景

### 环境

- Java 服务 Deployment，12 个副本，容器内存 limit 为 1.5GiB（模拟构造值）。
- 启动探针与 liveness 探针共用一个会访问数据库的 HTTP 端点（模拟构造值，制造依赖耦合）。
- 节点没有系统 OOM，镜像与配置可用（模拟构造值，排除节点级与配置类原因）。

### 异常现象

- Pod 每 4 分钟重启一次（模拟构造值，用于衡量可复现性与时间线）。
- 部分实例退出码 137（模拟构造值，SIGKILL 编码，但杀死者未知）。
- 部分实例日志在探针失败事件后中断（模拟构造值，指向探针误杀路径）。

### 已知条件

- 数据库偶发慢 3 秒（模拟构造值，与探针超时窗口重叠）。
- 容器 memory working set 高峰 1.45GiB（模拟构造值，距 1.5GiB limit 仅约 50MiB 余量）。
- 失败副本数为 5/12（模拟构造值，限定影响范围）。

### 排除条件

- 节点没有系统 OOM（模拟构造值，排除节点内存耗尽）。
- 镜像与配置可用（模拟构造值，排除镜像与配置错误）。

### 业务约束

- 不能一概调大 limit（避免无证据的容量放大）。
- 不能关闭探针（必须保持故障检测能力）。
- 服务在高峰期有在线流量，需要在不中断的前提下稳定实例。

### 要求做出的处理判断

请说明如何分流 OOM 与探针误杀两类杀死路径，如何在不调大 limit、不关探针的约束下先稳定实例，再分别修复内存与探针语义，以及如何验证恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 重启周期 4 分钟 | 模拟构造值 | 衡量可复现性，用于对齐 OOM/探针时间线。 |
| memory working set 1.45/1.5GiB | 模拟构造值 | 提示 cgroup 余量过小，是 OOM 假设的核心证据。 |
| 数据库延迟 3 秒 | 模拟构造值 | 与探针超时窗口重叠，支撑 liveness 依赖过重假设。 |
| 失败副本 5/12 | 模拟构造值 | 限定影响范围，判断止损与发布决策。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的探针参数、JVM 配置、节点容量与业务 SLO 为准。

## 常见追问

### 追问 1：探针默认参数是多少，能直接用来推断吗？

不能直接套。探针默认值（如 periodSeconds、failureThreshold、timeoutSeconds）与 K8s 版本和 kubelet 配置有关，生产环境经常被显式覆盖。面试中应说明先 `kubectl get pod -o yaml` 读实际探针配置，再用"timeout×failureThreshold 以内连续失败才会重启"的语义去对齐时间线，而不是背默认数字。

### 追问 2：为什么 liveness 探针不适合检查数据库依赖？

liveness 的目的是判断"进程是否值得被重启"，下游依赖抖动不代表进程不可恢复，重启反而让所有实例同时陷入冷启动，放大故障。数据库健康应由 readiness 承担（决定是否接流量），或由监控告警体现，不让 kubelet 因为 DB 慢而杀容器。

### 追问 3：调大 limit 之前必须先确认什么？

先确认三点：内存峰值是否真的是合理业务需求（而非泄漏或 GC 问题）；节点是否有足够可分配容量容纳放大后的 request/limit；以及调度余量会不会被其他工作负载挤占。只看"重启归零"就调大 limit，会把问题转嫁给节点容量。

### 追问 4：startupProbe 能同时解决 OOM 和探针误杀吗？

不能解决 OOM，只能解决启动阶段的探针误杀。startupProbe 给冷启动留出预算（期间 liveness 不生效），但对运行期内存触顶无效；而且 startupProbe 预算不能无限放大，否则会掩盖真正起不来的故障。两类问题要分开处置。

## 易错点

- 看到退出码 137 就下"OOM"结论，忽略 liveness 误杀同样产生 137，缺少对 OOMKilled reason 与探针事件的交叉验证。
- 启动探针与 liveness 共用依赖数据库的端点，把依赖抖动放大成实例重启，却不拆探针语义。
- 为了快速恢复一律调大 limit 或直接关闭探针，无证据放大容量或丧失故障检测。
- 只按"不再重启"验证恢复，不覆盖内存峰值与 DB 慢时段，遗漏复发窗口。

## 相关命令 / 配置 / 示例

```bash
# 按实例分组看终止原因（先分流 OOM 与探针）
kubectl get pod <pod> -n <namespace> -o json | jq '.status.containerStatuses[0].lastState'
kubectl describe pod <pod> -n <namespace> | grep -A5 "Last State"

# 查看探针失败事件与重启时间线
kubectl get events -n <namespace> --field-selector reason=Unhealthy --sort-by=.lastTimestamp
kubectl get pod <pod> -n <namespace> -o yaml | grep -A12 "livenessProbe\|startupProbe"

# 查看当前探针配置与重启次数
kubectl get pod <pod> -n <namespace> -o jsonpath='{.spec.containers[0].livenessProbe}{"\n"}'
kubectl get pod <pod> -n <namespace> -o jsonpath='{.status.containerStatuses[0].restartCount}{"\n"}'
```

```yaml
# 探针语义拆分示例：liveness 只查本地存活，readiness 查依赖，startup 管启动预算
# 具体参数必须按版本与冷启动实测设置，不是通用阈值
spec:
  containers:
    - name: app
      startupProbe:
        httpGet:
          path: /healthz/startup
          port: 8080
        failureThreshold: 30
        periodSeconds: 2
      livenessProbe:
        httpGet:
          path: /healthz/live
          port: 8080
        failureThreshold: 3
        periodSeconds: 10
      readinessProbe:
        httpGet:
          path: /healthz/ready
          port: 8080
        failureThreshold: 3
        periodSeconds: 5
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程 / 故障恢复
- 动画说明：可以对比两条杀死路径的状态链："内存触顶 → cgroup OOM killer → 137 重启" 与 "DB 慢 3 秒 → 探针超时 → kubelet 判定失败 → SIGKILL → 137 重启"，并展示 OOMKilled reason 与探针事件如何分流。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
