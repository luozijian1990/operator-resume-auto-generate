# etcd 触发 NOSPACE 后如何安全恢复写入并验证？

# 题目：etcd 触发 NOSPACE 后如何安全恢复写入并验证？

## 使用说明

本题考察 etcd 空间配额告警（NOSPACE）的机制理解与安全恢复顺序。已有场景题覆盖同主题的故障处置流程，因此本题聚焦机制层面：告警为什么持久化、恢复顺序为什么不能颠倒、compact 与 defrag 的差异、以及恢复后的验证项。适合高级岗位，重点看候选人能否解释“为什么这么做”而不是背命令。

## 元信息

- 分类目录：k8s
- 技术主题：etcd 空间配额告警的机制与安全恢复顺序
- 难度：高级
- 高频程度：中
- 适合岗位：SRE / 云原生运维 / 数据库运维
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要在“集群只读”的在线约束下，理解配额检查、告警的 Raft 持久化、MVCC 压缩与磁盘碎片整理之间的机制差异与先后依赖，并评估 defrag 的阻塞影响与版本风险、设计恢复后的多节点一致性验证；涉及在线约束、不可逆风险权衡和防复发治理，属于高级故障恢复决策。

## 面试官考察点

- 是否理解 NOSPACE 的触发机制：db 大小超过 `--quota-backend-bytes` 时配额模块产生告警，且告警通过 Raft 同步并持久化到 db。
- 是否理解恢复顺序的依赖：官方推荐先 compact 回收历史版本（告警期间允许执行）、再逐端点 defrag 归还物理空间、最后 disarm 清除写保护；“调大配额 + disarm”是应急恢复写路径的过渡手段，缺一步会失败或很快复发。
- 是否区分 compact（回收逻辑空间，db 文件不缩小）与 defrag（整理物理空间，会阻塞写并消耗磁盘空间）。
- 是否能给出恢复后的验证项：写入恢复、各节点 revision 与 key 数一致、db 大小回落，并说明如何防复发。

## 回答思路

1. 先给结论：NOSPACE 是配额层产生并经 Raft 持久化的集群级告警，告警未 disarm 前数据写请求（Put/Delete/Txn）被 API 层与 Apply 层拒绝；官方推荐恢复顺序是“compact → defrag → disarm”，“调大配额 + disarm”是应急恢复写路径的过渡手段。
2. 解释触发机制：MVCC 保留历史版本，历史版本不压缩时 db 持续增长，超过配额后数据写请求被拒，而 compact/defrag 这类维护操作在告警期间仍可执行。
3. 解释为什么 disarm 放最后、为什么 compact 后 db 文件不缩小、defrag 的风险与版本边界。
4. 讲恢复后的验证与防复发：endpoint status、hashkv、key 数对比、开启自动压缩。

## 标准答案

### 结论

etcd 的 NOSPACE 不是磁盘满，而是 db 文件大小超过 `--quota-backend-bytes` 配额后，配额模块触发 `mvcc: database space exceeded` 并把集群切为只读：告警经 Raft 持久化，未 disarm 前数据写请求（Put/Delete/Txn）被 API 层与 Apply 层拒绝，但 compact/defrag 这类维护操作不经过配额写检查，告警期间仍然允许执行。官方推荐的恢复顺序是：先 `etcdctl compact` 回收历史版本 → 逐端点 `etcdctl defrag` 归还物理空间 → 最后 `etcdctl alarm disarm` 清除写保护。顺序背后是依赖关系：只 compact 不 defrag，db 文件不缩小、disarm 后很快再次触发；只 disarm 不回收空间，写保护消失但空间没释放，下一次写又把告警打回来；仅扩配额不 disarm，告警仍持久化在 db 中，写请求依旧被拒。若恢复窗口紧张，可以把配额调大到合理值（不超过约 8GB 的官方建议上限）并滚动生效，配合 `alarm disarm` 作为应急过渡方案先恢复写入，再补做 compact/defrag。

### 触发机制：配额与告警持久化

etcd 的 MVCC 机制下每次写都产生新 revision，历史版本需要靠压缩（compact）回收。若未开启自动压缩，历史版本持续累积，db 文件增长直到超过配额。触发时配额模块产生 NOSPACE 告警，这个告警会通过 Raft 同步到所有节点并持久化到 db 中——这正是“为什么必须 disarm”的机制原因：告警不是进程内状态，重启不会自动消失，未 disarm 前数据写请求（Put/Delete/Txn）在 API 层和 Apply 层都会被拒绝。注意告警拦截的是数据写路径，compact/defrag 这类维护操作不经过配额写检查，告警期间仍可执行——所以官方顺序是先把历史版本 compact 掉、再逐端点 defrag 归还物理空间、最后才 disarm 清除写保护。理解这点后，恢复顺序就自然成立：先清数据（compact）、再还空间（defrag）、最后清告警（disarm）。

