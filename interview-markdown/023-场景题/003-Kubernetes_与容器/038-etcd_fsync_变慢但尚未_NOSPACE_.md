# etcd fsync 变慢但尚未 NOSPACE？

# 题目：etcd fsync 变慢但尚未 NOSPACE？

## 使用说明

三成员 etcd 的数据目录与一个每天固定窗口、吞吐约 220MiB/s 的备份任务共用同一磁盘；备份窗口 20 分钟内 fsync P99 从 8ms 升到 95ms、proposal pending 从 0 升到 1,100，无 NOSPACE 与 leader 切换，DB 文件 18GiB 中 in-use 仅约 7GiB、碎片率偏高。回答重点不是背诵 etcd 指标名，而是先用成员间对比和分层指标锁定瓶颈层，再滚动整理并验证 fsync 回落，同时保证任何时刻 quorum 完好。

题目中的 fsync P99、DB 大小与 in-use 比例、备份吞吐、proposal pending 数和观察窗口是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：etcd 写延迟分层定位与碎片整理滚动处置
- 难度：高级
- 高频程度：中
- 适合岗位：SRE / 云原生运维 / 数据库运维 / 平台工程师
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要在三成员 Raft 集群上把写延迟拆成 WAL fsync、Raft 复制、backend commit 多个阶段，区分周期性磁盘争用与持续碎片化两种叠加因素，在维护 quorum 的约束下按成员滚动 compact / defrag，并平衡“暂停备份止损”与“defrag 本身会持锁影响写入”之间的风险。

## 面试官考察点

- 是否理解 etcd 写路径的分层：WAL fsync、Raft 日志复制、Apply 到 boltdb 的 backend commit，各自对应什么指标。
- 是否能区分 `wal_fsync` 高和 `backend_commit` 高代表的不同瓶颈，而不是把“写慢”当成一个整体问题。
- 是否理解 defrag 的代价：defrag 会持有写锁阻塞写入，因此不能同时整理全部成员。
- 是否理解周期性写延迟与同盘备份任务这类外部 I/O 争用的时间相关性。
- 是否具备在维护 quorum 前提下滚动处置、逐成员验证的能力。

## 回答思路

1. 先确认写延迟的形态：是全时段升高还是周期性尖峰，尖峰周期是否与备份任务窗口重合。
2. 对比三个成员的 fsync P99：如果只有某个成员高，指向该节点磁盘；如果全成员同步升高，指向全局因素。
3. 拆分层指标：wal_fsync、backend_commit、proposal pending、peer RTT，判断瓶颈在磁盘、碎片还是网络。
4. 检查磁盘队列：备份吞吐 220MiB/s 与 etcd 同盘时，观察 iostat 队列深度和 await。
5. 止损与恢复：先暂停备份任务观察；再逐成员 compact + defrag，全程确认 quorum 不丢。
6. 验证：写延迟、proposal pending、告警和集群一致性恢复正常，再恢复备份任务并调整其时间窗口。

## 标准答案

### 1. 先确认影响面和紧急程度

第一步是量化“写慢”的形态和影响：

1. fsync P99 从 8ms 升到 95ms 是持续 20 分钟还是周期反复？
2. 写延迟升高期间，proposal pending 从 0 升到 1,100 意味着写入在排队，正在影响 API Server 的写请求。
3. 目前没有 NOSPACE，说明 quota 未满，问题不是空间耗尽，而是性能退化。
4. 影响面取决于该 etcd 集群上挂着什么：如果是 Kubernetes 控制面 etcd，写延迟会直接拖慢所有控制面操作。

紧急度：中等偏高。没有数据丢失风险（未触发 NOSPACE、未出现 leader 切换），但持续下去可能导致 API Server 写超时、控制器重试、甚至触发选举不稳。

### 2. 建立多个可证伪假设

**假设 A：同盘备份任务争用磁盘。** 备份任务以 220MiB/s 吞吐在运行，如果它与 etcd 数据目录共享同一块盘，会挤占 I/O 带宽，造成写延迟周期性升高。这个假设与“周期性”特征吻合。

