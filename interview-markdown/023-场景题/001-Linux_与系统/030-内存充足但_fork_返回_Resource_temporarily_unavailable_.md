# 内存充足但 fork 返回 Resource temporarily unavailable？

# 题目：内存充足但 fork 返回 Resource temporarily unavailable？

## 使用说明

一台 Linux API 服务器多线程模型、基线约 16,000 个线程，service cgroup 的 TasksMax 为 16,384；应用日志频繁出现 fork 失败 Resource temporarily unavailable、速率约 3,200/min，线程数爬升贴近上限，而主机内存只用 42%、系统 pid_max 131,072 远未打满、ulimit 为 unlimited。回答重点不是背诵 pid_max 与 ulimit 参数，而是先看 pids.current/max 定位到 cgroup 配额，再限流并重启泄漏实例，同时保证不把限制直接改成 unlimited。

题目中的线程基线 16,000、TasksMax 16,384、内存使用率 42% 和 fork 失败速率 3,200/min 是为形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.linux-system，Linux 与系统）
- 技术主题：Linux 进程/线程创建限制排障（pid_max / ulimit / cgroup pids）
- 难度：中级
- 高频程度：高
- 适合岗位：运维 / SRE / 云原生运维 / 后端工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：现象与资源指标互相矛盾（内存充足却无法创建线程），候选人必须在不重启整机的在线约束下，用 /proc、ulimit、cgroup 三层证据区分 pid_max、RLIMIT_NPROC 与 pids.max 三种限制，并评估提高限制的容量风险与僵尸进程等放大因素。

## 面试官考察点

- 是否理解 fork/clone 返回 EAGAIN 与内存无关的多种可能：系统 PID 空间、会话级 NPROC 限制、cgroup pids 限制、内核线程数等。
- 是否能区分 pid_max、`ulimit -u`（RLIMIT_NPROC）与 systemd TasksMax / cgroup pids.max 的作用层级和判定方法。
- 是否能将失败时间点、pids.current 增长曲线与线程泄漏趋势对齐，而不是只看瞬时快照。
- 是否具备在线止损意识：先稳定业务，再评估提高限制的容量模型，最后治理泄漏根因和防复发监控。

## 回答思路

1. 先确认失败影响面和紧急程度：失败是否集中在单个 service、失败速率是否持续上升、业务是否已经受损。
2. 按“先便宜后昂贵”的顺序取证：先查 systemd/cgroup 的 pids.current 与 pids.max，再查系统 pid_max 和系统进程总数，最后查进程/会话的 RLIMIT_NPROC。
3. 区分三类假设：系统 PID 耗尽、用户/会话 NPROC 命中、service cgroup 的 TasksMax 命中，并找出能相互排除的证据。
4. 确认命中层后先做低风险止损（限流、滚动重启泄漏实例），再评估是否提高限制及提高多少。
5. 提高限制必须附带容量模型（每线程栈虚拟内存、PID 位图占用、僵尸进程影响），并用监控验证恢复。

## 标准答案

这个现象不能因为“内存 42%”就直接排除进程创建限制。fork/clone 返回 EAGAIN（Resource temporarily unavailable）的常见原因恰恰是进程数量维度的限制，而不是物理内存不足。

### 1. 先确认影响面和紧急程度

我会先回答四个问题：

1. 失败是否集中在某个 service 或某批实例？是全部请求失败，还是只有创建线程/子进程的路径失败？
2. fork 失败速率 3,200/min 是稳定值还是持续上升？
3. 业务错误率和延迟是否同步恶化，是否已经影响 SLO？
4. 是否刚发布过新版本或调整过 systemd 单元文件？

需要把以下信息对齐到同一时间线：应用错误日志中的 EAGAIN 记录、`journalctl` 内核日志、cgroup 的 pids.current/max 变化、线程数增长曲线、发布事件。

### 2. 建立多个可证伪假设

