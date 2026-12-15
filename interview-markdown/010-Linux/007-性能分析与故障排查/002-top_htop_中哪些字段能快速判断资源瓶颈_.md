# top/htop 中哪些字段能快速判断资源瓶颈？

# 题目：top/htop 中哪些字段能快速判断资源瓶颈？

## 面试官考察点

- 是否理解 `top` 顶部 load、任务状态、CPU 分项、内存和 swap 的含义。
- 是否能解释进程列表里的 `VIRT`、`RES`、`SHR`、`%CPU`、`%MEM`、`TIME+`、状态位。
- 是否知道 `top` 只能做实时入口，生产判断还要结合 `pidstat`、`free`、`smaps`、`iostat`、`ss` 和日志。

## 回答思路

1. 先读上半区：load 趋势、任务数量、僵尸进程、CPU 分项、内存和 swap。
2. 再读进程区：按 CPU、内存、线程、命令行切换视图，找异常进程或线程。
3. 最后说明字段误区：VIRT 大不等于占用大，RES 也可能重复计算共享页。

## 标准答案

`top` 是实时观察入口。第一行看当前时间、运行时长、登录用户和 1、5、15 分钟 load。load 要和逻辑 CPU 数、业务基线、D 状态进程一起看，不能当作 CPU 百分比。任务行看总进程数、running、sleeping、stopped、zombie；running 很多说明可运行队列压力大，zombie 增多要查父进程回收。CPU 行重点看 `us`、`sy`、`wa`、`si`、`st`、`id`：`us` 高偏应用计算，`sy` 高偏系统调用或内核路径，`wa` 高偏 I/O 等待，`si` 高偏网络软中断，`st` 高偏虚拟化宿主机争抢。

内存行要看 total、free、used、buff/cache、available 和 swap。`free` 小但 `available` 足够、swap 不活跃，通常是 page cache；`available` 下降、`si/so` 活跃、OOM 日志出现，才说明内存压力。进程列表中 `PID/USER/PR/NI/S/VIRT/RES/SHR/%CPU/%MEM/TIME+/COMMAND` 都有意义。`VIRT` 是虚拟地址空间，包含预留地址、mmap、共享库和未实际驻留页；`RES` 是驻留物理页，更接近当前占用；`SHR` 是可能共享的部分，不能简单用 `RES-SHR` 得到精确独占内存，多进程场景应看 PSS 或 `smaps_rollup`。

操作上，按 `P` 按 CPU 排序，按 `M` 按内存排序，按 `1` 看各 CPU 核，按 `H` 看线程，按 `c` 展示完整命令。发现 Java、Go、Nginx、数据库等进程异常后，不要只在 `top` 里结束进程，应继续用 `top -H -p <pid>`、`pidstat -u -t`、`pmap`、`cat /proc/<pid>/status`、`jstack`、`perf top`、`iostat`、`ss` 和 `journalctl` 做证据确认。htop 更适合交互观察和线程树，但判断逻辑相同。

## 简短回答

`top` 先看 load、CPU 分项、内存 available、swap 和任务状态，再看进程的 `%CPU/%MEM/VIRT/RES/SHR/TIME+`。`us/sy/wa/si/st` 能快速区分应用计算、内核开销、I/O 等待、软中断和虚拟化争抢；`VIRT` 大不代表真实占用大，内存问题要继续看 RSS/PSS、smaps 和 cgroup。

## 实战场景

某容器平台告警 Java 进程内存异常，`top` 显示 VIRT 60G。继续看 RES 只有 3G，`/proc/<pid>/smaps_rollup` 的 PSS 和 cgroup `memory.current` 都稳定，`jcmd GC.heap_info` 也正常。结论是 JVM 预留地址和 mmap 导致 VIRT 大，告警改为 RSS、cgroup usage、heap/direct memory 和 OOM 事件。

## 常见追问

### 追问 1：`VIRT` 很大是否说明内存泄漏？

不一定。VIRT 是虚拟地址空间，包含预留但未实际分配的地址、共享库和 mmap 文件。判断泄漏更应看 RES/RSS、PSS、`VmRSS`、`RssAnon`、应用堆、cgroup usage 和是否持续增长。

### 追问 2：`top` 里 `%wa` 高说明什么？

说明 CPU 有较多时间在等待 I/O 完成，常见于磁盘、云盘、NFS、Swap、数据库同步写或文件系统延迟。下一步看 `vmstat`、`iostat -xz`、`pidstat -d`、D 状态进程和内核日志。

### 追问 3：`top` 里按 `k` 杀进程合适吗？

生产不应把它作为默认动作。先确认进程角色、主备、是否可摘流、是否需要保留线程栈、core、OOM 或连接证据。必要终止时优先走服务管理器或优雅停止，避免直接 `SIGKILL` 造成数据不一致。

## 易错点

- 把 `load` 当成 CPU 使用率，把 `VIRT` 当成物理内存占用。
- 只看进程 `%CPU`，不看 `sy/wa/si/st` 这类系统层 CPU 分项。
- 在 `top` 中看到异常进程就 kill，未确认连接数、文件描述符、数据写入和服务依赖。

## 相关命令 / 配置 / 示例

```bash
top
top -H -p <pid>
htop
ps -o pid,ppid,stat,pcpu,pmem,vsz,rss,comm -p <pid>
ps -L -o pid,tid,pcpu,stat,comm -p <pid>
cat /proc/<pid>/status | egrep 'VmSize|VmRSS|RssAnon|RssFile|VmSwap|Threads'
cat /proc/<pid>/smaps_rollup
pidstat -u -r -d -t -p <pid> 1 5
free -m
iostat -xz 1 5
ss -s
```
