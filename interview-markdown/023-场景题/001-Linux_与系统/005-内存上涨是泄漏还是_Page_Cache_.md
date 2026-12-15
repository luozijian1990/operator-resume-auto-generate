# 内存上涨是泄漏还是 Page Cache？

# 题目：内存上涨是泄漏还是 Page Cache？

## 使用说明

文件处理服务每天读取数百 GiB 文件，主机 used 内存从 40% 升到 92%，但应用 RSS 只增加 5%；MemAvailable 仍有 28%，cache 占主要增量，swap 无活动（si/so 均为 0）。回答重点不是背 free 输出，而是理解 used/MemAvailable/cache 的口径差异与 page cache 的回收机制，在"不能看到 free 低就重启或清空 cache、需判断真实风险"的约束下解释内存构成、验证回收行为并建立正确告警。

题目中的百分比与内存口径数据均为模拟构造值，只用于形成面试判断，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.linux-system，Linux 与系统）
- 技术主题：Linux 内存口径与 page cache 增长排障
- 难度：中级
- 高频程度：中
- 适合岗位：Linux 运维工程师 / SRE / 系统工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立"page cache 正常增长、进程泄漏、slab/tmpfs 占用、监控口径错误"等多个可证伪假设，独立确定证据优先级，并在"不能看到 free 低就重启或清空 cache、需判断真实风险"的约束下完成内存口径解释、回收行为验证与告警策略设计。

## 面试官考察点

- 是否理解 `free` 的 used/MemAvailable/cache 口径差异：MemAvailable 已计入可回收的 page cache，是比 free 更准确的风险指标。
- 是否能从"应用 RSS 仅增 5%、cache 占主要增量、swap 无活动"的组合，判断这是 page cache 正常增长而非进程泄漏。
- 是否具备在"不能乱清 cache、不能无依据重启"约束下，验证回收行为（内存压力下 cache 可回收）、评估真实风险并设计正确告警的能力。

## 回答思路

1. 先确认影响面和紧急程度：内存上升时间线是否与业务负载/文件读取量对齐、有无 OOM 或业务延迟异常。
2. 建立多个可证伪假设：page cache 正常增长、进程泄漏、slab/tmpfs 占用、监控口径错误。
3. 按"低成本且高解释力"优先取证：先拆解内存构成（free -h 各列、/proc/meminfo），再看进程 RSS/PSS 与 cache/slab 增量，最后核对回收行为与 swap 活动。
4. 在线止损：约束内不做无依据的 drop_caches 与重启，先确认风险边界；若判定真实内存压力再处置。
5. 定向处置：泄漏走进程与内核占用治理；page cache 正常则治理文件读取路径（缓存上限、复用、容量规划）。
6. 验证恢复并防复发：跨一个完整业务周期验证内存构成稳定，建立基于 MemAvailable/回收行为的告警。

## 标准答案

结论：这是 page cache 正常增长，不是进程内存泄漏。文件处理服务每天读取数百 GiB 文件（模拟构造值），读过的页面留在 page cache 中用于后续复用，于是 used 从 40% 升到 92%（模拟构造值）；但应用 RSS 只增 5%（模拟构造值）、cache 占主要增量、swap 无活动（si/so 为 0，模拟构造值），且没有 OOM 与业务延迟异常（排除条件）——这组证据指向可回收的缓存增长，而不是不可回收的进程内存膨胀。

### 1. 原理：内存口径与 page cache 的回收性

- `free` 的 used 约等于"总内存 - free - buff/cache"，cache 大时 used 必然高；但 page cache 是干净的可回收页面，内存紧张时内核会先回收 cache，不必然造成压力。
- 正确的风险指标是 MemAvailable：它估算"不用触发 swap 即可给新进程的内存量"，已计入可回收 cache 与可回收 slab，因此 MemAvailable 28%（模拟构造值）说明真实余量仍健康。
- swap si/so 为 0 说明没有发生换页活动，进一步证明内存压力不大；若存在真实泄漏或压力，内核会优先换出/回收而非一直空闲。
- 区分"进程内存"与"内核缓存"要按构成拆解：应用 RSS 只增 5%（模拟构造值）排除进程主导的增量，增量主要落在 cache（含文件缓存）而非不可回收的 anon/slab。

### 2. 取证：按优先级分流

第一优先：拆解内存构成。`free -h` 的 used/free/buff/cache、`/proc/meminfo` 的 MemAvailable、Cached、SReclaimable、AnonPages、Dirty 与写回中的页；确认增长主要落在 Cached 而非 AnonPages/Slab。

