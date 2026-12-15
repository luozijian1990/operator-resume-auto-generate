# SELinux 机制与作用如何排查和验证？

# 题目：SELinux 机制与作用如何排查和验证？

## 面试官考察点

- 是否理解 SELinux 是强制访问控制，和用户、属主、mode、ACL 这些自主访问控制不同。
- 是否能解释安全上下文、type enforcement、enforcing/permissive/disabled、boolean 和端口类型。
- 是否能在不粗暴关闭 SELinux 的前提下，用日志、audit 和最小变更修复生产问题。

## 回答思路

1. 先说明 SELinux 控制的是进程、文件、端口等资源之间的访问关系。
2. 再说明排查顺序：DAC 权限、上下文、boolean、端口类型、AVC 日志和 audit 规则。
3. 最后给出安全修复：`restorecon`、`semanage fcontext`、`setsebool`、`semanage port`，避免直接 disabled。

## 标准答案

SELinux 是 Linux 内核安全模块，提供强制访问控制。传统权限里，用户和组通过 rwx、ACL、sudo 控制访问；SELinux 额外给进程、文件、端口打安全上下文，常见格式是 `user:role:type:level`，实际排查最常看 type。例如 httpd 进程通常是 `httpd_t`，网页目录应是 `httpd_sys_content_t`；文件 mode 即使是 777，如果 type 不允许，SELinux 仍会拒绝访问。

SELinux 有 enforcing、permissive、disabled 三种状态。生产环境不应为了省事直接改成 disabled。排查权限问题时先确认普通权限和权限基线：用户是谁、属主属组、mode、ACL、挂载参数、sudo 策略是否正确；再用 `getenforce`、`sestatus`、`ls -Z`、`ps -eZ` 看 SELinux 状态和上下文。发现 AVC deny 后用 `ausearch -m AVC,USER_AVC -ts recent`、`journalctl -k`、`grep AVC /var/log/audit/audit.log` 定位拒绝原因。

修复要针对原因。文件上下文错误，用 `semanage fcontext -a -t httpd_sys_content_t '/data/www(/.*)?'` 持久登记，再 `restorecon -Rv /data/www` 恢复标签；服务需要访问网络，用 `setsebool -P httpd_can_network_connect on`；服务绑定非默认端口，用 `semanage port -a -t http_port_t -p tcp 8080`。临时验证可以把单台切到 permissive 观察日志，但要记录变更、限制窗口并恢复 enforcing。

SELinux 也要放进日志与安全闭环。journald、rsyslog、auth 日志、登录审计、sudo 和 auditd 会共同记录 SELinux 拒绝、账号操作和服务变更；SSH 安全和安全加固中要检查 `PermitRootLogin`、sudoers、文件标签、`/var/log/audit` 权限、日志轮转和远端日志。入侵排查时，SELinux 的 AVC 记录可能揭示 WebShell 访问系统文件、异常进程连接内网或服务尝试执行非预期二进制。

## 简短回答

SELinux 是强制访问控制，按进程、文件、端口的安全上下文和策略决定能不能访问。排查时先看普通权限，再看 `getenforce`、`ls -Z`、`ps -eZ`、`ausearch` 和 AVC 日志；修复用 `restorecon`、`semanage fcontext`、`setsebool`、`semanage port`，不要直接关闭。

## 实战场景

迁移 Nginx 静态目录到 `/data/www` 后，文件权限和属主都正确但访问 403。`journalctl -u nginx` 只有 permission denied，`ausearch -m AVC -ts recent` 显示 nginx 被拒绝读取 `default_t` 类型目录。登记 fcontext 并 `restorecon -Rv /data/www` 后，`ls -Z` 显示 `httpd_sys_content_t`，访问恢复，同时 auth 日志和 sudo 记录保留了变更人和时间。

## 常见追问

### 追问 1：为什么 `chmod 777` 后仍然访问失败？

因为 SELinux 是额外的强制访问控制。DAC 权限放开后，如果进程 type 和文件 type 的策略不允许访问，仍会被拒绝。要看 `ls -Z`、`ps -eZ` 和 AVC 日志。

### 追问 2：permissive 和 disabled 有什么区别？

permissive 不阻止访问，但记录本来会被拒绝的 AVC 日志，适合临时定位；disabled 完全关闭 SELinux，通常需要重启且会丢失保护边界，不适合作为生产修复手段。

### 追问 3：如何判断是 SELinux 还是普通权限问题？

先用 `id`、`namei -l`、`getfacl`、`ls -ld` 排除普通权限，再看 `getenforce`、`ls -Z`、`ps -eZ`、`ausearch -m AVC`。如果 permissive 后访问恢复且出现 AVC 记录，基本就是策略或标签问题。

## 易错点

- 一遇到权限问题就永久关闭 SELinux，绕过了真正的策略错误。
- 只改当前文件标签，不用 `semanage fcontext` 持久登记，后续 relabel 或 restorecon 后又恢复错误。
- 忽略 SELinux 端口类型和 boolean，导致服务改端口或访问网络时失败。

## 相关命令 / 配置 / 示例

```bash
getenforce
sestatus
ls -Z /data/www
ps -eZ | grep -E "nginx|httpd"
ausearch -m AVC,USER_AVC -ts recent
journalctl -k | grep -i "avc"
grep -i "avc" /var/log/audit/audit.log
semanage fcontext -a -t httpd_sys_content_t '/data/www(/.*)?'
restorecon -Rv /data/www
setsebool -P httpd_can_network_connect on
semanage port -l | grep http_port_t
semanage port -a -t http_port_t -p tcp 8080
```