### compact 与 defrag 的差异

compact 删除历史版本，回收的是逻辑空间：压缩 treeIndex 并删除 boltdb 中无效 revision 的 key，但释放的页面进入 freelist，db 文件大小不会缩小，只是后续写请求可以复用这些空闲页。所以“compact 后 db 大小没变”是正常现象，不是失败。defrag 才真正整理物理空间：把 db 重组为紧凑文件、归还磁盘空间。但 defrag 有明确成本：执行期间该节点写请求被阻塞（defrag 需要独占 db 文件），且需要额外的磁盘空间容纳临时文件；多节点集群要对所有节点逐个执行（可用 `etcdctl defrag --cluster` 或逐节点执行）。还要注意版本边界：早期版本存在 defrag 临时文件未清理的缺陷（修复版本约在 v3.2.29 / v3.3.19 / v3.4.4），生产集群应使用较新稳定版本并在变更前核对官方 changelog，以官方文档为准。

### 告警期间的读写边界与影响面

NOSPACE 的只读是“写路径只读”，不是集群冻结：读请求（Get/Range）与 Raft 日志同步不受配额写检查拦截，leader 选举照常进行；被拒绝的是所有需要经过配额写检查的数据写请求（Put/Delete/Txn）。这带来两个操作细节。其一，恢复期间业务仍可读，但依赖写路径的机制会照常演进——例如租约续期被拒时，对应 key 会按 TTL 正常过期，恢复写入后要复查关键租约与选主相关 key 的状态，具体行为以官方文档为准。其二，告警随 Raft 同步，新加入或重启的节点同样处于告警状态并拒写，所以“重启恢复”无效；这也是应急路径里“扩配额”必须与 disarm 配套的原因：只扩配额不 disarm，全集群（含新节点）依旧只读。排障时的好处是拒绝发生在 Apply 层、错误是显式的：客户端与 apiserver 日志中直接可见 `mvcc: database space exceeded`，不会被静默丢弃。

### 恢复与验证

恢复操作本身要控制节奏：若采用临时扩配额作为应急过渡，建议滚动修改各节点配置，避免一次重启多数节点；compact 的 revision 取当前 revision，注意不能对旧 revision 重复 compact（会报 `required revision has been compacted`），也不能超过当前 revision（报 future revision）。恢复后至少验证：执行一次写测试（`etcdctl put`）确认写入恢复；`etcdctl endpoint status` 查看各节点 db 大小回落、revision 一致；`etcdctl endpoint hashkv` 对比各节点 hash 一致（防 Apply 层不一致）；`etcdctl get "" --prefix --count-only` 对比 key 数。防复发：开启自动压缩（`--auto-compaction-mode=periodic --auto-compaction-retention` 或 revision 模式），监控 db 使用率与 `etcd_mvcc_db_total_size_in_bytes` 等指标并设置预警，评估写入模式（高频写大 value 的场景要控制 value 大小与写入频率）。

### 监控指标与告警设计

防复发的关键是让“使用率”可观测，而不是等 NOSPACE 再救火。核心指标包括：db 物理大小 `etcd_mvcc_db_total_size_in_bytes`（defrag 后才回落）、逻辑使用量 `etcd_mvcc_db_total_size_in_use_in_bytes`（compact 后回落）、配额 `etcd_server_quota_backend_bytes`、以及 key 数与 revision 增长速率。

告警阈值不要抄一个通用百分比：应结合集群的写入基线与增长斜率，估算“从当前使用率到配额耗尽还剩多久”，再倒推预警线，并预留完成一次 compact/defrag 所需的窗口——阈值必须保证告警触发后还有足够时间在低峰期执行恢复，而不是被迫在业务高峰做 defrag。配额上限也不是越大越好：db 越大，defrag 耗时、内存占用与恢复风险越大，官方建议上限约 8GB 正是出于这个权衡。指标口径随版本演进，具体以 etcd 官方 metrics 文档为准。

## 简短回答

