# Swap 抖动让 CPU 空闲但延迟飙升？

# 题目：Swap 抖动让 CPU 空闲但延迟飙升？

## 使用说明

一台 128GiB RAM 的混合负载主机开启 Swap、swappiness 60，各容器配置了内存与 swap 限制，正常 P99 约 60ms；延迟周期性飙升、P99 从 60ms 升到 900ms，峰值时 si/so 达 2GiB/s，而 CPU 不高、available 内存仍有约 18GiB、swap used 持续上升。回答重点不是背诵 swappiness 名词，而是先按 VmSwap 定位换出主体，再区分工作集超限与回收策略问题，受控回收 swap，同时保证不立即 swapoff 造成内存冲击。

题目中的 RAM 总量 128GiB、available 18GiB、si/so 2GiB/s、P99 60ms → 900ms 和全局 swappiness 60 是为形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.linux-system，Linux 与系统）
- 技术主题：Linux 内存回收与 Swap 抖动排障（kswapd / swappiness / 工作集）
- 难度：高级
- 高频程度：中
- 适合岗位：运维 / SRE / 数据库运维 / 平台工程师
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：现象跨全局与 cgroup 两个层级（全局 available 充足但局部受限），候选人在不能立即 swapoff 的约束下，需要区分工作集超限、swappiness、容器限制和 NUMA 局部耗尽四类假设，并用逐进程/cgroup 证据定位后才允许受控回收 swap，涉及数据风险与爆炸半径评估。

## 面试官考察点

- 是否理解 Swap 抖动的本质：匿名页频繁换出换入导致的高 si/so 与延迟，而不是只看内存使用率。
- 是否能解释全局 available 有余量时仍可能发生换页（局部 cgroup 限制、NUMA 节点耗尽、回收策略）。
- 是否能区分全局 swappiness 与 cgroup 级 swap 控制的差异，并知道 swappiness 只是权重而不是开关。
- 是否能从 vmstat、PSI、/proc/PID/status 的 VmSwap、cgroup memory.stat 中建立逐进程的证据链。
- 是否理解直接 swapoff 的风险（换出页一次性拉回、内存冲击与 OOM），并设计受控回收方案。

## 回答思路

1. 先确认现象周期与时间线：si/so 高峰、延迟波动、业务高峰是否同步。
2. 用 vmstat、free、PSI 快速建立全局画像，确认是换页而不是 CPU 或 I/O 瓶颈。
3. 定位“谁在被换”：按 VmSwap 排序找进程、按 cgroup 找容器，判断是全局压力还是局部限制。
4. 区分四类假设：工作集超限、swappiness 过高、cgroup 内存限制、NUMA 局部耗尽。
5. 在不能立即 swapoff 的约束下，先限流或迁移受影响进程，再受控回收 swap 并逐项验证。

## 标准答案

主机 RAM 128GiB 还有 18GiB available，但 si/so 高达 2GiB/s，这说明系统正在做大量匿名页换入换出，而不是简单的内存不足。Swap 抖动会放大应用延迟：换入是同步的缺页路径，进程必须等页从磁盘读回才能继续执行，所以表现为 CPU 看似空闲、延迟却飙升。

### 1. 先确认影响面和紧急程度

我会先确认：延迟波动是周期性还是持续、影响哪些服务、是否与业务高峰或定时任务对齐；si/so 的高峰窗口是否与 P99 从 60ms 升到 900ms 的时间窗一致。同时看 vmstat 的 si/so、free 的 available 与 swap used、以及 /proc/pressure/memory 的 some/full，判断压力是全局还是局部。

### 2. 建立多个可证伪假设

第一类假设是工作集超过物理内存。某些进程的活跃页总量超过 RAM 余量，但全局 available 18GiB 说明整体还未耗尽，因此重点要看是哪个进程或哪组进程的工作集异常增长（例如发布后缓存预载、连接池膨胀）。

第二类假设是 swappiness 策略导致激进换出。swappiness 高（如 60 或更高）时内核在回收中更倾向换出匿名页而不是回收文件页，即使还有 page cache 可回收。这会表现为 swap used 增长但 available 仍有余量。

第三类假设是 cgroup 内存限制造成局部换页。容器平台为服务设置了 memory.max 或 swap 限制，某个 cgroup 在组内水位紧张时被迫换出，而全局视角看不到压力。需要按 cgroup 逐层检查 memory.stat 与 swap 计量。

第四类假设是 NUMA 局部耗尽。多 NUMA 节点下，某个节点内存紧张触发该节点回收和换页，而另一个节点空闲。需要看 numastat 的节点内存分布和进程 NUMA 亲和性。

第五类假设是应用行为变化。发布后工作集突然增大、mmap 大文件、或者错误地锁定了不该常驻的匿名内存。

### 3. 按风险、概率和验证成本排证据优先级

优先级排序：

