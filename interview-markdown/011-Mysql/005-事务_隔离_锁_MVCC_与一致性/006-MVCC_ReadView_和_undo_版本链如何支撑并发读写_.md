# MVCC、ReadView 和 undo 版本链如何支撑并发读写？

# 题目：MVCC、ReadView 和 undo 版本链如何支撑并发读写？

## 面试官考察点

- 能否讲清一行数据的多版本物理结构：隐藏列 `DB_TRX_ID`（最近修改该行的事务 ID）、`DB_ROLL_PTR`（回滚指针指向 undo 中上一版本）、`DB_ROW_ID`（无主键时的隐式行 ID），undo 中通过回滚指针串联成单向版本链。
- 能否对比 RR 和 RC 下 ReadView 生成策略的差异及后果：RR 事务首次快照读时创建 ReadView 并复用→版本链可能跨越整个事务生命周期→长事务拖住 purge；RC 每条语句新建 ReadView→版本链释放更快但每次读都要重新判断可见性。
- 能否指出 MVCC 的代价面并关联生产指标：`Innodb_history_list_length` 表示 undo 中未 purge 的版本数→对应最老 ReadView→对应最长事务→形成"版本链长→长事务→应用代码"的排查链路。

## 回答思路

1. 从"没有 MVCC 会怎样"反向推导：如果只有锁，读操作也需要加共享锁→读写互相阻塞→高并发 OLTP 场景下写入阻塞所有查询→MVCC 让普通 `SELECT` 不加锁直接读 undo 历史版本，读不阻塞写、写不阻塞读。
2. 展开可见性判断算法：ReadView 包含 `m_ids`（创建时所有活跃事务 ID 列表）、`min_trx_id`（低水位）、`max_trx_id`（高水位）。一行数据的可见性判断——`trx_id < min`→可见；`trx_id IN m_ids`→不可见，需沿 `DB_ROLL_PTR` 在 undo 链中回溯找更早版本；`trx_id >= max`→不可见。
3. 强调 undo 版本链的"债"：长事务的 ReadView 不释放→purge 线程无法清理其低水位之前的旧版本→history list 膨胀→一致性读需要遍历更长的版本链才能找到可见版本→查询延迟上升。排查时从 `Innodb_history_list_length` 反向定位到最老的 `innodb_trx.trx_started`。

## 标准答案

MVCC 是多版本并发控制。InnoDB 每行隐藏事务 id 和回滚指针，更新时生成新版本并把旧版本放入 undo 链。普通一致性读根据 ReadView 判断哪个版本对当前事务可见。

ReadView 包含活跃事务集合、低水位和高水位。RR 下事务第一次一致性读生成 ReadView 并复用；RC 下每条语句生成新的 ReadView，所以能看到其他事务后续提交。

没有 MVCC，读写更容易互相阻塞，普通 SELECT 也可能等待写锁。MVCC 提升并发，但长事务会阻止旧版本清理，导致 undo 膨胀和查询变慢。

## 简短回答

MVCC 通过隐藏字段、undo 版本链和 ReadView 让读写并发。RR 复用 ReadView，RC 每语句新建。长事务会拖累版本清理。

## 实战场景

一个报表事务开着不提交，可能让 purge 线程无法清理旧版本，导致 undo 增长和查询变慢。

## 常见追问

### 追问 1：如何验证 RR/RC 下 ReadView 生成时机和 undo 链压力？

用 `information_schema.innodb_trx ORDER BY trx_started` 找最老 ReadView，再看 `SHOW GLOBAL STATUS LIKE 'Innodb_history_list_length';` 和 InnoDB status 的 purge 进度；两会话下 RR/RC 分别读取同一行，可以验证 ReadView 复用和每语句新建的差异。

### 追问 2：MVCC 提升并发的代价为什么会落到 undo 和 purge？

MVCC 的生产取舍是用 undo 空间和版本链换读写并发：普通读不加锁适合高并发查询，但长事务会拖住 purge；报表、导出和备份要控制快照生命周期，必要时放到从库或离线库，不能让线上 OLTP 长时间背版本债。

### 追问 3：版本链过长导致查询变慢时要保留哪些指标？

第一现场重点保留最老事务的连接、SQL、启动时间、`Innodb_history_list_length`、undo 表空间水位和 purge 状态；如果查询突然变慢，还要保存执行计划和一致性读耗时，判断是不是版本链过长而不是单纯索引问题。

## 易错点

- 以为 MVCC 是"数据库保留多份完整数据可随意选择版本"——实际只有一行当前数据加上 undo 中的增量差异（旧值），版本链中的历史版本是通过当前行+undo 记录反向"还原"出来的，不是存储了完整副本。
- 在 RR 下开长事务只读不写也危害大——只读事务不持行锁但持有 ReadView，阻止 purge 清理旧版本，导致全库 undo 膨胀和查询变慢，很多人只关注写事务持锁而忽视只读事务的 undo 债。
- 把 `Innodb_history_list_length` 高当成 bug——它本身是 MVCC 正常运作的表现，但持续增长且不回落说明有长事务拖住 purge，需要定位最老事务而非调整 InnoDB 参数。

## 相关命令 / 配置 / 示例

```sql
SELECT * FROM information_schema.innodb_trx ORDER BY trx_started;
SHOW ENGINE INNODB STATUS\G
SHOW GLOBAL STATUS LIKE 'Innodb_history_list_length';
```
