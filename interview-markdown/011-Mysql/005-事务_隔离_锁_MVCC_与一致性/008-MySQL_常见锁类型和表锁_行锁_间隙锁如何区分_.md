# MySQL 常见锁类型和表锁、行锁、间隙锁如何区分？

# 题目：MySQL 常见锁类型和表锁、行锁、间隙锁如何区分？

## 面试官考察点

- 能否按层级分类锁：Server 层——MDL（元数据锁，DDL/DML 互斥）、表锁（`LOCK TABLES`）；InnoDB 引擎层行级——记录锁（锁索引记录）、间隙锁（锁索引记录之间的间隙）、临键锁（记录锁+间隙锁）、插入意向锁（INSERT 时等待间隙锁释放的信号）；InnoDB 表级——意向锁（IS/IX，协调行锁和表锁）、自增锁（AUTO-INC）。
- 能否讲清行锁的索引依赖：InnoDB 行锁锁的是索引记录而非数据行——如果 UPDATE 的 WHERE 条件没走索引，会扫描全表并在所有扫描到的记录上加锁，这是"一个没索引的 UPDATE 锁住全表"的根本原因。
- 能否区分不同锁等待的排查入口：MDL 等待看 `performance_schema.metadata_locks`+`SHOW PROCESSLIST`（`Waiting for table metadata lock`），InnoDB 行锁等待看 `performance_schema.data_locks`+`data_lock_waits`+`SHOW ENGINE INNODB STATUS`（LATEST DETECTED DEADLOCK 和锁等待段落）。

## 回答思路

1. 按粒度从大到小讲：表锁（MyISAM 时代遗留，InnoDB 中主要用于 DDL 或显式 `LOCK TABLES`）→MDL（DDL 需要排他 MDL，DML 持有共享 MDL，DDL 等不到 MDL 升级就是常见的 DDL 卡死场景）→意向锁（InnoDB 在表级别标记"表里有行被锁了"，用于协调表锁和行锁，不需要用户显式操作）→行级锁家族（记录锁/间隙锁/临键锁/插入意向锁）。
2. 用 EXPLAIN 连接锁行为：`type=ALL` 且无索引→全表扫描在 RR 下对所有扫描行加临键锁→并发写几乎全部阻塞；`type=range` 在 RR 下→对扫描的范围加临键锁，范围外的间隙也被锁→INSERT 在间隙中等待；`type=eq_ref`+唯一索引等值查找→只加记录锁（无间隙锁）。
3. 排查实践：锁等待报错→查 `data_lock_waits` 找到 `BLOCKING_ENGINE_TRANSACTION_ID`→查 `data_locks` 看阻塞者持有哪些锁模式和锁的索引→对被阻塞 SQL 做 `EXPLAIN` 看索引使用→修复路径：补索引、统一访问顺序、缩小事务范围、必要时降级隔离级别到 RC 减少间隙锁。

## 标准答案

MySQL 锁可以按粒度分为全局锁、表锁、行锁；按语义分为共享锁、排他锁、意向锁、记录锁、间隙锁、临键锁、自增锁和元数据锁。InnoDB 主要依赖行锁和 MVCC，但 DDL 和表级操作仍会涉及 MDL。

表锁锁整张表，冲突大但实现简单；行锁锁索引记录，粒度小但依赖索引。如果 UPDATE 条件没有走索引，可能扫描并锁住大量记录。间隙锁和临键锁用于范围当前读，防止幻读。

排查锁问题要看事务、processlist、performance_schema.data_locks 和 InnoDB status，定位谁持锁、谁等待、锁在哪个索引范围。

## 简短回答

锁有全局锁、表锁、行锁、MDL、记录锁、间隙锁、临键锁等。InnoDB 行锁依赖索引，没走索引可能锁很多行。

## 实战场景

按非索引字段更新订单状态，可能扫描大量行并造成锁等待，应先补索引或改写条件。

## 常见追问

### 追问 1：如何查看锁等待涉及的索引、锁模式和锁范围？

先用 `SHOW ENGINE INNODB STATUS\G` 看锁等待摘要，再查 `performance_schema.data_locks` 和 `data_lock_waits` 定位表、索引、锁模式和范围；同时对等待 SQL 做 `EXPLAIN`，确认是否因为没走索引导致行锁退化成大范围扫描锁。

### 追问 2：行锁、间隙锁和 MDL 的生产取舍分别是什么？

锁的取舍要围绕锁粒度和访问路径：能用唯一索引点查就不要范围扫，能用条件更新就不要先查后改，DDL 要避开高峰并关注 MDL；RR 下间隙锁能保护范围一致性，但热点写入场景可能需要改索引、拆分热点或评估 RC。

### 追问 3：锁等待现场如何区分记录锁、间隙锁、表锁和 MDL？

第一现场要保留持锁者和等待者 SQL、锁住的索引名、锁模式、`EXPLAIN`、表结构、事务开始时间和 MDL 情况；不要只截 `SHOW PROCESSLIST`，否则后续很难判断是记录锁、间隙锁、表锁还是 DDL 元数据锁。

## 易错点

- 认为"行锁就是锁一行"——InnoDB 行锁锁的是索引记录，一条 SQL 扫描了 100 行就可能在 100 行上加锁，和用户直觉的"我就改一行 WHERE id=1"差距巨大，`EXPLAIN` 中的 `rows` 是关键参考。
- 混淆 MDL 和 InnoDB 行锁的等待表现——DDL 被阻塞时 `SHOW PROCESSLIST` 显示 `Waiting for table metadata lock`，而行锁等待通常显示 `updating`，排查入口和使用的 `performance_schema` 表完全不同。
- 在 RR 下做范围 `DELETE`/`UPDATE` 不指定精确条件——触发临键锁锁住索引扫描的整个范围及相邻间隙，并发 INSERT 全部阻塞在插入意向锁上，这是许多"间歇性写入卡顿"的根因。

## 相关命令 / 配置 / 示例

```sql
SHOW ENGINE INNODB STATUS\G
SELECT * FROM performance_schema.data_locks\G
SELECT * FROM performance_schema.data_lock_waits\G
SHOW PROCESSLIST;
```
