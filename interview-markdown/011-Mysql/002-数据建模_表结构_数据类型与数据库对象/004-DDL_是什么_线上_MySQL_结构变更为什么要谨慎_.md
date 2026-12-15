# DDL 是什么，线上 MySQL 结构变更为什么要谨慎？

# 题目：DDL 是什么，线上 MySQL 结构变更为什么要谨慎？

## 面试官考察点

- 能否按 MySQL 版本说出不同 ALTER TABLE 操作的 algorithm 支持情况：`INSTANT`（8.0.12+ 仅支持加列默认值等少数操作）、`INPLACE`（不改行格式的操作）、`COPY`（重建表，最慢且空间翻倍）——并能用 `ALTER TABLE ... ALGORITHM=INSTANT` 先探测再执行。
- 能否画出 MDL 锁的等待链条：一个未提交的长事务持有表的 MDL_SHARED_READ → ALTER TABLE 申请 MDL_EXCLUSIVE 被阻塞 → 后续所有的 `SELECT` 和 `DML` 申请 MDL_SHARED_READ 排队在 ALTER 后面 → 整张表的所有读写全部卡住，不是只有 DDL 在等待。
- 能否比较 gh-ost 和 pt-online-schema-change 的工作原理差异：gh-ost 基于 binlog 回放 + 触发器（可选），可以在从库执行以减少主库负载；pt-osc 依赖触发器在行变更时同步数据——工具选择影响变更对业务的侵入程度。

## 回答思路

1. 用一个真实的 DDL 事故时间线讲排查过程：22:00 执行 `ALTER TABLE orders ADD COLUMN ...` → 发现卡住 → `SHOW PROCESSLIST` 看到 MDL 等待 → `information_schema.innodb_trx` 发现 3 小时前开始的未提交事务持有该表的 MDL 锁 → `KILL` 那个事务后 ALTER 继续执行 → 但此时主从延迟已经飙到 2000s——逐步展示完整的排查和决策链路。
2. 给出不同表大小对应的变更策略对照：< 10 万行 → 直接在低峰期 `ALTER TABLE` 窗口变更；10 万-1000 万行 → `ALGORITHM=INPLACE` 或 `INSTANT` 优先；> 1000 万行 → gh-ost 或 pt-osc 在线变更——每种方式都有具体的行数参考和前置检查步骤。
3. 最后讲 DDL 回滚的陷阱：`ADD COLUMN` 可以通过 `DROP COLUMN` 回滚（但数据已经丢失了）；`MODIFY COLUMN` 缩小 VARCHAR 长度可能已经截断数据，回滚时数据不可恢复；`DROP TABLE` 的回滚不是 `CREATE TABLE` 而是从备份恢复——回滚策略必须在执行前就确定。

## 标准答案

DDL 是 Data Definition Language，用来定义和修改数据库对象，例如 CREATE、ALTER、DROP、TRUNCATE、RENAME。它改变的是结构，不是普通业务行数据，因此影响范围和回滚方式与 DML 不同。

线上 ALTER TABLE 可能触发表重建、元数据锁、长时间复制延迟、磁盘空间放大和回滚困难。即使 MySQL 支持 online DDL，也要看版本、存储引擎、变更类型和表上并发事务。

生产做 DDL 要先在从库或测试环境演练，确认执行算法、锁级别、耗时和空间；大表优先考虑 gh-ost、pt-online-schema-change 或原生 INSTANT/INPLACE 能力，并准备回滚和限流。

## 简短回答

DDL 用于定义或变更结构。线上 DDL 要评估 MDL、锁表、表重建、空间、复制延迟和回滚，不能在高峰期直接改大表。

## 实战场景

给 5 亿行订单表新增字段，应先确认 MySQL 版本是否支持 INSTANT，再评估从库延迟和磁盘空间，必要时用在线变更工具。

## 常见追问

### 追问 1：如何验证线上 DDL 会使用哪种算法和锁级别？

先在测试或从库执行同类 `ALTER TABLE ... ALGORITHM=INSTANT`，用返回结果确认算法是否被接受，再查 `SHOW PROCESSLIST` 和 `performance_schema.metadata_locks` 看 MDL 阻塞；大表还要记录耗时、磁盘空间、复制延迟和回滚方案。

### 追问 2：大表结构变更时如何选择原生 DDL 或在线变更工具？

生产取舍要按表大小、MySQL 版本、变更类型和高峰流量决定：小表可窗口期直接改，大表优先 INSTANT/INPLACE 或 gh-ost、pt-osc；涉及重建表、改主键、改大字段时要准备灰度、限流、备份和回滚。

### 追问 3：ALTER 卡住或阻塞业务时第一现场要保留什么？

第一现场要保留原始 DDL、执行中的 ALTER、MDL 等待链、长事务、主从延迟、磁盘余量和工具日志。处理时先判断能否安全 kill 阻塞源或暂停变更，避免盲目重启导致更长恢复。

## 易错点

- 认为 `ALGORITHM=INPLACE` 的 DDL 不会阻塞 DML——INPLACE 在准备和提交阶段仍然需要短暂的 MDL 排他锁，如果有长事务一直持有 MDL 共享锁，这段"短暂"的排他锁也拿不到，DDL 会一直等待直到超时。
- 在 MySQL 5.6 上用 `ALTER TABLE ... ADD INDEX` 不指定 `ALGORITHM=INPLACE`——默认可能走 COPY 算法，对大表意味着创建临时表并复制全量数据，磁盘空间需要额外一倍，且全程持有 MDL 排他锁。
- gh-ost 执行过程中手动 `KILL` 了 gh-ost 的连接但没有清理幽灵表（`_gho` 和 `_ghc` 后缀的表）——下次 gh-ost 运行会因为残留表名冲突而报错，且幽灵表占用磁盘空间不会被 MySQL 自动清理。

## 相关命令 / 配置 / 示例

```sql
ALTER TABLE orders ADD COLUMN source TINYINT NOT NULL DEFAULT 0, ALGORITHM=INSTANT;
SHOW PROCESSLIST;
SELECT * FROM performance_schema.metadata_locks WHERE OBJECT_NAME='orders';
```
