# SHOW PROCESSLIST 能排查哪些 MySQL 问题？

# 题目：SHOW PROCESSLIST 能排查哪些 MySQL 问题？

## 面试官考察点

- 能否按 State 字段的值分类解读问题类型：Sending data（实际在做数据扫描而非传输）、Copying to tmp table（磁盘临时表，配置 tmp_table_size 问题）、Waiting for table metadata lock（MDL 阻塞，通常由长事务持有）、Waiting for table level lock（MyISAM 或显式 LOCK TABLES）、Statistics（优化器在计算统计信息）
- 能否讲清楚 processlist 的三大局限：不显示行级锁等待的持有者链路、在高并发实例上执行 SHOW FULL PROCESSLIST 本身有性能开销、不记录历史执行过的 SQL
- 能否说明 processlist 和 performance_schema 的分工：processlist 做快速巡检（10 秒内定位问题类型），p_s 做深度取证（锁等待链、语句各阶段耗时、I/O 等待分布）

## 回答思路

- 先讲 processlist 的巡检价值：一个命令能同时看到当前所有连接的来源 IP、用户、正在执行的 SQL、运行时长和状态——是故障响应的"第一眼"，配合按 Time 排序可以直接锁定最可疑的线程
- 分三个常见故障场景展开：连接耗尽场景——看 Host 分布和 Command=Sleep 的比例判断是否连接池问题；锁等待场景——State 中含 lock 的行需要上 p_s 追持锁者；慢 SQL 场景——Time>阈值且 State 为 Sending data/Sorting result 的线程直接定位到 SQL
- 最后强调 kill 的安全边界：KILL QUERY（只中止当前语句不断开连接）与 KILL CONNECTION（断开连接但事务可能回滚）的区别，以及哪些线程绝对不能杀——复制 IO/SQL 线程、DDL 执行线程、系统后台线程

## 标准答案

SHOW PROCESSLIST 展示当前连接线程、用户、来源、库、命令、状态、耗时和正在执行的 SQL。它是排查连接耗尽、慢 SQL、锁等待、Sleep 堆积和复制线程状态的入口。

重点看 Command、Time、State 和 Info。大量 Query 长时间 Sending data、Copying to tmp table、Waiting for lock、Waiting for table metadata lock 都有不同含义。

生产使用时可配合 performance_schema 和 sys schema 找更完整的等待事件。kill 前要确认线程角色，复制线程、备份线程或关键事务不能随意杀。

## 简短回答

PROCESSLIST 是连接和执行现场入口，可看慢 SQL、锁等待、Sleep、MDL 和来源。kill 前要确认线程角色。

## 实战场景

DDL 卡住时 processlist 出现 Waiting for table metadata lock，说明有长事务或查询持有 MDL。

## 常见追问

### 追问 1：PROCESSLIST 中哪些字段能定位慢 SQL、锁等待和 Sleep？

用 `SHOW FULL PROCESSLIST;` 直接看 Id、User、Host、Command、Time、State、Info，按 Time 倒序筛出长时间 Query、Sleep、Waiting for lock 或 metadata lock；再结合 `information_schema.processlist` 过滤来源和 SQL，必要时用 performance_schema 查等待事件。

### 追问 2：什么时候用 KILL QUERY，什么时候不能随便杀连接？

PROCESSLIST 是现场入口但信息有限，生产决策要结合锁表、事务表和业务来源；kill 前区分 `KILL QUERY` 和 `KILL CONNECTION`，复制线程、备份线程、DDL 和关键事务要格外谨慎，避免止血动作扩大损失。

### 追问 3：执行 kill 前后要保留哪些线程和等待链信息？

保留完整 `SHOW FULL PROCESSLIST` 输出、长时间线程的 Id/Host/User/State/Info、锁等待链路、关联事务和应用实例；执行 kill 前后都要留快照，方便确认是哪个会话阻塞了 DDL、慢 SQL 或连接池。

## 易错点

- 在 QPS 极高的实例上反复执行 SHOW FULL PROCESSLIST 观察——这个命令会遍历所有线程并获取锁，当连接数上千时执行本身可能消耗可观的 CPU，加剧性能抖动
- 看到 Command=Sleep 的线程就认为是"浪费"并批量 kill——连接池的正常空闲连接也是 Sleep 状态，暴力 kill 后应用端的连接池会拿到已断开的连接导致请求报错
- 把 State='Sending data' 按字面理解为"正在向客户端传输数据"——它实际上是 InnoDB 在做数据扫描、过滤和读取，是 CPU 消耗的主要阶段，而不是网络 I/O

## 相关命令 / 配置 / 示例

```sql
SHOW FULL PROCESSLIST;
SELECT * FROM information_schema.processlist WHERE TIME > 30 ORDER BY TIME DESC;
KILL QUERY <id>;
KILL <id>;
```
