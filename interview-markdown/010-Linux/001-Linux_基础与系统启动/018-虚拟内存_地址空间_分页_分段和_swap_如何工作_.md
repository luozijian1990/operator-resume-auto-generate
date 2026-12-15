# 虚拟内存、地址空间、分页、分段和 swap 如何工作？

# 题目：虚拟内存、地址空间、分页、分段和 swap 如何工作？

## 面试官考察点

- 是否理解虚拟地址、物理地址、页表、TLB、缺页异常和 swap。
- 是否能区分分段、分页、栈、堆、VIRT、RSS 等概念。
- 是否能把内存机制用于 OOM、swap 抖动、栈溢出、堆泄漏排查。

## 回答思路

1. 先说明虚拟内存让每个进程拥有独立地址空间。
2. 解释 MMU、页表、TLB、页、页框和缺页异常。
3. 区分分段和分页，说明现代 Linux 主要依赖分页。
4. 补充栈、堆、swap、HugePages 和排障指标。

## 标准答案

虚拟内存让每个进程看到独立的虚拟地址空间。应用里的指针或对象引用通常是虚拟地址，不是物理内存芯片上的真实地址。CPU 通过 MMU、页表和 TLB 把虚拟地址转换为物理地址；两个进程可以访问相同的虚拟地址 `0x1000`，但映射到不同物理页，从而实现隔离和保护。

分页把虚拟地址空间切成固定大小的页，把物理内存切成页框，常见页大小是 4KiB。页表记录虚拟页到物理页框的映射，TLB 缓存近期转换结果。访问未建立映射或不在内存的页，会触发缺页异常，由内核分配页、从文件读取、处理 copy-on-write 或从 swap 换入。分段按逻辑模块划分代码段、数据段、栈段等，现代 x86_64 Linux 中分段机制基本弱化，虚拟内存管理主要依赖分页。

swap 是物理内存压力下的后备策略，内核可把不活跃匿名页写入 swap 区，再需要时换回。分页是内存管理机制，swap 是内存不足时的一种换出介质。频繁 swap in/out 会造成明显延迟，`vmstat` 的 `si/so`、`sar -B`、`swapon --show` 和 `dmesg` OOM 日志是常用排查入口。

进程内部常说栈和堆。栈用于函数调用、局部上下文、返回地址和寄存器保存，每个线程有自己的栈，空间有限，递归过深或大对象放栈上可能栈溢出。堆用于运行时动态分配对象，C/C++ 通过 `malloc/new`，Java/Go 由运行时管理，问题常见为泄漏、碎片、GC 压力或 OOM。Linux 可用 `/proc/<pid>/maps` 看 `[heap]`、`[stack]`，用 `pmap`、`smaps_rollup`、语言运行时工具进一步分析。

HugePages 或 THP 可以减少页表项和 TLB miss，适合部分数据库和大内存场景，但配置不当会浪费内存或引入延迟抖动。内存排障不能只看 `free`，要结合 RSS/PSS、page cache、swap、cgroup limit、OOM killer 和应用堆。

## 简短回答

虚拟内存让进程使用独立虚拟地址，MMU 通过页表和 TLB 映射到物理页。分页是固定大小页的映射机制，分段是逻辑段划分，现代 Linux 主要靠分页。swap 是内存压力下把页换到磁盘。栈用于调用链，堆用于动态对象。

## 实战场景

容器服务频繁 OOMKilled，但宿主机 `free` 还有空闲。查看 cgroup memory limit 只有 1GiB，`/proc/<pid>/smaps_rollup` 显示 RSS 持续上涨，应用 heap dump 发现对象泄漏。调整代码和 limit 后，`memory.events` 中 OOM 不再增加。

## 常见追问

### 追问 1：物理地址和逻辑地址有什么区别？

物理地址是内存硬件上的真实地址；逻辑地址或虚拟地址是进程看到的地址。MMU 根据页表把虚拟地址转换成物理地址。

### 追问 2：缺页异常一定是故障吗？

不是。首次访问匿名页、mmap 文件、copy-on-write 都可能触发缺页。频繁 major fault 或 swap in/out 才通常意味着性能风险。

### 追问 3：栈内存和堆内存如何排查？

用 `/proc/<pid>/maps` 看 `[stack]`、`[heap]`，`/proc/<pid>/status` 看线程数和 RSS，`pmap`、`smaps_rollup` 看内存区域，语言运行时工具看堆对象和分配热点。

## 易错点

- 把 VIRT 大直接判断为真实物理内存占用大。
- 把所有 page fault 都当异常故障。
- 认为 swap 只要存在就有问题，或认为禁用 swap 一定更安全。
- 忽略 cgroup memory limit，拿宿主机总内存解释容器 OOM。

## 相关命令 / 配置 / 示例

```bash
getconf PAGE_SIZE
free -h
cat /proc/meminfo | egrep 'Mem|Swap|Huge|PageTables'
swapon --show
vmstat 1 5
cat /proc/<pid>/maps | egrep '\[heap\]|\[stack\]'
pmap -x <pid> | tail
cat /proc/<pid>/status | egrep 'VmRSS|VmSize|Threads|VmSwap'
cat /proc/<pid>/smaps_rollup
dmesg -T | grep -i oom
cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null
```
