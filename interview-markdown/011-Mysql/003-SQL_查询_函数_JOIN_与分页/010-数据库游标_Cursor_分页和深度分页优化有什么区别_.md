# 数据库游标、Cursor 分页和深度分页优化有什么区别？

# 题目：数据库游标、Cursor 分页和深度分页优化有什么区别？

## 面试官考察点

- 能否明确区分三种不同含义的"游标"：MySQL 服务端游标（`DECLARE CURSOR` 在存储过程中逐行处理，持有连接和事务上下文，每 FETCH 一次都要与存储引擎交互）、业务层 Cursor-Based Pagination（基于上一页最后一个排序键值继续查询，需要稳定且唯一的排序键）、API 中的游标令牌（如 Twitter 的 cursor 参数，本质是偏移量或位置编码），三者不应在面试回答中混用。
- 能否用 LIMIT 100000, 20 的 EXPLAIN 数据说明深分页的真正代价不是最后返回的 20 行——优化器必须扫描并丢弃前面 100000 行，丢弃操作的 I/O 和 CPU 成本与 offset 大小呈线性增长。
- 能否设计基于 `(created_at, id)` 联合索引的游标分页方案：上一页最后一个元素的 `(created_at, id)` 作为下一页的锚点，使用行值比较语法 `WHERE (created_at, id) < (?, ?)`，并解释为什么必须用行值比较而非拆分条件（拆分会破坏联合索引的一维顺序导致排序不准确）。

## 回答思路

1. 用具体的用户时间线场景建立对比：取第 5001-5020 条数据，分别写出 `OFFSET 5000 LIMIT 20` 和 `WHERE (created_at, id) < (last_ts, last_id) ORDER BY created_at DESC, id DESC LIMIT 20` 两种写法，说明后者如何利用联合索引直接定位起始行。
2. 深分页的 EXPLAIN 差异可视化：OFFSET 5000 版的 rows 估算 > 5000 且每行都需读取；游标版直接用索引定位到起始点，rows 约等于 LIMIT 值（20），Extra 可能显示 Using index（覆盖）。explain 是区分两种方案的最直观武器。
3. 回答产品追问"如果产品坚持要可跳页的分页"：说明主库直接跳页分页的上限（数据量 < 1 万行可接受），超出后应引入搜索系统（Elasticsearch/Solr）做搜索层，或采用"页码 → 游标"的映射服务维护最近查询的 offset→cursor 对应关系，而非在主库强行做深分页。

## 标准答案

数据库游标是在服务端逐行遍历结果集的机制，适合存储过程中的逐行处理，但会占用连接和事务上下文。业务里的 Cursor 分页通常指基于上一页最后一个排序键继续查询，不等于数据库游标。

LIMIT offset, size 深分页会丢弃 offset 之前的大量行，offset 越大越慢。Cursor 分页用 `id > last_id` 或 `(created_at,id) < (?,?)` 继续取下一页，可以利用索引直接定位。

优化深分页要有稳定排序键、联合索引和不可跳页的产品约束。需要跳到任意页的后台查询，应走搜索系统、临时结果集或异步导出，而不是主库直接大 offset。

## 简短回答

数据库游标是逐行遍历；业务 Cursor 分页是基于上一页游标继续查。深分页应避免大 OFFSET，用稳定排序键和联合索引。

## 实战场景

订单列表滚动加载使用 `(created_at,id)` 作为游标，每次取上一页最后一条之后的数据，避免 OFFSET 100000。

## 常见追问

### 追问 1：如何对比大 OFFSET 和 Cursor 分页的扫描量？

对比大 offset 的 `EXPLAIN SELECT id ... LIMIT 100000,20` 和 `WHERE id > last_id ORDER BY id LIMIT 20`，看扫描行数是否从跳过十万行变成索引定位；复合排序要验证 `(created_at,id)` 游标条件和联合索引方向一致。

### 追问 2：产品要求跳页时还能不能用 Cursor 分页？

生产要明确产品取舍：无限滚动和下一页适合 Cursor 分页，不能天然支持任意跳页；后台必须跳页或导出时，应走搜索、临时结果集或异步任务，避免主库大 offset 反复丢弃数据。

### 追问 3：深分页慢或翻页错乱时要保留哪些上下文？

现场要保留页码/offset、排序字段、最后一条游标值、`Rows_examined`、慢日志和相关索引；如果出现翻页重复或漏数据，还要保留并发写入时间点和排序键是否唯一稳定。

## 易错点

- 在分页 API 中用 `ORDER BY created_at DESC LIMIT offset, 20`，没有在 ORDER BY 中追加唯一列（如 id）——当多条记录 created_at 相同时，排序结果不唯一，前后翻页可能出现同一行出现在两页（翻页重复）或某行被跳过（翻页漏数据）。稳定排序是分页正确性的前提。
- 在游标分页中，上一页的 last_id 被硬编码在客户端作为下一请求的起始值——如果该行被删除后，`WHERE id > last_id` 将跳过被删除行之后的所有数据（因为 last_id 对应的行不再存在），应使用 `>=` 配合去重或做空页检测逻辑。
- 误认为存储过程中 `DECLARE CURSOR` 遍历百万行比逐条 SQL 查询高效——服务端游标每 FETCH 一行都要与存储引擎交互，整个过程持有事务和 Metadata Lock，比一次 SELECT + 应用层流式遍历更慢且更危险（更长时间持有锁和事务）。

## 相关命令 / 配置 / 示例

```sql
-- 深分页低效
EXPLAIN SELECT id FROM orders ORDER BY id LIMIT 100000, 20;
-- 游标分页
SELECT id, created_at FROM orders WHERE id > 100000 ORDER BY id LIMIT 20;
```
