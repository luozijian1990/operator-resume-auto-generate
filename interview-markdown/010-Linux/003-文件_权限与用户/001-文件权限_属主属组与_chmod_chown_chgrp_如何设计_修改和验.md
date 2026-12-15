# 文件权限、属主属组与 chmod/chown/chgrp 如何设计、修改和验证？

# 题目：文件权限、属主属组与 chmod/chown/chgrp 如何设计、修改和验证？

## 面试官考察点

- 能否解释 `ls -l` 首列中文件类型、9 个权限位、属主、属组和硬链接数的含义。
- 能否区分普通文件、目录、软链接、块设备、字符设备、管道和 Unix socket 的权限影响。
- 能否在生产环境中用 `chmod`、`chown`、`chgrp` 做最小权限变更并验证路径目录权限。

## 回答思路

1. 先从 `ls -li` 和 `stat` 说明 inode、文件类型、硬链接数、属主属组和 mode。
2. 再解释 `rwx` 对普通文件和目录的不同含义，以及 755、644、750、600 的常见用途。
3. 最后给出变更前备份现场、限定递归范围、验证应用用户访问的步骤。

## 标准答案

Linux 权限首先要看文件系统元数据。`ls -li` 输出中的 inode 号标识文件系统里的文件实体，第一列第一个字符表示文件类型：`-` 是普通文件，`d` 是目录，`l` 是软链接，`b`/`c` 是块设备和字符设备，`p` 是命名管道，`s` 是 Unix socket。后面 9 位按所有者、所属组、其他用户分成三组，每组 `rwx` 分别对应读、写、执行，数字值是 `r=4`、`w=2`、`x=1`。`chmod 755 file` 表示 owner 为 `rwx`，group 和 others 为 `r-x`；`chmod 640 config` 表示 owner 可读写、group 可读、others 无权限。

普通文件的 `r` 是读取内容，`w` 是修改内容，`x` 是作为程序或脚本执行。目录权限不同：`r` 是列出目录项，`w` 是创建、删除、重命名目录项，`x` 是进入目录和按已知文件名访问。文件本身是 644 但上级目录没有 `x` 时，应用仍会报 `Permission denied`；删除文件看父目录的 `w+x`，不只看文件自身权限。软链接自身权限通常不作为最终访问判断，访问时会检查目标文件及其路径权限；硬链接共享同一个 inode，改其中一个路径的 mode、owner 或内容会影响同一 inode 的所有路径。

属主属组由 `chown user:group file`、`chgrp group file` 修改。生产中一般让服务进程使用专用用户，例如 `nginx`、`mysql`、`app`，配置文件常用 640/600，静态资源目录常用 755 或 750，日志目录按写入用户和组协作设计。递归修改要非常谨慎，先用 `find` 收敛范围，例如只修改应用目录下普通文件或目录，不对 `/`、`/usr`、`/etc` 这类系统路径做宽泛递归。验证时用 `id appuser` 确认用户和附加组，用 `namei -l /path/file` 逐级看路径权限，用 `stat` 看 inode、mode、UID/GID 和硬链接数，用应用用户执行只读访问测试。

## 简短回答

文件权限由文件类型、inode、属主、属组、mode 和路径目录权限共同决定。`chmod` 改 `rwx` 权限，`chown` 改 owner/group，`chgrp` 只改组；目录的 `x` 是进入路径，`w+x` 才能创建或删除目录项。生产上按服务用户和最小权限授权，用 `ls -li`、`stat`、`id`、`namei -l`、`getfacl` 验证。

## 实战场景

应用启动时报无法读取 `/opt/app/conf/app.yml`。文件是 `-rw-r----- app app`，看起来没问题，但 `namei -l /opt/app/conf/app.yml` 发现 `/opt/app` 属于 `root:root` 且只有 700，应用用户无法进入路径。修复时只给应用组补目录执行权限，避免把配置文件改成 777。

## 常见追问

### 追问 1：`chmod +x some_file` 会影响哪些用户？

不带 `u/g/o/a` 时，`+x` 默认对所有类别加执行位，但仍会受当前 umask 对新增权限类别的约束。生产脚本更建议写清楚 `chmod u+x script.sh` 或 `chmod 750 script.sh`。

### 追问 2：为什么目录没有写权限也可能能读文件？

如果目录有 `x` 权限且知道文件名，可以访问目录里的已知文件；目录 `r` 只影响能否列出文件名。读取文件内容还要看文件自身的 `r` 权限和 ACL。

### 追问 3：软链接和硬链接排查权限时有什么区别？

软链接是独立的路径指针，最终检查目标文件及目标路径权限；硬链接共享同一个 inode，`ls -li` 看到 inode 相同，改一个硬链接路径上的 mode 会影响同一 inode 的所有名字。

## 易错点

- 只看目标文件 `ls -l`，忽略上级目录的 `x` 权限。
- 误把软链接权限当成最终权限，没有检查目标文件和真实路径。
- 使用 `chmod -R 777` 或 `chown -R` 扫过大目录，造成敏感文件过度授权。

## 相关命令 / 配置 / 示例

```bash
ls -li /opt/app/conf/app.yml
stat /opt/app/conf/app.yml
namei -l /opt/app/conf/app.yml
id appuser
chmod 640 /opt/app/conf/app.yml
chown app:app /opt/app/conf/app.yml
chgrp app /opt/app/logs
find /opt/app -type d -exec chmod 750 {} \;
find /opt/app -type f -name '*.sh' -exec chmod 750 {} \;
```
