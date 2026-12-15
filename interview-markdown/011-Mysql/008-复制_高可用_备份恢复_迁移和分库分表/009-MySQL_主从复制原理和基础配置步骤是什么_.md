# MySQL 主从复制原理和基础配置步骤是什么？

# 题目：MySQL 主从复制原理和基础配置步骤是什么？

## 面试官考察点

- 能否讲清楚 binlog 从生成到回放的完整链路：事务提交 → binlog cache → binlog 文件刷盘 → 主库 dump 线程发送 → 网络传输 → 从库 IO 线程写入 relay log → SQL 线程/worker 回放 → 从库数据文件，以及每个环节可能的故障点
- 能否给出安全规范的配置步骤：主库启用 log_bin + 唯一 server_id + GTID 模式 + 创建最小权限复制账号（仅 REPLICATION SLAVE），从库基于一致性备份初始化后用 CHANGE REPLICATION SOURCE TO 指定源并启动，而非从零追 binlog
- 能否说明配置中的常见坑：server_id 遗漏或冲突、复制账号凭证在 relay log 中明文存储、从库未设置 read_only 导致误写入破坏一致性、复制过滤（binlog_do_db）可能导致故障切换后数据结构不全

## 回答思路

- 先画 binlog 的一生，用数据的流动路径讲清楚复制的本质：不是"主库推数据给从库"，而是"从库主动从主库拉 binlog 然后在本地重放"——这个拉模式的理解直接影响后续排障思维
- 再分步骤讲配置的关键决策点：server_id 为什么必须全局唯一（用于区分事件来源防止循环复制）、GTID 为什么替代传统 file+pos（自动找位点减少了切换时的配置错误）、最小权限复制账号的创建方式、从库初始化的正确姿势（先用 XtraBackup 或 mysqldump --master-data 恢复再启动复制）
- 最后强调生产复制的四条铁律：从库必须 read_only + super_read_only、复制过滤谨慎使用或不用、GTID 模式下不能用 sql_slave_skip_counter 跳过事务、复制延迟和线程状态必须纳入监控告警

## 标准答案

主从复制基于 binlog。主库提交事务写 binlog，从库 IO 线程拉取主库 binlog 写入 relay log，SQL 线程或 worker 线程读取 relay log 并重放到从库。

基础配置包括主库开启 log_bin、设置 server_id、创建复制账号、记录 binlog 位点或使用 GTID，从库配置 source host、user、password、位点并启动复制。

生产还要设置只读、复制过滤谨慎使用、监控 IO/SQL 线程、延迟、relay log 和错误。MySQL 8 术语中推荐 source/replica，但旧环境仍常见 master/slave 命令。

## 简短回答

复制由主库 binlog、从库 IO 线程、relay log 和 SQL 线程组成。配置要有 server_id、复制账号、位点/GTID 和监控。

## 实战场景

新建报表从库时，先用主库一致性备份恢复，再从备份位点启动复制，避免从空库直接追。

## 常见追问

### 追问 1：主从复制配置如何验证账号、位点、GTID 和线程状态？

验证复制配置要看主库 `log_bin`、`server_id`、复制账号权限和 `SHOW MASTER STATUS`，从库看 `CHANGE REPLICATION SOURCE TO` 后的 `SHOW REPLICA STATUS\G`，重点确认 IO/SQL 线程、位点/GTID、Last_Error 和延迟。

### 追问 2：GTID、复制过滤、只读保护和一致性备份怎么取舍？

生产取舍要说明异步复制有丢失窗口，GTID 简化切换但要求规范管理，复制过滤可能造成数据不一致；新建从库应基于一致性备份启动复制，不能从空库硬追，也不能忽略只读保护和账号最小权限。

### 追问 3：复制配置异常时要保留哪些 binlog、relay log 和错误信息？

保留主库 binlog 位点或 GTID、从库 `SHOW REPLICA STATUS\G`、复制账号变更、备份恢复来源、relay log 状态和错误日志；复制异常时不要急着 `RESET REPLICA`，先保留位点和错误信息。

## 易错点

- 忘记配置 server_id 或主从使用相同 server_id——复制会静默失败或在 GTID 模式下产生难以排查的诡异行为
- 给复制账号授予了 ALL PRIVILEGES 或包含 SUPER 权限——复制只需要 REPLICATION SLAVE，过度授权如果复制账号泄露会造成严重的安全问题
- 从库忘记设置 read_only=ON 或未配置 super_read_only——应用误写从库后主从出现静默数据不一致，问题往往在很久之后的数据校验中才暴露

## 相关命令 / 配置 / 示例

```sql
CREATE USER 'repl'@'%' IDENTIFIED BY '***';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
CHANGE REPLICATION SOURCE TO SOURCE_HOST='10.0.0.1', SOURCE_USER='repl', SOURCE_PASSWORD='***', SOURCE_AUTO_POSITION=1;
START REPLICA;
SHOW REPLICA STATUS\G
```
