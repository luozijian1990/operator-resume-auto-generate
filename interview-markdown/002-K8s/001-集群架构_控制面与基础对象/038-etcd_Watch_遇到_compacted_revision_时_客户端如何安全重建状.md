# etcd Watch 遇到 compacted revision 时，客户端如何安全重建状态？

# 题目：etcd Watch 遇到 compacted revision 时，客户端如何安全重建状态？

## 使用说明

本题考察 etcd Watch 在历史被压缩后的恢复契约：收到 compacted revision 后客户端如何安全重建状态——先全量 List 拿到新 revision 再续接 Watch，并处理 List 与 Watch 之间的竞态。回答重点是解释为什么不能继续增量、锚定 revision 的重建协议与分页读放大等工程细节。适合高级岗位，要求候选人能给出数据不丢不重的重建方案。

## 元信息

- 分类目录：k8s
- 技术主题：etcd Watch 与 MVCC / 压缩后的状态重建
- 难度：高级
- 高频程度：中
- 适合岗位：运维 / SRE / 云原生运维 / 平台工程
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要在不丢事件、不引入状态缺口的约束下设计"全量重列 + 增量续接"的重建协议，处理 List 与 Watch 之间的竞态窗口，并负责压缩策略与保留窗口这类长期治理决策；跨客户端与存储系统的一致性责任、SLA 与磁盘空间的冲突权衡，定级高级。

## 面试官考察点

- 候选人是否理解 etcd 的 revision 是全局逻辑时钟，Watch 基于历史版本回放，压缩（compaction）会删除历史版本并导致 ErrCompacted。
- 候选人是否掌握遇到 ErrCompacted 后的正确恢复姿势——全量重新列举拿最新 revision，再从该点续接 Watch，而不是盲目跳过。
- 候选人是否理解 List 与 Watch 之间的竞态处理，以及如何用压缩策略（保留窗口）把这类故障从根上控制住。

## 回答思路

1. 先给出明确结论：ErrCompacted 意味着历史已不可回放，唯一安全路径是"重新全量列出 + 记录新 revision + 续接 Watch"，任何"跳到最新继续"的做法都会留状态缺口。
2. 解释核心原理：MVCC 历史版本、revision 递增、compaction 清理、ErrCompacted 触发条件。
3. 结合生产环境：informer/reflector 的重列与 resync 模式、自动压缩策略与磁盘配额。
4. 补充边界条件：List 与 Watch 的竞态窗口、clientv3 自动重连行为、版本敏感行为以官方文档为准。

## 标准答案

先说结论：Watch 请求的起始 revision 小于已压缩版本时，etcd 返回 ErrCompacted——意思是"你要回放的那段历史已经不存在了"。此时唯一安全的做法是重新全量列出目标 key 范围，拿到当前状态和最新 revision，再从新 revision 继续 Watch。直接"从最新版本开始听"是错误的：中间错过的变更事件永远无法补回，客户端本地状态会出现不可自愈的缺口，最终表现为"watch 还活着，但缓存与真实状态不一致"。

原理层面要理解三层。第一，revision 是 etcd 的全局逻辑时钟，每次写操作递增，MVCC 把每个 key 的历史版本持久化在 boltdb 里，Watch 就是基于"从某个 revision 回放事件 + 之后流式推送"工作的。第二，compaction 会清理指定 revision 之前的历史版本（treeIndex 和 boltdb 里的旧数据），目的是回收磁盘空间——所以历史可回放窗口不是无限的，取决于压缩策略。第三，客户端断连恢复时，clientv3 会用已收到的最大版本号重建 watcher 以增量续接，避免旧事件回放；但如果断连时间超过了保留窗口，重建时就会撞上 ErrCompacted。注意这里的"重建"不是应用自己发起的：clientv3 内部自动重连与业务层的重列是两个层次，前者保续接、后者保正确性，排障时要分清是哪个层次断了。

