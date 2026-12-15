# fsck、只读文件系统与启动恢复如何处理？

# 题目：fsck、只读文件系统与启动恢复如何处理？

## 面试官考察点

- 是否知道文件系统只读常见于内核保护性 remount ro。
- 能否区分 ext4 的 fsck/e2fsck 与 XFS 的 xfs_repair。
- 是否具备备份、快照、离线修复、救援模式和业务验证意识。

## 回答思路

1. 先判断现象：只读、挂载失败、启动失败、I/O error 还是元数据损坏。
2. 再收集只读证据：挂载参数、内核日志、块设备、SMART、RAID/LVM 状态。
3. 最后按文件系统类型离线修复，并验证业务和底层存储。

## 标准答案

Linux 文件系统突然只读，常见原因是内核检测到严重 I/O 错误或元数据错误，为保护数据把文件系统 remount 为 `ro`。也可能是 fstab 参数本来只读、NFS 服务端异常、RAID 降级、云盘/SAN 链路故障或磁盘硬件错误。首先用 `findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS`、`mount`、`df -hT` 确认哪个挂载点只读，再看 `dmesg -T` 和 `journalctl -k` 中的 EXT4、XFS、I/O error、buffer error、metadata corruption。

文件系统损坏不能上来就 `fsck -y`。先确认块设备和文件系统类型：`lsblk -f`、`blkid`、LVM 的 `lvs -a -o +devices`、RAID 的 `/proc/mdstat`、磁盘的 `smartctl -a`。如果底层磁盘、RAID、云盘还在持续报错，要先处理存储层或迁移数据；否则修复工具可能在坏设备上继续扩大损坏。生产优先做云盘快照、存储快照、备份校验或镜像。

修复通常要求文件系统未挂载。ext2/3/4 用 `fsck` 或 `e2fsck`，XFS 用 `xfs_repair`；不能对已挂载的可写生产文件系统直接修复。根文件系统有问题时，需要进救援模式、Live 环境或单用户维护场景。XFS 日志严重损坏时可能用 `xfs_repair -L`，但这会丢弃日志，存在数据丢失风险，只能在备份和窗口下作为最后选择。

恢复后不是挂上就结束。要检查 `lost+found`、关键目录、数据库恢复日志、应用写入、`df -hT`、`df -i`、`iostat`、`dmesg` 是否继续报错。若涉及 fstab 修复，先 `mount -a` 验证，避免下次启动失败。对只读场景，不建议第一时间 `mount -o remount,rw`，除非确认只是参数误挂且底层健康。

## 简短回答

只读文件系统多是内核发现 IO 或元数据错误后的保护动作。先查 `findmnt`、`dmesg`、`lsblk -f` 和底层磁盘健康，做快照或备份，再按类型离线修复：ext4 用 `fsck/e2fsck`，XFS 用 `xfs_repair`。不要直接 remount rw 或在线修复。

## 实战场景

应用写 `/data` 报 `Read-only file system`，`findmnt` 显示 `/data` 已是 `ro`，`dmesg` 有 XFS metadata I/O error。处理时先切走业务，云盘做快照，卸载 `/data` 后执行 `xfs_repair -n` 预检查，再在维护窗口修复或从备份恢复。恢复后持续观察内核日志和业务写入。

## 常见追问

### 追问 1：能不能直接 `mount -o remount,rw`？

不建议。只读可能是保护动作，底层错误未解决时恢复写入会扩大损坏。只有确认磁盘和文件系统无错、只是误挂载参数时才考虑。

### 追问 2：为什么不能对已挂载文件系统执行 fsck？

挂载状态下内核和应用可能继续修改元数据，修复工具也在改元数据，会造成更严重不一致。根分区需要救援环境处理。

### 追问 3：文件系统修好了还要查什么？

继续查磁盘 SMART、RAID、云盘状态、dmesg、异常断电、内核 bug 和应用数据一致性。文件系统损坏常常是结果，不一定是根因。

## 易错点

- 未备份就执行 `fsck -y` 或 `xfs_repair -L`。
- 把底层 I/O error 当成单纯文件系统错误。
- 修复 fstab 后不执行 `mount -a`，重启才发现系统进救援模式。

## 相关命令 / 配置 / 示例

```bash
findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS
mount | grep ' ro[),]'
df -hT
lsblk -f
blkid
dmesg -T | egrep -i 'read-only|i/o error|ext4|xfs|buffer|metadata|corrupt'
journalctl -k -n 200 --no-pager
smartctl -a /dev/sdX
fsck -N /dev/<dev>
e2fsck -f /dev/<dev>
xfs_repair -n /dev/<dev>
```