1. vmstat/free 二次采样确认 si/so 与 swap 使用趋势——零风险。
2. 按 VmSwap 排序定位换出量最大的进程——直接指向责任主体。
3. 检查 cgroup 内存与 swap 计量（v2 的 memory.swap.current、memory.stat）——覆盖容器限制假设。
4. /proc/pressure/memory 与 PSI——佐证延迟来源是内存压力。
5. numastat 检查节点分布——覆盖 NUMA 假设，成本略高。

### 4. 获取能区分假设的证据

典型证据链是：swap used 持续上升，si/so 在业务周期内同步冲高；某几个进程的 VmSwap 合计占掉绝大部分 swap 使用；这些进程所在 cgroup 的 memory.max 相对其工作集过紧，或者全局 swappiness 明显高于基线；numastat 显示各节点内存使用严重不均衡（一个节点耗尽、另一个节点空闲）。这组证据可以把“工作集超限”或“策略激进”与“局部限制”区分开：如果换出集中在特定 cgroup 而全局 available 充足，主因是该 cgroup 的限制；如果换出分布在多个进程且全局内存趋紧，则主因是工作集总量。

### 5. 在业务约束内止损或恢复

不能立即 swapoff：swapoff 会把所有换出页一次性拉回内存，形成瞬时内存冲击，可能直接触发全局 OOM，这是不可逆风险。合理顺序是：

- 先限流或摘除受影响实例的流量，降低工作集压力，停止延迟继续恶化。
- 若确认是某 cgroup 限制过紧，先小步调整该 cgroup 的内存/swap 配置，观察 si/so 回落。
- 若确认是 swappiness 策略问题，先确认 page cache 回收空间充足，再小幅降低 swappiness（或按 cgroup 单独设置），而不是直接清零。
- 把换出量最大的进程受控迁移到内存充足的节点，或重启单实例使其工作集重建。
- 在 si/so 已经回落、available 回升后，再考虑受控回收 swap：以业务低谷为窗口，小步降低 swap 使用，逐阶段验证内存水位和延迟。
- 若需要最终关闭 swap，必须等换出量接近零，并在容量评估通过后分节点执行，绝不能作为止损第一步。

### 6. 验证服务、数据和依赖恢复

- si/so 回落到接近 0 的基线，P99 回到 60ms 附近并持续观察一个完整业务周期。
- swap used 下降且不再随业务周期反复冲高。
- available 与 page cache 回收正常，PSI some/full 回落。
- 确认没有因限流或迁移造成数据不一致、请求积压或下游抖动。

### 7. 区分直接原因、根因和放大因素

直接原因是匿名页被高频换出换入，进程在同步缺页路径上等待换入导致延迟飙升。根因可能有两个层次：全局层次是某些服务的工作集超过其内存配额或物理余量；局部层次是 cgroup 限制过紧或 swappiness 策略不当。放大因素包括：没有 per-cgroup swap 监控、没有对 VmSwap 排序的告警、业务高峰与内存回收周期叠加。

### 8. 防复发

- 监控 si/so、swap used、per-process VmSwap 和 cgroup swap 计量，设置趋势告警而不是只设静态阈值。
- 为内存配额建立容量模型，工作集估算覆盖峰值，避免限制贴着基线。
- swappiness 调整必须基于“文件页 vs 匿名页”的证据，按全局或 cgroup 粒度灰度验证。
- 把换页事件与延迟 SLO 关联，建立“内存压力 → 延迟”的自动关联视图。

## 简短回答

available 有余量不代表不会抖动。Swap 抖动是匿名页高频换出换入，换入是同步路径，所以 CPU 空闲、延迟却飙升。我会先用 vmstat 确认 si/so 与 P99 时间窗一致，再按 VmSwap 排序定位换出最多的进程，并检查它们所在 cgroup 的 memory.max/swap 配置和全局 swappiness，区分工作集超限、策略激进、容器限制与 NUMA 局部耗尽。

不能立即 swapoff，那会把换出页一次性拉回，可能直接 OOM。正确做法是先限流或迁移受影响进程止血，再按 cgroup 小步调整限制或 swappiness，等 si/so 回落后在业务低谷受控回收 swap。最后把 VmSwap、si/so 纳入监控防复发。

## 实战场景

### 环境

- 一台 128GiB RAM 的数据库/缓存混合主机，开启 Swap，全局 swappiness 为 60。
- 服务运行在容器平台，各容器配置了 memory.max 与 swap 限制。
- 服务正常时 P99 延迟约 60ms。

### 异常现象

- 服务延迟周期性飙升，P99 从 60ms 涨到 900ms，随后回落，周而复始。
- vmstat 显示 si/so 在延迟高峰时达到 2GiB/s。
- CPU 使用率不高，主机 available 内存仍有约 18GiB。

### 已知条件

- swap used 持续上升，且延迟峰值与 si/so 峰值时间窗一致。
- 多个容器的 memory.max 相对其工作集较紧，部分容器 memory.stat 中 swap 相关计数增长。
- 近期发布过缓存服务的预载逻辑变更。
- 磁盘为 SSD，swap 分区读写正常，无硬件故障。

### 排除条件

