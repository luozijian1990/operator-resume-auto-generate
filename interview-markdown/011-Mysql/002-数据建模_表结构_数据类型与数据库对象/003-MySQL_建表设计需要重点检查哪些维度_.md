# MySQL 建表设计需要重点检查哪些维度？

# 题目：MySQL 建表设计需要重点检查哪些维度？

## 面试官考察点

- 能否列出一个完整的建表 checklist 并说明每一项在 MySQL 中对应的检查命令：字符集用 `SHOW CREATE TABLE` 验证、行格式用 `SELECT ROW_FORMAT FROM information_schema.tables`、索引基数用 `SHOW INDEX` 中的 `Cardinality`——把设计评审变成可执行的检查。
- 能否说明"表设计"和"查询模式"之间的依赖关系：先列出这个表的所有查询 SQL（按主键查、按状态列表查、按时间范围查），再决定建哪些索引及索引列的顺序——索引设计不应在表结构定稿之后才补，否则大概率需要二次变更。
- 能否评估一个表设计的容量增长风险：用 `(当前行数 × (平均行长 + 索引长度) × 月增长率 × 12)` 估算一年后的大小，再对照 `innodb_buffer_pool_size` 判断热数据是否能全部缓存在内存中——用数字而不是感觉做容量规划。

## 回答思路

1. 以一个交易流水表为例从头走一遍完整设计过程：定义实体和唯一标识（trade_no）→ 确定主键类型（BIGINT vs VARCHAR trade_no）和聚簇索引策略 → 枚举查询条件（按用户、按时间、按状态）→ 选择性高的列放联合索引前缀 → 字段类型逐一匹配范围 → 估算增长和归档周期。
2. 引入一个 review 视角：拿到一个待审核的建表 SQL，检查"不该出现的信号"——`CHARSET=utf8` 而不是 `utf8mb4`（emoji 不支持）、`VARCHAR(255)` 对所有字段都用 255（没有按业务上限设计）、`DEFAULT NULL` 和 `NOT NULL` 混用没有标准、缺少 `created_at`/`updated_at` 审计字段。
3. 最后讲建表后的持续观测：`SHOW TABLE STATUS` 看 `Avg_row_length` 是否和设计预期相符、`information_schema.tables` 看 `DATA_FREE` 是否说明有过多碎片——表设计不是写完 DDL 就结束，上线后仍需验证。

## 标准答案

建表设计要先从业务语义出发：表代表什么实体或事实，主键是什么，唯一约束是什么，字段是否可空，状态枚举如何演进，时间字段和审计字段是否完整。不要先堆字段再补索引。

MySQL 侧要关注 InnoDB、字符集、排序规则、行格式、字段类型、默认值、主键长度、二级索引、唯一索引和数据增长。大表设计还要考虑归档、分区或分表边界。

运维管理上，DDL 要评估锁表、复制延迟、回滚方案和变更窗口。跨库表管理的语法不同，但核心都是 schema 可读、约束清晰、变更可控。

## 简短回答

建表要明确实体、主键、唯一约束、字段类型、索引、字符集、增长和 DDL 风险。MySQL 生产默认优先 InnoDB。

## 实战场景

设计交易流水表时，应使用 BIGINT 主键、唯一交易号、DECIMAL 金额、状态字段、创建更新时间和按查询模式设计索引。

## 常见追问

### 追问 1：如何检查建表 SQL 是否覆盖主键、约束、类型和索引？

围绕 `CREATE TABLE payment_flow` 检查是否有 BIGINT 主键、唯一交易号、DECIMAL 金额、状态字段、创建更新时间和符合查询模式的索引，再用 `SHOW CREATE TABLE`、`SHOW TABLE STATUS` 验证引擎、字符集、行数和自增增长。

### 追问 2：高增长业务表设计时如何权衡索引、归档和分表？

生产取舍要从业务语义出发：先定实体、事实唯一性和查询路径，再定字段类型和索引。流水表这类高增长表要提前考虑归档、分区或分表，不能等慢查询和 DDL 变更困难后再补设计。

### 追问 3：表设计缺陷导致慢查或重复写入时要保留什么？

保留建表 SQL、索引定义、表状态、自增值、慢 SQL、写入 QPS 和最近 DDL 记录；如果是缺唯一约束、字段类型不当或索引设计错误导致事故，先保住写入一致性，再做在线变更和数据清理。

## 易错点

- 建表时使用 `CHARSET=utf8`——MySQL 的 `utf8` 是阉割版，最多 3 字节，不支持 Emoji 和部分 CJK 扩展字符，必须用 `utf8mb4`。这个错误在面试中被发现基本等于减分项。
- 给状态字段设置 `DEFAULT NULL` 而不是具体的默认状态值——导致 `WHERE status=0` 查询漏掉 `NULL` 行，业务对账出现差异。状态字段应该有 `NOT NULL` 和明确的 `DEFAULT` 值。
- 用 `SELECT COUNT(*)` 验证表行数和设计预期，但没注意 InnoDB 的 `COUNT(*)` 在大表上是全索引扫描且非常耗时——设计评估阶段应该用 `information_schema.tables` 的近似值或 `SHOW TABLE STATUS` 的 `Rows` 估算。

## 相关命令 / 配置 / 示例

```sql
CREATE TABLE payment_flow (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  trade_no VARCHAR(64) NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  status TINYINT NOT NULL,
  created_at DATETIME NOT NULL,
  UNIQUE KEY uk_trade_no(trade_no),
  KEY idx_created_status(created_at, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```