NOSPACE 是 db 超过 `--quota-backend-bytes` 配额后集群变只读，告警经 Raft 持久化，未 disarm 前数据写请求（Put/Delete/Txn）被拒，但 compact/defrag 维护操作在告警期间仍可执行。官方恢复顺序：先 `compact` 回收历史版本 → 逐节点 `defrag` 归还物理空间 → 最后 `alarm disarm` 清除写保护。缺一步都会出问题：只 compact 不 defrag 文件不缩小、disarm 后很快再触发；只 disarm 不回收空间，下次写又把告警打回；仅扩配额不 disarm 依旧拒写。“调大配额（建议不超过 8GB）+ disarm”是应急恢复写路径的过渡方案，先让写入恢复再补 compact/defrag。compact 只回收逻辑空间，db 文件不缩小，defrag 才缩文件，但 defrag 阻塞写且需要额外磁盘空间，早期版本还有临时文件缺陷。恢复后验证写测试、各节点 endpoint status 与 hashkv 一致，并开启自动压缩防复发。

## 实战场景

某 Kubernetes 集群的 etcd 突然拒绝所有写：apiserver 报 `etcdserver: mvcc: database space exceeded`，新 Pod 无法创建，`kubectl create` 批量失败。判断：`etcdctl alarm list` 显示 NOSPACE；`etcdctl endpoint status` 显示 db 大小约 2.1GB，恰好越过默认 2GB 配额；检查启动参数确认未配置自动压缩，且监控面板上 db 使用率曲线在故障前一周持续线性上升（写入基线高、历史版本无人回收），确认是历史版本累积触发 NOSPACE，而非宿主机磁盘满（`df` 显示磁盘尚有大量余量）。

处理顺序：先 `etcdctl compact <当前revision>` 压缩历史版本（告警期间 compact 允许执行），观察逻辑使用量回落、db 文件大小未缩小（符合预期，属正常现象）；低峰期对三节点逐节点执行 `etcdctl defrag` 归还物理空间，db 文件从约 2.1GB 回落到几十 MB，期间单节点写请求短暂阻塞，其余两节点维持多数派写入；最后 `etcdctl alarm disarm` 清除写保护并确认 `alarm list` 为空。若恢复窗口紧张，可先将三节点 `--quota-backend-bytes` 调至 6GB 并逐节点滚动重启（避免同时重启破坏多数派），再 `alarm disarm` 作为应急过渡先恢复写入，随后补做 compact/defrag。

验证恢复：写入一个测试 key 成功；三节点 `endpoint status` 的 revision 与 db 大小一致；`endpoint hashkv` hash 一致；`count-only` key 数一致；复查关键租约与选主相关 key 未因 TTL 过期丢失。防复发：为集群启用 periodic 自动压缩（如保留 1h），并新增两条告警——db 使用率与配额比例超过预警线（阈值结合写入基线与增长斜率估算）、使用率在告警后仍持续上升；此后按月复盘 db 增长斜率，把配额使用率纳入集群健康看板。

## 常见追问

### 追问 1：为什么官方顺序是 compact → defrag → disarm，而不是先 disarm？

告警拦截的是数据写请求（Put/Delete/Txn），compact/defrag 是维护操作、不经过配额写检查，告警期间仍然允许执行，所以可以先把历史版本 compact 掉、再逐端点 defrag 归还物理空间，最后 disarm 清除写保护。反过来先 disarm 的问题是：写保护一解除，db 文件里仍然塞满未回收的历史版本与碎片，下一个写入立刻再次越过配额把告警打回来，甚至陷入反复告警的循环。同理，如果只扩配额不 disarm，告警仍持久化在 db 中，写请求依旧被拒；“调大配额 + disarm”只能作为应急恢复写路径的过渡方案——先让写入恢复，再补做 compact/defrag 回收空间。所以 compact → defrag → disarm 是官方推荐的恢复顺序，不是习惯。

### 追问 2：defrag 期间业务写入会怎样，如何降低影响？

defrag 需要对 db 文件做独占式重组，节点上的写请求会被阻塞，直到 defrag 完成；对三节点集群逐节点执行时，只要不出现双节点同时 defrag 加故障叠加，多数派仍可服务。降低影响的做法：低峰执行、逐节点串行、给 defrag 预留足够磁盘空间（临时文件）、监控该节点写延迟与 leader 心跳。注意 defrag 不会自动切换 leader，若 leader 所在节点 defrag 时间过长，可考虑先做 leader 转移再 defrag，具体以官方运维文档为准。

