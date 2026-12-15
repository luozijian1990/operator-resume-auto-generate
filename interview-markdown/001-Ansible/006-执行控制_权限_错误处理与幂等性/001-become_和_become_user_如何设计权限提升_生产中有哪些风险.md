# become 和 become_user 如何设计权限提升，生产中有哪些风险？

# 题目：become 和 become_user 如何设计权限提升，生产中有哪些风险？

## 面试官考察点

- 是否理解 become、become_user、sudo、su 的执行身份切换。
- 是否能说明最小权限、sudoers、密码凭据和审计。
- 是否会排查权限提升失败。

## 回答思路

1. 先说明 Ansible 连接用户和任务执行用户可以不同。
2. 再讲 become/become_user 的使用场景和范围控制。
3. 最后说明生产安全、sudoers 和排障方法。

## 标准答案

Ansible 的连接用户由 Inventory 中的 `ansible_user` 或 SSH 配置决定，但很多任务需要 root 或特定业务用户权限。`become: true` 表示启用权限提升，默认常用 sudo；`become_user` 指定提升后执行任务的用户，例如 root 或 app。可以在 play、block、task 级别设置，范围越小越安全。

生产中不建议所有任务无脑 root。安装包、写系统目录、管理 systemd 需要 root；部署应用文件、执行应用命令可能应切到业务用户。sudoers 应按命令或角色最小授权，凭据通过 Vault、AWX Credential 或安全通道管理。高危任务要保留审计，避免共享 root 私钥。

排查 become 失败要看连接用户是否能 SSH 登录、是否有 sudo 权限、是否需要密码、sudoers 是否要求 TTY、目标命令路径是否允许、`become_user` 是否存在。执行时可加 `-K` 输入 sudo 密码，或用 `-vvv` 查看权限提升细节。

## 简短回答

`become` 用于权限提升，`become_user` 指定提升后的执行用户。生产中应按任务最小授权，不要全局 root，sudo 凭据要安全托管，并用 `-vvv`、sudoers 和目标用户状态排查失败。

## 实战场景

Playbook 用 `deploy` 用户 SSH 登录；安装系统包和写 `/etc/systemd` 时 `become: true` 到 root；启动应用前切到 `app` 用户执行数据库迁移，避免应用文件归属错乱。

## 常见追问

### 追问 1：become 和 ansible_user 有什么区别？

`ansible_user` 是连接远端的 SSH 用户，`become_user` 是连接后通过 sudo/su 切换成的执行用户。

### 追问 2：sudo 需要密码怎么办？

可以运行时用 `-K`，也可以通过 AWX Credential 或 Vault 管理，但不能把明文密码写在 Inventory。

### 追问 3：为什么不建议全局 become？

全局 root 会扩大误操作影响，还可能让应用文件 owner 错误，掩盖权限设计问题。

## 易错点

- 把连接用户和执行用户混淆。
- 所有任务都 root 执行，造成文件权限和安全风险。
- sudoers 没配好时只看 Ansible 报错，不到远端验证 sudo。

## 相关命令 / 配置 / 示例

```yaml
- hosts: app
  remote_user: deploy
  tasks:
    - name: Install package as root
      become: true
      ansible.builtin.package:
        name: nginx
        state: present

    - name: Run app migration
      become: true
      become_user: app
      ansible.builtin.command: /opt/app/bin/migrate
```