第二优先：看进程与内核占用。`top`/`ps -o rss` 时间序列对比（本场景应用 RSS 仅增 5%）；`smem`/`ps -o rss,pss` 看进程实际占用；`slabtop` 看内核 slab 是否有异常增长（如 dentry/inode 缓存、特定驱动对象）；`find`/`du` 或 `lsof` 排除 tmpfs/shm 占用。

第三优先：验证回收行为与压力。`sar -r` 看内存与 swap 历史；内存压力下观察 cache 是否被回收（如触发后 MemAvailable 回升）；`/proc/pressure/memory` 看 psi 是否异常；对比业务文件读取量与 cache 增量是否符合线性关系。

### 3. 止损：在"不能乱清 cache"约束下

- 不执行 `echo 3 > /proc/sys/vm/drop_caches` 作为例行操作：它只能暂时把 used 降下来，业务继续读文件后 cache 会再涨，且 drop 干净缓存对系统无益、还引入额外 IO；只有明确要回收"无法自动回收的缓存"或在测试环境验证口径时才考虑，且要评估对正在使用的 dirty 页的影响。
- 不因 free/used 数字难看就重启：重启丢现场且 cache 会随业务重新增长，问题必然复现。
- 本场景 MemAvailable 28%、无 swap 活动、无 OOM，真实风险低：先按证据向业务解释口径，把"看起来满"与"实际紧张"分开，而不是仓促处置。

### 4. 处置：按增长来源分路径

- 若判定为泄漏（RSS/PSS 持续上升、重启后回落再涨、anon 或 slab 不可回收部分增长）：走泄漏治理——定位堆/线程/堆外/内核对象，评估限流与扩容。
- 若判定为 page cache 正常增长：治理文件读取路径——复用读、按业务窗口做缓存规划（如确认读吞吐与缓存增量的比例）、必要时调整 dirty 写回参数并基于容量做存储规划。
- 若 slab/tmpfs 异常增长：单独定位（dentry/inode 缓存风暴、shm 未释放），不能归因到"内存泄漏"或"cache 正常"。

### 5. 恢复验证与防复发

验证标准：跨过至少一个完整业务周期（数小时～数天窗口），内存构成保持稳定：cache 增长与读吞吐线性一致、MemAvailable 维持在健康区间、swap 保持无活动、无 OOM；若做了处置，验证处置后内存曲线斜率回落。

防复发：监控改口径——以 MemAvailable（或可用率）而非 free/used 作为告警指标；补 cache 增量与文件读吞吐的关系基线；对 anon 增长、slab 增长、psi 分别建告警；把"内存上涨先看构成与回收性"纳入排障 SOP，避免误重启与误 drop cache。

直接原因/根因/放大因素：直接原因是读取大量文件使 page cache 占满可用内存；根因是监控与告警只看 free/used 口径，把可回收缓存误当成内存风险；放大因素是缺少 MemAvailable、cache 增量与读吞吐的关联分析，导致"看着危险"却无实际压力的虚警。

## 简短回答

先别慌，这大概率不是泄漏。used 从 40% 到 92% 涨的是 page cache——文件服务每天读几百 GiB，读过的页留在缓存里，used 必然高；但应用 RSS 只涨 5%、MemAvailable 还有 28%、swap 一点活动都没有，也没有 OOM。MemAvailable 才是真实风险指标，它已经把可回收 cache 算进去了，28% 说明余量健康。

取证顺序：free -h 和 /proc/meminfo 拆构成，确认增量在 Cached 而不是 AnonPages/slab；ps/smem 看进程 RSS/PSS 只增 5%；slabtop 排除内核缓存异常；sar -r 看历史。处置上不 echo 3 清 cache、不重启，先向业务解释口径；如果确实有压力，按构成找泄漏或调整读路径。告警改成 MemAvailable 和 psi，别拿 free 低当故障。

## 实战场景

### 环境

- 文件处理服务，每天读取数百 GiB 文件（模拟构造值，构成 page cache 增长的来源）。

### 异常现象

- 主机 used 内存从 40% 升到 92%（模拟构造值，产生"内存满了"的观感）。

### 已知条件

- 应用 RSS 只增加 5%（模拟构造值，排除进程主导的内存增长）。
- MemAvailable 仍有 28%（模拟构造值，判断真实内存余量）。
- cache 占主要增量（模拟构造值，定位增长落在内核缓存）。
- swap 无活动，si/so 均为 0（模拟构造值，验证无换页压力）。

### 排除条件

- 没有 OOM 和业务延迟异常（模拟构造值，排除内存压力已经影响业务）。