- 排除磁盘故障：swap 设备无错误，正常时段延迟无异常。
- 排除网络瓶颈：延迟波动与网络指标不相关。
- 排除 CPU 竞争：r 队列与 CPU 使用率均不高。

### 业务约束

- 不能立即执行 swapoff（会把换出页一次性拉回内存，有 OOM 风险）。
- 不允许重启所有实例，只允许对单个实例做受控迁移或重启。
- 要求先定位工作集和回收策略，再决定如何受控回收 swap。

### 要求做出的处理判断

请说明如何区分工作集超限、swappiness 策略、cgroup 限制与 NUMA 局部耗尽；如何在不 swapoff 的前提下止损；如何设计受控回收 swap 的步骤并验证恢复。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| RAM 128GiB | 构造条件 | 定义容量基线，用于判断工作集与物理内存的比例关系。 |
| available 18GiB | 构造条件 | 与“Swap 抖动”并存的反常信号，迫使候选人解释局部压力与全局压力的差异。 |
| si/so 2GiB/s | 构造条件 | 换页强度指标，观察窗口为延迟峰值时段；用于确认抖动假设并跟踪恢复。 |
| P99 60ms → 900ms | 构造条件 | 业务影响指标，与 si/so 时间窗对齐以验证因果。 |
| 全局 swappiness 60 | 构造条件 | 回收策略输入，用于区分策略激进与工作集超限，不代表任何通用推荐值。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的配置、内核版本、监控口径、历史基线和业务 SLO 为准。

## 常见追问

### 追问 1：swappiness 设成 0 是不是就能不用 Swap？

不是。swappiness 是匿名页与文件页回收的权重偏好，不是开关：swappiness 0 时 kswapd 优先回收文件页，但直接回收路径下文件页不足时仍可能换出匿名页；cgroup 级和全局级的语义在不同内核版本还有差异。而且换页的根源通常是工作集或配额问题，只改 swappiness 不治本，还可能导致 page cache 被过度回收而伤及依赖缓存的业务。

### 追问 2：怎么快速定位是谁在被换出？

按 VmSwap 排序：`top` 按 SWAP 列、`ps` 取 VmSwap 字段、或对 cgroup 看 memory.swap.current / memory.stat。把换出量与 si/so 时间线对齐，就能区分是少数进程的集中换出还是全局性换页。集中换出通常指向某个服务的配额或工作集问题；全局性换页才更多指向整体容量或策略。

### 追问 3：如果确认是某个 cgroup 限制过紧，怎么恢复？

先限流或摘流降低该 cgroup 的分配压力，再把其 memory.max 或 swap 限制小步上调（例如每次 10%～20%），每次调整后观察一个业务周期内 si/so 和 VmSwap 是否回落。不能一步调到很大，否则可能把该容器的问题转移成宿主机全局 OOM。调整前要确认宿主机整体容量有足够余量。

### 追问 4：什么时候才可以考虑 swapoff？

只有在 swap used 接近零、连续多个业务周期无换页、且容量评估确认物理内存能承载峰值工作集之后，才可以在业务低谷分节点执行。swapoff 本身是一个同步过程，会把残留换出页全部拉回，必须逐节点、可回退地做。它永远不是应急止损手段，而是容量规划后的收尾动作。

## 易错点

- 看到 available 18GiB 就断定“内存够用”，忽略 cgroup 局部限制与换页同步延迟的放大效应。
- 把 swappiness 当成 Swap 开关，直接清零或直接 swapoff 处理抖动。
- 只看全局 swap used，不定位换出主体（进程或 cgroup），导致措施无的放矢。
- 忽略 NUMA 局部耗尽：全局有余量但单个节点耗尽同样触发局部回收和换页。
- 在延迟高峰中直接调大所有容器限制，把局部压力转移成宿主机 OOM 风险。
- 恢复验证只看一次快照，没有覆盖完整业务周期确认抖动不再复现。

## 相关命令 / 配置 / 示例

```bash
# 全局内存与换页画像
vmstat 1
free -h
cat /proc/pressure/memory

# 按换出量排序定位进程
top -o SWAP
ps -eo pid,comm,rss,vsz --sort=-vsz | head -20

# 查看进程级 swap 使用（VmSwap 字段）
grep VmSwap /proc/<PID>/status

# 查看 cgroup 级内存与 swap 计量（cgroup v2 路径以本机挂载结构为准）
cat /sys/fs/cgroup/<container-path>/memory.stat
cat /sys/fs/cgroup/<container-path>/memory.swap.current
cat /sys/fs/cgroup/<container-path>/memory.swap.max

# NUMA 节点内存分布
numactl --hardware
numastat -m
```

```conf
# swappiness 调整示例：基于文件页/匿名页证据小步灰度，不要直接清零
vm.swappiness=30
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程
- 动画说明：可以展示“匿名页换出到 swap 分区 → 进程访问缺页 → 同步换入阻塞请求 → P99 尖峰”的循环，并对比“全局 available 充足但 cgroup 局部受限”的两层视图，以及受控回收 swap 与直接 swapoff 的内存冲击差异。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