**假设 B：数据碎片导致 backend commit 变慢。** DB 文件 18GiB 而 in-use 只有 7GiB，说明大量空间是历史版本残留（碎片）。boltdb 在碎片严重时，事务提交需要遍历或管理大量空闲页，commit 延迟升高。这个假设解释“持续偏高的基线”。

**假设 C：网络抖动导致 Raft 复制变慢。** 如果 leader 的写延迟由等待 follower 确认引起，peer RTT 或 follower 本地 apply 慢都会抬高整体写延迟。需要 peer RTT 和成员对比来验证。

三者可能叠加：碎片抬高了基线，备份任务周期性地把它推到 95ms 的尖峰。

### 3. 按风险、概率和验证成本排证据优先级

1. 成员间 fsync 对比：成本最低，能立刻区分“单节点问题”和“集群性问题”。
2. 分层指标：wal_fsync 与 backend_commit 的对比，判断瓶颈在 WAL 还是 boltdb。
3. 磁盘层：iostat 看 await、util 和队列深度，确认备份任务的 I/O 争用。
4. Raft 层：proposal pending、peer RTT、leader 状态，验证网络假设。
5. 时间相关性：备份任务窗口与延迟尖峰的对应关系。

### 4. 获取能区分假设的证据

- 如果 fsync P99 只在备份任务运行时升高，且 iostat 显示磁盘 util 接近饱和 → 支持假设 A。
- 如果 backend_commit 持续偏高而 wal_fsync 正常，且 in-use 7GiB 远小于 DB 18GiB → 支持假设 B（碎片）。
- 如果三个成员中只有 leader 或只有某个成员 fsync 高 → 指向该节点磁盘或该成员状态，而非全局配置。
- 如果 peer RTT 正常、proposal pending 升高与磁盘尖峰同步 → 排除网络（假设 C 不成立）。
- 如果碎片率高但 commit 延迟只在尖峰期升高，说明碎片是“放大器”而不是“触发器”。

### 5. 在业务约束内止损与恢复

约束是“不能同时 defrag 全部成员”，因为 defrag 会持有写锁，全集群同时 defrag 等于短暂失去写能力。处置顺序：

- 先暂停备份任务（可逆、低成本），观察 fsync P99 是否立即回落。这一步同时是止损和验证假设 A 的手段。
- 确认磁盘层恢复后，开始滚动碎片整理：先对 follower 执行 compact（压缩历史版本）再 defrag，整理完观察该成员追 leader 的速度和 fsync；确认健康后，再整理下一个 follower；最后才处理 leader，并在 defrag 期间确认其他成员能正常形成 quorum。
- 如果 defrag 期间 leader 必须被整理，可考虑先触发一次安全的 leader 转移（如果环境支持），减少对写路径的影响。
- 全程监控 proposal pending 和 API Server 写超时，随时准备回退。

### 6. 验证服务、数据和依赖恢复

- fsync P99 回到基线附近，proposal pending 回落到 0 附近。
- 备份任务恢复后，在其运行窗口内写延迟不再出现同样尖峰（验证时间窗口已调整）。
- 三个成员 apply 进度一致，无 leader 切换告警，无 NOSPACE。
- API Server 写请求延迟恢复正常，控制面操作（创建、更新、续约）无超时。

### 7. 区分直接原因、根因和放大因素

- 直接原因：磁盘 I/O 被备份任务争用，WAL fsync 延迟升高。
- 根因：备份任务与 etcd 数据目录同盘运行，且窗口与业务高峰重叠。
- 放大因素：碎片率高（DB 18GiB / in-use 7GiB）使 boltdb 事务提交本已偏慢，任何外部 I/O 争用都被放大成 95ms 的尖峰。

### 8. 防复发

