# NUMA 远端内存让双路主机性能不稳定？

# 题目：NUMA 远端内存让双路主机性能不稳定？

## 使用说明

一台双路主机共 2 个 NUMA 节点，服务多实例部署、线程绑定在 node0，正常 P99 约 40ms；部分实例延迟高、P99 从 40ms 升到 260ms，CPU 与内存总量都不高，numastat 显示慢实例 remote 访问约 68%，大部分页落在 node1，node0 空闲仅 6GiB、node1 空闲 70GiB。回答重点不是背诵 NUMA 名词，而是先验证 cpuset 只绑了 cpus 没绑 mems，再单实例同绑 CPU+内存试点，同时保证不改 BIOS、不同时重启全部实例。

题目中的 remote 访问比例 68%、P99 40ms → 260ms、node0 空闲 6GiB 和 node1 空闲 70GiB 是为形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.linux-system，Linux 与系统）
- 技术主题：NUMA 架构下的内存放置与亲和性排障（numastat / cpuset）
- 难度：高级
- 高频程度：中
- 适合岗位：运维 / SRE / 数据库运维 / 平台工程师
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：现象具有局部性（部分实例慢、整体指标正常），候选人必须理解 NUMA 拓扑、内存分配策略（local/绑定）与运行时亲和性的分离，用 numastat 与 cpuset 证据验证线程和内存的错位，并在不能先动 BIOS/整机的约束下设计单实例迁移试点，同时评估跨节点内存与内核内存迁移的代价。

## 面试官考察点

- 是否理解 NUMA 下本地内存与远端内存的访问延迟差异，以及 remote ratio 对性能的影响。
- 是否能区分“线程绑在 node0”与“内存落在 node1”的错位来源：cpuset.cpus 与 cpuset.mems 的分离、进程启动位置、内存分配策略。
- 是否能从 numastat -p、/proc/PID/numa_maps、cgroup cpuset 接口建立证据链。
- 是否能理解为什么不先动 BIOS：爆炸半径大、且问题可能只是运行时绑定配置。
- 是否具备单实例迁移试点（CPU+memory 同时绑定）与验证 remote ratio、吞吐恢复的完整方案。

## 回答思路

1. 先确认影响面：哪些实例慢、是否与实例所在的 NUMA 节点相关、延迟差异是否稳定可复现。
2. 用 numastat 建立节点级画像：node0/node1 的分配与空闲分布，确认内存放置错位。
3. 用 numastat -p 与 /proc/PID/numa_maps 定位线程与内存的错位：线程固定在 node0，但多数页落在 node1。
4. 检查 cgroup cpuset（cpuset.cpus / cpuset.mems）与 taskset 配置，找出错位的配置来源。
5. 单实例试点迁移：同时绑定 CPU 与内存到同节点，验证 remote ratio 下降与 P99 恢复，再灰度推广。

## 标准答案

双路主机上同一服务部分实例延迟高、部分正常，而 CPU 与内存总量都不高，这类“局部性差异”首先要怀疑 NUMA 内存放置：跨节点访问远端内存会带来更高的访存延迟和带宽竞争，尤其在内存密集型服务上会直接体现在 P99 上。

### 1. 先确认影响面和紧急程度

我会先确认慢实例是否集中在某个节点、延迟差异是否稳定，并采集节点级视图：`numactl --hardware` 看拓扑、`numastat` 看各节点分配与空闲、`numastat -p <PID>` 看目标进程的 numa_hit/numa_miss/foreign 比例。若 slow 实例的 remote 访问比例高达 68%，而 fast 实例很低，基本可以锁定是内存放置问题。

### 2. 建立多个可证伪假设

第一类假设是线程与内存的亲和性错位：线程被绑定在 node0 的 CPU 上（taskset 或 cpuset.cpus），但内存页大量落在 node1。可能来源：进程启动时未被绑核，先被调度到 node1 并按默认 local 策略把页分配到 node1，之后才被 taskset 绑到 node0；或 cpuset 只设置了 cpus 没有设置 mems。

第二类假设是 node0 内存不足导致分配回退。如果 node0 只剩 6GiB 空闲而 node1 有 70GiB，新分配会按 NUMA 回退策略落到 node1，进一步加剧 remote 访问。

第三类假设是内存分配策略配置问题：numa_balancing、mbind/mempolicy 或应用自身的分配策略导致页集中到单节点。

第四类假设是实例间负载不均：慢实例承担了更多数据分片，工作集本身更大。这需要对比各实例的工作集大小，而不是只看延迟。

### 3. 按风险、概率和验证成本排证据优先级

优先级排序：

1. numastat 与 numastat -p：零风险，直接给出 remote 比例与节点分布。
2. 检查 cgroup cpuset（cpuset.cpus / cpuset.mems）与 taskset -cp：零风险，定位配置来源。
3. /proc/PID/numa_maps 或 smaps 的页分布：确认具体映射落在哪个节点。
4. 对比慢实例与快实例的工作集大小和负载：排除负载不均假设。
5. 最后才做单实例迁移试点，这是唯一带服务影响的验证动作。

