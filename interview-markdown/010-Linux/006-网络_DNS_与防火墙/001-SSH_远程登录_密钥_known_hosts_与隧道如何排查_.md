# SSH 远程登录、密钥、known_hosts 与隧道如何排查？

# 题目：SSH 远程登录、密钥、known_hosts 与隧道如何排查？

## 面试官考察点

- 是否理解 SSH 基于 TCP 22 提供加密远程登录、远程命令执行、文件传输和端口转发。
- 是否能区分 TCP 建连失败、主机指纹变化、认证失败、PAM/DNS 慢和登录 shell 慢。
- 是否知道密钥、`authorized_keys`、`known_hosts`、`sshd_config`、防火墙和服务监听之间的关系。

## 回答思路

1. 先确认服务端是否监听：`ss -lntp`、`systemctl status sshd`、`journalctl -u sshd`。
2. 再按客户端链路排查：DNS、路由、TCP 22、SSH 握手、主机指纹、用户认证、PAM、shell 初始化。
3. 最后说明密钥管理、端口转发和生产变更风险，避免因改 `sshd_config` 锁死远程入口。

## 标准答案

SSH 是加密远程管理协议，常见服务端是 OpenSSH 的 `sshd`，默认监听 TCP 22。排查远程登录首先看网络层和监听层：服务端用 `ss -lntp | grep ':22'` 确认是否有进程监听，用 `systemctl status sshd` 和 `journalctl -u sshd` 看服务状态和认证日志；客户端用 `ssh -vvv user@host` 看停在哪一步，用 `nc -vz host 22` 或 `curl -v telnet://host:22` 验证 TCP 端口是否可达。`connection refused` 通常表示目标 IP 可达但端口没有进程监听、监听地址不包含目标地址，或本机防火墙返回拒绝；`timeout` 更偏向路由、防火墙、安全组或中间链路丢包。

密钥认证由客户端私钥、本地公钥、服务端 `~/.ssh/authorized_keys` 和文件权限共同决定。`ssh-keygen -t ed25519` 或 `ssh-keygen -t rsa -b 4096` 生成密钥，`ssh-keygen -l -f ~/.ssh/id_ed25519.pub` 查看指纹。私钥必须保护好，服务端用户家目录、`.ssh` 目录和 `authorized_keys` 权限不合适会导致认证被拒绝。`~/.ssh/known_hosts` 存的是服务端主机密钥指纹，用来防中间人攻击；出现 `Host key verification failed` 说明当前服务端主机密钥和本机记录不一致，可能是服务器重装、IP 复用、DNS 指错，也可能是链路被劫持。不能直接删除整份 `known_hosts`，应先通过资产平台、控制台或带外渠道核对新指纹，再用 `ssh-keygen -R host` 清理对应条目。

SSH 慢要拆阶段。TCP 建连慢看路由、丢包、防火墙和安全组；握手慢看 CPU、熵源、算法协商和主机负载；认证慢常见于服务端反向 DNS、`UseDNS`、GSSAPI、PAM、LDAP/AD、堡垒机审计；认证成功后 shell 慢则看用户家目录、NFS、`.bashrc`、`/etc/profile` 和组信息查询。定位时客户端看 `ssh -vvv` 的停顿行，服务端看 `/var/log/secure`、`/var/log/auth.log` 或 `journalctl -u sshd`。

SSH 端口转发本质是把 TCP 流量放进 SSH 加密隧道。本地转发 `ssh -L 8080:127.0.0.1:80 user@server` 表示访问本机 `127.0.0.1:8080` 时，由远端服务器视角访问 `127.0.0.1:80`；远程转发 `-R` 让远端监听端口再转回本地；动态转发 `-D` 提供 SOCKS 代理。生产上要限制绑定地址、用户权限和审计，避免把只允许本机访问的管理端口意外暴露到外网。

## 简短回答

SSH 排查按 TCP 22 可达、`sshd` 监听、主机指纹、密钥认证、PAM/DNS 和登录 shell 分层看。`known_hosts` 存主机指纹，指纹变化要先核对资产再清理；密钥认证要检查私钥、公钥、`authorized_keys` 和权限；端口转发是通过 SSH 隧道转发 TCP 流量，生产要控制暴露范围。

## 实战场景

一台机器 `ssh user@app01` 要等 30 秒才出现密码提示。客户端 `ssh -vvv` 显示 TCP 已连接但认证前停顿，服务端日志延迟出现连接记录；同时 `time getent hosts <client_ip>` 很慢。根因是内网 DNS 反向解析超时，临时方案是在确认审计策略允许后调整 `UseDNS`，长期修复是恢复 DNS 服务并加监控。

## 常见追问

### 追问 1：`Host key verification failed` 能不能直接删 `known_hosts`？

不能直接清空。应先核对服务器是否重装、IP 是否复用、DNS 是否指错、堡垒机是否变更，并通过可信渠道确认新主机指纹；确认无风险后只删除对应主机条目。

### 追问 2：`ssh 127.0.0.1` 显示 `connection refused` 说明什么？

说明本机到 `127.0.0.1` 的 TCP 连接被拒绝，常见是 `sshd` 未安装、未启动、未监听 127.0.0.1:22、端口被改掉，或本机防火墙明确拒绝。先用 `ss -lntp` 和 `systemctl status sshd` 查。

### 追问 3：SSH 端口转发最容易带来什么风险？

最常见是绕过网络边界，把数据库、管理后台或内网 HTTP 端口通过隧道暴露给不该访问的人。要限制 `AllowTcpForwarding`、绑定地址、账号权限和堡垒机审计。

## 易错点

- 把 TCP 端口不通、认证失败和登录后 shell 慢混成一个问题。
- 主机指纹变化时直接关闭校验或清空 `known_hosts`。
- 修改 `sshd_config` 前不执行 `sshd -t`，也不保留现有会话和带外回滚入口。

## 相关命令 / 配置 / 示例

```bash
ss -lntp | grep ':22'
systemctl status sshd --no-pager
journalctl -u sshd -n 100 --no-pager
ssh -vvv user@host
nc -vz host 22
ssh-keygen -t ed25519
ssh-keygen -l -f ~/.ssh/id_ed25519.pub
ssh-keygen -R host
sshd -t
sshd -T | egrep 'port|listenaddress|usedns|gssapiauthentication|allowtcpforwarding'
ssh -L 8080:127.0.0.1:80 user@server
```