第一类假设是系统级 PID 空间耗尽。`kernel.pid_max` 限制系统同时存在的任务总数。若系统总进程/线程数接近 pid_max，任何进程创建都会失败。验证成本最低：读 `/proc/sys/kernel/pid_max`，并统计 `/proc` 下的任务总数。

第二类假设是会话或用户的 RLIMIT_NPROC（`ulimit -u`）命中。这个限制按 real UID 统计进程数，超出后 fork 返回 EAGAIN，且同一用户的其他会话也会失败。可以通过 `/proc/<PID>/limits` 中的 Max processes 和该用户当前进程数验证。它与 cgroup 限制的区别在于作用范围是用户而不是服务单元。

第三类假设是 service 所在 cgroup 的 pids 限制命中。systemd 通过 `TasksMax`（底层是 cgroup pids 控制器的 pids.max）限制每个单元的进程/线程总数。与 ulimit 不同，它按 cgroup 而非用户统计，且 cgroup v1 与 v2 的接口位置不同。验证方法是读取该 service 的 `pids.current` 与 `pids.max`。

第四类假设是应用自身线程泄漏。即使没有外部限制，线程无限增长也可能耗尽 PID 或虚拟地址空间。这需要看线程数是否随时间单调上升，以及是否有线程池上限失效的迹象。

### 3. 按风险、概率和验证成本排证据优先级

优先级从低到高的证据获取顺序是：

1. `systemctl show <service> -p TasksCurrent -p TasksMax`（或直接读 cgroup 文件）——一行命令、零风险，直接覆盖第三类假设。
2. `cat /proc/sys/kernel/pid_max` 加系统任务总数统计——覆盖第一类假设。
3. `cat /proc/<PID>/limits` 与 `ulimit -u`——覆盖第二类假设。
4. 线程数随时间采样的增长曲线——用于区分“限制太紧”还是“泄漏正在逼近限制”。

### 4. 获取能区分假设的证据

典型证据链是：该 service 的 `pids.current` 已接近 16,370，而 `pids.max` 为 16,384；系统总进程数远低于 pid_max；`ulimit -u` 为 unlimited；失败速率与 pids.current 逼近上限的时间点吻合。这三组证据可以同时排除系统级 PID 耗尽和 RLIMIT_NPROC，把直接原因锁定在 cgroup pids 限制上，并进一步追问：为什么这个 service 的线程数会涨到 16,000。

如果 cgroup v2 环境，可在 `/sys/fs/cgroup/` 对应路径下读 `pids.current`、`pids.max` 和 `pids.events`（max 事件计数）；cgroup v1 环境则位于独立的 pids 控制器目录，路径与 v2 不同，以本机挂载结构为准。

### 5. 在业务约束内止损或恢复

不能重启整机、也不应直接把 TasksMax 改成 infinity。我会按以下顺序处置：

- 对该 service 做流量限流或摘除部分流量，降低新任务创建速率，为排查争取时间。
- 找出线程泄漏的实例（按线程数排序），滚动重启这些实例，观察 pids.current 回落。
- 若业务确实需要更高线程数，先按容量模型评估：每线程默认栈（常见 8 MiB 虚拟地址空间）、PID 位图与内核元数据占用、同宿主其他 service 的 pids 配额，再小步提高 TasksMax（例如从 16,384 提到 24,576）并灰度观察，而不是一次放开。
- 提高限制本身不治本。若线程数继续单调上升，必须回到应用侧修复泄漏（线程池上限、任务超时回收、避免每请求新建线程）。

### 6. 验证服务、数据和依赖恢复

- fork 失败速率从 3,200/min 回落到基线并持续观察一个完整业务周期。
- pids.current 稳定在 new max 之下且不再逼近上限。
- 业务错误率、延迟、吞吐恢复，且没有因限流产生新的数据积压。
- 系统总任务数、内存、FD 同步观察，确认没有把瓶颈转移到其他维度。

### 7. 区分直接原因、根因和放大因素

