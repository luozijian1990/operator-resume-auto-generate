# load average、CPU 使用率和高负载如何区分？

# 题目：load average、CPU 使用率和高负载如何区分？

## 面试官考察点

- 是否知道 load average 是 1、5、15 分钟平均负载，不等于 CPU 使用率。
- 是否理解 Linux load 统计可运行任务和不可中断睡眠任务，D 状态会推高 load。
- 是否能结合 CPU 核数、`mpstat`、`vmstat`、`ps`、`iostat`、容器 quota 和业务延迟解释高负载。

## 回答思路

1. 先定义 CPU 使用率回答“CPU 时间花在哪”，load 回答“平均有多少任务在运行或等待”。
2. 再按三类场景解释：CPU 高且 load 高、load 高但 CPU 不高、CPU 高但 load 不高。
3. 最后给出排查路径：看核数、CPU 分项、R/D 状态、I/O、网络、cgroup 和业务指标。

## 标准答案

CPU 使用率表示 CPU 时间的占比，常见分项有 `us`、`sy`、`wa`、`si`、`st`、`id`。它回答的是 CPU 时间被应用代码、内核、I/O 等待、软中断、虚拟化偷取或空闲分别占用了多少。load average 显示最近 1、5、15 分钟的平均负载，Linux 中主要统计可运行状态任务和不可中断睡眠状态任务。比如 `1.43 2.34 2.78` 分别是 1、5、15 分钟窗口内的负载趋势；1 分钟低于 15 分钟通常表示压力在下降，1 分钟高于 15 分钟表示压力刚上来。

判断 load 是否异常要结合逻辑 CPU 数和业务基线。8 核机器 load 长期接近 8 可能已经接近饱和，长期远高于 8 并伴随延迟上升说明存在排队；但 load 高不一定是 CPU 算力不足。大量进程卡在磁盘、NFS、云盘、网络存储或内核锁等待的 D 状态，也会计入 load，此时 CPU idle 可能还很高。容器环境还要看 CPU quota，如果容器只有 2 核配额，宿主机 32 核并不能代表该容器可用 CPU。

排查路径是先用 `uptime`、`top`、`cat /proc/loadavg` 看趋势，再用 `nproc`、`lscpu` 和 cgroup `cpu.max` 确认可用核数。`mpstat -P ALL` 区分是否单核打满、`vmstat` 看 `r` 和 `b`，`ps -eo pid,stat,wchan,comm` 找 R/D 状态，`iostat -xz` 看 I/O 延迟，`ss -s` 和 `sar -n TCP,ETCP` 看连接和重传，`dmesg -T` 查设备错误或 OOM。只有当 `us` 或 `sy` 高、运行队列长、热点线程明确时，才更像 CPU 瓶颈；如果 `wa` 高、D 状态多、`await` 高，就该先处理存储或依赖。

## 简短回答

CPU 使用率是 CPU 时间占比，load 是可运行任务和 D 状态任务的平均数量。load 高可能是 CPU 不够，也可能是 I/O、NFS、云盘、锁等待或容器 quota。判断时看 1/5/15 分钟趋势、CPU 核数、`us/sy/wa/si/st`、R/D 状态、`iostat` 和业务延迟。

## 实战场景

一台 16 核机器 load 到 90，但 `top` 显示 CPU idle 仍有 50%。`ps` 发现大量 D 状态进程，`iostat` 显示某块云盘 `await` 超过 120ms，`dmesg -T` 有存储 timeout。处理存储后 D 状态减少，load 下降。这个场景不能通过加 CPU 解决。

## 常见追问

### 追问 1：load 高但没有高 CPU 进程，最常见原因是什么？

常见是大量 D 状态任务等待磁盘、NFS、块设备、网络存储或内核锁。Linux load 统计这些不可中断等待任务，所以进程不消耗 CPU 也能把 load 推高。

### 追问 2：load 超过 CPU 核数一定要扩容吗？

不一定。短时超过可能只是突发，长期超过并伴随 P99、错误率、队列长度恶化才需要处理。处理前要确认是 CPU 饱和、I/O 等待、连接风暴、内存回收还是容器配额限制。

### 追问 3：CPU 使用率高但 load 不高可能正常吗？

可能。单核机器上一个计算任务 CPU 100%、load 接近 1 是典型情况，说明一个任务正在持续使用 CPU，但没有大量任务排队。是否异常取决于业务延迟和可用容量。

## 易错点

- 把 load 当作百分比，看到 load 8 就说 CPU 8%。
- 只按物理机核数判断容器负载，忽略 cgroup CPU quota。
- load 高就重启服务，未查 D 状态、I/O、网络存储、OOM 和设备日志。

## 相关命令 / 配置 / 示例

```bash
uptime
cat /proc/loadavg
nproc
lscpu | egrep '^CPU\\(s\\)|Core|Socket|Thread'
cat /sys/fs/cgroup/cpu.max 2>/dev/null
top
mpstat -P ALL 1 5
vmstat 1 5
ps -eo pid,ppid,stat,wchan:32,pcpu,comm --sort=stat | head -50
ps -eo state | sort | uniq -c
iostat -xz 1 5
ss -s
dmesg -T | tail -100
```
