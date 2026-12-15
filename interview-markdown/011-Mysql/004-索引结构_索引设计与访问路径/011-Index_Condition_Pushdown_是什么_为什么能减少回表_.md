# Index Condition Pushdown 是什么，为什么能减少回表？

# 题目：Index Condition Pushdown 是什么，为什么能减少回表？

## 面试官考察点

- 能否准确描述 ICP 的两个生效前提：① 查询必须走 type=range/ref/ref_or_null 的索引访问路径（type=ALL 的全表扫描和 type=index 的全索引扫描不触发 ICP）② 过滤条件中有一部分列在索引中但不能用于索引定位（如范围条件后的等值列、最左前缀断点后的列），这些列才可以被下推到存储引擎层过滤。
- 能否通过对比 `optimizer_switch` 中 `index_condition_pushdown=on` 和 `off` 状态下的同一条 SQL 执行耗时，并结合 `HANDLER_READ_NEXT` 状态的差值，定量证明 ICP 减少了回表到 server 层的行数——而不只是背诵 Extra 中的 Using index condition 关键字。
- 能否解释 ICP 和 MRR（Multi-Range Read）的关系与区别：ICP 在存储引擎层利用索引列条件过滤以减少不必要的回表；MRR 将二级索引回表时需要的聚簇索引主键值先排序再进行批量随机读转换为顺序读——两者可同时生效且功能互补，但它们优化的不是同一个环节（ICP 优化"是否回表"，MRR 优化"如何回表"）。

## 回答思路

1. 用一条"ICP 不生效就性能崩溃"的典型 SQL 开篇：联合索引 `(zipcode, lastname, firstname)`，查询 `WHERE zipcode='100000' AND lastname LIKE 'Z%' AND firstname='John'`。无 ICP 时：InnoDB 根据 zipcode 范围将匹配行全部返回给 server 层，server 层再逐一检查 lastname 和 firstname 条件，大量不满足 firstname 的行白跑了一次回表。有 ICP 时：InnoDB 在扫描 zipcode 匹配范围时直接在索引层面用 lastname 和 firstname 条件过滤，只有同时满足三个条件的行才回表。
2. 验证 ICP 效果的定量方法：`SET optimizer_switch='index_condition_pushdown=off'` → 记下 `SHOW SESSION STATUS LIKE 'Handler_read_next'` → 执行查询 → 记差值 A → `SET optimizer_switch='index_condition_pushdown=on'` → 重复上述步骤得差值 B → A > B 说明 ICP 生效（更多行在存储引擎层被过滤，没送到 server 层）。
3. 说明 ICP 的适用边界和局限：不能下推的条件类型包括——不在索引中的列、子查询条件、存储过程和函数调用结果、以及 `SELECT ... FOR UPDATE` 的锁定读取场景（因为行锁检查需要 server 层参与判断 MVCC 可见性）。

## 标准答案

索引下推 ICP 是 MySQL 在存储引擎层利用索引中的条件先过滤一部分记录，再决定是否回表。它常用于联合索引中部分条件不能用于定位但仍在索引列上的场景。

没有 ICP 时，存储引擎可能把满足前缀范围的记录都回表给 server 层再过滤；有 ICP 时，能在二级索引扫描阶段先判断后续索引列条件，减少回表次数。

ICP 是否生效要看执行计划 Extra 中的 Using index condition。它不能代替合理联合索引，也不能过滤不在索引中的列。

## 简短回答

索引下推把部分 WHERE 条件下推到存储引擎，在索引扫描阶段过滤，减少回表。看 EXPLAIN 的 Using index condition。

## 实战场景

联合索引 `(zipcode, lastname, firstname)`，按 zipcode 范围和 lastname 条件查询时，ICP 可减少回表。

## 常见追问

### 追问 1：如何通过 Using index condition 验证 ICP 生效？

用联合索引场景跑 `EXPLAIN`，重点看 Extra 是否出现 `Using index condition`；再关闭或调整 `optimizer_switch` 对比回表次数和耗时，验证 ICP 是在二级索引扫描阶段先过滤索引列条件。

### 追问 2：ICP 能减少回表但为什么不能替代联合索引设计？

生产取舍要说明 ICP 是减少回表的优化，不是索引设计替代品；如果过滤列不在索引里或联合索引顺序很差，ICP 帮不上忙，仍要回到联合索引、返回列和选择性的设计。

### 追问 3：ICP 相关计划变化时要保留哪些优化器信息？

现场要保留 `EXPLAIN` Extra、`optimizer_switch`、联合索引定义、WHERE 条件中哪些列在索引内、Rows_examined 和回表相关耗时；版本升级后计划变化时也要记录 MySQL 版本和统计信息更新时间。

## 易错点

- 期待 ICP 能解决"联合索引跳过最左列"的问题——例如联合索引 `(a,b,c)`，查询 `WHERE b=1 AND c=2`（跳过了 a），ICP 不能变魔术让这个索引被选中作为访问路径。ICP 的前提是"索引已经被优化器选中用于定位"，它只能在定位后的扫描阶段做额外的列过滤。
- 在 MySQL 5.5 或更早的环境中期望 ICP 生效——ICP 是 MySQL 5.6 版本引入的特性（MariaDB 5.3 更早引入了类似机制），如果管理的系统仍运行老版本，就不能依赖 ICP 来减少回表，必须用联合索引设计或覆盖索引做弥补。
- 在 EXPLAIN 中只看了 type 和 key，完全没有注意 Extra 中的 Using index condition，导致故障排查时误判"这个索引只有前缀生效，性能应该很差"，而实际 ICP 在存储引擎层默默过滤了大量后续列的条件，查询的实际性能比 EXPLAIN 看起来要好得多。

## 相关命令 / 配置 / 示例

```sql
EXPLAIN SELECT * FROM users WHERE zipcode='100000' AND lastname LIKE 'Z%';
SHOW VARIABLES LIKE 'optimizer_switch';
```