- 备份任务迁移到独立磁盘或错峰执行，避免与 etcd 写高峰重叠。
- 定期监控 DB 大小与 in-use 比例，把碎片率纳入巡检，按计划滚动 compact / defrag。
- 建立 wal_fsync、backend_commit、proposal pending 的分层基线告警。
- defrag 操作固化为标准作业流程（逐成员、低峰期、带 quorum 监控）。

## 简短回答

我会先看写延迟的形态和成员差异：95ms 是周期性尖峰还是持续偏高，三个成员是否同步升高。然后分层定位：wal_fsync 高指向磁盘，backend_commit 高指向碎片，peer RTT 高指向网络。

从证据看，备份任务 220MiB/s 与 etcd 同盘是触发因素，碎片率高（18GiB DB 只有 7GiB 在用）是放大器。止损先暂停备份验证假设；确认后滚动整理：先 follower 后 leader，逐个 compact + defrag，全程保证 quorum。最后验证 fsync 回落、proposal pending 清零、无 leader 切换，再把备份错峰或换盘。

## 实战场景

### 环境

- 三成员 etcd 集群，承载 Kubernetes 控制面状态。
- 成员节点的 etcd 数据目录与一个数据库备份任务的存储目录在同一块磁盘上。
- 备份任务每天固定窗口运行，吞吐约 220MiB/s。

### 异常现象

- 写延迟周期性升高：观察窗口 20 分钟内，fsync P99 从 8ms 升至 95ms。
- 尖峰期间 proposal pending 从 0 升至 1,100，写入排队。
- 尖峰与备份任务运行窗口重合，备份结束时段未见明确回落证据。
- 未出现 NOSPACE，磁盘仍有可用空间。

### 已知条件

- DB 文件 18GiB，其中 in-use 约 7GiB，碎片率偏高。
- 三个成员均存活，未发生 leader 切换。
- etcd 版本对应环境中 freelist 的默认实现已知，碎片对 commit 延迟的影响可复现。
- 备份任务与 etcd 数据目录同盘，迁移备份需要约 1 小时准备时间。

### 排除条件

- 磁盘空间充足且无 NOSPACE，排除 quota 耗尽，但不排除碎片与 I/O 争用。
- 无 leader 切换与选举告警，但不能排除网络抖动在尖峰期被掩盖，仍需 peer RTT 验证。
- 备份任务暂停后延迟回落才能证明争用假设，不能仅凭时间重合下结论。

### 业务约束

- 不能同时 defrag 全部成员，任何时刻必须保证 quorum。
- 备份任务不能永久停止，只能暂停、错峰或迁移。
- defrag 会短暂阻塞该成员写入，必须在业务低峰执行并控制爆炸半径。

### 要求做出的处理判断

请说明：如何区分磁盘争用、数据碎片和网络抖动三类假设；先暂停备份还是先整理碎片；defrag 的滚动顺序和 quorum 保障；如何验证写延迟与一致性恢复；以及长期如何防复发。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| fsync P99 8ms → 95ms（20 分钟窗口） | 构造条件 | 量化写路径恶化，并用周期性特征指向时间相关的争用因素。 |
| DB 18GiB / in-use 7GiB | 构造条件 | 提示碎片率高，把碎片列为放大因素，与磁盘争用区分开。 |
| 备份吞吐 220MiB/s | 构造条件 | 量化同盘 I/O 争用强度，是验证“备份争用”假设的关键量级。 |
| proposal pending 0 → 1,100 | 构造条件 | 说明写入在排队，写延迟已传导到上层 API Server 写请求。 |
| 三成员 + 无 NOSPACE + 无 leader 切换 | 构造条件 | 界定处置约束（quorum 保护、滚动 defrag），并排除 quota 耗尽假设。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的配置、版本、监控口径、历史基线和业务 SLO 为准，不能把题中的数值当成通用生产阈值。

## 常见追问

### 追问 1：为什么不能三个成员同时 defrag？

defrag 会持有该成员的写锁，执行期间该成员无法写入。三个成员同时 defrag 等于整个集群短暂失去写能力，Raft 日志无法提交，API Server 写入全部失败。正确做法是逐个整理，任何时刻保持多数派可写：先 follower、后 leader，并监控 quorum 和 proposal pending。

