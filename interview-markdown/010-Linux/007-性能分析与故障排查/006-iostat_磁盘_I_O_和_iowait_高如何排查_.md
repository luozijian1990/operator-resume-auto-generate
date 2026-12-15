# iostat、磁盘 I/O 和 iowait 高如何排查？

# 题目：iostat、磁盘 I/O 和 iowait 高如何排查？

## 面试官考察点

- 是否理解 iowait 是 CPU 等 I/O 的时间占比，不等于磁盘一定坏。
- 是否能解释 `iostat -x` 的 `r/s`、`w/s`、`await`、`r_await`、`w_await`、`aqu-sz`、`%util`。
- 是否能从应用、进程、文件系统、块设备、云盘限额和硬件日志逐层排查。

## 回答思路

1. 先确认慢的类型：读慢、写慢、fsync 慢、某目录慢、数据库慢还是整机卡。
2. 再看系统和设备：`top/vmstat/iostat` 判断 iowait、延迟、队列和设备忙碌。
3. 最后找进程、文件和后端：`pidstat -d`、`lsof`、`/proc/<pid>/io`、文件系统、云盘指标和内核日志。

## 标准答案

`iowait` 高表示 CPU 有时间在等待 I/O 完成，常见表现是应用线程阻塞、接口 P99 上升、数据库慢、系统 load 变高、命令读写文件卡顿。它不是 CPU 忙，也不一定说明磁盘坏；单线程同步写、网络存储、云盘限速、Swap、文件系统错误、数据库 fsync、备份任务或日志暴涨都可能让 `wa` 升高。

`iostat -xz 1 5` 是核心工具。`r/s`、`w/s` 是每秒读写请求，`rkB/s`、`wkB/s` 是吞吐，`await` 是 I/O 完成平均等待时间，`r_await`、`w_await` 区分读写延迟，`aqu-sz` 是平均队列长度，`%util` 表示设备忙碌程度。`%util` 接近 100% 在传统单队列设备上通常表示设备持续忙，但 NVMe、多队列、RAID 和云盘还要结合延迟、队列深度、IOPS、吞吐和厂商监控。不要只看一个指标下结论。

排查时先用 `vmstat` 看 `wa`、`b`、`si/so`，用 `ps` 找 D 状态进程。然后用 `pidstat -d 1 5`、`iotop` 或 `/proc/<pid>/io` 找高 I/O 进程，用 `lsof -p <pid>` 看文件路径。再看 `df -hT`、`df -ih`、`mount`、`dmesg -T` 中的 ext4/xfs/nvme/scsi/reset/timeout 错误。数据库场景还要看慢 SQL、锁等待、redo/binlog、checkpoint、临时表和 fsync。处理方式可以是暂停报表和备份、限速或错峰、优化 SQL 和日志刷盘、迁移热点、扩容或升配云盘、拆分日志盘和数据盘。写盘压测、fsck、xfs_repair、重启数据库都属于有影响动作，不能在高峰直接执行。

## 简短回答

我会先用 `top/vmstat` 确认 `wa` 和阻塞任务，再用 `iostat -xz` 看 await、队列和 `%util`，用 `pidstat -d` 或 `/proc/<pid>/io` 找哪个进程打盘。之后检查空间、inode、文件系统错误、云盘 IOPS/吞吐限额、Swap 和业务写入模式。

## 实战场景

MySQL 主库 load 变高但 CPU user 不高，`top` 显示 iowait 45%。`iostat -xz 1` 显示数据盘 `w_await` 超过 80ms，`pidstat -d` 指向 mysqld，慢日志显示报表 SQL 产生大量临时表写盘。应急暂停报表并切只读流量，长期补索引、迁移报表到从库并提升云盘 IOPS。

## 常见追问

### 追问 1：`%util` 100% 是否一定代表磁盘满负荷？

不一定。传统设备上接近 100% 表示设备几乎一直忙；多队列 NVMe、RAID、云盘还要看 `await`、吞吐、IOPS、队列深度、业务延迟和云厂商限额。低 `%util` 但高延迟也可能是网络存储或单请求慢。

### 追问 2：如何判断是否是 Swap 导致 I/O 等待？

看 `vmstat` 的 `si/so` 是否持续非零，`free -m` 的 swap 使用和 `MemAvailable`，再看 `/proc/meminfo`、OOM 日志和进程 RSS。如果 swap in/out 持续活跃，应用延迟通常会明显抖动。

### 追问 3：生产能不能用 `dd` 测磁盘？

高峰不能随便跑。`dd` 会制造真实 I/O，可能进一步打满磁盘或污染 page cache。需要在批准窗口、指定测试文件、明确大小、限速、清理路径和回滚方案后执行，优先使用已有监控和只读指标。

## 易错点

- 把 `iowait` 当成 CPU 算力问题，只考虑加 CPU。
- 只看 `%util`，不看 `await`、`aqu-sz`、进程 I/O、D 状态和内核错误。
- 忽略云盘 IOPS、吞吐、突发积分或网络存储延迟，把所有慢都归因于本机磁盘。

## 相关命令 / 配置 / 示例

```bash
top -b -n 1 | head -20
vmstat 1 5
iostat -xz 1 5
sar -d 1 5 2>/dev/null
pidstat -d 1 5
ps -eo pid,stat,wchan:32,cmd | awk '$2 ~ /D/ {print}'
cat /proc/<pid>/io
lsof -p <pid> | head
df -hT
df -ih
mount | column -t
dmesg -T | egrep -i 'i/o error|blk|nvme|scsi|xfs|ext4|reset|timeout'
```