重建协议的关键是竞态处理：如果先 List 再 Watch，List 完成到 Watch 建立之间发生的变更可能两头都不在——List 的视图里没有，Watch 从 List 之后开始也收不到。标准解法是把两个操作锚定在同一个 revision 上：List 时拿到当前 revision（比如 R），然后 Watch 从 R（或 R 的某个安全起始点）开始；这样 List 视图与 Watch 事件流有重叠区间，客户端按 revision 去重合并，就能保证不漏不重。Kubernetes 的 informer 机制（reflector）做的就是这件事：遇 ErrCompacted 触发 re-list 重建本地缓存，并配合周期性的 resync 兜底长期漂移。

重叠合并的实现还要注意顺序与幂等：Watch 事件按 revision 单调递增推送，List 结果没有顺序概念，合并时要以 revision 为唯一键做 upsert——同 revision 的事件无论来自 List 视图还是 Watch 流都只应用一次，客户端本地状态机要能容忍"先增量后全量、先全量后增量"两种到达顺序。

实战与治理上，压缩策略决定了这类故障的发生频率和恢复成本：自动压缩可以按周期（auto-compaction-mode=periodic）或按 revision 保留数（revision 模式）配置，保留窗口必须大于"客户端最长离线时间 + 重建所需余量"——保留越久磁盘占用越大，越短则 ErrCompacted 越频繁，这是磁盘空间与可用性的直接权衡。还要配套监控：db 大小接近配额会触发告警与只读风险（database space exceeded），压缩后需要 defrag 才能真正释放空间。监控指标里 applied index、db_total_size、压缩频率要一起看。最后提醒：clientv3 的重建行为、ErrCompacted 的错误码语义是版本敏感内容，落地前以官方文档为准。

还有两个机制细节值得展开。一是进度通知（withProgressNotify 类选项）：长时间无事件时，Watch 流本身没有输出，客户端无法区分"没有变更"与"连接已死"——开启进度通知后服务端周期性发送空事件作为活性证明，客户端据此判断 Watch 是否仍然健康，这能显著缩短故障发现时间，避免"Watch 假活"造成的静默漂移。二是 List 的成本治理：ErrCompacted 触发的全量重列本质上是读放大，客户端数量多、key 空间大时，成批重列会瞬时拉高 etcd 读负载；需要控制重列并发（客户端侧退避错峰）、对大 key 空间分页列举，并监控重列次数与耗时。两者一个管"发现故障快"，一个管"重建状态便宜"，是重建协议里常被忽略的两个配套件。告警设计上结合基线与 SLO：ErrCompacted 发生率、重列耗时 P95、db 大小增长斜率三者联动——ErrCompacted 突增往往意味着压缩周期配置错误或存在批量子系统离线，而不是先怀疑 etcd 本身。

## 简短回答

Watch 的起始 revision 小于压缩点时会返回 ErrCompacted，历史事件已不可回放。安全恢复路径是：重新 List 全量状态并记录最新 revision，再从该 revision 续接 Watch，中间靠 revision 去重合并处理 List 与 Watch 的竞态重叠。直接跳到最新版本继续听会留下永久的本地状态缺口。治理上，压缩保留窗口必须大于客户端最长离线时间，配合磁盘配额告警与 defrag。K8s informer 的 reflector 就是这个协议的标准实现。

一句话记忆：ErrCompacted 是"历史不可回放的声明"，正确的响应是回到现在（全量重列），而不是跳到未来（从最新续接）。

## 实战场景

场景：一个基于 etcd 的配置中心客户端（示意数值：约 200 个客户端，每个维持 1 个 watch 流）在一次网络分区后出现"客户端配置永久停留在旧版本"的批量故障。

