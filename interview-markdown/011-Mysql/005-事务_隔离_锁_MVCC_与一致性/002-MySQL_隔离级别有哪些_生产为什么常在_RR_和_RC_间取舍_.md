# MySQL 隔离级别有哪些，生产为什么常在 RR 和 RC 间取舍？

# 题目：MySQL 隔离级别有哪些，生产为什么常在 RR 和 RC 间取舍？

## 面试官考察点

- 能否说出四种级别的核心差异：RU 不防脏读、RC 语句级快照防脏读但不可重复读、RR 事务级快照+next-key lock 防幻读、Serializable 退化串行执行——并能用具体 SQL 时序演示每种级别的行为。
- 能否讲清 RR 和 RC 的 ReadView 生成时机差异——RR 下事务首次快照读生成一个 ReadView 并复用，RC 下每条语句新建 ReadView——以及这对 "SELECT 两次结果是否一致" 的直接影响。
- 能否结合生产给出选择理由：主从复制用 ROW 格式时 RC 通常够用且间隙锁冲突更少，但报表/对账等依赖事务内可重复读语义的场景必须保留 RR。

## 回答思路

1. 从"每个级别解决了什么、没解决什么"递进讲解：RU 什么都不防→RC 防脏读但允许同一事务两次读结果不同→RR 防脏读+不可重复读+快照读防幻读→Serializable 串行防所有并发异常。用递进关系串联而非孤立背定义。
2. 展开 RR 的 next-key lock 机制：当执行范围条件的当前读（`SELECT FOR UPDATE`、`UPDATE`、`DELETE`）时，InnoDB 对扫描到的索引记录加临键锁（记录锁+间隙锁），阻止其他事务在该范围内 INSERT。这是 RR 能防幻读的机制，也是 RR 比 RC 锁冲突更多的根源。
3. 给出生产决策路径：先确认 binlog_format（ROW 降低对 RR 的依赖）→再评估业务代码是否依赖事务内可重复读→最后权衡锁冲突和一致性需求——大多数互联网 OLTP 用 RC+ROW binlog 是合理选择。

## 标准答案

四种隔离级别是 READ UNCOMMITTED、READ COMMITTED、REPEATABLE READ、SERIALIZABLE。MySQL InnoDB 默认是 REPEATABLE READ，它通过 MVCC 和 next-key lock 在很多场景下避免幻读。

RR 下一致性读在同一事务内看到同一个 ReadView，适合需要重复读取稳定结果的业务；RC 每个语句生成新 ReadView，能减少部分锁冲突，更接近很多互联网业务的读已提交语义。

生产选择要看业务一致性、锁冲突、复制模式和历史兼容。不能只说默认 RR，一定要说明当前环境为什么选它，长事务和锁等待怎么治理。

## 简短回答

隔离级别有 RU、RC、RR、Serializable。MySQL 默认 RR，生产常根据一致性和锁冲突在 RR/RC 间取舍。

## 实战场景

高并发更新库存时，如果 RR 下间隙锁冲突明显，可评估 RC，但必须验证业务是否依赖可重复读语义。

## 常见追问

### 追问 1：如何确认当前会话和实例实际使用的隔离级别？

先查全局和会话级 `transaction_isolation`，再用两个会话分别在 RC/RR 下做"事务内两次查询、另一会话提交更新"的对比；如果涉及范围更新，还要用 `SHOW ENGINE INNODB STATUS\G` 或 `performance_schema.data_locks` 看是否出现 next-key lock。

### 追问 2：RR 切到 RC 前要评估哪些一致性和锁冲突风险？

RR 适合依赖事务内稳定视图、范围当前读防幻读的业务，但更容易出现间隙锁冲突；RC 通常锁冲突小、和部分互联网读已提交语义更贴近，但要确认代码不依赖可重复读，切换前必须灰度验证死锁率、锁等待和一致性用例。

### 追问 3：隔离级别调整后出现异常应采集哪些锁和变更证据？

保留当前隔离级别、正在等待的 SQL、`innodb_trx`、`data_locks/data_lock_waits`、死锁片段和慢日志样本；如果刚调整过 RC/RR，还要记录变更时间、实例范围和业务报错，用来判断是锁冲突下降还是一致性假设被破坏。

## 易错点

- 以为 RR 级别"完全防止幻读"——RR 的快照读确实看不到其他事务新插入的行，但当前读（`SELECT FOR UPDATE`/`UPDATE`）仍可能碰到并发插入的行，只是被间隙锁阻塞而非"读到"。
- 在 STATEMENT 格式 binlog 下使用 RC 隔离级别——RC+STATEMENT 组合中非确定性函数（`NOW()`、`RAND()`）、`LIMIT` 无 `ORDER BY` 等场景会导致主从数据不一致，这是经典故障组合。
- 盲目认为隔离级别越高越安全——Serializable 下每条 `SELECT` 隐式加 `LOCK IN SHARE MODE`，高并发下退化为串行执行，性能代价远超一致性收益。

## 相关命令 / 配置 / 示例

```sql
SHOW VARIABLES LIKE 'transaction_isolation';
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
SELECT @@transaction_isolation;
```
