# crontab 定时任务无法执行怎么排查？

# 题目：crontab 定时任务无法执行怎么排查？

## 面试官考察点

- 是否能区分 cron 没触发和脚本触发后执行失败。
- 是否熟悉用户 crontab、系统 crontab、`/etc/cron.d` 格式差异。
- 是否知道 cron 环境变量、PATH、工作目录、权限、百分号和日志问题。

## 回答思路

1. 先确认 cron 服务、时间、表达式和日志，判断是否触发。
2. 再用同一用户和近似 cron 环境手工模拟脚本。
3. 最后检查 PATH、绝对路径、权限、解释器、输出重定向、锁和 SELinux。

## 标准答案

定时任务有 cron、at 和 systemd timer 等方式。cron 表达式通常是 `分 时 日 月 周 命令`，用户自己的任务通过 `crontab -e` 管理；`/etc/crontab` 和 `/etc/cron.d/*` 多一个“执行用户”字段。任务无法执行要先分两类：cron 没触发，或触发了但命令失败。

没触发的常见原因包括 `cron`/`crond` 服务未运行，表达式写错，系统时间或时区错误，用户被 `/etc/cron.allow`、`/etc/cron.deny` 限制，`/etc/cron.d` 文件权限或格式不对，文件缺少结尾换行。已触发但失败，常见于 cron 环境很简洁：PATH 短、没有加载 `~/.bashrc`、相对路径错、脚本无执行权限、shebang 指向不存在解释器、依赖环境变量缺失、没有 tty、输出未重定向、命令里的 `%` 未转义。

排查先看 `systemctl status crond` 或 `systemctl status cron`，再看 `journalctl -u crond`、`/var/log/cron` 或 `/var/log/syslog` 是否按时触发。脚本要写绝对路径，开头显式设置 `SHELL`、`PATH`，切换到工作目录，并把 stdout/stderr 重定向到日志。生产任务还要防止重入，可用锁文件或 `flock`，并把失败退出码、执行耗时和关键输出纳入监控。

## 简短回答

先看 cron 有没有触发，再看脚本是否成功。常见原因是 cron 服务未运行、表达式或用户字段错误、PATH 不同、相对路径、权限、解释器、输出没记录、`%` 未转义和系统时间问题。脚本应使用绝对路径并记录日志。

## 实战场景

备份脚本手工执行正常，cron 中失败。`/var/log/cron` 显示已触发，但日志里 `pg_dump: command not found`。修复为 `/usr/bin/pg_dump` 绝对路径并设置 PATH、日志重定向后，任务正常。

## 常见追问

### 追问 1：`/etc/crontab` 和 `crontab -e` 格式有什么区别？

用户 crontab 不写执行用户；`/etc/crontab` 和 `/etc/cron.d/*` 在时间字段后要写执行用户。把格式混用会导致命令解析错误。

### 追问 2：为什么手工能跑 cron 不能跑？

手工 shell 有登录环境、完整 PATH、当前工作目录和交互上下文；cron 环境很小，通常没有用户的 shell 配置，也没有 tty。

### 追问 3：crontab 里 `date +%F` 为什么可能出问题？

crontab 命令部分未转义的 `%` 会被当成换行，后面的内容可能作为 stdin。可写成 `date +\%F`，或把命令放入脚本。

## 易错点

- 手工执行成功就认为定时任务一定成功。
- cron 没有日志重定向，失败时没有证据。
- 在 `/etc/cron.d` 忘记执行用户字段。

## 相关命令 / 配置 / 示例

```bash
systemctl status crond
systemctl status cron
crontab -l
journalctl -u crond --since today
grep CRON /var/log/cron
grep CRON /var/log/syslog
date
ls -l /path/to/script.sh
```

```cron
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
0 2 * * * cd /opt/job && /usr/bin/flock -n /tmp/backup.lock /opt/job/backup.sh >>/var/log/backup.log 2>&1
```
