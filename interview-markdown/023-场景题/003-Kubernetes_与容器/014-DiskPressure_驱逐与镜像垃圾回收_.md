# DiskPressure 驱逐与镜像垃圾回收？

# 题目：DiskPressure 驱逐与镜像垃圾回收？

## 使用说明

某节点同时运行构建和业务 Pod，容器镜像与 emptyDir 共用根盘；节点触发 DiskPressure，8 个 BestEffort Pod 被驱逐，新 Pod 调度失败。已知 imagefs 使用 94%，存在大量未使用镜像和一个 120GiB 的 emptyDir。回答重点不是背驱逐阈值，而是区分"镜像垃圾回收为什么不生效"与"emptyDir 无限制增长"两个来源，在"不能直接删除运行容器数据、需先恢复节点容量并保护关键 Pod"的约束下确认驱逐信号与目录占用，隔离构建、清理可回收内容并设置 ephemeral request/limit。

题目中的 imagefs 使用率、被驱逐 Pod 数、emptyDir 大小与回收目标是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：K8s DiskPressure 驱逐与镜像垃圾回收
- 难度：中级
- 高频程度：中
- 适合岗位：Kubernetes 平台工程师 / SRE / 运维工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"镜像垃圾回收阈值、emptyDir 无限制、构建与业务共用节点"等多个假设，独立确定证据优先级，并在"不能直接删除运行容器数据"的约束下完成隔离构建、清理与容量恢复验证。

## 面试官考察点

- 是否理解 DiskPressure 与 imagefs/nodefs 驱逐阈值的区分，以及驱逐顺序（BestEffort 优先）背后的 QoS 机制。
- 是否能区分镜像垃圾回收失效与 emptyDir 无限制增长两类容量来源，并分别处置。
- 是否知道 emptyDir 默认无配额，需用 ephemeral-storage 的 request/limit 约束。
- 是否具备在"不能删运行容器数据"约束下先隔离构建、再清理、最后验证恢复的能力。

## 回答思路

1. 先确认影响面：8 个 BestEffort Pod 被驱逐、新 Pod 调度失败，判断是节点级容量问题而非单个应用故障。
2. 建立可证伪假设：镜像垃圾回收阈值未触发或失效、emptyDir 无限制增长、构建与业务共用节点放大容量竞争。
3. 取证：节点 DiskPressure 条件与驱逐事件、imagefs/nodefs 使用率、大目录归属。
4. 止损：隔离构建任务、暂停新调度，先恢复节点容量。
5. 处置：清理可回收内容（未使用镜像、构建缓存），为 emptyDir 设置配额，验证节点恢复。
6. 防复发：构建与业务分层、ephemeral 配额治理、容量告警。

## 标准答案

结论：这是节点 imagefs 容量耗尽触发的驱逐，来源有两个：大量未使用镜像占住空间，以及一个 120GiB 的 emptyDir 无限制增长；两者共用根盘，叠加后把 imagefs 推到 94%，触发 DiskPressure。kubelet 按 QoS 优先驱逐 BestEffort Pod（本题 8 个），节点标记 DiskPressure 后新 Pod 不再被调度。镜像垃圾回收没有把空间收回来，说明要么使用率还没回到低水位线、要么大量"未使用"镜像与构建缓存未被判定为可回收。

### 1. 原理：DiskPressure 与驱逐机制

- kubelet 对 nodefs（容器日志、emptyDir 等）与 imagefs（镜像层）分别维护驱逐阈值，低于阈值时设置 DiskPressure 条件（NEEDS_VERIFY：默认阈值与水位线随版本变化）；
- DiskPressure 期间节点不可调度，已运行 Pod 按 QoS 顺序驱逐：BestEffort → Burstable → Guaranteed，且优先驱逐超用者；
- 镜像垃圾回收在 imagefs 超过高水位时启动，回收到低水位为止；正在被容器引用的镜像不回收，构建缓存类内容可能不被镜像 GC 覆盖；
- emptyDir 默认不设大小上限，写入无限制，是"看不见的容量黑洞"。

### 2. 取证：确认信号与占用

第一优先：节点状态——`kubectl describe node` 的 Conditions（DiskPressure=True）与驱逐事件，确认 8 个 BestEffort Pod 被驱逐的直接原因（模拟构造值：业务 PVC 空间正常、磁盘硬件无错误，排除设备故障）。

第二优先：容量归属——imagefs 94%（模拟构造值）与 nodefs 分开看；`du` 定位大目录：120GiB emptyDir 挂在哪个 Pod、构建缓存与未使用镜像各占多少。

