# Linux namespace 有哪些类型，隔离边界是什么？

# 题目：Linux namespace 有哪些类型，隔离边界是什么？

## 面试官考察点

- 是否能列出 Linux namespace 类型及每类隔离的资源。
- 是否理解 PID namespace 的父子可见性、PID 1 语义和 user namespace 的 uid 映射。
- 是否能把 namespace 与容器隔离、`lsns`、`nsenter`、`unshare` 联系起来。

## 回答思路

1. 先定义 namespace 是内核提供的资源视图隔离机制。
2. 按 PID、mount、network、UTS、IPC、user、cgroup、time 说明隔离内容。
3. 解释父子 PID namespace 可见性和容器 PID 1。
4. 补充 namespace 不是安全边界的全部，还要配合 cgroups、capability、seccomp、LSM。

## 标准答案

Linux namespace 是内核提供的隔离机制，让一组进程看到独立的系统资源视图。常见类型包括 PID namespace 隔离进程号空间；mount namespace 隔离挂载点；network namespace 隔离网卡、路由表、端口、iptables/nftables 视图和协议栈资源；UTS namespace 隔离 hostname 和 domainname；IPC namespace 隔离 System V IPC 和 POSIX message queue；user namespace 隔离 uid/gid 映射和 capability 视图；cgroup namespace 隔离进程看到的 cgroup 路径；time namespace 允许进程看到不同的 monotonic/boottime 偏移。

PID namespace 有层级关系。每个 PID namespace 内的第一个进程会成为该 namespace 里的 PID 1，并承担回收孤儿进程、处理信号等特殊职责。父 PID namespace 能看到子 namespace 的进程，但 PID 编号不同；子 namespace 看不到父 namespace 里的所有进程。容器里看到的 PID 1 可能在宿主机上是另一个普通 PID。

user namespace 容易被误解。子 user namespace 中可以有 uid 0 的 root，但它只是映射后的 root，默认不等于宿主机全局 root。通过 uid_map/gid_map 和 capability 限制，容器内 root 的权限可以被限制在 namespace 范围内。UTS namespace 让进程看起来拥有不同 hostname，time namespace 可为特定进程提供不同时间视图。

namespace 只解决“看见什么”和部分权限视图，不直接限制 CPU、内存和 I/O，也不能替代所有安全控制。完整容器隔离还需要 cgroups、capabilities、seccomp、AppArmor/SELinux、只读根文件系统和最小权限配置。

## 简短回答

namespace 隔离进程看到的资源视图。常见有 PID、mount、network、UTS、IPC、user、cgroup、time。父 PID namespace 能看到子 namespace 进程，子看不到父；子 user namespace 可以有 uid 0，但不等于宿主机 root。

## 实战场景

容器内 `ps` 只看到几个进程，但宿主机能看到该容器所有进程。用 `readlink /proc/<pid>/ns/pid` 比较 PID namespace，再用 `nsenter -t <pid> -p -m -n` 进入容器视图，确认进程、挂载和网络配置是否符合预期。

## 常见追问

### 追问 1：为什么容器里的第一个进程是 PID 1？

它是该 PID namespace 内创建的第一个进程，所以在这个 namespace 里编号为 1。宿主机父 namespace 会给它另一个 PID。

### 追问 2：UTS namespace 隔离什么？

UTS namespace 隔离 hostname 和 NIS domain name。两个容器可以在同一宿主机上显示不同主机名。

### 追问 3：user namespace 里的 root 有多大权限？

它在该 user namespace 内是 uid 0，但对宿主机资源的权限取决于 uid/gid 映射和 capability。没有映射和授权时，不能直接获得宿主机 root 权限。

## 易错点

- 认为容器内 PID 1 就是宿主机 PID 1。
- 认为 namespace 能限制 CPU 和内存，忽略 cgroups。
- 把 user namespace root 等同于宿主机 root。

## 相关命令 / 配置 / 示例

```bash
lsns
lsns -p <pid>
readlink /proc/<pid>/ns/pid
readlink /proc/<pid>/ns/net
unshare --fork --pid --mount-proc bash
nsenter -t <pid> -p -m -n -u -i bash
ip netns list
cat /proc/<pid>/uid_map
cat /proc/<pid>/gid_map
```
