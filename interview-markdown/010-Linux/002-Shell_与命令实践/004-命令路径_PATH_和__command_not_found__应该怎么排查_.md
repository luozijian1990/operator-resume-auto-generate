# 命令路径、PATH 和 `command not found` 应该怎么排查？

# 题目：命令路径、PATH 和 `command not found` 应该怎么排查？

## 面试官考察点

- 是否理解 shell 通过 PATH 查找外部命令，并区分内建、函数、alias 和可执行文件。
- 是否能定位 `df: command not found` 这类问题的原因。
- 是否知道交互 shell、非交互脚本、sudo、cron 下 PATH 可能不同。

## 回答思路

1. 先确认命令是否存在：`type -a`、`command -v`、`which`、包管理查询。
2. 再检查 PATH、执行权限、shebang、架构和动态库。
3. 最后说明脚本和 cron 中使用绝对路径或显式设置 PATH。

## 标准答案

shell 执行 `df` 时会先判断是否是 alias、函数、内建命令，再按 `$PATH` 中的目录顺序查找可执行文件。排查时先 `type -a df` 或 `command -v df`，正常通常是 `/usr/bin/df` 或 `/bin/df`。如果返回为空，检查 `echo "$PATH"` 是否缺少 `/usr/bin:/bin:/usr/sbin:/sbin`，再用 `ls -l /usr/bin/df /bin/df` 看文件是否存在、是否有执行权限。

`command not found` 可能是 PATH 被改坏、软件包没装、命令名拼错、脚本 shebang 指向不存在解释器，或在 sudo/cron 环境中 PATH 被重置。CentOS/RHEL 可用 `rpm -qf /usr/bin/df` 查所属包，Debian/Ubuntu 可用 `dpkg -S /bin/df`。如果是脚本报错，还要看第一行 `#!/usr/bin/env bash` 或 `#!/bin/bash` 是否适配目标机器。

生产脚本不要依赖个人登录环境。可以在脚本开头设置 `PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`，核心命令使用绝对路径，例如 `/usr/bin/df -hT`。修 PATH 时不要覆盖原值导致系统命令失效，追加自定义目录可用 `export PATH="/opt/app/bin:$PATH"`，并确认目录权限不能被普通用户写入，防止命令劫持。

## 简短回答

排查 `command not found` 先用 `type -a` 或 `command -v` 看 shell 解析结果，再看 `$PATH`、文件是否存在和执行权限。脚本、sudo、cron 环境要显式设置 PATH 或使用绝对路径。

## 实战场景

cron 中备份脚本提示 `rsync: command not found`，交互终端正常。原因通常是 cron PATH 很短，修复是在 crontab 或脚本开头设置 PATH，或直接写 `/usr/bin/rsync -a --delete /data/ /backup/data/`。

## 常见追问

### 追问 1：`type` 和 `which` 有什么区别？

`type` 是 shell 内建，能显示 alias、函数、内建和外部命令；`which` 通常只查 PATH 中的外部可执行文件。

### 追问 2：为什么 sudo 后命令找不到？

sudo 可能启用 `secure_path`，使用 `/etc/sudoers` 中定义的 PATH，而不是当前用户的 PATH。

### 追问 3：PATH 里为什么不要放当前目录 `.`？

当前目录可被写入时容易发生命令劫持，例如误执行本目录里的恶意 `ls` 或 `ssh`。

## 易错点

- 在 `.bashrc` 里改 PATH 后以为 cron 和 systemd 服务也会继承。
- 用 `which` 查不到就认为命令不存在，忽略 alias、函数和 shell 内建。
- 把自定义目录放在 PATH 前面，却没有控制目录写权限。

## 相关命令 / 配置 / 示例

```bash
type -a df
command -v rsync
echo "$PATH"
ls -l /usr/bin/df /bin/df
rpm -qf /usr/bin/df 2>/dev/null || dpkg -S /bin/df
```