- 现象：网络恢复后约 20% 的客户端 watch 流重建失败，日志出现 ErrCompacted；这些客户端本地缓存停在旧状态，业务侧配置不生效（示意：持续 2 小时无人感知，直到有配置更新才暴露）。
- 如何判断：对比集群压缩配置与客户端离线时长，确认断连时间超过了历史保留窗口（示意：压缩周期 1 小时，离线约 75 分钟）；客户端代码对 ErrCompacted 只做了"重连 + 从最新版本继续"的处理，没有触发全量重列；同时确认其余正常客户端未受影响，把故障面圈定在"离线时长超过保留窗口"的子集。
- 怎么处理：修复客户端重建协议——ErrCompacted 时触发全量 List、记录新 revision、续接 Watch，并用 revision 去重合并处理重叠窗口；短期对受影响客户端强制重建缓存，重列请求加退避错峰避免瞬时读放大；中期把压缩周期调整到大于"最大预期离线时长 + 余量"（示意：调整为 3 小时）并加磁盘配额监控。
- 如何验证恢复：注入一次"长时间断连"演练（示意：断 90 分钟），确认全部客户端自动完成重列并恢复最新配置；对账脚本比对客户端缓存版本与服务端 revision，抽样（示意：全部 200 个客户端）一致后关闭演练。
- 复盘与治理：客户端增加"ErrCompacted 计数、重列耗时"指标并纳入告警（结合基线）；对账脚本改为常驻周期任务，发现缓存版本落后即告警；把"压缩周期 ≥ 最大离线时长 + 余量"写成容量评审的必查项，防止下次调整压缩配置时回退。

## 常见追问

### 追问 1：为什么不能"收到 ErrCompacted 后直接从最新版本继续 Watch"？

因为从压缩点到最新版本之间的事件已经永久不可回放，本地缓存里缺失的这段时间的变更永远补不回来。Watch 流本身还在，但状态是"从某个最新点开始的新流"，之前的缺口不修复，缓存就与真实状态偏离且不再自愈。唯一安全的做法是先全量重列对齐当前状态，再续接增量流，这也是为什么 reflector 在 re-list 之外还要定期 resync 兜底长期漂移。更细的做法是：客户端在收到 ErrCompacted 时把"错过的 revision 范围"记下来并上报监控，这个数据对排查"为什么离线这么长"和评估压缩窗口是否合理都很有价值。

### 追问 2：先 List 再 Watch 有什么竞态？怎么解决？

竞态是：List 完成后、Watch 建立前的变更，既不在 List 的视图里，也不会被新 Watch 推送（因为 Watch 从更晚的点开始）。解决办法是锚定 revision——List 时记录返回的 revision R，Watch 从 R 开始（或从 R 向前重叠一小段），这样 List 视图与 Watch 事件流有重叠区间，客户端按 revision 去重合并，保证不漏不重。反过来"先 Watch 再 List"也需要同样的合并逻辑。

### 追问 3：压缩保留窗口怎么定？

至少满足"客户端最长可能离线时间 + 重列与恢复的余量"。离线时间取决于网络分区、维护窗口、客户端重启排队等最坏情形；余量要覆盖重建过程本身消耗的时间。窗口越大磁盘占用越高，且压缩后要 defrag 才能真正释放空间；窗口太小则 ErrCompacted 常态化。这是一组显式的权衡，需要在容量规划里同时给出磁盘预算和故障恢复 SLA——两者写在同一个文档里，避免"调大窗口没批磁盘"或"砍窗口没同步 SLA"的割裂。

### 追问 4：磁盘配额满了和压缩有什么关系？

etcd 有数据库配额（quota），超出后进入告警并可能拒绝写入（database space exceeded）。压缩只是删除历史版本记录，磁盘文件不一定会立即变小，需要 defrag 回收物理空间。所以完整治理链是：自动压缩控制历史增长 + 配额告警提前预警 + 定期或低峰期 defrag 释放空间；只开压缩不做 defrag，磁盘水位照样上涨。

### 追问 5：List 返回的视图和 revision 是什么关系？高频写入下重列怎么保证一致性？

etcd 的 Range（List）默认是线性一致读：请求会经过 Raft 确认，返回的是某个 revision 时刻的一致快照，并把该 revision 带给客户端。客户端必须以这个 revision 作为 Watch 起点——若忽略它从最新 revision 开始，List 之后、Watch 建立之前的变更就丢了。高频写入下 List 与 Watch 的重叠区间会很大，合并逻辑要按 revision 有序处理并去重；另外大 key 空间的重列应分页（prefix + limit 续页），避免单次 List 把 etcd 和客户端内存同时打满。

### 追问 6：进度通知（progress notify）和周期 resync 有什么区别？能互相替代吗？

