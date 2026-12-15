# 磁盘空间满、inode 满与 df/du 不一致如何排查？

# 题目：磁盘空间满、inode 满与 df/du 不一致如何排查？

## 面试官考察点

- 能否区分 block 满、inode 满、quota、只读文件系统和权限问题。
- 是否理解 `df` 统计文件系统块，`du` 遍历可见目录项，两者口径不同。
- 能否安全处理大日志、删除未释放、挂载覆盖、扩容和备份恢复。

## 回答思路

1. 先确认报错所在路径属于哪个挂载点。
2. 同时看 `df -hT`、`df -i`、`du -xhd1`、`lsof +L1`。
3. 按 block 满、inode 满、删除未释放、挂载覆盖、quota、只读和文件系统错误分支处理。

## 标准答案

遇到 `No space left on device`，第一步不是直接删文件，而是确认具体路径和挂载点。用 `df -hT /path` 看块空间和文件系统类型，用 `df -i /path` 看 inode，用 `findmnt /path` 看源设备和挂载参数。`df -h` 满说明 block 不足；`df -i` 满说明小文件太多；两者都不满还可能是用户/项目配额、只读挂载、权限、文件系统错误或目录实际在另一个挂载点。

定位大目录用 `du -xhd1 /var | sort -h`，`-x` 可以避免跨文件系统统计。找大文件用 `find /var -xdev -type f -size +1G -ls`，找近期增长用 `find /var -xdev -type f -mtime -1 -ls`。日志、容器层、备份包、core dump、包缓存、临时目录、用户上传目录都是高频来源。处理时优先压缩、归档、日志轮转、清理确认无用文件，删除前确认业务归属和备份价值。

`df` 与 `du` 不一致最常见原因是文件已删除但仍被进程打开。目录项消失后 `du` 统计不到，但进程文件描述符仍引用 inode，`df` 仍显示占用。用 `lsof +L1` 或 `lsof | grep deleted` 定位，优先让服务 reload/reopen 日志或在窗口重启。另一个原因是挂载覆盖：目录原来有大文件，后来被新文件系统挂载到同一路径，`du` 看不到底层被遮住的文件。

清理不能替代治理。恢复后要补日志轮转、容量阈值、inode 阈值、容器日志大小限制、备份保留策略和扩容预案。如果确实要扩容，按分区、LVM、文件系统层级处理：`lsblk`、`pvs/vgs/lvs`、`lvextend`、`xfs_growfs` 或 `resize2fs`，并在变更前确认快照、备份和回滚路径。

## 简短回答

先用 `df -hT` 和 `df -i` 判断 block 还是 inode，再用 `du -xhd1`、`find`、`lsof +L1` 找大目录、海量小文件和删除未释放文件。`df` 看文件系统块，`du` 看可见目录项；不一致常见于 deleted 文件、挂载覆盖、保留块、稀疏文件和硬链接。

## 实战场景

`/var` 显示 95%，但 `du -xhd1 /var` 只找到 20G。`lsof +L1` 发现应用进程持有一个已删除的 80G 日志。先从负载均衡摘除实例，reload 让日志重新打开，空间释放后修复 logrotate 的 postrotate，并加上 `copytruncate` 或服务 reload 策略。

## 常见追问

### 追问 1：`df -h` 没满但仍创建不了文件怎么办？

看 `df -i`、quota、挂载参数是否 `ro`、父目录权限和内核日志。inode 满、配额硬限制、只读文件系统都可能返回类似空间不足。

### 追问 2：为什么删除日志后空间不释放？

进程仍打开旧 inode。目录项删除不等于数据块释放，必须让进程关闭文件描述符，常见方式是 reload、reopen 或重启服务。

### 追问 3：清理磁盘时为什么强调挂载点？

同一路径树下可能有多个文件系统。若不确认挂载点，可能在根分区排查却把时间花在 `/data` 子挂载点，或者误删其他业务数据。

## 易错点

- 直接在根目录执行大范围删除，误删系统或业务文件。
- 只看 `du` 找不到大文件就认为 `df` 错了。
- 清理后不补日志轮转、告警和容量规划，故障重复发生。

## 相关命令 / 配置 / 示例

```bash
df -hT /var
df -i /var
findmnt /var
du -xhd1 /var 2>/dev/null | sort -h
find /var -xdev -type f -size +1G -ls
find /var -xdev -type f -mtime -1 -ls | head
lsof +L1
journalctl --disk-usage
tune2fs -l /dev/<dev> 2>/dev/null | egrep 'Reserved block|Block count'
```
