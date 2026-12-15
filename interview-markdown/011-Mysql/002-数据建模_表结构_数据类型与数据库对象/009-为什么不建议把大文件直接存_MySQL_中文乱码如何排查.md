# 为什么不建议把大文件直接存 MySQL，中文乱码如何排查？

# 题目：为什么不建议把大文件直接存 MySQL，中文乱码如何排查？

## 面试官考察点

- 能否用具体的 MySQL 内部行为说明大文件存储的危害：`max_allowed_packet` 的默认值 4MB 会直接拒绝大文件 INSERT；binlog 会把 BLOB 完整写进去导致 binlog 文件暴增和复制延迟；`innodb_buffer_pool_size` 被 BLOB 污染后常规查询的缓存命中率断崖下降——每个点都有可观测的具体指标。
- 能否画出中文乱码的完整排查链路（7 个节点）：应用代码编码 → JDBC/驱动的 `characterEncoding` 参数 → MySQL `character_set_client` → `character_set_connection` → 表和列 `character_set` → `character_set_results` → 展示端编码——七个节点任何一个不一致都会乱码，并能用 `HEX()` 函数判断字节在写入时是否就已经错误。
- 能否比较 BLOB/TEXT 列的三种存储策略：inline 存储（小字段直接存在行内）、off-page 存储（超过 `innodb_page_size` 阈值的字段溢出到独立页）、外部存储（对象存 OSS/S3，MySQL 只存 URL+etag+size）——每种的空间成本、I/O 模式和备份恢复时间完全不同。

## 回答思路

1. 从一个图片存储的反面案例讲起：应用把头像 base64 编码后存入 `MEDIUMTEXT` → 3 个月后 `user_avatar` 表膨胀到 80GB → `SELECT * FROM user WHERE id=1` 网络传输 2MB → 备份从 30 分钟变成 4 小时 → 迁移到 OSS，MySQL 只存 `avatar_key`，表从 80GB 降到 200MB——用实际数字展示收益，比单纯说"不要存大文件"有力得多。
2. 讲乱码排查时的关键分叉点：`SELECT HEX(nickname) FROM users WHERE id=1;` 看原始字节——如果是 `E6 B1 89` 开头则是正确的 UTF-8 汉字"汉"，如果是 `BA BA` 则是 GBK 编码 → 问题出在写入端；如果字节正确但 `SELECT` 显示乱码 → 问题在读取端的 `character_set_results`——先二分定位问题端再修。
3. 最后给出一个完整的字符集迁移 checklist：备份全量数据 → 导出为 `utf8mb4` → 修改 `my.cnf` 中所有 `utf8` 为 `utf8mb4` → `ALTER TABLE ... CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci` → 验证 `SHOW VARIABLES LIKE 'character_set%'` → 应用连接指定 `characterEncoding=utf8mb4` → 灰度验证 emoji 可以正常写入和读取。

## 标准答案

图片、音频、视频等大对象直接放 MySQL 会放大数据文件、redo/binlog、备份恢复、复制和网络传输成本，也会挤占 Buffer Pool。更常见的设计是文件放对象存储或文件系统，MySQL 保存 URL、哈希、大小、类型和权限元数据。

中文乱码通常来自客户端、连接、库表字段字符集或展示层不一致。MySQL 推荐统一 utf8mb4，确认 character_set_client、connection、results、database、server，以及表和列的字符集。

排查时要分清已经写入错误字节还是展示解码错误。前者需要数据修复和重导，后者通常调整连接字符集即可。迁移前必须备份并抽样校验。

## 简短回答

大文件应放对象存储，MySQL 存元数据。中文乱码从客户端、连接、库表字段和展示层字符集逐层排查，推荐统一 utf8mb4。

## 实战场景

上传头像时把文件写到 OSS/S3，MySQL 只存 object_key、etag 和大小；插入中文乱码则先查连接和列字符集。

## 常见追问

### 追问 1：如何区分连接字符集问题和已写入错误字节？

乱码先查 `SHOW VARIABLES LIKE 'character_set%';`、`SHOW VARIABLES LIKE 'collation%';` 和 `SHOW CREATE TABLE user_profile\G`，再确认客户端连接是否 `SET NAMES utf8mb4`；大文件问题则用表大小、binlog 体积和备份耗时验证是否把 BLOB 当对象存储。

### 追问 2：文件本体、元数据和字符集规范在生产中怎么拆分？

生产取舍要把文件内容和元数据拆开：对象本体放 OSS/S3/文件系统，MySQL 保存 key、hash、大小、权限和状态；字符集统一用 utf8mb4，并把客户端、连接、库表字段和展示层一起纳入发布规范。

### 追问 3：乱码或大对象拖垮 MySQL 时要保留哪些证据？

现场要保留乱码样本的原始字节、连接字符集、表和列字符集、应用请求编码、导入脚本和最近迁移记录；大文件事故还要保留表空间、binlog、备份恢复耗时和对象迁移计划，先防止继续写入错误编码或大对象。

## 易错点

- 用 `LOAD DATA INFILE` 导入包含中文的 CSV 时没指定 `CHARACTER SET utf8mb4`——默认使用 `character_set_database`，如果库的字符集是 `latin1`，中文字节在被写入行之前就已经被错误转码，后续 `ALTER TABLE ... CONVERT TO CHARACTER SET` 也无法修复已损坏的数据。
- 认为 `SHOW GLOBAL VARIABLES LIKE 'character_set%'` 中所有值都是 `utf8mb4` 就不会乱码——如果应用层发起连接时手动执行了 `SET NAMES gbk`，会话级字符集会覆盖全局配置，排查时需要用 `SHOW SESSION VARIABLES` 而不是只看 GLOBAL。
- 把图片 base64 编码后存在 `VARCHAR(8192)` 而不是 `TEXT`——`VARCHAR` 的数据是 inline 存储在主索引页中的，一张 200KB 的图片 base64 后会变成约 270KB 的字符串，远超一个 16KB InnoDB 页，导致行溢出链和严重的空间碎片。

## 相关命令 / 配置 / 示例

```sql
SHOW VARIABLES LIKE 'character_set%';
SHOW VARIABLES LIKE 'collation%';
SHOW CREATE TABLE user_profile\G
SET NAMES utf8mb4;
ALTER TABLE user_profile CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
```
