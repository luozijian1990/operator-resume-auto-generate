# Kerberos 认证机制如何解释和排障？

# 题目：Kerberos 认证机制如何解释和排障？

## 面试官考察点

- 是否能说明 Kerberos 通过 KDC、TGT、服务票据和对称加密完成身份认证。
- 是否知道 Linux 上 Kerberos 常和 SSSD、PAM、SSH GSSAPI、NFS、LDAP/AD 集成。
- 是否能从时间同步、DNS、SPN、keytab、票据缓存、auth 日志和 sudo 审计定位认证失败。

## 回答思路

1. 先讲认证流程：用户向 AS 获取 TGT，再向 TGS 换服务票据，服务端用 keytab 验证。
2. 再讲 Linux 落地：`/etc/krb5.conf`、SSSD/PAM、SSH GSSAPI、NFS 或企业 AD 域。
3. 最后讲排障：时间、DNS、principal/SPN、keytab、票据有效期、auth 日志和 audit 记录。

## 标准答案

Kerberos 是基于票据的网络认证协议，核心目标是在不可信网络里验证身份，而不在网络上传输明文密码。用户先用密码或密钥向 KDC 的 AS 获取 TGT，之后用 TGT 向 TGS 申请访问某个服务的 service ticket。服务端通过自己的 keytab 验证票据，确认请求者身份。整个过程依赖对称加密、时间戳和票据有效期，所以时间同步非常关键。

Linux 生产环境里，Kerberos 常和 SSSD、PAM、LDAP/AD、NFS、Hadoop、数据库、SSH GSSAPI 结合。客户端关键配置是 `/etc/krb5.conf`，服务端或受管服务会有 keytab，例如 `/etc/krb5.keytab`。用户侧用 `kinit` 获取票据，`klist` 查看票据缓存，`kvno <service/principal>` 验证能否获取某个服务票据，`kdestroy` 清理缓存。SSH 场景还要看 `sshd -T` 中的 `gssapiauthentication`，以及 PAM/SSSD 是否启用对应认证链。

排障时先看四件事：时间是否偏差过大，DNS 正反解析是否正确，principal/SPN 是否匹配服务名，keytab 是否包含对应条目且权限合规。再看日志：journald 里的 `sssd`、`sshd`、PAM 记录，rsyslog 写出的 `/var/log/secure` 或 `/var/log/auth.log`，以及必要时 auditd 的登录审计。sudo 场景要确认用户组解析和 sudoers/LDAP 策略是否生效，否则可能表现为登录成功但 sudo 失败。

安全加固上，Kerberos 不等于万能免密。仍要做 SSH 安全配置、权限基线、auth 日志留存、日志轮转、密钥和 keytab 权限控制、入侵排查流程。keytab 相当于服务身份凭证，必须限制为 root 或服务账号可读；离职、主机下线、服务迁移时要轮换 principal 密钥并清理旧票据。集中日志要保留 `kinit`、SSH、sudo、SSSD 和登录失败时间线，方便追踪异常认证和横向移动。

## 简短回答

Kerberos 用 KDC 发放 TGT 和服务票据，服务端用 keytab 验证票据，避免在网络上传密码。Linux 上常和 SSSD、PAM、SSH GSSAPI、NFS、LDAP/AD 集成。排障先查时间同步、DNS、principal/SPN、keytab 和票据缓存，再看 `/var/log/secure`、`/var/log/auth.log`、`journalctl -u sssd` 和 SSH/sudo 审计。

## 实战场景

某批服务器域账号可以登录但访问 NFS 失败。`klist` 显示用户有 TGT，`kvno nfs/fileserver.example.com` 失败；继续查 DNS 发现客户端访问的是别名，KDC 中没有对应 SPN。补齐服务 principal 和 keytab 后，NFS 访问恢复，同时通过 auth 日志和 SSSD 日志确认没有异常登录。

## 常见追问

### 追问 1：Kerberos 为什么怕时间不同步？

Kerberos 票据依赖时间戳防重放攻击。客户端、KDC、服务端时间偏差超过允许窗口时，认证会失败。生产中要保证 chrony/NTP 正常，并把时间偏差纳入监控。

### 追问 2：登录成功但 sudo 失败可能是什么原因？

可能是 Kerberos 认证成功，但本地 sudoers、LDAP/AD 组解析、SSSD 缓存或 PAM/sudo 策略不匹配。需要同时查 `id`、`sudo -l`、SSSD 日志、auth 日志和 sudo 记录。

### 追问 3：keytab 泄露有什么风险？

keytab 可让持有人冒充对应服务 principal 获取或验证票据。泄露后要立即吊销或轮换 principal 密钥、替换 keytab、检查 auth/audit 日志，并排查是否出现异常服务访问。

## 易错点

- 只看用户名密码，忽略时间同步、DNS、SPN 和 keytab。
- 把 `kinit` 成功当成所有服务都可用，没有用 `kvno` 验证服务票据。
- keytab 权限过宽或被纳入普通备份、配置仓库，造成服务凭证泄露。

## 相关命令 / 配置 / 示例

```bash
date
chronyc tracking
kinit user@EXAMPLE.COM
klist
kvno host/server.example.com
kdestroy
ls -l /etc/krb5.conf /etc/krb5.keytab
journalctl -u sssd -n 100 --no-pager
journalctl -u sshd -n 100 --no-pager
tail -F /var/log/secure
tail -F /var/log/auth.log
sshd -T | grep -i gssapi
sudo -l
ausearch -m USER_LOGIN,USER_AUTH,USER_CMD -ts recent
```
