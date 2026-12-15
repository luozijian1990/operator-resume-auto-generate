# binlog 有什么作用，STATEMENT、ROW、MIXED 如何选择？

# 题目：binlog 有什么作用，STATEMENT、ROW、MIXED 如何选择？

## 面试官考察点

- 能否讲清 binlog 的三大核心作用及其对应的消费方：主从复制（从库 IO/SQL 线程回放 binlog 事件）→时间点恢复 PITR（全量备份+binlog 回放到指定时间点）→CDC/数据变更捕获（Canal/Debezium 等工具消费 binlog 流做异构同步或事件驱动）。
- 能否对比三种格式的精确行为及一致性风险：STATEMENT 记录 SQL 原文（体积小但 `NOW()`/`RAND()`/`LIMIT` 无 `ORDER BY`/触发器/UDF→主从不一致风险）；ROW 记录每行变更前后完整镜像（最可靠但体积大）；MIXED 自动选择（STATEMENT 优先，非确定性场景自动降级 ROW）——生产推荐 ROW。
- 能否讲清 ROW 格式中 `binlog_row_image` 的影响：FULL(记录所有列)→MINIMAL(只记变更列+主键)→NOBLOB(无 BLOB 时 MINIMAL，有 BLOB 时 FULL)→影响 binlog 体积和 CDC 工具的可用性。

## 回答思路

1. 先讲"为什么需要 binlog 而不仅靠 redo"：redo 是引擎级物理日志只服务 InnoDB、不记录 SQL→binlog 是 Server 级逻辑日志跨存储引擎、记录 SQL/行事件→redo 不能用于跨引擎复制和按时间点恢复→binlog 是复制生态和 PITR 的基础设施。
2. 展开格式选择：STATEMENT→体积小但非确定性函数+触发器+环境差异→主从不一致风险（实际已很少用）；ROW→每行变更前后各列完整记录→复制最准确、CDC 可用、但日志量大；MIXED→非确定场景自动降级 ROW→但切换边界不透明→排查比纯 ROW 更难→生产推荐直接 ROW。
3. 讲生产关注点：磁盘规划（保留天数 × 日均 binlog 量）、`sync_binlog` 设置（1=每次事务 fsync vs N=每 N 个事务 fsync）、`server_id` 唯一性（复制环路防护）、binlog 自动清理（`binlog_expire_logs_seconds`）。

## 标准答案

binlog 是 MySQL server 层日志，记录已提交变更，用于主从复制、时间点恢复、审计和 CDC。它不同于 InnoDB redo，跨存储引擎并服务复制生态。

STATEMENT 记录 SQL，体积小但遇到非确定函数、触发器或环境差异可能不安全；ROW 记录行变更，复制最准确但体积较大；MIXED 在两者间自动选择。生产通常优先 ROW。

企业选择还要看恢复粒度、复制一致性、binlog 体积、保留周期和下游 CDC 工具。关键参数包括 log_bin、binlog_format、sync_binlog、expire_logs_days/binlog_expire_logs_seconds。

## 简短回答

binlog 用于复制、恢复和 CDC。ROW 最可靠，STATEMENT 体积小但有一致性风险，生产常用 ROW。

## 实战场景

要用 Canal/Debezium 做 CDC，通常要求开启 binlog 且格式为 ROW，并设置合适的 server_id 和保留期。

## 常见追问

### 追问 1：如何确认 binlog 是否开启、格式和当前位点？

查 `log_bin`、`binlog_format`、`sync_binlog`、`server_id` 和 `SHOW BINARY LOGS;`，再用 `mysqlbinlog --base64-output=DECODE-ROWS -vv` 抽样确认 ROW 事件；有 CDC 时还要核对下游消费位点和 binlog 保留期。

### 追问 2：STATEMENT、ROW、MIXED 的一致性和日志量如何取舍？

格式选择要明确风险：ROW 复制和 CDC 最可靠但日志量大，STATEMENT 体积小但非确定 SQL 有一致性风险，MIXED 依赖自动判断；生产通常选 ROW，并通过保留周期、磁盘容量和归档策略解决体积问题。

### 追问 3：binlog 磁盘满、复制或 CDC 异常时要保留哪些位点？

binlog 相关事故要保留当前 binlog 文件、position/GTID、`SHOW MASTER STATUS` 或等价输出、`SHOW REPLICA STATUS\G`、错误日志和下游 CDC 位点；磁盘满时不要先 purge，先确认备份、从库和 CDC 是否还依赖这些日志。

## 易错点

- 在 ROW 格式下仍用 `mysqlbinlog` 不加 `-vv` 直接查看 binlog 文件——ROW 格式的 binlog 中 DML 事件是 base64 编码，不加 `-vv` 看到的是乱码而非 SQL，容易误以为 binlog 损坏或为空。
- 配置 MIXED 格式后以为"系统自动判断就永远安全"——MIXED 的切换策略不覆盖所有危险场景，部分边缘 SQL 仍会以 STATEMENT 格式记录，排查起来比纯 ROW 更难（你不知道一条 SQL 最终以什么格式记录的）。
- 在多级复制链中 `server_id` 重复或不设——binlog 中 `server_id` 标识事件最初的写入来源，重复会导致从库检测到自己的 server_id 出现在回放事件中而跳过（复制环路防护机制静默丢数据），排查极难发现。

## 相关命令 / 配置 / 示例

```sql
SHOW VARIABLES LIKE 'log_bin';
SHOW VARIABLES LIKE 'binlog_format';
SHOW BINARY LOGS;
mysqlbinlog --base64-output=DECODE-ROWS -vv mysql-bin.000123 | less
```
