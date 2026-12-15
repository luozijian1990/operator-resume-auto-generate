# 如何排查 RDS、多 AZ、只读副本、备份与加密 的典型故障？

# 题目：如何排查 RDS、多 AZ、只读副本、备份与加密 的典型故障？

## 面试官考察点

- 能否建立系统性的排障方法论——"外部验证快速收敛 → 内部指标深挖 → 日志定位根因"——而不是对着指标列表乱翻。
- 是否知道 RDS 常见故障的表象-根因映射：连接超时可能是因为连接数打满 / SG 变更 / 网络路由问题 / 实例状态异常；慢查询可能是因为锁等待 / 索引缺失 / 统计信息过期 / 参数不合理。
- 能否熟练使用 Performance Insights（按 SQL、User、Host 维度切分负载）和 Enhanced Monitoring（OS 进程级视图）来缩小排查范围。

## 回答思路

1. 按"故障表象"而不是"服务组件"分类：连接问题（不能连、连不上、频繁掉线）、性能问题（突然变慢、持续慢、周期性慢）、数据问题（丢失、不一致、恢复失败）、高可用问题（failover 异常、切换后不可用）。
2. 每一类给一个"5 分钟快速排查清单"：先查什么指标、排除什么常见原因、再看什么日志。
3. 最后强调沟通——面试中排障不只是分析技术，还要说出你怎么判断影响范围和决定要不要 escalate。

## 标准答案

RDS 排障最忌讳的是"我打开 CloudWatch 看看所有指标有没有异常"。没有方向的排障等同于在 50 个指标里大海捞针。正确的习惯是先收敛外部边界：你人在哪（VPN? 堡垒机? 同 VPC 内 EC2?）、安全组和 NACL 最近有没有变、IAM 权限有没有过期——大多数"数据库突然连不上"的问题根本不在数据库本身。

分类排查的第一类：连接故障。用户报"连不上"，先在 EC2 上用 `telnet <rds-endpoint> 3306` 做连通性测试。不通 → 查 SG outbound（客户端所在 SG）和 RDS SG inbound（RDS 的 SG 是否允许客户端的 SG/ IP）。通但报 authentication error → 查密码/ IAM token / Secrets Manager 轮换。通且认证通过但连不上 → 看 `DatabaseConnections` 指标是否触达 `max_connections` 上限；如果连接数远低于上限但仍然连不上，可能的原因是 SSL/TLS 握手失败（CA 证书过期）、VPC 的 DNS Resolver 间歇故障、或中间有网络设备（如第三方防火墙）对 MySQL/PostgreSQL 协议做了 deep packet inspection。

第二类：性能故障。突然变慢：先看 `CPUUtilization` 和 `ReadLatency`/`WriteLatency`。CPU 高 → 用 Performance Insights 的 Top SQL 视图找到用 CPU 最多的 SQL（按 `DBLoad` 排序），再看是否是近期刚部署的新代码或新报表。CPU 不高但延迟高 → 看 `DiskQueueDepth`（Enhanced Monitoring）和 `BurstBalance`（gp2），可能是存储 IOPS 不够。持续慢：看 `SlowQueryLog` + Performance Insights 的 Wait Events——如果是高 `synch/mutex/innodb/trx_sys_mutex` 等锁等待，问题可能在事务设计（长事务、未提交、死锁）。周期性慢：关联维护窗口（备份窗口、自动快照）和外部定时任务（cron 大批量写），用 `FreeableMemory` 和 `BufferCacheHitRatio` 看是否是内存不够导致频繁读磁盘。

第三类：高可用故障。failover 发生后应用服务仍不可用，常见原因：① DNS 缓存——failover 后 endpoint 的 DNS 记录切换了，但应用端（JDBC 连接池/OS/ JVM DNS cache）仍缓存着旧 IP，未及时刷新；② 应用连接池——连接池持有着到旧 primary 的连接，连接断开后重连逻辑是否正确；③ 只读副本未同步——failover 前 Read Replica 的 `ReplicaLag` 过大，导致提升后数据比预期旧。验证方式：failover 后在应用服务器上跑 `nslookup <rds-endpoint>` 看 DNS 是否指向新 primary IP。

第四类：备份/恢复故障。PITR 恢复出来的实例数据对但连接不上应用：因为恢复出来的实例有新的 endpoint、默认的安全组绑定的是 `default` SG 而非原实例的 SG、参数组也没跟着走。把用户自定义参数组绑定到新实例、把安全组改成应用的 SG、确认新的 endpoint 后更新连接串。

## 简短回答

RDS 排障三板斧：先验外部（网络/SG/DNS）→ 再看指标（CPU/连接数/延迟/复制延迟）→ 最后钻日志和 Performance Insights 的 Wait Events。连接问题超出数据库范围，性能问题查 Top SQL 和锁等待，failover 异常查 DNS 缓存和连接池。面试中展示你用 Performance Insights 定位一条慢 SQL 的完整链路比报一堆指标名有效。