直接原因是该 service cgroup 的 pids.current 达到 TasksMax 上限，内核拒绝继续创建任务。根因是应用线程泄漏或线程模型缺陷，导致线程数持续增长到上限。放大因素是 TasksMax 设置时没有按容量建模、缺乏 pids.current/max 的监控告警，以及可能有僵尸进程占位（僵尸进程已退出但未回收，不占内存却占用 PID 表项），使可用余量比表面更小。

### 8. 防复发

- 对关键 service 监控 pids.current / pids.max 的比值，设置分级告警（如 70%、85%）。
- 监控线程数增长趋势，而不是只看是否达到上限。
- 为 TasksMax 建立容量模型并随实例规格调整，避免拍脑袋取值。
- 应用侧固定线程池并设置上限；检查父进程是否及时 wait() 回收，避免僵尸进程累积。
- 把 fork 失败速率（EAGAIN 计数）纳入 SLO 指标。

## 简短回答

内存充足不代表能创建进程。fork 返回 EAGAIN 时我会同时检查三层限制：系统 pid_max、用户/会话 RLIMIT_NPROC（`ulimit -u`）、service cgroup 的 TasksMax（pids.max）。先看 pids.current 是否逼近 pids.max、系统总进程数是否接近 pid_max、进程 limits 里的 Max processes 是多少，用这三组证据锁定命中层。

确认是 cgroup pids 限制后，先限流并滚动重启线程泄漏的实例止血，再按容量模型（线程栈、内核元数据、僵尸进程）小步提高 TasksMax。最后验证失败速率回落、pids.current 稳定，并把 pids 使用率和线程增长趋势纳入监控防复发。

## 实战场景

### 环境

- 一台 Linux API 服务器，systemd 管理服务，使用 cgroup 资源控制。
- 服务为多线程模型，正常运行基线约 16,000 个线程。
- 服务 cgroup 的 TasksMax 配置为 16,384。

### 异常现象

- 应用日志频繁出现 `fork()/pthread_create(): Resource temporarily unavailable`。
- 失败速率约 3,200/min，且集中出现在同一个 service 上。
- 服务线程数从 16,000 附近逐渐爬升到贴近 16,384。

### 已知条件

- 主机内存使用率 42%，CPU、磁盘、FD 均未达到明显瓶颈。
- 系统 pid_max 为 131,072，系统当前进程/线程总数远低于该值。
- 该服务启动用户的 `ulimit -u` 为 unlimited。
- 近期没有内核参数变更，但一周前发布过应用新版本。

### 排除条件

- 排除物理内存不足：内存使用率 42%，且无 OOM 记录。
- 排除系统 PID 空间耗尽：系统总任务数远低于 pid_max。
- 排除 RLIMIT_NPROC：服务用户无 NPROC 限制。

### 业务约束

- 不能重启整机，也不能重启宿主机上其他无关服务。
- 不允许直接把 TasksMax 改成 infinity。
- 需要区分 pid_max、ulimit 与 cgroup pids 三种限制，并给出有证据的结论。

### 要求做出的处理判断

请说明如何用证据区分 pid_max、RLIMIT_NPROC 与 cgroup pids/TasksMax 三层限制；如何在线止损；提高限制需要附带什么容量评估；以及如何验证恢复并防止线程数再次逼近上限。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 服务线程数 16,000（基线） | 构造条件 | 与 TasksMax 对比，判断线程增长是否正在逼近限制，并用于观察泄漏趋势。 |
| TasksMax 16,384 | 构造条件 | 命中的限制上限；与 pids.current 对比可直接锁定直接原因。 |
| 内存使用率 42% | 构造条件 | 排除内存不足假设，把候选原因收窄到进程数量维度。 |
| fork 失败 3,200/min | 构造条件 | 影响面与紧急程度指标，观察窗口为 1 分钟；用于判断止损优先级与恢复验证。 |
| 系统 pid_max 131,072 且总任务数远低于它 | 构造条件 | 排除系统级 PID 空间耗尽，把范围收窄到单元级限制。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的配置、内核版本、监控口径、历史基线和业务 SLO 为准。

## 常见追问

### 追问 1：为什么内存才 42%，fork 还会失败？

