# MySQL 常见日志有哪些，分别用于什么场景？

# 题目：MySQL 常见日志有哪些，分别用于什么场景？

## 面试官考察点

- 能否按层级分类并说明每种日志的存储位置和管控参数：Server 层——error log(启动/崩溃/复制错误，`log_error`)、slow query log(慢 SQL 治理，`slow_query_log`+`long_query_time`)、general log(全量请求记录，慎用)、binlog(复制/PITR/CDC)；引擎层——redo log(崩溃恢复，循环写)、undo log(回滚+MVCC)。
- 能否为不同排查场景选择正确的日志组合：查询慢→slow log+`EXPLAIN`；主从复制中断→error log+`SHOW REPLICA STATUS`+relay log+binlog；崩溃/重启→error log(InnoDB recovery 段落)；锁等待/死锁→`SHOW ENGINE INNODB STATUS`；审计追溯→general log(短期)+审计插件。
- 能否讲清各日志的磁盘开销差异：general log 全量记录开销极大（生产不应常开）、slow log 可通过 `long_query_time` 和 `log_slow_admin_statements` 控制量、binlog 必须开且需规划磁盘（ROW 格式日志量更大）、redo log 固定空间循环写。

## 回答思路

1. 按"出什么问题看什么日志"组织：启动/连接/崩溃/复制错误→error log（`SHOW VARIABLES LIKE 'log_error'`）；SQL 执行慢→slow query log（`mysqldumpslow` 或 `pt-query-digest` 分析）；主从复制延迟/中断→relay log+`SHOW REPLICA STATUS\G`+error log；死锁/锁等待→`SHOW ENGINE INNODB STATUS`（LATEST DETECTED DEADLOCK 段落）；数据恢复→binlog（`mysqlbinlog` 解析+按时间/位置回放）。
2. 讲各日志的采集和管理策略：slow log 配 `long_query_time`+`log_queries_not_using_indexes`+`log_slow_admin_statements`→用 `pt-query-digest` 分析后轮转；binlog 配 ROW 格式+`sync_binlog=1`+`binlog_expire_logs_seconds` 自动清理；general log 只在排查时临时开启且用完立即关闭——长期开启会迅速撑满磁盘。
3. 补充 relay log 和 redo/undo 的不可见性：relay log 是从库缓存的 binlog 副本，看 `SHOW REPLICA STATUS` 的 `Relay_Log_File/Pos`；redo/undo 是引擎内部日志，不直接可读，通过 `SHOW ENGINE INNODB STATUS` 的 LOG 段落和 history list 间接观察。

## 标准答案

MySQL 常见日志包括 error log、general log、slow query log、binlog、relay log、redo log、undo log。不同日志层级和用途不同，不能混为一谈。

error log 看启动、崩溃、复制和严重错误；slow log 用于慢 SQL 治理；general log 记录所有请求但开销大；binlog 用于复制和恢复；relay log 是从库中继日志；redo/undo 属于 InnoDB 事务恢复和回滚。

故障排查要按问题选择日志。查询慢看慢日志和执行计划，主从问题看 binlog/relay log 和复制状态，崩溃看 error log 和 InnoDB recovery 信息。

## 简短回答

日志包括 error、general、slow、binlog、relay、redo、undo。每类服务不同排查和恢复场景。

## 实战场景

从库复制中断时，不应只看慢日志，要看 `SHOW REPLICA STATUS`、relay log 和 error log。

## 常见追问

### 追问 1：如何分别确认 slow、error、binlog 和 relay log 状态？

按日志类型分别验证：`slow_query_log` 看慢 SQL，`log_error` 看错误日志路径，`SHOW BINARY LOGS` 看 binlog，`SHOW REPLICA STATUS\G` 看 relay/复制；redo/undo 则主要通过 InnoDB status 和相关状态变量侧面观察。

### 追问 2：general log、slow log 和 binlog 的开启成本如何取舍？

日志不是开得越全越好：general log 排障有用但开销和敏感信息风险高，slow log 适合长期治理，binlog 影响磁盘和恢复能力，redo 刷盘影响提交延迟；生产要按问题开启、限时采集、做好脱敏和保留策略。

### 追问 3：日志清理或轮转前要保留哪些恢复链路信息？

日志类故障要先保留对应原始日志文件、时间范围、时区、实例 ID、binlog/relay 位点、慢日志样本和 error log 上下文；如果要轮转或清理日志，先确认备份与复制不再依赖，避免把恢复链条删断。

## 易错点

- 开启 general log 排查问题后忘记关闭——general log 记录每一条客户端 SQL，生产实例长期开启会迅速占满磁盘并显著拖慢性能（每条 SQL 都写文件），是常见的"排查问题引发新问题"的案例。
- 清理 binlog 用 `rm` 命令而非 `PURGE BINARY LOGS TO`——`rm` 删除 binlog 文件后 `mysql-bin.index` 索引文件未更新，`SHOW BINARY LOGS` 仍显示已删除的文件，复制报"找不到 binlog 文件"错误。
- 排查从库复制延迟只看 relay log 不看 error log——从库 SQL 线程因错误停止时 error log 中会有明确错误信息（如主键冲突、表不存在），跳过错误 `SET GLOBAL sql_slave_skip_counter=1` 可能导致数据不一致，应先评估影响。

## 相关命令 / 配置 / 示例

```sql
SHOW VARIABLES LIKE 'slow_query_log';
SHOW VARIABLES LIKE 'log_error';
SHOW BINARY LOGS;
SHOW REPLICA STATUS\G
```
