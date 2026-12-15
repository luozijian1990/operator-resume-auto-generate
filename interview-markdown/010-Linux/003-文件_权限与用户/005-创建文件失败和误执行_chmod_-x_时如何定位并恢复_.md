# 创建文件失败和误执行 chmod -x 时如何定位并恢复？

# 题目：创建文件失败和误执行 chmod -x 时如何定位并恢复？

## 面试官考察点

- 能否把“创建文件失败”拆成磁盘空间、inode、目录权限、只读挂载、quota 和安全策略。
- 能否解释目录写权限、目录执行权限、inode 耗尽和硬链接计数的关系。
- 能否在 `chmod` 自身失去执行权限时用其他工具恢复，而不是扩大破坏范围。

## 回答思路

1. 先根据报错区分 `No space left on device`、`Permission denied`、`Read-only file system` 等类型。
2. 再用 `df -h`、`df -i`、`namei -l`、`mount/findmnt`、`quota` 和 `getfacl` 查证。
3. 最后按最小修复动作恢复，例如清理空间、补目录权限、修复 `/usr/bin/chmod` 执行位。

## 标准答案

创建文件失败最常见的原因至少包括：文件系统数据块满、inode 满、父目录没有 `w+x` 权限、路径某一级目录缺少 `x` 权限、文件系统被只读挂载、用户 quota 达上限、ACL 或 SELinux/AppArmor 拒绝、目标路径是不可写的软链接目标，或者目录 sticky bit 限制了删除/替换。`df -h` 只能看空间，很多小文件堆积会导致 `df -i` inode 耗尽，此时即使还有容量也无法创建新 inode。硬链接不创建新文件内容，但会增加同一 inode 的目录项；误删文件时，如果进程仍打开该 inode，空间可能不会释放，需要结合 `lsof +L1` 查找已删除但仍被占用的文件。

权限排查要看父目录。创建文件需要父目录 `w+x`，列目录还需要 `r`；删除或重命名目录项也看父目录权限，文件本身 `w` 不是决定因素。共享目录带 sticky bit 时，普通用户不能删除其他用户拥有的文件。若 `touch /srv/app/a` 报 `Permission denied`，要用 `id`、`namei -l /srv/app/a`、`getfacl /srv/app` 确认用户、组、ACL 和目录 mode，而不是直接给目标目录 `777`。

误执行 `chmod -x $(which chmod)` 后，`chmod` 二进制失去执行位，不能再用它修自己。先确认实际路径，例如 `command -v chmod` 和 `stat /usr/bin/chmod`。如果 `setfacl` 可执行，可以临时恢复执行权限，例如 `sudo setfacl -m u::rwx,g::rx,o::rx /usr/bin/chmod`，随后运行 `sudo chmod 755 /usr/bin/chmod` 并清理临时 ACL。也可以从同版本系统或包管理器恢复 coreutils，或进救援模式修复。恢复后要核对 owner、group、mode、校验包完整性，并审计谁执行了误命令。

## 简短回答

创建文件失败要同时查空间、inode、父目录 `w+x`、路径 `x` 权限、只读挂载、quota、ACL 和安全策略。`chmod` 被误去掉执行位时，先定位二进制路径和当前 mode，再用 `setfacl`、包恢复或救援环境恢复 755，最后验证包完整性和审计误操作。

## 实战场景

应用报无法创建临时文件，但 `df -h` 还有空间。继续查 `df -i` 发现 inode 100%，根因是临时目录产生大量小文件。处理时先确认可清理范围，按业务时间和文件类型清理，再观察 inode 使用率和应用写入恢复。

## 常见追问

### 追问 1：为什么磁盘还有空间却创建不了文件？

文件系统需要 inode 描述每个文件。小文件过多会耗尽 inode，`df -h` 看着有容量，但 `df -i` 是 100%，新文件无法分配 inode。

### 追问 2：删除文件后空间为什么没有释放？

如果进程仍持有已删除文件的文件描述符，目录项没了但 inode 仍被打开，空间不会释放。用 `lsof +L1` 找到进程，评估重启或截断方式。

### 追问 3：修复 `/usr/bin/chmod` 时为什么不直接复制一个 chmod 覆盖？

直接覆盖可能破坏包管理器记录、owner、SELinux context 或文件能力。优先恢复执行位并校验包，必要复制时也要从同版本可信来源恢复并验证属性。

## 易错点

- 只查 `df -h`，忽略 inode、quota 和只读挂载。
- 只改目标文件权限，忽略创建和删除依赖父目录权限。
- `chmod` 失效后随意下载二进制，带来供应链和版本风险。

## 相关命令 / 配置 / 示例

```bash
touch /srv/app/tmp/testfile
df -hT /srv/app/tmp
df -i /srv/app/tmp
id appuser
namei -l /srv/app/tmp/testfile
getfacl /srv/app/tmp
findmnt -no TARGET,FSTYPE,OPTIONS /srv/app/tmp
quota -u appuser 2>/dev/null
lsof +L1 2>/dev/null
command -v chmod
stat /usr/bin/chmod
sudo setfacl -m u::rwx,g::rx,o::rx /usr/bin/chmod
sudo chmod 755 /usr/bin/chmod
getfacl /usr/bin/chmod
```
