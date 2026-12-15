# sysctl 如何查看、修改和持久化内核运行时参数？

# 题目：sysctl 如何查看、修改和持久化内核运行时参数？

## 面试官考察点

- 是否知道 sysctl 与 `/proc/sys` 的对应关系。
- 是否能区分临时修改、配置文件持久化和 systemd-sysctl 加载顺序。
- 是否能举出网络、文件句柄、内存、队列类参数及其风险。

## 回答思路

1. 先说明 `sysctl` 是管理内核运行时参数的用户态工具。
2. 展示读取、临时修改、持久化和加载命令。
3. 用 IPv4 转发、连接队列、文件句柄和 swappiness 举例。
4. 强调调优必须基于指标、原值、灰度和回滚。

## 标准答案

`sysctl` 管理的是 Linux 内核运行时参数，底层对应 `/proc/sys` 里的伪文件。例如 `net.ipv4.ip_forward` 对应 `/proc/sys/net/ipv4/ip_forward`。读取可以用 `sysctl key`，列出全部用 `sysctl -a`；普通用户和 root 看到的范围可能不同，因为部分路径受权限控制。临时修改用 `sysctl -w key=value`，也可以直接写 `/proc/sys/...`，但推荐通过 `sysctl` 留下清晰操作。

以启用 IPv4 转发为例，临时生效是 `sysctl -w net.ipv4.ip_forward=1`，立即影响内核网络转发行为；持久化可以写入 `/etc/sysctl.d/90-router.conf`，再执行 `sysctl --system` 验证。启动时 `systemd-sysctl` 会读取 `/etc/sysctl.conf`、`/etc/sysctl.d/`、`/run/sysctl.d/`、`/usr/lib/sysctl.d/` 等配置并应用。

常见参数可以按场景记：连接队列有 `net.core.somaxconn`、`net.ipv4.tcp_max_syn_backlog`；临时端口有 `net.ipv4.ip_local_port_range`；文件句柄有 `fs.file-max`，但进程级还要看 `ulimit -n` 和 systemd `LimitNOFILE`；内存有 `vm.swappiness`、`vm.overcommit_memory`、`vm.dirty_ratio`；安全和路由相关有 `net.ipv4.conf.all.rp_filter`、`kernel.dmesg_restrict`。

参数不是越大越好。`somaxconn` 增大还要应用 listen backlog 配合；`fs.file-max` 增大不代表单个进程 fd 限制变大；`swappiness=0` 不等于完全禁用 swap；开启 `ip_forward` 会让主机具备三层转发能力，需要配合路由、防火墙和安全策略。生产调优应记录原值，基于监控指标做假设，小范围灰度，验证延迟、错误率、内存和连接指标，再持久化。

## 简短回答

`sysctl` 通过 `/proc/sys` 管理运行时内核参数。`sysctl key` 查看，`sysctl -w key=value` 临时修改，写 `/etc/sysctl.d/*.conf` 并 `sysctl --system` 持久化。生产修改要记录原值、灰度验证并准备回滚。

## 实战场景

Nginx 高峰出现 listen queue overflow。排查发现应用 backlog 和 `net.core.somaxconn` 都偏小。先提高应用 listen backlog，再灰度调整 `somaxconn` 和 `tcp_max_syn_backlog`，观察连接失败率、队列溢出计数和内存占用，确认有效后写入 `/etc/sysctl.d/`。

## 常见追问

### 追问 1：`sysctl -w` 和写配置文件有什么区别？

`sysctl -w` 修改当前运行内核，重启后丢失；配置文件用于持久化，由 `sysctl --system` 或启动时的 `systemd-sysctl` 加载。

### 追问 2：为什么 root 执行 `sysctl -a` 可能比普通用户看到更多？

部分 `/proc/sys` 路径有权限限制，普通用户读取会被拒绝或看不到完整内容。排查内核参数时，权限差异会影响采集结果。

### 追问 3：如何安全回滚 sysctl 变更？

变更前记录旧值和配置文件版本。异常时先用 `sysctl -w key=old_value` 临时回滚，再恢复 `/etc/sysctl.d/` 文件并 `sysctl --system`，同时确认监控指标恢复。

## 易错点

- 复制通用调优模板，不说明业务瓶颈和原始指标。
- 只改内核参数，不改应用 backlog、ulimit、systemd limit 等相关限制。
- 临时变更后忘记持久化，或者配置文件顺序导致后面的文件覆盖前面的值。

## 相关命令 / 配置 / 示例

```bash
sysctl -a
sysctl net.ipv4.ip_forward
sysctl -w net.ipv4.ip_forward=1
cat /proc/sys/net/ipv4/ip_forward
grep -R "ip_forward" /etc/sysctl.conf /etc/sysctl.d 2>/dev/null
systemctl status systemd-sysctl
sysctl --system
ulimit -n
```

```ini
# /etc/sysctl.d/90-router.conf
net.ipv4.ip_forward = 1
net.core.somaxconn = 4096
```