第三优先：镜像 GC 是否失效——镜像清单中"未被引用"的量、高/低水位配置，判断是"没到回收条件"还是"GC 不会处理这些内容"。

### 3. 止损：先隔离再清理

在"不能直接删除运行容器数据、需先恢复节点容量并保护关键 Pod"约束下：

- 暂停该节点上的构建任务（构建是临时内容主要制造者），隔离到专用节点或限流；
- 对超用 emptyDir 的 Pod 做受控处理：先停写/摘流，确认无在途关键数据后再清空临时文件，不直接 rm 运行中的容器数据；
- 必要时先驱逐或迁移非关键工作负载腾出空间，保护关键业务 Pod；
- 不做"整节点重置/重启"这类高爆炸半径操作，除非证据指向文件系统损坏（本题已排除）。

### 4. 处置：清理与约束

1. 清理可回收内容：删除未被引用的镜像与构建缓存（按 GC 与镜像仓库策略），回收目标为 imagefs 降到 75% 以下（模拟构造值，作为本题恢复线）；
2. 给 emptyDir 制造者设置 ephemeral-storage 的 request/limit（模拟构造值：120GiB 说明需要显式配额），让超用成为可驱逐与可监控的明确行为；
3. 评估构建与业务分层：构建使用独立节点池或独立镜像存储，避免与业务共享根盘；
4. 核对驱逐阈值与水位线配置与容量规划匹配，避免再次触发。

### 5. 恢复验证与防复发

验证：DiskPressure 条件清除、节点重新可调度；8 个被驱逐 Pod 中关键部分恢复且状态健康；imagefs 使用率稳定低于恢复线；观察一个完整高峰或构建窗口。

直接原因：镜像 + 120GiB emptyDir 撑满 imagefs 触发驱逐。根因：emptyDir 无配额约束、构建与业务共用节点、镜像回收无水位监控。放大因素：无容量告警、BestEffort 负载无预期、GC 与业务需求不匹配。防复发：ephemeral request/limit 基线、构建节点隔离、imagefs 使用率告警、驱逐事件演练。

## 简短回答

这是节点 imagefs 被撑满的驱逐事故，两个来源叠加：一堆未使用镜像 + 一个 120GiB 的 emptyDir，都压在根盘上，imagefs 到 94% 触发 DiskPressure，kubelet 按 QoS 先把 8 个 BestEffort Pod 驱逐，节点不可调度后新 Pod 也进不来。镜像 GC 没救回来，要么没到低水位，要么那些内容（构建缓存等）GC 本来就不回收。

先取证：看节点 DiskPressure 条件和驱逐事件，du 定位 120GiB 到底挂在哪个 Pod、镜像和缓存各占多少。止损：暂停构建、摘流超用 Pod，先腾空间保护关键业务，不直接删运行容器数据。处置：删未使用镜像和构建缓存，目标 imagefs 降到 75% 以下；给 emptyDir 制造者配 ephemeral-storage 的 limit；构建挪到独立节点。最后验证 DiskPressure 清除、关键 Pod 恢复，补容量告警和配额治理。

## 实战场景

### 环境

- 某节点同时运行构建和业务 Pod（模拟构造值，构成容量竞争场景）。
- 容器镜像与 emptyDir 共用根盘（模拟构造值，决定 imagefs 与 nodefs 互相挤占）。

### 异常现象

- 节点触发 DiskPressure（模拟构造值，核心症状）。
- 8 个 BestEffort Pod 被驱逐（模拟构造值，衡量影响面，对应 QoS 驱逐顺序）。
- 新 Pod 调度失败（模拟构造值，衡量容量封锁的后果）。

### 已知条件

- imagefs 使用率 94%（模拟构造值，接近驱逐触发条件）。
- 存在大量未使用镜像（模拟构造值，构成可回收容量来源之一）。
- 存在一个 120GiB 的 emptyDir（模拟构造值，构成无上限增长来源）。
- 回收目标为 imagefs 低于 75%（模拟构造值，定义恢复线）。

### 排除条件

- 业务 PVC 空间正常（模拟构造值，排除持久卷容量问题）。
- 磁盘硬件无错误（模拟构造值，排除设备故障）。

### 业务约束

- 不能直接删除运行容器数据（模拟构造值，约束清理范围与顺序）。
- 需先恢复节点容量并保护关键 Pod（模拟构造值，定义止损优先级）。

### 要求做出的处理判断