不能。进度通知解决的是"Watch 流活性"问题：长时间无事件时流上没有输出，客户端分不清"没变更"与"连接已死"，开启后服务端周期性发送空事件，客户端据此快速发现假活并重建 Watch——它让故障发现变快，但并不能发现"事件已丢失"的漂移。resync 解决的是"状态正确性"问题：周期性地全量重列并与本地缓存对账，能兜底包括漏事件在内的长期漂移，但代价是周期性的读放大。两者互补：进度通知缩短故障检测时间，resync 保证最终一致，只开其中一个都会留下盲区。

对账维度的差异也值得区分：进度通知验证的是"流是否还通"，resync 验证的是"内容是否还对"，而 revision 对账（客户端缓存版本 vs 服务端当前 revision）验证的是"是否落得足够近"——三者组合起来才是一条完整的漂移检测链，排障时先分清报警来自哪一层。

## 易错点

- 对 ErrCompacted 只做重连、不做全量重列：状态缺口永久存在，是最常见也最危险的实现错误。
- 忽略 List 与 Watch 的竞态窗口：不锚定 revision 就合并，会出现漏事件或重复事件。
- 压缩窗口按"平均离线时间"配置：应按最长离线时间加余量，否则批量分区场景必然打爆。
- 只压缩不 defrag：物理空间不释放，磁盘水位和配额告警持续上涨。
- 重列后不记录 List 返回的 revision，直接用最新 revision 续接 Watch：与"从最新开始"犯同一个错，重叠窗口事件丢失。
- 成批客户端同时触发重列不设退避：瞬时读放大把 etcd 打高，故障面从客户端扩散到集群。

## 相关命令 / 配置 / 示例

```bash
# 从指定 revision 回放 watch（revision 早于压缩点会得到 ErrCompacted）
etcdctl watch <key> --rev=100

# 手动压缩到指定 revision
etcdctl compact <revision>

# 压缩后整理碎片，释放物理空间
etcdctl defrag

# 查看告警与配额状态
etcdctl alarm list
etcdctl endpoint status --write-out=table
```

```text
# 概念示意：客户端重建协议伪代码
# 1. 收到 ErrCompacted：
#    items, rev = full_list(prefix)     # 全量重列，拿到当前 revision
#    watch_from(prefix, rev)            # 从该 revision 续接 watch
# 2. 事件合并：按 revision 去重（List 视图与 Watch 事件重叠区间）
# 3. 治理侧：auto-compaction 保留窗口 > 最大离线时长 + 恢复余量
# 4. 可观测：记录错过的 revision 范围，上报 relist 次数与耗时
# 5. 故障注入演练：定期模拟超窗口断连，验证重建链路端到端可用
```

```bash
# 概念示意：自动压缩配置（周期模式，保留窗口示例值，实际以官方文档为准）
etcd --auto-compaction-mode=periodic --auto-compaction-retention=3h
```

```bash
# 概念示意：把"ErrCompacted → 重列"链路做成可观测（指标名示意，以官方文档为准）
# 客户端侧：relist_total（重列次数）、relist_duration_seconds（重列耗时）
# etcd 侧：etcd_mvcc_db_total_size_in_bytes（db 大小与配额余量）
# 告警思路：rate(relist_total[5m]) 突增 => 检查压缩窗口与客户端离线情况；db 增长斜率 => 触发 defrag
rate(relist_total[5m]) > 0
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：故障恢复 / 状态变化
- 动画说明：适合动画的知识点是压缩与重建的时间线——revision 轴从 0 递增，compaction 指针前移删掉旧历史；客户端断连超过保留窗口后，重建 watch 撞上压缩点返回 ErrCompacted；动画展示错误路径（从最新点继续 → 状态缺口）与正确路径（全量 List 拿新 revision → 续接 Watch → 重叠区间去重合并）的对比，以及状态如何最终对齐。

## Desktop 复用说明

P2 desktop 可以把元信息、标准答案、简短回答、实战场景、常见追问、易错点、命令示例、动画讲解预留映射成编辑表单、draft inbox 或预览样式。P1a/P1b 不新增前端，也不新增结构化字段。