### 业务约束

- 不能看到 free 低就重启或清空 cache。
- 需判断真实内存风险并给出正确处置。

### 要求做出的处理判断

请说明如何解释内存口径并验证 RSS/PSS/cache/slab 与回收行为，如何区分 page cache 正常增长与进程泄漏，在"不能乱重启、不能乱清 cache"约束下如何评估真实风险，以及应建立什么样的告警。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| used 40%→92% | 模拟构造值 | 制造"内存快满"的观感，考验口径理解。 |
| 应用 RSS 仅增 5% | 模拟构造值 | 排除进程泄漏主导，把增量指向内核缓存。 |
| MemAvailable 28% | 模拟构造值 | 判断真实余量：可回收 cache 已被计入。 |
| swap si/so 为 0 | 模拟构造值 | 验证无换页压力，佐证非真实内存紧张。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的业务读模型、内核版本、监控口径与历史基线为准，92% 不是通用告警阈值。

## 常见追问

### 追问 1：free 显示 used 92%，为什么还说内存不紧张？

因为 used 把可回收的 page cache 都算进去了，它不代表"不可回收占用"。判断真实紧张要看 MemAvailable（已折算可回收 cache/slab 后的可用量）、swap 活动与 psi 内存压力、以及是否发生 OOM。本场景 MemAvailable 28%、swap 零活动、无 OOM，三者一致说明没有真实内存压力，92% 只是口径观感。

### 追问 2：什么情况下才应该考虑 drop_caches？直接执行有什么风险？

drop_caches 只应作为诊断手段：比如确认某块内存到底是可回收 cache 还是不可回收占用，或在测试环境验证回收路径；不应作为日常"释放内存"的操作。风险：清掉还在使用的页会引发额外 IO（重新读盘）、对脏页/正在写的文件有性能影响，而且业务继续读文件后 cache 会立刻再涨，问题必然复现——它解决的是观感，不是根因。

### 追问 3：RSS 只增 5% 就能排除泄漏吗？

不能完全排除。RSS 只统计进程常驻内存：mmap 后未 touch 的页、被 swap 出的页、以及部分堆外（如显式 mmap 匿名、JNI）不反映在 RSS。所以要结合 PSS（共享页分摊）、swap 统计、slab 与 tmpfs 一起看；本场景"cache 占主要增量 + swap 零活动 + 无 OOM"已构成一致证据，但如果要下"无泄漏"结论，还应把应用自身的内存指标（堆/线程/连接池）纳入观察，而不只依赖 RSS。

### 追问 4：page cache 增长到 92%，会不会真的触发 OOM？

当内存压力真实存在时，内核会先回收干净 cache（这是它被设计成"可回收"的原因），然后才考虑换出和 OOM；所以 page cache 大本身不会直接触发 OOM。真正会触发 OOM 的是不可回收部分的持续增长：匿名内存、不可回收 slab、进程 RSS 暴涨，配合 MemAvailable 触底。监控应该盯 MemAvailable 与不可回收占用，而不是盯 cache 数值。

## 易错点

- 把 used/free 当成内存风险指标，忽略 MemAvailable 已折算可回收 cache。
- 看到内存高就重启或 echo 3 清 cache，制造额外 IO 且不解决根因。
- 只看总量不拆构成，把 page cache 增长误判成进程泄漏。
- 忽略 swap 活动与 psi 证据，单凭一个百分比下结论。

## 相关命令 / 配置 / 示例

```bash
# 内存口径总览：重点看 MemAvailable 而非 used/free
free -h

# 拆解内存构成：MemAvailable/Cached/SReclaimable/AnonPages/Dirty
grep -E "MemTotal|MemAvailable|MemFree|Cached|SReclaimable|SUnreclaim|AnonPages|Dirty" /proc/meminfo

# 进程内存时间序列：RSS/PSS 是否增长
ps -o pid,rss,vsz,comm --sort=-rss | head -20
smem -rs | head -20

# 内核 slab 是否异常增长
slabtop -s size | head -20

# 内存与 swap 历史：si/so 与压力
sar -r 1 5
vmstat 1 10

# 内存压力指标（psi）
cat /proc/pressure/memory

# 仅诊断用途：显式回收干净缓存（日常不要执行）
# echo 3 > /proc/sys/vm/drop_caches
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 故障恢复
- 动画说明：可以展示"文件读取 → 页面进入 page cache → used 上升但 RSS 不变 → MemAvailable 仍健康 → swap 零活动"的构成拆解，以及"内存压力时内核先回收 cache"的回收顺序。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
