# OOM Killer 与进程被杀如何排查？

# 题目：OOM Killer 与进程被杀如何排查？

## 面试官考察点

- 是否理解 OOM Killer 是内核在内存分配失败时杀进程释放内存的保护机制。
- 是否能区分整机 OOM、cgroup OOM、systemd/supervisor 强杀、人工 kill 和应用崩溃。
- 是否能从内核日志、退出码、`oom_score`、cgroup、监控和业务时间线还原原因。

## 回答思路

1. 先确认进程是被外部信号杀掉还是自己崩溃退出：退出码、signal、服务日志。
2. 查 OOM 证据：`dmesg -T`、`journalctl -k`、`Killed process`、`memory cgroup out of memory`。
3. 结合内存曲线、RSS、cache、swap、limit、发布和流量判断根因，再制定止血和修复。

## 标准答案

OOM Killer 是 Linux 内核在内存严重不足、无法满足分配请求时触发的机制。内核会根据进程内存占用、`oom_score`、`oom_score_adj`、权限和 cgroup 等因素选择进程杀掉。进程突然消失不一定都是 OOM，退出码 137 表示收到 SIGKILL，可能是 OOM，也可能是人工 `kill -9`、编排系统强杀或超时策略；143 常见于 SIGTERM。排查要先确认时间点、退出码和谁发出信号。

证据入口包括 `journalctl -k`、`dmesg -T`、`journalctl -u <service>`、`systemctl status`、`coredumpctl`、auditd、容器事件和部署平台记录。整机 OOM 日志通常包含 `Out of memory`、`Killed process`、被杀 PID、进程名、RSS 和分配上下文；cgroup OOM 会出现 `memory cgroup out of memory`，同时对应 cgroup 的 `memory.events` 中 `oom` 或 `oom_kill` 增加。systemd 还要看 `MemoryMax`、`OOMPolicy`、`TimeoutStopSec`、`WatchdogSec`、`Restart`；Kubernetes 看 pod last state、OOMKilled、events、container limit 和 node 内存压力。

根因判断要结合 `MemAvailable`、swap、page cache、slab、进程 RSS 增长曲线、容器 limit、业务流量、发布、批任务和缓存预热。短期可以摘流、限流、扩容、重启泄漏实例、调整合理内存限制；长期要修复泄漏、设置内存告警、优化堆/堆外配置、保留 core 或 heap dump 策略。不要关闭 OOM Killer，也不要随意把关键进程的 `oom_score_adj` 调得极低，否则可能把单个服务问题扩大为整机不可用。

## 简短回答

我会先确认退出码和时间点，再查 `dmesg -T`、`journalctl -k` 是否有 OOM 或 cgroup OOM。然后看被杀 PID、RSS、`oom_score_adj`、`MemAvailable`、swap、容器 limit、发布和流量。处理时先止血，再修复泄漏或调整合理配额，不能直接关闭 OOM Killer。

## 实战场景

某 Java 容器高峰期退出，Kubernetes 显示 Last State 为 OOMKilled，退出码 137。节点日志出现 `memory cgroup out of memory`，容器 limit 4G，进程 RSS 接近 3.9G，而宿主机仍有可用内存。应急扩容副本和 limit，随后用 NMT 定位 direct buffer 增长并修复堆外内存泄漏。

## 常见追问

### 追问 1：退出码 137 一定是 OOM 吗？

不一定。137 是 128+9，表示进程收到 SIGKILL。OOM Killer 会发送 SIGKILL，但人工 `kill -9`、Kubernetes 超时强杀、systemd 策略也可能产生 137，要结合内核日志和管理平台事件判断。

### 追问 2：如何区分整机 OOM 和容器 OOM？

整机 OOM 通常伴随全局 `Out of memory`、`MemAvailable` 很低、系统级 `Killed process`。容器 OOM 会出现 cgroup 相关日志，容器 `memory.max` 或 v1 limit 达到上限，`memory.events` 的 `oom_kill` 增加，宿主机未必内存耗尽。

### 追问 3：Cache 占满会导致 OOM 吗？

正常 page cache 可回收，不等同于泄漏。只有可回收内存不足、匿名内存或不可回收 slab 持续占用、swap 无法缓解时才可能 OOM。要看 `MemAvailable`、`SReclaimable`、`SUnreclaim`、进程 RSS 和 OOM 日志。

## 易错点

- 看到进程没了就认定 OOM，不查 signal、退出码、systemd、容器 events 和 audit。
- 容器里只看宿主机 `free`，忽略 cgroup limit 和 `memory.events`。
- 为保护业务乱调 `oom_score_adj`，导致系统只能杀其他关键进程。

## 相关命令 / 配置 / 示例

```bash
journalctl -k --since "2 hours ago" | egrep -i 'out of memory|oom|killed process'
dmesg -T | egrep -i 'out of memory|oom|killed process'
journalctl -u <service> --since "2 hours ago"
systemctl status <service>
free -m
cat /proc/meminfo
ps -eo pid,ppid,user,comm,rss,vsz,%mem,oom_score,oom_score_adj --sort=-rss | head
cat /proc/<pid>/status | egrep 'VmRSS|VmHWM|Threads'
cat /proc/<pid>/cgroup
cat /sys/fs/cgroup/<service-or-container>/memory.current 2>/dev/null
cat /sys/fs/cgroup/<service-or-container>/memory.max 2>/dev/null
cat /sys/fs/cgroup/<service-or-container>/memory.events 2>/dev/null
coredumpctl list <program>
```
