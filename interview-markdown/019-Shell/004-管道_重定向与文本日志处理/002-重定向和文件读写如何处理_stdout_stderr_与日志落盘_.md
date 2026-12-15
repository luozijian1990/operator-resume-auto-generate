# 重定向和文件读写如何处理 stdout、stderr 与日志落盘？

# 题目：重定向和文件读写如何处理 stdout、stderr 与日志落盘？

## 面试官考察点

- 是否掌握 `>`、`>>`、`<`、`2>`、`2>&1`、`&>` 的含义。
- 是否能安全写文件、追加日志和分离错误输出。
- 是否知道文件描述符顺序、覆盖风险和权限控制。

## 回答思路

1. 先按输入、输出、错误三类重定向说明。
2. 再说明覆盖与追加、合并 stdout/stderr 的顺序。
3. 最后结合 crontab、备份和日志脚本说明生产规范。

## 标准答案

重定向控制命令的输入输出。`>` 覆盖写 stdout，`>>` 追加写 stdout，`<` 从文件读 stdin，`2>` 写 stderr，`2>&1` 把 stderr 合并到 stdout 当前指向的位置。顺序很重要：`cmd >file 2>&1` 表示 stdout 和 stderr 都进 file；`cmd 2>&1 >file` 则 stderr 仍指向原来的 stdout。

生产脚本里，常见做法是普通输出进日志，错误输出保留到 stderr 或单独错误日志。crontab 中通常写 `script.sh >>/var/log/job.log 2>&1`，避免 cron 邮件堆积。写配置文件时不要直接覆盖目标，应该写到临时文件、校验后 `mv` 原子替换。日志文件要考虑权限、轮转和磁盘空间。

文件读取可用 `while IFS= read -r line; do ...; done < file`。不要用 `cat file | while read` 后又期望循环内变量影响外层。

## 简短回答

`>` 覆盖，`>>` 追加，`2>` 写错误，`cmd >file 2>&1` 合并 stdout/stderr 到文件。生产中写配置先临时文件校验，日志要追加、轮转和控制权限。

## 实战场景

凌晨备份任务无输出记录，失败只能从 cron 邮件找。改为 `backup.sh >>/var/log/backup.log 2>&1` 后，失败命令和时间点可追踪。

## 常见追问

### 追问 1：`2>&1` 为什么顺序重要？

它表示把 fd2 指向 fd1 当前目标；如果先合并再改 fd1，stderr 不会跟着后续改变。

### 追问 2：如何同时输出到屏幕和文件？

用 `tee`，例如 `cmd 2>&1 | tee -a job.log`，配合 pipefail 保持失败可见。

### 追问 3：覆盖配置文件前怎么降低风险？

写临时文件，权限设置正确，执行语法校验，备份旧文件，再原子替换并 reload。

## 易错点

- 把 `>` 当追加用，覆盖历史日志。
- 重定向顺序写错导致错误输出丢失。
- 直接覆盖生产配置，没有校验和回滚。

## 相关命令 / 配置 / 示例

```bash
log="/var/log/app-maintenance.log"
exec >>"$log" 2>&1

echo "$(date -Is) start"
tmp="$(mktemp)"
printf 'key=value\n' > "$tmp"
install -m 0644 "$tmp" /etc/app/app.conf
echo "$(date -Is) done"
```
