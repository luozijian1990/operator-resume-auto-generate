# 常用 Linux 命令怎样按运维场景选择并解释输出？

# 题目：常用 Linux 命令怎样按运维场景选择并解释输出？

## 面试官考察点

- 能否把 `ls`、`cp`、`mv`、`rm`、`cat`、`less`、`tail`、`grep`、`find`、`df`、`du`、`ps`、`ss` 等命令放到具体排障场景里。
- 能否解释关键输出字段，而不是只列命令名。
- 能否在生产主机上优先使用只读命令收集证据，并识别删除、覆盖、递归、批量执行的风险。

## 回答思路

1. 先按场景分类：文件查看、文本检索、容量分析、进程网络、复制归档、权限检查。
2. 再说明常用参数和输出字段，例如 `df -hT` 的文件系统类型、`ps -eo` 的 PID/CPU/MEM、`ss -lntp` 的监听端口。
3. 最后补充生产约束：先只读查询，再小范围验证，涉及写操作时备份、dry-run 或交互确认。

## 标准答案

常用命令要和工作场景绑定。看文件内容用 `less /var/log/nginx/error.log`、`tail -n 200 -f /var/log/app/app.log`；找文本用 `grep -RIn --color=auto 'timeout' /etc/nginx /opt/app/conf`；定位文件用 `find /data/logs -type f -name '*.log' -mtime -1`；看容量用 `df -hT` 判断哪个挂载点满了，再用 `du -xh --max-depth=1 /var | sort -h` 找大目录；看进程用 `ps -eo pid,ppid,stat,%cpu,%mem,cmd --sort=-%cpu | head`；看端口用 `ss -lntp`。

回答命令时要能解释输出。例如 `ls -lh` 显示权限、链接数、属主属组、大小、时间和文件名；`df -hT` 中 `Type` 是文件系统类型，`Use%` 是块空间使用率；`du` 统计目录实际占用，和 `ls -lh` 看到的单个目录项大小不是一回事。`cat` 适合小文件，生产日志应优先用 `less`、`tail`、`grep`，避免把几 GB 文件直接刷到终端。

生产风险集中在写操作和批量操作。`rm -rf`、`cp -r`、`mv`、`chmod -R`、`chown -R`、`sed -i` 都要先用 `pwd`、`ls -ld`、`find ... -print | head` 确认目标，再备份或使用 dry-run。脚本中用 `set -euo pipefail` 暴露错误，用明确路径如 `/usr/bin/rsync` 减少 PATH 差异；管道统计要考虑退出码，必要时检查 `${PIPESTATUS[@]}`。

## 简短回答

常用命令按场景选：文件查看用 `less/tail`，文本查找用 `grep/find`，容量用 `df/du`，进程端口用 `ps/ss`，复制同步用 `cp/rsync`。生产上先只读确认范围，再执行有备份、可验证、可回退的写操作。

## 实战场景

发布后接口 502 增多，可以先 `tail -n 200 /var/log/nginx/error.log` 看 upstream 错误，再 `grep -RIn 'upstream' /etc/nginx/conf.d` 找配置，随后用 `ss -lntp | grep ':8080'` 确认后端监听，最后用 `ps -eo pid,stat,%cpu,%mem,cmd | grep app` 判断进程状态。

## 常见追问

### 追问 1：`df` 和 `du` 结果为什么可能不一致？

`df` 从文件系统角度看块使用量，`du` 遍历目录项累加文件占用；被进程持有但已删除的文件会让 `df` 仍显示占用，可以用 `lsof +L1` 找到。

### 追问 2：查看大日志为什么不用 `cat`？

`cat` 会连续输出全文件，容易刷屏、拖慢终端并影响排查效率；大日志用 `less` 分页、`tail -f` 追踪、`grep -n` 精确过滤。

### 追问 3：命令写进脚本时最先注意什么？

变量要加引号，路径要明确，脚本开头使用 `set -euo pipefail`，写操作前检查目录存在性和目标数量，失败时返回非 0 退出码。

## 易错点

- 只说命令名，不解释字段和适用边界。
- 用 `cat` 打开大日志，或在未知目录执行 `rm -rf *`。
- 把 `du -sh /var/*` 的报错吞掉后直接下结论，忽略权限和挂载点边界。

## 相关命令 / 配置 / 示例

```bash
df -hT
du -xh --max-depth=1 /var | sort -h
grep -RIn --color=auto 'timeout' /etc/nginx /opt/app/conf
ps -eo pid,ppid,stat,%cpu,%mem,cmd --sort=-%cpu | head
ss -lntp
```