## 实战场景

凌晨 03:00 告警：RDS primary CPU 从 30% 飙升到 95%。步骤：① 先看 `DatabaseConnections`——正常，排除连接风暴；② 再看 Performance Insights 的 Top SQL——一条全表 `UPDATE` 语句占了 92% 的 DB Load，来自一个平时不活跃的应用账户；③ 查 `slow_log` 发现这条更新命中了一个没有索引的大表字段；④ `SHOW PROCESSLIST` 显示有 40 个同样的慢查询并发在执行；⑤ 解法：先把那个应用账户的连接 `KILL` 掉，停止伤害，然后紧急创建缺失的索引（在低峰期执行 `CREATE INDEX` 会有短暂的元数据锁但要评估影响），次日将这条 SQL 的执行路径改为索引扫描。

## 常见追问

### 追问 1：RDS 突然出现大量连接超时但 CPU 正常，先查什么？

CPU 正常说明不是计算瓶颈，优先排查"连接资源路径"：① `DatabaseConnections` 是否触达 `max_connections`——连接满后新连接直接被拒，老连接可能正常响应所以 CPU 不高；② `max_connections` 在参数组中的值是否被近期修改过；③ 应用端是否有连接泄漏——用 `SHOW PROCESSLIST` 看是否有大量连接处于 `Sleep` 状态且 `Time` 很长，说明应用没正确关闭连接；④ 如果是 RDS Proxy 架构，Proxy max_connections 是否打满；⑤ VPC DNS 和 RDS DNS 解析是否正常（`nslookup` 测试）。

### 追问 2：磁盘空间突然下降但 FreeStorageSpace 还没告警，是什么原因？

FreeStorageSpace 在 CloudWatch 中有约 5 分钟的报告延迟。可能原因：① 一个大的事务正在进行（如 ALTER TABLE 的 copy 算法），产生了大量的临时表和 binlog——`SHOW ENGINE INNODB STATUS` 看 `History list length`；② binlog 未及时清理——`CALL mysql.rds_show_configuration` 看 `binlog retention hours`；③ 开启了 PITR 但 binlog 备份任务短暂卡住导致磁盘上的 binlog 堆积；④ RDS 的 `temp` 表空间膨胀（某些排序和大查询）。临时应对：如果能确认是 binlog，手动调用 `CALL mysql.rds_rotate_general_log; CALL mysql.rds_rotate_slow_log;` 清理通用日志和慢日志文件释放空间。

### 追问 3：Failover 完成后应用报 read-only 错误是什么情况？

这个错误发生在新提升的 primary 还没完全完成角色切换的时候。Aurora/RDS 在 failover 过程中，被提升的实例会短暂地保持 read-only 模式直到所有内部状态转换完成。如果应用在这个窗口内（通常 < 5 秒，但极端可达 30 秒）发送写请求，会收到 read-only 错误。解决方案：① 应用侧捕获 read-only 错误并重试（指数退避）；② 连接池检测到连接异常后丢弃旧连接并重新建连；③ 如果是频繁 failover，检查为什么总是触发 failover（硬件故障、维护操作、补丁导致的意外重启）。

## 易错点

- 遇到性能问题第一反应是升配实例（scale up），而不是先看是否有缺失索引或低效 SQL。
- 用 `KILL <connection_id>` 终止一个正在回滚的大事务——回滚操作比原事务更消耗 I/O 和 CPU。
- failover 后忘了检查 replica 的 `ReplicaLag`——如果 failover 是因为 primary 崩溃且 replica 有大量未追平日志，提升后会永久丢失那段数据，应该先确认延迟再决定是否 failover。

## 相关命令 / 配置 / 示例

```bash
# 测试 RDS 端口连通性（从同 VPC EC2）
timeout 3 bash -c "</dev/tcp/prod-mysql.xxxxx.us-east-1.rds.amazonaws.com/3306" && echo "OPEN" || echo "CLOSED"

# 查看当前连接数（MySQL）
# mysql -h prod-mysql.xxxxx.us-east-1.rds.amazonaws.com -u admin -p \
#   -e "SELECT COUNT(*) AS current_connections FROM information_schema.processlist;"

# 查看 Performance Insights 指标
aws pi get-resource-metrics \
  --service-type RDS \
  --identifier db-PROD-MYSQL \
  --start-time 2026-06-23T02:00:00Z --end-time 2026-06-23T04:00:00Z \
  --period-in-seconds 60 \
  --metric-queries '{"Metric": "db.load.avg", "GroupBy": {"Group": "db.sql", "Limit": 5}}'

# 查看 RDS 事件历史（failover、维护等）
aws rds describe-events \
  --source-identifier prod-mysql --source-type db-instance \
  --duration 1440 --query 'Events[*].{Time:Date,Message:Message}'

# 强制刷新 DNS 缓存（应用服务器上）
# sudo systemd-resolve --flush-caches   # systemd-resolved
# sudo killall -HUP mDNSResponder        # macOS
```
