# 密码设置、/etc/shadow 与 root 密码恢复如何处理？

# 题目：密码设置、/etc/shadow 与 root 密码恢复如何处理？

## 面试官考察点

- 能否解释 `passwd` 如何更新 `/etc/shadow`，以及 shadow 字段不是明文密码。
- 能否说明普通用户、root、锁定账号和密码过期的差异。
- 能否描述 root 密码丢失后的救援模式处理步骤和安全边界。

## 回答思路

1. 先说明设置密码使用 `passwd`，密码哈希保存在 `/etc/shadow`。
2. 再解释 shadow 权限、哈希字段、锁定标记和密码周期字段。
3. 最后给出 root 密码恢复的救援流程、SELinux relabel 和审计要求。

## 标准答案

用户密码用 `passwd user` 设置或修改。普通用户执行 `passwd` 通常只能改自己的密码，root 可以改任意用户密码，也可以用 `passwd -l user` 锁定密码登录、`passwd -u user` 解锁。密码哈希不保存在 `/etc/passwd`，该文件第二字段通常是 `x` 占位；真正的哈希和密码策略字段在 `/etc/shadow`，通常只有 root 或 shadow 组授权程序可读。`/etc/shadow` 字段包括用户名、密码哈希、最后修改日期、最小/最大使用天数、警告期、不活动期和账号过期时间。

shadow 中密码字段不是明文。常见哈希前缀如 `$6$` 表示 SHA-512 crypt，`!` 或 `!!` 开头通常表示密码登录被锁定，空字段可能意味着无密码风险。生产中还要区分“锁定密码登录”和“禁止 SSH 登录”：账号 shell、PAM、SSH 配置、公钥认证、sudo 权限都可能影响实际登录。修改密码策略可用 `chage` 查看和设置，批量账号管理要避免把密码写进 shell history。

root 密码丢失时，不应重装系统。常见恢复方式是通过控制台进入单用户/救援模式，挂载根文件系统为读写，必要时 `chroot /sysroot`，执行 `passwd root` 重置密码。RHEL/CentOS 开启 SELinux 时，修改 shadow 后可能需要 `touch /.autorelabel` 或按发行版流程 relabel。云主机还可以通过云厂商控制台、挂载系统盘到救援机或使用授权的自动化重置机制。整个过程属于高风险操作，需要变更审批、控制台访问审计、重启窗口和事后轮换相关凭据。

## 简短回答

设置密码用 `passwd`，哈希和密码周期在 `/etc/shadow`，不是所有人都能读。root 密码丢失通常进救援模式，读写挂载根分区，`chroot` 后 `passwd root`，再按 SELinux 和发行版要求处理 relabel，最后审计控制台操作。

## 实战场景

离职管理员掌握 root 密码，需要轮换。先确认有 sudo 备份通道和控制台访问，再用 root 或 sudo 执行 `passwd root`，检查 `/etc/shadow` 修改时间，验证新密码或禁用 root SSH 密码登录，并留存变更记录。

## 常见追问

### 追问 1：`passwd -l user` 是否等于完全禁用账号？

不是。它通常锁定密码哈希，阻止密码登录；如果用户还有 SSH key、cron、已有进程或 sudo 规则，仍需分别处理。

### 追问 2：为什么 `/etc/passwd` 所有人可读而 `/etc/shadow` 不能？

许多程序需要读取用户名、UID、GID、家目录和 shell，所以 `/etc/passwd` 可读；密码哈希属于敏感信息，放到权限受限的 `/etc/shadow`。

### 追问 3：救援模式改完 root 密码后为什么要关注 SELinux？

某些恢复流程会在非正常上下文修改 `/etc/shadow`。SELinux context 不正确可能导致认证异常，需按发行版要求 relabel。

## 易错点

- 把 `/etc/passwd` 第二字段当成真实密码。
- 锁定密码后误以为账号所有访问都被禁用。
- root 密码恢复后没有清理控制台访问记录、轮换相关密钥和验证 SELinux context。

## 相关命令 / 配置 / 示例

```bash
sudo passwd app
sudo passwd -l app
sudo passwd -u app
sudo chage -l app
sudo getent shadow app
sudo stat /etc/shadow
sudo pwck
sudo grpck

# 救援环境示例，按发行版实际流程调整
mount -o remount,rw /sysroot
chroot /sysroot
passwd root
touch /.autorelabel
```
