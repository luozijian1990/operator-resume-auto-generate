# Redis 如何做安全加固和访问控制？

# 题目：Redis 如何做安全加固和访问控制？

## 面试官考察点

- 是否能从网络、认证、ACL、TLS、危险命令和审计多层加固 Redis。
- 是否知道 bind、protected-mode、requirepass/ACL 和最小权限。
- 是否能说明公网暴露和弱密码风险。

## 回答思路

1. 先说明 Redis 安全第一原则是不暴露公网。
2. 再展开网络隔离、认证授权、TLS、危险命令和审计。
3. 最后补充升级、备份和应急。

## 标准答案

Redis 安全加固首先是网络边界：不要暴露公网，使用内网访问、安全组、防火墙、bind 指定地址和 protected-mode。其次是认证和授权，老版本使用 requirepass，新版本应优先使用 ACL，为不同应用设置独立用户、命令权限和 key 前缀权限。

高安全场景要启用 TLS 或通过安全隧道传输，禁用或重命名危险命令，例如 FLUSHALL、CONFIG、DEBUG、SHUTDOWN、KEYS 等，限制管理命令只允许运维通道访问。还要做好审计、慢查询、异常连接、配置变更和版本漏洞升级。

安全不等于只设置密码。弱密码、共享账号、日志泄露、备份文件泄露、容器环境变量泄露、云安全组误开，都可能导致 Redis 被清空、挖矿或数据泄露。

## 简短回答

Redis 安全核心是不暴露公网，配合网络隔离、ACL/密码、TLS、危险命令控制、最小权限、审计和及时升级。不要只靠一个 requirepass。

## 实战场景

发现 Redis 有公网访问记录，应立即收敛安全组、轮换密码/ACL、检查 key 是否被写入异常内容、审计命令和备份数据。

## 常见追问

### 追问 1：protected-mode 能替代安全组吗？

不能，它只是保护机制之一，网络层仍必须隔离。

### 追问 2：ACL 比 requirepass 好在哪里？

ACL 可按用户限制命令和 key 范围，便于最小权限和审计。

### 追问 3：危险命令为什么要控制？

误用或被攻击会导致数据清空、配置泄露或服务中断。

## 易错点

- Redis 暴露公网。
- 所有应用共用 admin 密码。
- 备份和配置文件明文泄露。

## 相关命令 / 配置 / 示例

```bash
CONFIG GET bind
CONFIG GET protected-mode
ACL LIST
ACL SETUSER app on >strongpass ~app:* +@read +@write -FLUSHALL
CLIENT LIST
```