### 4. 获取能区分假设的证据

典型证据链是：`numastat -p <PID>` 显示慢实例的 numa_foreign 与 remote 访问比例 68%，快实例约 10%；`taskset -cp <PID>` 显示线程被固定在 node0 的 CPU 列表；`cat /proc/<PID>/numa_maps` 显示大量页落在 node1；cgroup 的 cpuset.mems 为空或与 cpuset.cpus 不一致；node0 空闲 6GiB、node1 空闲 70GiB，说明分配自然向 node1 倾斜。这组证据能同时排除负载不均（工作集相近）并锁定“线程在 node0、内存在 node1”的错位。

注意：remote 访问比例高只能证明存在远端访问，还需要与延迟时间线对齐，并排除“远端访问只是次要路径”的可能。

### 5. 在业务约束内止损或恢复

不能先改 BIOS：改 BIOS NUMA 策略（如节点交错）影响整机所有进程，爆炸半径大、可回退性差，且多数情况下问题只是运行时绑定配置。合理顺序是：

- 短期止损：把受影响实例的流量限流或迁移到健康实例，先压住业务影响。
- 单实例试点：对一个慢实例做迁移，重启时同时绑定 CPU 与内存到同节点——如果实例绑定 node0，则设置 cpuset.mems=0（或使用 numactl --cpunodebind=0 --membind=0 启动）；如果 node0 空闲内存不足（6GiB 不够工作集），则评估把实例整体迁到 node1（CPU+内存都绑 node1），而不是继续在 node0 上混绑。
- 配置修复：修正 cpuset 只绑 cpus 不绑 mems 的缺陷，统一由编排平台下发一致的 CPU+内存绑定。
- 若使用内核自动 NUMA balancing，检查其配置是否符合负载特征，而不是盲目开关。
- 迁移完成后对比试点实例的 remote 比例与 P99，确认有效后再灰度推广到其余慢实例。

### 6. 验证服务、数据和依赖恢复

- 试点实例 P99 从 260ms 回落到 40ms 基线附近，并持续观察一个完整业务周期。
- remote 访问比例从 68% 回落到与健康实例接近的水平。
- 节点内存分配恢复均衡，node0/node1 空闲不再出现单节点耗尽。
- 吞吐、错误率与数据一致性验证通过，没有因迁移试点造成请求丢失或下游抖动。

### 7. 区分直接原因、根因和放大因素

直接原因是应用线程运行在 node0，而大部分内存页位于 node1，导致远端访问比例高达 68%。根因是绑核配置只约束了 CPU 而没约束内存（cpuset.cpus 与 mems 分离，或先运行后绑核的顺序问题）。放大因素是 node0 空闲内存不足（6GiB）使新分配持续回退到 node1，进一步固化错位；以及缺少 per-instance 的 remote 比例监控，使问题长期不可见。

### 8. 防复发

- 编排层把 CPU 与内存绑定作为同一原子配置下发，禁止只绑其一。
- 监控 numastat 的 remote/foreign 比例并按实例告警，而不是只看节点总量。
- 为双路/多路主机建立 NUMA 容量模型：每个节点的内存配额与实例工作集匹配，避免单节点耗尽引发分配回退。
- 新实例启动顺序规范化：先设置 cpuset，再启动进程，避免“先落错节点再被绑核”。

## 简短回答

总量正常但部分实例慢，先怀疑 NUMA 放置。我会用 numastat -p 看 remote 比例：慢实例 68% 而快实例很低，就是典型的“线程在 node0、内存在 node1”错位。接着查 taskset 与 cgroup cpuset，通常会发现只绑了 cpus 没绑 mems，或者进程先落在 node1 后被绑到 node0。

不能先改 BIOS，那是全机爆炸半径。先限流止血，再选一个慢实例做试点：重启时同时绑定 CPU 与内存到同一节点（若 node0 空闲不够就整体迁到 node1），对比 remote 比例和 P99 确认有效后灰度推广。长期让编排层把 CPU+内存绑定原子化，并监控每个实例的 remote 比例防复发。

## 实战场景

### 环境

- 一台双路 Linux 主机，共 2 个 NUMA 节点（node0、node1）。
- 同一服务以多实例方式部署，实例通过 taskset 或 cgroup cpuset 绑定在 node0 的 CPU 上。
- 服务正常时 P99 延迟约 40ms。

### 异常现象

- 同一服务中部分实例延迟明显偏高，P99 从 40ms 升到 260ms，其余实例正常。
- CPU 使用率与内存总量都不高，无 OOM、无磁盘异常。
- numastat -p 显示慢实例的 remote 访问比例约 68%。

### 已知条件

- node0 空闲内存约 6GiB，node1 空闲内存约 70GiB。
- 慢实例的线程确认绑定在 node0，但 /proc/PID/numa_maps 显示大部分页落在 node1。
- cgroup cpuset 配置中设置了 cpuset.cpus=node0，未设置 cpuset.mems。
- 快实例的 remote 比例约 10%，工作集大小与慢实例相近。

### 排除条件

