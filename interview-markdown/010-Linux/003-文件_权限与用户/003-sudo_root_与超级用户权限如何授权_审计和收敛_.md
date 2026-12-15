# sudo、root 与超级用户权限如何授权、审计和收敛？

# 题目：sudo、root 与超级用户权限如何授权、审计和收敛？

## 面试官考察点

- 能否区分 root 用户、UID 0、sudo 临时提权和直接共享 root 密码。
- 能否解释 sudoers 中用户、主机、目标用户、命令白名单和免密选项。
- 能否识别 `ALL=(ALL) NOPASSWD:ALL`、可逃逸命令和环境变量注入风险。

## 回答思路

1. 先说明 root 是 UID 0 的超级用户，默认绕过大多数文件权限检查。
2. 再说明 sudo 根据 sudoers 策略认证、匹配授权、切换有效 UID/GID 并记录日志。
3. 最后给出生产授权原则：命令级白名单、绝对路径、`visudo` 校验和定期审计。

## 标准答案

root 是 Linux 本地最高权限账号，UID 为 0。内核做权限判断时，很多文件访问、进程控制、网络管理、挂载、包安装和用户管理操作都需要 root 能力或特定 capability。普通用户不能直接写 `/etc/shadow`、安装系统包、改系统服务，除非通过 sudo、polkit、setuid 程序或其他受控机制获得临时权限。生产环境不应该多人共享 root 密码，因为无法精确审计个人操作，也不利于最小权限。

sudo 的流程是：用户执行 `sudo command`，sudo 验证调用者身份，读取 `/etc/sudoers` 和 `/etc/sudoers.d/`，匹配“谁在什么主机上可以以哪个目标用户执行哪些命令”，通过后以目标用户的有效 UID/GID 启动命令，并记录日志。sudoers 必须用 `visudo` 或 `visudo -f` 修改，它会加锁并做语法检查，避免写坏配置导致管理员全部无法提权。授权应使用命令绝对路径，例如 `%deploy ALL=(root) NOPASSWD: /bin/systemctl reload nginx`，并用 `sudo -l -U deploy` 验证最终权限。

sudo 收敛的重点是不要把命令白名单写成实际 root shell。`vim`、`less`、`tar`、`find -exec`、`awk`、`python`、`bash`、包管理器和可写脚本都可能逃逸到 shell；通配符参数也可能扩大权限。sudo 默认会清理环境变量，但仍要注意 `secure_path`、`env_keep`、`LD_PRELOAD`、`PATH` 等配置。审计时查看 `journalctl _COMM=sudo`、`/var/log/auth.log` 或 `/var/log/secure`，并检查 sudoers.d 文件 owner 和 mode，通常应是 root 拥有且不可被普通用户写。

## 简短回答

root 是 UID 0 的超级用户，sudo 是按 sudoers 策略临时以目标用户执行指定命令。生产上用个人账号登录，再通过 sudo 获取最小必要权限；配置用 `visudo` 校验，授权写绝对路径和固定命令，验证用 `sudo -l`，审计看 sudo 日志。

## 实战场景

发布用户只需要重载 Nginx，不需要完整 root 权限。可以给 `deploy` 组授权 `/bin/systemctl reload nginx`，上线前用 `visudo -c` 和 `sudo -l -U deploy` 验证。日志中发现有人通过 `sudo vim /etc/nginx/nginx.conf` 进入 root shell 时，应改成受控编辑流程或配置管理发布。

## 常见追问

### 追问 1：安装软件包一定需要 root 或 sudo 吗？

系统包管理器写入 `/usr`、`/etc`、rpm/dpkg 数据库和 systemd 单元，通常需要 root 或 sudo。用户目录里的语言包、虚拟环境或容器镜像构建可以不需要系统 root，但不等同于安装系统软件包。

### 追问 2：`sudo -i` 和 `sudo command` 有什么差异？

`sudo command` 只以目标用户执行一条命令；`sudo -i` 启动目标用户的登录 shell，权限面更大。生产审计更倾向授权具体命令，减少长时间 root shell。

### 追问 3：如何确认某个用户到底能 sudo 做什么？

用 `sudo -l -U user` 查看 sudo 解析后的权限，检查 `/etc/sudoers`、`/etc/sudoers.d/*`、用户附加组和日志。不要只看用户是否在 wheel 或 sudo 组。

## 易错点

- 把 sudo 当成 root 密码共享工具，忽略按用户审计和命令级授权。
- sudoers 使用相对路径或通配符，导致命令匹配和参数边界失控。
- 允许用户以 root 执行可启动 shell 的交互式程序。

## 相关命令 / 配置 / 示例

```bash
id deploy
sudo -l
sudo -l -U deploy
visudo -c
visudo -f /etc/sudoers.d/deploy
journalctl _COMM=sudo --since today
grep -i sudo /var/log/auth.log 2>/dev/null
grep -i sudo /var/log/secure 2>/dev/null
find /etc/sudoers.d -type f -exec stat -c '%a %U:%G %n' {} \;
```

```text
%deploy ALL=(root) NOPASSWD: /bin/systemctl reload nginx
Defaults secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
```