请说明如何确认驱逐信号与目录占用，如何隔离构建、清理可回收内容，并为 emptyDir 设置 ephemeral request/limit，以及如何验证恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| imagefs 94% | 模拟构造值 | 触发压力判断，决定清理优先级。 |
| 被驱逐 Pod 8 个 | 模拟构造值 | 衡量影响面，与 QoS 驱逐顺序相互印证。 |
| emptyDir 120GiB | 模拟构造值 | 定位主要无约束来源，决定是否加 ephemeral 配额。 |
| 回收目标低于 75% | 模拟构造值 | 定义恢复线，验证处置效果。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的 kubelet 驱逐配置、容器运行时版本与业务容量规划为准。

## 常见追问

### 追问 1：镜像垃圾回收为什么没把 94% 收回来？

镜像 GC 有触发水位与回收水位的设计：超过高水位才开始回收，回收到低水位即停；同时"未使用"的判定依赖镜像是否被容器引用，构建缓存、临时层等可能不在 GC 回收范围内。94% 说明要么高水位配置下 GC 还没来得及回收到低水位，要么大头（如 120GiB 的 emptyDir）根本不是镜像，GC 管不着。所以要 du 定位，而不是假设 GC 会解决一切。

### 追问 2：BestEffort 先被驱逐是必然的吗？

是设计倾向不是必然保证：kubelet 驱逐按 QoS 顺序（BestEffort 最先），但在同 QoS 内还看实际用量，且驱逐顺序与"谁超用"相关。本题 8 个 BestEffort 全被驱逐，说明节点没有更低优先级的对象可牺牲。这也提示：关键业务如果也是 BestEffort，在容量紧张时会先于 Burstable/Guaranteed 被清掉，所以生产上关键 Pod 应显式声明资源并分级。

### 追问 3：给 emptyDir 加 ephemeral-storage limit 后，超用会发生什么？

写超限时 Pod 会被标记驱逐（由于超过 ephemeral 存储限制），这是把"无约束增长"变成"受控、可观测、可治理"的行为：超用成为明确事件而不是悄悄撑满节点。但要小心：写入接近 limit 时容器可能先被终止或写失败（NEEDS_VERIFY：具体触发行为随 K8s 与运行时版本变化），所以 limit 要按业务峰值留余量，并配合监控。

### 追问 4：为什么不直接把驱逐阈值调高或把镜像都删掉？

调高驱逐阈值等于让节点更晚报警，镜像删除只解决一部分来源（本题还有 120GiB emptyDir 与构建缓存）。两者都是"缓解症状"：不约束 emptyDir、不隔离构建，空间很快又被吃回去。正确路径是配额化 + 分层 + 监控，阈值与镜像保留策略按版本与业务验证后设置。

## 易错点

- 看到 DiskPressure 就删镜像，忽略 emptyDir 与构建缓存这些 GC 管不到的大头。
- 直接 rm 运行中容器的数据或整节点清理，违反"保护关键 Pod"约束且可能造成数据丢失。
- 只恢复容量不设 ephemeral 配额，问题会在下一个构建周期复发。
- 不区分 nodefs 与 imagefs，把日志盘和镜像盘问题混在一起排查。
- 恢复验证只看"能调度新 Pod"，不确认 DiskPressure 条件清除与 imagefs 稳定低于恢复线。

## 相关命令 / 配置 / 示例

```bash
# 查看节点 DiskPressure 条件与驱逐事件
kubectl describe node <node> | grep -A15 "Conditions"
kubectl get events -A --sort-by=.lastTimestamp | grep -iE "evict|pressure|BestEffort"

# 定位容量归属（按运行时选择命令）
df -h
du -sh /var/lib/containers/* 2>/dev/null
crictl images | sort -k5 -h | tail -20

# 查看镜像垃圾回收水位（kubelet 配置）
kubelet --version
cat /var/lib/kubelet/config.yaml 2>/dev/null | grep -i imageGC
```

```yaml
# Pod 示例：为 emptyDir 设置 ephemeral 配额（按业务峰值留余量）
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  containers:
    - name: app
      image: <image>
      resources:
        requests:
          ephemeral-storage: 10Gi
        limits:
          ephemeral-storage: 20Gi
```

NEEDS_VERIFY：kubelet 驱逐阈值、镜像 GC 高低水位与 ephemeral 超限触发行为随 K8s 与容器运行时版本变化，落地前按实际版本核实。

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 故障恢复 / 其他
- 动画说明：可以展示"镜像与 120GiB emptyDir 共用根盘 → imagefs 到 94% → DiskPressure → 按 QoS 驱逐 8 个 BestEffort Pod → 清理镜像与构建缓存 → 设置 ephemeral 配额 → 节点恢复可调度"的状态链。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
