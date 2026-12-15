# GRUB、/boot 和内核启动参数如何配合？

# 题目：GRUB、/boot 和内核启动参数如何配合？

## 面试官考察点

- 是否知道 GRUB 位于固件和内核之间，负责加载内核与 initramfs。
- 是否熟悉 `/boot`、`/boot/efi`、`grub.cfg`、`/proc/cmdline` 的关系。
- 是否能处理 `/etc/fstab` 写错、`/boot` 满、默认内核错误等启动问题。

## 回答思路

1. 先定义 GRUB 的启动职责。
2. 说明 `/boot` 里有哪些文件及它们在启动链路中的角色。
3. 解释内核命令行在哪里配置、在哪里查看。
4. 补充高风险修复动作的备份、救援和验证步骤。

## 标准答案

GRUB2 是 Linux 常用 bootloader，位于 BIOS/UEFI 固件和 Linux 内核之间。固件找到启动设备或 EFI 启动项后，把控制权交给 GRUB；GRUB 读取配置、显示菜单、选择内核版本，加载 `/boot` 中的 `vmlinuz-*` 和 `initramfs-*`，并把启动参数传给内核。

`/boot` 通常包含内核镜像 `vmlinuz-*`、initramfs/initrd、`System.map-*`、`config-*`、GRUB 配置和模块。UEFI 系统还会有 EFI System Partition，常挂载到 `/boot/efi`，其中放 `.efi` 启动文件和 EFI 启动项。不同发行版 GRUB 配置路径可能是 `/boot/grub/grub.cfg` 或 `/boot/grub2/grub.cfg`；RHEL 系还会使用 BLS 条目目录 `/boot/loader/entries/`。

当前运行内核实际收到的参数看 `/proc/cmdline`，不是看配置文件猜。常见参数包括 `root=`、`ro`、`console=`、`crashkernel=`、`quiet`、`rd.lvm.lv=`、`systemd.unit=`。修改内核参数通常编辑 `/etc/default/grub` 或发行版对应配置，再重新生成 GRUB 配置，最后重启验证 `/proc/cmdline`。

`/etc/fstab` 写错也会影响启动，因为 systemd 会根据它生成 mount unit。恢复时如果能进入 emergency mode，可先 `mount -o remount,rw /`，备份并修正 `/etc/fstab`，用 `findmnt --verify` 和 `mount -a` 验证；如果无法进入系统，使用救援模式、live ISO 或挂盘到其他机器修复。修复 GRUB、重建 initramfs、fsck、改分区都属于高风险动作，执行前要做快照或备份并确认控制台可用。

## 简短回答

GRUB 负责加载 `/boot` 里的内核和 initramfs，并传递启动参数。`/boot` 放内核、initramfs、System.map、config 和 GRUB 配置；当前实际启动参数看 `/proc/cmdline`。fstab、GRUB 和 `/boot` 变更前要备份并验证救援通道。

## 实战场景

升级内核后新内核启动失败，旧内核能进系统。检查 `/boot` 发现空间不足，导致新 initramfs 生成不完整。清理旧内核包、重新生成 initramfs 和 GRUB 配置，在维护窗口重启验证，并把 `/boot` 空间加入监控。

## 常见追问

### 追问 1：`grub.cfg` 能不能直接手工改？

紧急救援时可以谨慎临时改，但多数发行版推荐修改 `/etc/default/grub` 或 `/etc/grub.d/` 后重新生成配置。直接改生成文件可能被内核更新覆盖。

### 追问 2：`/proc/cmdline` 里看到的 `root=` 是什么？

它告诉内核或 initramfs 真实根文件系统在哪里，可能是 UUID、LABEL、LVM 逻辑卷或设备路径。错误会导致找不到 rootfs 或进入 initramfs emergency shell。

### 追问 3：fstab 写错后怎么降低恢复风险？

先通过控制台或救援模式进入系统，备份 fstab，修正 UUID、文件系统类型和参数，用 `findmnt --verify`、`mount -a` 验证；非关键盘可加 `nofail` 和合理超时。

## 易错点

- 不区分 BIOS/MBR 和 UEFI/ESP，修复 GRUB 时装错磁盘或分区。
- `/boot` 空间满时直接删除文件，而不是用包管理器清理旧内核。
- 修改 fstab 后不验证，或者在 fstab 里使用易漂移的 `/dev/sdX`。

## 相关命令 / 配置 / 示例

```bash
ls -lh /boot
findmnt /boot
findmnt /boot/efi
cat /proc/cmdline
grep -E '^(GRUB_|menuentry)' /etc/default/grub /boot/grub*/grub.cfg 2>/dev/null
lsblk -f
blkid
findmnt --verify
journalctl -xb
efibootmgr -v
```

```fstab
# 非关键数据盘示例：使用 UUID，并避免数据盘异常阻断启动
UUID=xxxx-xxxx /data xfs defaults,nofail,x-systemd.device-timeout=10s 0 2
```
