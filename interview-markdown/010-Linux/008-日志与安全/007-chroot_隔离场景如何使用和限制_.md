# chroot 隔离场景如何使用和限制？

# 题目：chroot 隔离场景如何使用和限制？

## 面试官考察点

- 是否理解 `chroot` 只是改变进程看到的根目录，不等于完整容器或虚拟机隔离。
- 是否知道 chroot 常用于救援环境、SFTP jail、构建沙盒、老服务隔离和最小文件系统。
- 是否能说明日志、认证、sudo、设备节点、挂载、能力权限和逃逸风险。

## 回答思路

1. 先定义 chroot：把某个目录作为进程的新 `/`，限制路径解析范围。
2. 再讲落地条件：准备二进制、动态库、配置、用户、设备节点、必要挂载和日志 socket。
3. 最后讲边界：root 权限、capabilities、mount namespace、设备节点和日志审计决定实际隔离强度。

## 标准答案

`chroot` 是系统调用和命令，用来把进程的根目录切换到指定目录。进入后，进程看到的 `/` 实际是宿主机上的某个子目录，因此它不能按普通路径访问该目录之外的文件。常见场景包括系统救援、从 LiveCD 挂载原系统后修复 bootloader，给 SFTP 用户做目录 jail，构建最小测试环境，或让老服务只看到必要文件。

chroot 能限制路径视图，但不是强安全边界。进入环境前要准备命令、动态库、配置文件、用户组信息、证书、DNS 配置、必要的 `/dev/null`、`/dev/urandom`，以及可能需要的 `/proc`、`/sys` 或 `/run` 挂载。动态链接程序缺少库会直接无法启动。服务要写日志时，还要考虑 journald/rsyslog 的 socket：很多系统的 `/dev/log` 指向 `/run/systemd/journal/dev-log`，chroot 内没有这个 socket 时，syslog 日志可能丢失。

安全上，chroot 进程如果拥有 root、过多 capabilities、可创建设备节点、可挂载文件系统，仍可能逃逸或影响宿主机。生产隔离应优先考虑 systemd sandbox、namespace、容器、SELinux/AppArmor 和最小权限；chroot 适合补充限制文件视图，不适合单独承载高风险不可信代码。SFTP jail 还要确保 chroot 根目录由 root 拥有且普通用户不可写，否则 OpenSSH 会拒绝或留下逃逸风险。

chroot 环境仍然要纳入日志与安全闭环。SSH 安全要通过 `sshd -T` 和 `ChrootDirectory` 校验，auth 日志会记录登录和 sftp 会话，sudo 一般不应在 jail 内开放；权限基线要检查 jail 根目录、用户可写目录、密钥、证书和配置。journald、rsyslog、日志轮转、登录审计、`last`、`lastb`、`ausearch`、`auditctl` 仍用于入侵排查和安全加固，尤其要确认 chroot 内异常进程是否试图访问宿主敏感路径。

## 简短回答

chroot 把进程看到的 `/` 改成指定目录，适合救援、SFTP jail、构建和老服务隔离，但它不是完整安全沙箱。落地要准备二进制、库、配置、设备节点和日志 socket；安全上要限制 root、capabilities、挂载和可写目录，并结合 SSH、sudo、auditd、SELinux 和日志审计验证。

## 实战场景

给外包账号开放 SFTP 上传目录时，用 OpenSSH 的 `ChrootDirectory` 把用户限制在 `/sftp/%u`。上线前用 `sshd -T` 和 `sshd -t` 验证配置，确保 chroot 根目录 root 拥有且不可写，只把 `/upload` 目录授权给用户。上线后通过 `/var/log/secure`、`journalctl -u sshd`、`last` 和 auditd 规则确认登录、上传和权限变更可追踪。

## 常见追问

### 追问 1：chroot 和容器最大的区别是什么？

chroot 主要改变路径根目录；容器通常还结合 mount、PID、network、user namespace、cgroups、capabilities 和安全模块。chroot 的隔离面更窄，不能直接替代容器。

### 追问 2：为什么 chroot 里的程序启动失败提示找不到文件？

常见是缺少动态链接器、共享库、配置文件、DNS 文件、设备节点或必要挂载。用 `ldd` 查看依赖，把所需文件放入新根目录，或构建完整最小 rootfs。

### 追问 3：SFTP chroot 为什么要求根目录不能由用户写？

如果用户可写 chroot 根目录，可能替换目录结构、链接或文件，增加逃逸和权限绕过风险。OpenSSH 要求 `ChrootDirectory` 路径组件通常由 root 拥有且不可被普通用户写。

## 易错点

- 把 chroot 当成强安全隔离，给里面的进程 root 和过多 capabilities。
- 忘记准备 `/dev/log`、动态库或 DNS 配置，导致服务能启动但日志丢失或解析失败。
- SFTP jail 目录权限设计错误，既无法登录，又留下可写根目录风险。

## 相关命令 / 配置 / 示例

```bash
ldd /usr/bin/bash
mkdir -p /srv/jail/{bin,lib,lib64,dev,etc,home,run}
chroot /srv/jail /bin/bash
sshd -T | grep -i chroot
sshd -t
grep -nE 'Match|ChrootDirectory|ForceCommand|AllowTcpForwarding' /etc/ssh/sshd_config
tail -F /var/log/secure
journalctl -u sshd -n 100 --no-pager
last -a | head
lastb -a | head
auditctl -w /srv/jail -p wa -k chroot_jail
ausearch -k chroot_jail -ts recent
find /srv/jail -maxdepth 2 -ls
```