### 追问 2：先 compact 再 defrag 有什么区别？

compact 是压缩历史版本，把旧 revision 删除，回收逻辑空间；defrag 是物理整理 boltdb 文件，把 compact 后留下的空闲页合并，回收物理空间。只 compact 不 defrag，DB 文件不会变小，碎片依然存在；只 defrag 不 compact，历史版本还在，整理收益有限。所以顺序通常是先 compact 再 defrag。

### 追问 3：wal_fsync 和 backend_commit 都升高时怎么判断谁先谁后？

wal_fsync 对应 WAL 顺序写，backend_commit 对应 boltdb 事务提交。如果 iostat 显示磁盘 await 同步升高，先怀疑外部 I/O 争用（同盘备份）；如果 backend_commit 单独偏高而 wal_fsync 正常，指向碎片导致的 freelist 管理开销。两者同时升高时，按时间顺序看谁先起跳、谁随备份暂停而恢复。

### 追问 4：defrag 期间 API Server 写请求怎么办？

defrag 期间该成员写入会短暂变慢或被排队，但 Raft 多数派仍可提交，写请求会由其他成员确认。关键是把 defrag 放在低峰期，缩短单成员阻塞时间，并监控 proposal pending 与 API Server 写延迟；如果出现明显排队，先停止 defrag 再评估。

## 易错点

- 看到“磁盘有空间、无 NOSPACE”就排除存储问题，忽略碎片和 I/O 争用。
- 把“写慢”当成单一指标，不拆 wal_fsync / backend_commit / peer RTT 分层定位。
- 三个成员同时 defrag，导致集群短暂失去写能力。
- 先 defrag 不先 compact，整理收益低，甚至引发不必要的锁等待。
- 用时间重合代替证据链，不验证“暂停备份后延迟是否回落”。
- 恢复备份任务时忽略错峰和换盘，几周后同样问题复发。

## 相关命令 / 配置 / 示例

```bash
# 分层看写路径指标（Prometheus 查询示例，实际按集群监控系统调整）
# etcd_disk_wal_fsync_duration_seconds_bucket
# etcd_disk_backend_commit_duration_seconds_bucket
# etcd_server_proposals_pending
# etcd_network_peer_round_trip_time_seconds

# 磁盘层观察 I/O 争用
iostat -x 1

# 查看成员与存储状态
ETCDCTL_API=3 etcdctl --endpoints=<endpoint-a>,<endpoint-b>,<endpoint-c> endpoint status -w table
ETCDCTL_API=3 etcdctl --endpoints=<endpoint-a> endpoint health

# 滚动整理：先 compact 历史版本，再对单个成员 defrag
ETCDCTL_API=3 etcdctl --endpoints=<endpoint-a> compact <revision>
ETCDCTL_API=3 etcdctl --endpoints=<endpoint-a> defrag

# 确认告警与集群一致性
ETCDCTL_API=3 etcdctl --endpoints=<endpoint-a> alarm list
ETCDCTL_API=3 etcdctl --endpoints=<endpoint-a> member list -w table
```

```conf
# etcd 启动参数示例：quota 与心跳相关，具体值按官方文档和集群规模验证
# --quota-backend-bytes=8589934592
# --heartbeat-interval=100
# --election-timeout=1000
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 故障恢复 / 流程
- 动画说明：可以展示“备份任务启动 → 同盘 I/O 争用 → WAL fsync 尖峰 → proposal pending 排队 → 暂停备份回落 → 逐成员 compact + defrag（先 follower 后 leader）→ quorum 保持 → 写延迟恢复”的时间线，以及 defrag 期间单个成员短暂不可写但集群仍可提交的状态变化。

## Desktop 复用说明

Desktop 可以把元信息、考察点、标准答案八步推理链、简短回答、实战场景六要素、数据与阈值说明表、常见追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