fork/clone 失败不一定是内存问题。除了内存耗尽，进程创建还会受 PID 空间（pid_max）、按用户统计的 RLIMIT_NPROC、cgroup pids 限制以及线程栈虚拟地址空间约束。EAGAIN 与 ENOMEM 代表不同失败原因：ENOMEM 更接近内存不足，EAGAIN 更常见于进程数限制或任务数限制命中。所以看到内存有余量时，第一反应是查进程数量维度的限制而不是内存。

### 追问 2：`ulimit -u` 和 TasksMax 到底有什么区别？

两者作用范围不同。`ulimit -u`（RLIMIT_NPROC）按 real UID 统计该用户的所有进程，是 per-user 的会话级限制；TasksMax 是 systemd 对单元设置的 cgroup pids 限制，按 cgroup 统计该单元内所有进程和线程，与用户无关。同一个用户运行的多个服务共享 ulimit 上限，但每个 service 有独立的 TasksMax。排查时要分别取证，不能用一个解释另一个。

### 追问 3：直接把 TasksMax 改成 infinity 有什么风险？

pids 限制本身就是防 fork bomb、防线程泄漏拖垮整机的保护机制。直接放开会让一个泄漏的 service 无限创建任务，最终耗尽 PID 空间或内存，影响宿主机上所有服务。正确做法是先按容量模型（线程栈虚拟内存、内核 task_struct 元数据、PID 位图、同宿主其他服务配额）评估合理上限，再小步调整并灰度验证。

### 追问 4：僵尸进程在这里会有什么影响？

僵尸进程已经退出、不占内存，但会保留 task_struct 并占用 PID 表项，直到父进程 wait() 回收。大量僵尸会侵蚀 pids 配额和 PID 空间，让表面上的“线程数未超限”仍然创建失败。排查时应同时统计 Z 状态进程数量，并检查父进程的回收逻辑，而不是对僵尸进程本身执行 kill。

## 易错点

- 看到“内存 42%”就排除进程创建限制，忽略 EAGAIN 与进程数量维度限制的强相关性。
- 把 ulimit -u 与 TasksMax 混为一谈，或者在宿主机 cgroup 顶层查到余量后，没有确认业务进程实际挂载在哪个子 cgroup。
- 只查一次瞬时快照就下结论，没有把 pids.current 增长曲线与失败时间点对齐。
- 直接重启整机“一劳永逸”，既违反约束，又会丢失线程泄漏的现场证据。
- 盲目调大 TasksMax 而不做容量模型，把压力转移给 PID 空间或内存。
- 忽略僵尸进程对 PID 表项的隐性占用。

## 相关命令 / 配置 / 示例

```bash
# 查看 service 的任务数限制与当前值（systemd）
systemctl show <service> -p TasksCurrent -p TasksMax

# 直接查看 cgroup 的 pids 配置（cgroup v2 示例路径，以本机挂载结构为准）
cat /sys/fs/cgroup/system.slice/<service>.service/pids.current
cat /sys/fs/cgroup/system.slice/<service>.service/pids.max
cat /sys/fs/cgroup/system.slice/<service>.service/pids.events

# 查看系统 PID 上限与当前总任务数
cat /proc/sys/kernel/pid_max
ps -eLf | wc -l

# 查看会话/用户级进程数限制
ulimit -u
cat /proc/<PID>/limits | grep -i process

# 统计线程数增长趋势（按线程数排序观察泄漏实例）
ps -eLf | awk '{print $2}' | sort | uniq -c | sort -rn | head
```

```conf
# systemd 单元文件调整 TasksMax 示例：按容量模型小步调整并灰度验证
[Service]
TasksMax=24576
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程
- 动画说明：可以展示“线程泄漏 → pids.current 逼近 pids.max → fork/clone 返回 EAGAIN → 三层限制排查路径（pid_max / ulimit / cgroup pids）→ 滚动重启与限流后 pids.current 回落”的状态链，并对比三种限制的作用范围差异。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
