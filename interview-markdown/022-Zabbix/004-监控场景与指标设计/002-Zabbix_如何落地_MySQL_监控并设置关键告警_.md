# Zabbix 如何落地 MySQL 监控并设置关键告警？

# 题目：Zabbix 如何落地 MySQL 监控并设置关键告警？

## 面试官考察点

- 是否能说明 Zabbix 监控 MySQL 的接入方式和权限配置。
- 是否能列出 MySQL 核心指标和告警阈值。
- 是否能处理模板、宏、慢查询和复制延迟。

## 回答思路

1. 先安装 Agent2 或配置 MySQL 模板。
2. 再创建最小权限账号并配置宏。
3. 最后验证连接数、QPS、复制、慢查询和可用性指标。

## 标准答案

Zabbix 监控 MySQL 通常使用官方 MySQL 模板、Agent2 插件、ODBC 或自定义脚本。生产推荐优先使用维护良好的模板和 Agent2 插件，创建只读监控账号，在主机或模板宏里配置连接地址、端口、账号和密码。

关键指标包括 MySQL up、连接数、Threads_running、QPS/TPS、慢查询、InnoDB buffer pool 命中率、锁等待、临时表、磁盘空间、复制状态、Seconds_Behind_Master 或复制延迟、主从 IO/SQL 线程状态。阈值要区分主库、从库和业务峰值。

排障时先验证 Zabbix 是否能连 MySQL，再看 Latest data、模板宏、账号权限、防火墙、慢查询和复制状态。监控账号权限过大有安全风险，权限过小会导致部分指标 unsupported。

## 简短回答

Zabbix 监控 MySQL 可用 Agent2/MySQL 模板或脚本，配置只读账号和宏。重点看可用性、连接、QPS、慢查询、锁、Buffer Pool、磁盘和复制延迟。

## 实战场景

MySQL 从库复制延迟超过阈值时，Zabbix 触发告警，DBA 需要结合慢 SQL、IO、主库写入峰值和网络状态判断原因。

## 常见追问

### 追问 1：监控账号需要什么权限？

按模板要求授予最小只读权限，避免使用 root。

### 追问 2：MySQL 监控没数据先看什么？

看宏、账号密码、网络端口、模板 item 错误和 Agent 日志。

### 追问 3：复制延迟告警怎么分级？

按业务可接受延迟和持续时间分级，不同库阈值不同。

## 易错点

- 用 root 做监控账号。
- 只监控 MySQL 进程，不看业务关键指标。
- 复制延迟阈值所有实例一刀切。

## 相关命令 / 配置 / 示例

```bash
mysql -u zbx_monitor -p -h <mysql-host> -e "show global status"
zabbix_get -s <host> -k mysql.ping
zabbix_get -s <host> -k mysql.version
# Web UI: Host -> Macros -> {$MYSQL.*}
```
