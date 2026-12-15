# Linux 服务器调优应该从哪些证据开始？

# 题目：Linux 服务器调优应该从哪些证据开始？

## 面试官考察点

- 是否知道调优要基于业务目标、容量基线和瓶颈证据，而不是直接套 sysctl 模板。
- 是否能覆盖 CPU、内存、磁盘、网络、连接数、文件描述符、systemd 限制和应用参数。
- 是否理解灰度、回滚、压测和变更前后指标对比的重要性。

## 回答思路

1. 先明确目标：提升 QPS、降低 P99、减少错误率、提高连接承载还是降低成本。
2. 建立基线并定位瓶颈：CPU/load、内存/swap、I/O、网络、fd、连接池、应用队列。
3. 选择小范围调优项，灰度验证，保留回滚，扩大前做压测和监控对比。

## 标准答案

Linux 调优要从目标和证据开始。先明确业务希望改善什么：P99 延迟、吞吐、连接数、错误率、数据库写入、磁盘抖动、CPU 成本还是容量水位。然后建立基线：CPU 的 `us/sy/wa/si/st`、load 和运行队列，内存 `MemAvailable`、swap、OOM，磁盘 `await/%util/aqu-sz`，网络带宽、重传、丢包、连接数、TIME_WAIT，文件描述符使用率，应用 QPS、错误率、线程池、连接池、队列和 GC。没有基线就无法证明调优有效。

常见调优维度包括 CPU 亲和性、NUMA、进程/线程数量；内存的 `vm.swappiness`、透明大页、脏页回写；磁盘调度器、挂载参数、日志刷盘策略、数据盘和日志盘分离；网络的 `somaxconn`、`tcp_max_syn_backlog`、`ip_local_port_range`、TIME_WAIT、conntrack、网卡队列；系统限制如 `ulimit -n`、`nproc`、systemd `LimitNOFILE`、`TasksMax`；应用层还有连接池、缓存、限流、超时、批量大小、GC 参数。很多性能瓶颈不在内核参数，而在 SQL、日志、线程池或下游依赖。

生产调优必须可控。一次只改少量参数，先在测试或灰度节点验证，记录变更前后同一流量模型下的 P95/P99、错误率、CPU、load、内存、I/O、网络、连接数和 fd 使用。调 sysctl、ulimit、systemd unit、挂载参数都要有配置备份和回滚。网上模板不能跨业务通用，例如盲目扩大 conntrack、端口范围或 backlog 可能增加内存压力，盲目关闭 swap 或清 cache 可能让故障更难恢复。

## 简短回答

我会先定目标和基线，再定位主要瓶颈，按 CPU、内存、磁盘、网络、连接数、文件描述符、systemd 限制和应用参数逐层优化。每次只改少量项，灰度、压测、可回滚，并用 P99、错误率和资源指标证明有效。

## 实战场景

网关高峰偶发连接失败。监控显示 `accept` 队列溢出、`ss -s` 连接数高、进程 fd 接近上限。灰度调整 Nginx worker 连接数、systemd `LimitNOFILE`、内核 backlog，并压测验证。上线后连接失败率下降，同时观察内存和 conntrack 未异常增长。

## 常见追问

### 追问 1：为什么不能一上来改 sysctl？

sysctl 作用于内核或全机网络栈，影响范围大。没有瓶颈证据时，改动可能无效甚至引入端口耗尽、conntrack 膨胀、内存压力或连接异常。应先定位瓶颈，再小范围验证。

### 追问 2：`ulimit -n` 调大后服务一定生效吗？

不一定。systemd 服务还受 unit 的 `LimitNOFILE` 影响，应用自身 worker、连接池或 epoll 资源也有限制。要看 `/proc/<pid>/limits` 和服务实际 fd 使用。

### 追问 3：调优后如何证明有效？

比较同类流量、同一时间窗口或压测模型下的吞吐、P95/P99、错误率、CPU/load、I/O、网络、队列长度、连接数和 fd 使用，并确认没有把瓶颈转移到下游或磁盘。

## 易错点

- 把调优等同于复制一组 sysctl 参数。
- 只看平均延迟，不看 P99、错误率、队列和饱和度。
- 一次修改太多项，导致无法判断哪一项有效或引入副作用。

## 相关命令 / 配置 / 示例

```bash
uptime
vmstat 1 5
mpstat -P ALL 1 5
iostat -xz 1 5
free -m
ss -s
sar -n TCP,ETCP 1 5
sysctl -a | egrep 'somaxconn|tcp_max_syn_backlog|ip_local_port_range|tcp_fin_timeout|swappiness|dirty|conntrack'
ulimit -n
cat /proc/<pid>/limits
ls /proc/<pid>/fd | wc -l
systemctl show <service> -p LimitNOFILE -p TasksMax -p MemoryMax
```