- 排除负载不均：慢实例与快实例的工作集和请求量相近。
- 排除磁盘与网络：延迟波动与 IO/网络指标不相关。
- 排除 CPU 争用：各实例 CPU 使用率均不高。

### 业务约束

- 不能先改 BIOS 或整机 NUMA 策略，影响面不可控。
- 不允许同时重启所有实例，只允许单实例试点迁移。
- 要求先验证亲和性和内存放置，再决定迁移方案。

### 要求做出的处理判断

请说明如何用证据确认线程与内存的 NUMA 错位；为什么只绑 CPU 不够；如何在单实例试点中同时绑定 CPU 与内存并验证恢复；以及长期如何防止错位复发。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 2 个 NUMA 节点 | 构造条件 | 定义拓扑，双路主机的基本假设。 |
| remote 访问比例 68% | 构造条件 | 直接证据：与健康实例约 10% 对比，锁定内存放置错位。 |
| P99 40ms → 260ms | 构造条件 | 业务影响指标，与 remote 比例一起用于试点前后对比。 |
| node0 空闲 6GiB / node1 空闲 70GiB | 构造条件 | 解释分配回退倾向，并影响试点方案选择（留在 node0 还是整体迁 node1）。 |
| cpuset.cpus 已设、cpuset.mems 未设 | 构造条件 | 指向错位的配置来源，区分“运行时绑核顺序”与“配置缺陷”两类根因。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的硬件拓扑、内核版本、监控口径、历史基线和业务 SLO 为准。

## 常见追问

### 追问 1：为什么线程绑了 node0，内存却跑到 node1？

绑核（cpuset.cpus / taskset）只约束线程运行在哪些 CPU 上，不约束内存页分配在哪个节点。内存分配默认策略是 local（分配在触发分配的 CPU 所在节点），但如果进程在绑核前先运行并被调度到 node1，页就按 local 落在 node1；或者 node0 空闲内存不足时，分配按回退策略落到 node1。所以“绑 CPU”与“内存放置”必须同时治理。

### 追问 2：node0 只剩 6GiB，试点实例应该绑哪里？

如果实例工作集超过 node0 的可用内存（6GiB），强行 membind=0 会导致分配失败或频繁回收，反而更糟。合理选择是把试点实例整体迁到 node1（CPU 和内存都绑 node1，利用 70GiB 空闲），保证同节点亲和。是否留在 node0 取决于工作集大小与节点余量的匹配，而不是“绑得越紧越好”。

### 追问 3：内核的 NUMA balancing 能自动解决吗？

自动 NUMA balancing 通过页迁移和任务迁移来缓解错位，但它是收敛性的、有开销的机制，不是配置缺陷的替代品。如果根因是 cpuset 只绑 cpus 不绑 mems，自动平衡可能在反复迁移中消耗额外开销，且收敛效果不稳定。正确顺序是先修正绑定配置，再评估是否需要保留自动平衡。

### 追问 4：为什么不能直接改 BIOS 的 NUMA 策略？

BIOS 级策略（如 node interleave）作用于整机所有进程：它会让所有内存分配跨节点交错，对本来亲和良好的服务反而是伤害，而且需要重启整机才能生效，可回退成本极高。当前问题是单个服务的绑定缺陷，整机级变更的爆炸半径与问题规模不匹配。

## 易错点

- 只绑 CPU 不绑内存，把“线程亲和”误当成“内存亲和”。
- 看到 CPU 和内存总量不高就排除 NUMA 问题，忽略局部性差异与远端访问延迟。
- 不做单实例试点就批量重启所有实例，或直接改 BIOS，爆炸半径失控。
- 忽略 node0 空闲不足的事实，强行 membind 到 node0 造成回收抖动。
- 只看节点总量，不看 per-process 的 numa_miss/foreign，无法定位是哪个实例错位。
- 把 NUMA balancing 当成万能药，不修根因的配置缺陷。

## 相关命令 / 配置 / 示例

```bash
# 查看 NUMA 拓扑与节点内存
numactl --hardware
numastat -m

# 查看进程的 NUMA 统计（numa_hit/numa_miss/foreign）
numastat -p <PID>

# 查看进程页在各节点的分布
cat /proc/<PID>/numa_maps | head

# 查看线程绑核情况
taskset -cp <PID>

# 查看 cgroup cpuset 配置（cgroup v2 路径以本机挂载结构为准）
cat /sys/fs/cgroup/<cgroup-path>/cpuset.cpus
cat /sys/fs/cgroup/<cgroup-path>/cpuset.mems
```

```bash
# 试点实例启动示例：CPU 与内存绑定到同一节点（以实际工作集与节点余量评估为准）
numactl --cpunodebind=0 --membind=0 <command>
# 若 node0 余量不足、node1 充足，则整体绑 node1
numactl --cpunodebind=1 --membind=1 <command>
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程
- 动画说明：可以展示“线程绑在 node0 → 内存页按 local 策略落在 node1 → 每次访问跨 QPI/UPI 链路 → 远端访问 68% → P99 升高 → 试点同时绑定 CPU+内存 → remote 比例回落”的状态链，并对比节点空闲内存对分配回退的影响。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