### 追问 3：compact 之后，Watch 或历史版本查询会不会受影响？

会。compact 删除指定 revision 之前的历史版本，依赖旧 revision 的 Watch（从过旧 revision 恢复的 watcher）会收到 `mvcc: required revision has been compacted`，需要用当前 revision 重新建立 Watch。因此保留窗口要覆盖业务需求：自动压缩的 retention 要大于最长的客户端断线重连窗口与快照恢复需求。如果某些消费者依赖长历史版本，压缩策略需要与业务方对齐，不能为了释放空间无差别压缩。

### 追问 4：为什么 defrag 不能对全集群并行执行？逐节点串行的停顿怎么评估？

因为 defrag 期间该节点写请求被阻塞。若同时对所有节点执行，等于在 defrag 窗口内集群失去全部写能力——leader 被阻塞时写提议无法及时处理，业务写全面失败；逐节点串行则其余两个节点仍构成多数派，写路径只损失单节点吞吐。停顿评估看两点：db 文件大小（越大重组越慢）与磁盘性能；对 leader 所在节点可先转移 leadership 再 defrag，缩短写延迟影响。此外 defrag 需要额外磁盘空间容纳重组产物，空间不足会失败，执行前要核对可用空间，具体以官方运维文档为准。

## 易错点

- 把 NOSPACE 当成“磁盘满了”去清理宿主机磁盘，实际是 db 配额，磁盘清理无效。
- 只调大配额不 disarm，集群依旧只读；或只 disarm 不压缩，空间很快再次耗尽。
- 认为 compact 后 db 文件应该变小，误判为操作失败。
- 在业务高峰对所有节点同时 defrag，导致写阻塞与选举抖动叠加。
- 恢复后不验证节点间数据一致性（hashkv / revision / key 数），掩盖 Apply 层或运维操作引入的不一致。
- 开启自动压缩后就不再关心 defrag：自动压缩只等价于定期 compact，物理文件仍需定期 defrag 回收，两者机制不同。

## 相关命令 / 配置 / 示例

```bash
# 查看当前告警与状态
etcdctl alarm list
etcdctl endpoint status --write-out=table

# 恢复顺序（官方推荐）：先压缩历史版本（告警期间允许执行）
etcdctl compact <revision>

# 逐端点碎片整理，归还物理空间（低峰期执行）
etcdctl defrag --cluster

# 最后取消告警、清除写保护（必须在空间回收之后）
etcdctl alarm disarm

# 应急过渡：恢复窗口紧张时，可先扩配额（配置文件或启动参数，建议不超过 8GB）
# 再 disarm 恢复写入，随后补做 compact/defrag
etcd --quota-backend-bytes=$((6*1024*1024*1024))
```

```bash
# 恢复后验证：写测试、大小与一致性
etcdctl put /healthcheck "$(date +%s)"
etcdctl endpoint status --write-out=table
etcdctl endpoint hashkv
etcdctl get "" --prefix --count-only
```

```bash
# 开启自动压缩（periodic 示例），防复发
etcd \
  --auto-compaction-mode=periodic \
  --auto-compaction-retention=1h
```

```promql
# 防复发监控：db 使用率与配额比例（告警阈值结合写入基线与增长斜率设计）
etcd_mvcc_db_total_size_in_bytes / etcd_server_quota_backend_bytes > 0.8

# 逻辑使用量：compact 后观察其回落；物理大小需 defrag 后才回落
etcd_mvcc_db_total_size_in_use_in_bytes
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化
- 动画说明：适合动画化 NOSPACE 状态机：db 增长越过配额 → 告警产生并经 Raft 同步持久化到各节点 → 集群进入只读（数据写请求被 API/Apply 双拒绝，compact/defrag 仍可执行）→ 按“compact → defrag → disarm”顺序逐步恢复 → 各节点写恢复并验证一致。可重点展示 compact 后文件大小不变（freelist 复用）与 defrag 后物理缩小的对比，以及“仅扩配额不 disarm 写请求被继续拒绝”与“应急过渡先扩配额 + disarm 恢复写入、再补 compact/defrag”两个分支。

## Desktop 复用说明

P2 desktop 可把“恢复顺序四步 + 验证四步”提取为步骤卡；把 NOSPACE 状态机标记为“状态变化”动画候选；命令块可直接作为 draft inbox 的命令示例；来源备注中的版本边界可作为 P2 后续核验任务项。
