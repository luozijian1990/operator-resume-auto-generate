# MySQL ORDER BY 是如何执行的，什么时候会 filesort？

# 题目：MySQL ORDER BY 是如何执行的，什么时候会 filesort？

## 面试官考察点

- 能否解释"filesort"这个命名的误导性——filesort 不一定写磁盘：当排序数据量小于 `sort_buffer_size` 时在内存中完成（快速排序算法），只有超出时才使用临时文件做归并排序，并说明 `max_length_for_sort_data` 如何决定优化器选择"全字段排序"还是"rowid 排序"。
- 能否用联合索引 `(a,b,c)` 说明 ORDER BY 利用索引避免 filesort 的三个前提：排序列是索引的最左连续前缀、所有排序列的 ASC/DESC 方向一致、排序之前没有范围条件打断索引顺序。
- 能否分析 `ORDER BY RAND()`、`ORDER BY FIELD(col, ...)` 等表达式排序必然触发 filesort 的原因，并给出生产中的替代方案（应用层随机采样、映射表、预计算排序列）。

## 回答思路

1. 用一条具体的慢 SQL 复现问题：`SELECT * FROM orders WHERE user_id=100 ORDER BY created_at DESC LIMIT 20`，用 EXPLAIN 对比有无 `(user_id, created_at)` 联合索引时的 Extra 差异——无索引时 Extra 显示 Using filesort，有联合索引后 Using filesort 消失，type 变为 ref。
2. 深入临时文件触发机制：当排序数据超过 sort_buffer_size，且 max_length_for_sort_data 限制使优化器选择"全字段排序"模式时，说明 InnoDB 如何通过归并排序将数据分片写入临时文件，并用 `SHOW GLOBAL STATUS LIKE 'Sort_merge_passes'` 和 `Sort_scan` 监控磁盘排序次数。
3. 给出优化优先级排序：第一步调整联合索引让 WHERE + ORDER BY 对齐（收益最大）；第二步减少 SELECT 返回列让行变窄（降低排序数据总量）；第三步谨慎评估调大 sort_buffer_size 的风险（会话级分配，高并发下瞬时内存可能耗尽）；第四步考虑业务降级（缩小查询时间窗口、异步导出）。

## 标准答案

ORDER BY 可以直接利用索引顺序，也可能触发 filesort。若 WHERE 条件和 ORDER BY 能匹配同一个联合索引方向，MySQL 可以按索引顺序返回，避免额外排序。

filesort 不是一定写磁盘，它表示 MySQL 额外排序。数据量小可能在内存完成，数据量大或行太宽会使用临时文件。sort_buffer_size、max_length_for_sort_data、LIMIT、字段宽度都会影响成本。

设计排序 SQL 要把过滤、排序、分页一起看。常见优化是建立联合索引、减少返回列、使用覆盖索引、避免函数表达式排序，深分页改成游标条件。

## 简短回答

ORDER BY 能走索引最好；否则会 filesort，可能产生临时文件。优化要结合 WHERE、ORDER BY、LIMIT 和联合索引。

## 实战场景

订单列表按用户和时间倒序展示，应建立 `(user_id, created_at, id)` 索引，而不是只给 created_at 单列索引。

## 常见追问

### 追问 1：如何判断 ORDER BY 是否触发了 filesort？

用 `EXPLAIN` 验证 `WHERE user_id=... ORDER BY created_at DESC,id DESC LIMIT ...` 是否命中 `(user_id,created_at,id)` 这类联合索引，重点看 Extra 里有没有 `Using filesort`；同时用 `SHOW GLOBAL STATUS LIKE 'Sort%'` 和慢日志确认排序次数、扫描行数和临时文件风险。

### 追问 2：排序场景什么时候该建联合索引而不是调参数？

生产上要在"新增联合索引"和"接受 filesort"之间按数据量取舍：小结果集内存排序可接受，大流量列表页应让过滤、排序、分页共用一个索引，并控制返回列宽度，避免为了排序单独调大 `sort_buffer_size` 掩盖 SQL 问题。

### 追问 3：filesort 或临时文件飙升时现场要看什么？

现场要保留触发 filesort 的 SQL、真实 LIMIT/offset、`EXPLAIN` Extra、`Sort_merge_passes`/`Sort_scan` 变化、临时目录或磁盘告警和相关索引定义；处理前先确认是否深分页或新增排序字段导致计划变化。

## 易错点

- 相信"ORDER BY id DESC 一定会走主键索引"——当 WHERE 条件过滤后优化器选择了某个二级索引作为驱动路径时，返回行的主键顺序可能已被破坏，ORDER BY id 同样需要 filesort。EXPLAIN 的 Extra 才是唯一证据。
- 在线上直接 `SET GLOBAL sort_buffer_size = 16M` 来"急救"filesort 慢查询——sort_buffer_size 是会话级分配，每个需要排序的线程都会独立分配，高并发场景下（如 500 并发排序查询）瞬时额外内存可能达到 500*16M=8GB，导致 OOM。
- 认为 `LIMIT 20` 意味着排序最多只需处理 20 条记录——filesort 在应用 LIMIT 之前必须先找出所有满足 WHERE 的行，做完整排序后取前 20 条。如果 WHERE 匹配了 100 万行，filesort 就要排序 100 万行，LIMIT 不能减少排序的输入数据量。

## 相关命令 / 配置 / 示例

```sql
EXPLAIN SELECT id, amount FROM orders WHERE user_id=1001 ORDER BY created_at DESC, id DESC LIMIT 20;
SHOW GLOBAL STATUS LIKE 'Sort%';
SHOW VARIABLES LIKE 'sort_buffer_size';
```
