# EXISTS 和 IN 在 MySQL 中如何选择？

# 题目：EXISTS 和 IN 在 MySQL 中如何选择？

## 面试官考察点

- 能否通过 EXPLAIN FORMAT=JSON 识别优化器对 EXISTS 和 IN 分别做了 semijoin（半连接）、materialization（物化）还是 DEPENDENT SUBQUERY（相关子查询），并解释三种优化策略的选择条件和代价差异——semijoin 用 FirstMatch/LooseScan 策略直接在 JOIN 阶段去重，物化会把子查询结果存入临时表后再 JOIN。
- 能否构造 NULL 值场景演示 NOT IN 的经典陷阱：当子查询结果集中包含 NULL 时，`col NOT IN (SELECT ...)` 整体返回空集——因为 `x != NULL` 结果为 UNKNOWN，导致 NOT IN 对所有行都无法确定真值，而 NOT EXISTS 不受此影响。
- 能否分析不同 MySQL 版本（5.6 vs 5.7 vs 8.0）中 IN 子查询的优化行为演进：5.6 中 IN 子查询可能因优化器缺陷走全表扫描，8.0 对 semijoin 策略（FirstMatch、LooseScan、DuplicateWeedout）做了显著完善，老版本的"EXISTS 一定比 IN 快"口诀可能在新版本中完全失效。

## 回答思路

1. 以"查询有订单的用户"为固定需求，分别写出 EXISTS、IN、INNER JOIN + DISTINCT 三种等价 SQL 写法，确保三种写法的语义完全一致。
2. 用实际测试对比：构造 users(10 万行) + orders(50 万行，user_id 有索引)，分别 EXPLAIN FORMAT=JSON 三种写法，重点关注驱动表顺序、rows 估算、Extra 中的 semijoin/FirstMatch 策略差异，并用 `SHOW WARNINGS` 观察优化器的最终改写结果——在 8.0 中三种写法可能生成完全相同的执行计划。
3. 重点演示 NOT IN + NULL 的翻车场景：构造子查询结果包含 NULL 的数据集，证明 `WHERE id NOT IN (1, 2, NULL)` 返回零行，而 `WHERE NOT EXISTS (SELECT 1 FROM ... WHERE ...)` 返回正确结果，并给出防护写法——子查询内加 `WHERE col IS NOT NULL`。

## 标准答案

IN 表达集合匹配，EXISTS 表达是否存在关联行。现代 MySQL 优化器会对很多子查询做半连接、物化或改写，所以不能简单背"EXISTS 一定快"或"IN 一定快"。

选择要看内外表数据量、索引、NULL 语义和执行计划。IN 子查询结果较小且可物化时很直观；EXISTS 适合相关子查询，只要找到一行就可返回。NOT IN 还要特别注意 NULL 造成结果为空或不符合预期。

生产判断以 EXPLAIN 和实际执行为准，必要时改写为 JOIN 或临时表，确保关联列有索引并避免对列使用函数。

## 简短回答

EXISTS 看存在性，IN 看集合匹配。性能取决于优化器改写、数据量、索引和 NULL 语义，必须看 EXPLAIN。

## 实战场景

查有订单的用户，可以用 EXISTS，也可以 JOIN 去重；如果订单表 user_id 有索引，两种计划可能都很好。

## 常见追问

### 追问 1：如何对比 EXISTS、IN 和 JOIN 的执行计划？

把 `EXISTS`、`IN` 和等价 `JOIN` 都跑 `EXPLAIN FORMAT=JSON`，看优化器是否做 semijoin、materialization 或子查询改写，并确认关联列索引、子查询结果规模和 `NOT IN` 遇到 NULL 时的返回差异。

### 追问 2：EXISTS 和 IN 的选择要看哪些业务边界？

生产取舍不要背"EXISTS 一定更快"，而是按外表/内表规模、NULL 语义、是否需要去重和索引情况选择；结果集小且稳定可物化时 `IN` 简洁，强相关存在性判断用 `EXISTS` 清楚，复杂场景可改 JOIN 或临时表。

### 追问 3：子查询慢或结果异常时要保留哪些信息？

现场要留 `EXISTS/IN/NOT IN` 原 SQL、子查询返回规模、是否存在 NULL、关联列索引、执行计划的半连接/物化信息和慢日志样本；如果结果异常，先保存能复现的边界数据再改写 SQL。

## 易错点

- 背诵"EXISTS 比 IN 快"的口诀作为金科玉律上线——在 MySQL 8.0 中优化器对 IN 子查询已经能做 semijoin 改写，执行计划可能与 EXISTS 完全一致。不看 EXPLAIN 就改写 SQL 属于盲目优化，且可能引入新的 SQL 错误。
- 在 DELETE/UPDATE 语句中使用 IN 子查询时没有注意到 MySQL 的限制：`DELETE FROM t WHERE id IN (SELECT id FROM t WHERE ...)` 会报 "You can't specify target table 't' for update in FROM clause"，需要用派生表（外层包一个 SELECT）或先查 id 写入临时表再执行。
- 忘记 IN 子查询中的结果集如果很大，优化器选择物化策略时会创建无索引的临时表——外部查询与物化临时表的关联可能变成全表扫描，因为临时表上没有索引。这种情况应评估改写为 EXISTS 或 JOIN 是否能利用原表索引。

## 相关命令 / 配置 / 示例

```sql
EXPLAIN SELECT * FROM users u WHERE EXISTS (SELECT 1 FROM orders o WHERE o.user_id=u.id);
EXPLAIN SELECT * FROM users WHERE id IN (SELECT user_id FROM orders WHERE status=2);
```
