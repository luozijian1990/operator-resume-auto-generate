# strace、ltrace 和二进制调试如何定位程序问题？

# 题目：strace、ltrace 和二进制调试如何定位程序问题？

## 面试官考察点

- 是否理解 `strace` 跟踪系统调用和信号，`ltrace` 跟踪动态库调用。
- 是否能用 `file`、`ldd`、`readelf`、`objdump`、`gdb`、`coredumpctl` 判断二进制启动失败或崩溃。
- 是否知道线上 attach、trace 和 core dump 的开销与权限边界。

## 回答思路

1. 先区分问题类型：启动失败、卡住、慢、崩溃、权限错误、缺库、网络连接异常。
2. 再选择工具：ELF 和依赖用 `file/ldd/readelf`，系统调用用 `strace`，库调用用 `ltrace`，崩溃用 core/gdb。
3. 最后说明生产使用限制：过滤系统调用、限定时间、保存日志、保护敏感参数。

## 标准答案

二进制启动失败先看文件和依赖。`file <bin>` 判断架构和格式，确认是否和系统 CPU 架构匹配；`ldd <bin>` 看动态库 `not found`；更安全的静态方式是 `readelf -d` 或 `objdump -p` 看 `NEEDED`、`RPATH`、`RUNPATH`；缺动态链接器或库版本不匹配会导致程序启动即失败。崩溃场景要看 `coredumpctl list`、core 文件、`gdb <bin> core` 的 backtrace、应用日志和内核信号记录。

`strace` 用于观察系统调用和信号，适合定位文件不存在、权限不足、DNS 或 connect 慢、频繁 `fsync`、进程卡在哪个 syscall、收到什么 signal。常用方式是 `strace -tt -T -p <pid>` 看时间戳和每次系统调用耗时，`-e trace=openat,connect,read,write` 做过滤，`-c` 做汇总。`ltrace` 跟踪用户态动态库函数调用，适合看 libc、openssl、malloc、特定共享库 API 调用，但对静态链接、内联、优化和 Go/Java 这类运行时不一定有效。

生产使用要谨慎。`strace` 基于 ptrace，会影响目标进程，尤其是高 QPS 进程；输出可能包含文件路径、URL、token 或 SQL 参数。线上应短时间 attach、过滤 syscall、输出到受控文件，必要时先摘流量或只跟踪单个低流量实例。调试后的结论要和 CPU、load、I/O、网络、连接数、文件描述符、OOM 和服务日志对齐，不能只看一行 `strace` 输出就改生产配置。

## 简短回答

启动失败先用 `file/ldd/readelf` 查架构和依赖；运行卡住或慢用 `strace` 看系统调用、耗时和信号；库调用问题可用 `ltrace`；崩溃用 core、`coredumpctl` 和 `gdb`。生产上要过滤、限时、保存证据，避免长时间跟踪高流量进程。

## 实战场景

某程序在新服务器启动后秒退，应用日志没有输出。`strace ./app` 的最后几行显示 `openat` 查找 `libssl.so.1.1` 返回 `ENOENT`，`readelf -d` 也确认依赖旧 OpenSSL。最终重新按目标发行版构建并补包依赖，而不是从网上复制 `.so`。

## 常见追问

### 追问 1：`strace -c` 适合看什么？

它适合汇总一段时间内系统调用次数、总耗时、平均耗时和错误数，用来判断时间是否花在 `connect`、`read`、`write`、`futex`、`fsync` 等调用上。它不直接告诉业务代码栈，需要结合日志、perf 或语言 profiler。

### 追问 2：为什么 `ldd` 不是任何二进制都能安全运行？

对不可信二进制要谨慎，因为某些情况下 `ldd` 可能触发加载相关行为。更稳妥的静态查看方式是 `readelf -d` 或 `objdump -p` 看依赖项。

### 追问 3：进程卡住时 `strace` 没输出说明什么？

可能进程在用户态死循环、被调度不到、卡在不可见的语言运行时路径，或 attach 到了不活跃线程。应结合 `top -H`、`perf top`、线程栈、`ps wchan` 和应用 profiler。

## 易错点

- 线上长时间 `strace -p` 高 QPS 主进程，进一步拖慢服务。
- 只用 `ldd` 看依赖，不检查架构、动态链接器、RPATH/RUNPATH 和发行版 ABI。
- 有 core dump 不保存，重启后覆盖现场，导致崩溃无法定位。

## 相关命令 / 配置 / 示例

```bash
file /path/to/program
ldd /path/to/program
readelf -d /path/to/program | grep -E 'NEEDED|RPATH|RUNPATH'
objdump -p /path/to/program | grep NEEDED
strace -tt -T -f -p <pid> -o /tmp/strace.<pid>.log
strace -c -p <pid>
strace -e trace=openat,connect,read,write ./program
ltrace -p <pid>
coredumpctl list <program>
coredumpctl info <program>
gdb /path/to/program /path/to/core
lsof -p <pid>
```
