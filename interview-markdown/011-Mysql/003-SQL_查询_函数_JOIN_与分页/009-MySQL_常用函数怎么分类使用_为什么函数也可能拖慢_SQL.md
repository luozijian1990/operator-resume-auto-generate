# MySQL 常用函数怎么分类使用，为什么函数也可能拖慢 SQL？

# 题目：MySQL 常用函数怎么分类使用，为什么函数也可能拖慢 SQL？

## 面试官考察点

- 能否列举 5 种以上对索引使用产生副作用的函数场景：`DATE(col)` 日期函数包列、`LOWER(col)` 字符集不匹配时触发隐式函数、`CONCAT(col, suffix)` 字符串拼接、`col + 0` 隐式类型转换、`JSON_EXTRACT(col, '$.key')` JSON 路径提取，并各用 EXPLAIN 证明索引失效前后的 type 变化（ref/range→ALL）。
- 能否区分"函数放在常量侧"和"函数放在列侧"的性能差异：`WHERE created_at >= CURDATE()`（CURDATE() 在常量侧，执行一次，索引可用）vs `WHERE DATE(created_at) = CURDATE()`（DATE() 在列侧，每行都要计算，索引失效），并解释原因是对列应用函数破坏了 B+ 树的排序性。
- 能否说明 MySQL 8.0 的函数索引（Functional Index / Generated Column + INDEX）如何解决必须对列做函数运算的场景，以及函数索引的维护限制——不能使用 NOW()、RAND() 等非确定性函数。

## 回答思路

1. 用日期查询作为核心演示：一条 `WHERE DATE(created_at) = '2026-06-24'` 的 SQL，先用 EXPLAIN 证明 type=ALL（全表扫描），再改写为 `WHERE created_at >= '2026-06-24' AND created_at < '2026-06-25'`，证明 type=range 走索引，rows 从百万级降到几十。
2. 展开隐式类型转换的"隐蔽函数"问题：orders 表中 user_id 定义为 VARCHAR(32)，但应用传入的绑定参数是整数，MySQL 会对每行的 user_id 做 `CAST(user_id AS SIGNED)` 隐式转换——等价于对索引列包了函数，导致索引失效。用 `SHOW WARNINGS` 可观察隐式转换的提示信息。
3. 给出工程化对策：不允许在 WHERE 子句的过滤列上包函数作为编码规范的第一条，确实需要的场景（如大小写不敏感查询）使用 Generated Column + INDEX 或在写入时做规范化预处理，把性能代价放在写入侧而非查询侧。

## 标准答案

MySQL 函数可以按字符串、日期时间、数值、条件、聚合和 JSON 分类。常见如 CONCAT、SUBSTRING、DATE_FORMAT、NOW、IFNULL、CASE、COUNT、SUM、JSON_EXTRACT。

函数使用要注意可读性和索引。对索引列做函数运算，例如 DATE(created_at)=...，通常会让普通索引失效，改成范围条件更好。隐式类型转换也是函数类问题，会导致扫描和结果错误。

生产 SQL 中函数应放在返回值或常量侧，避免在过滤列上包函数。复杂计算可考虑生成列、函数索引、预计算字段或离线任务。

## 简短回答

函数按字符串、时间、条件、聚合、JSON 等分类。过滤条件中对索引列使用函数常导致索引失效，应改成范围查询或生成列。

## 实战场景

按天查订单不要写 `DATE(created_at)=CURDATE()`，应写 `created_at >= CURDATE() AND created_at < CURDATE()+INTERVAL 1 DAY`。

## 常见追问

### 追问 1：如何验证函数包裹索引列导致索引失效？

把 `DATE(created_at)=CURDATE()` 和范围写法分别跑 `EXPLAIN`，对比 key、type、rows 和 Extra，验证函数包在索引列上是否导致扫描扩大；隐式转换场景还要执行 `SHOW WARNINGS` 和检查字段类型。

### 追问 2：过滤条件中的函数应该如何改写或预计算？

生产取舍是把函数尽量放在常量侧或 SELECT 展示侧，过滤列保持原值可走索引；确实需要按表达式检索时，再评估生成列、函数索引或预计算字段的写入成本和兼容性。

### 追问 3：函数条件慢查询要保留哪些类型和边界信息？

现场要留原 SQL、字段类型、绑定参数类型、`EXPLAIN`、`SHOW WARNINGS`、慢日志和相关索引；如果是日期函数引发慢查询，还要保留时区、日期边界和改写后的范围条件样本。

## 易错点

- 用 `SELECT * FROM table WHERE col = NOW()`——NOW() 本身在查询期间只计算一次（是确定性函数），放在右值不会影响索引使用，但面试中很多人把"对列用函数（如 DATE(col)）"和"SQL 中有函数（如 NOW()）"混为一谈，回答成"只要 SQL 中有函数就不走索引"——这是错误的。
- 在一条复杂的 SQL 中同时使用了 CONCAT、JSON_EXTRACT 和 CASE WHEN，发现慢查询后逐个把所有用函数的列都改成计算列——没有先确认哪个函数的列在 WHERE/JOIN 条件中（只有过滤列上的函数才影响索引），SELECT 列表中的 DATE_FORMAT/CONCAT 不会导致索引失效，也不需要计算列。
- 错误地认为设置 `sql_mode = ''` 可以避免隐式类型转换——这只会关闭严格模式下的数据校验和零日期等行为控制，隐式类型转换是优化器/执行器内部的类型强制行为，完全不受 sql_mode 控制。

## 相关命令 / 配置 / 示例

```sql
EXPLAIN SELECT * FROM orders WHERE DATE(created_at)=CURDATE();
EXPLAIN SELECT * FROM orders WHERE created_at >= CURDATE() AND created_at < CURDATE() + INTERVAL 1 DAY;
SELECT IFNULL(nickname, 'unknown') FROM users;
```
