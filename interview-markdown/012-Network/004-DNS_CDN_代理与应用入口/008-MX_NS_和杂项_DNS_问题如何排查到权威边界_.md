# MX、NS 和杂项 DNS 问题如何排查到权威边界？

# 题目：MX、NS 和杂项 DNS 问题如何排查到权威边界？

## 面试官考察点

- 是否理解 MX 影响邮件路由，NS 影响区域委派。
- 是否能排查邮件解析、权威不一致和缓存污染。
- 是否知道 DNS 排障要看 SOA、NS、TTL、递归和权威。

## 回答思路

1. 先说明 MX 和 NS 的作用。
2. 再列常见杂项问题。
3. 最后给出权威和递归对比。

## 标准答案

MX 记录指定接收该域邮件的服务器及优先级，邮件发送方会查 MX 后连接对应主机的 SMTP 端口。NS 记录指定区域的权威名称服务器，父区的 NS 委派和子区自己的 NS/SOA 应保持一致，否则会出现解析不稳定。

DNS 杂项问题包括负缓存、递归缓存未过期、DNSSEC 校验失败、EDNS 被防火墙拦截、权威多节点数据不同步、运营商劫持、搜索域补全和 split-horizon 内外网解析不一致。

排查时分别查本机、公共递归、运营商递归和权威 NS，比较 answer、authority、TTL 和 SOA serial。邮件问题还要查 MX 目标是否有 A/AAAA、25 端口、SPF/DKIM/DMARC。

## 简短回答

MX 决定邮件入口，NS 决定区域权威。DNS 排障要比较递归和权威结果，并检查 SOA serial、TTL、DNSSEC 和内外网视图。

## 实战场景

两个权威 NS 返回不同 A 记录，用户随机解析到旧地址，根因是 DNS 主从同步或多平台配置不一致。

## 常见追问

### 追问 1：NS 记录在哪里改才算生效？

父区委派决定外部递归去问谁，子区 NS 也应保持一致。
### 追问 2：邮件收不到只看 MX 够吗？

不够，还要看 MX 目标地址、SMTP 端口、反垃圾记录和邮件服务器日志。
### 追问 3：SOA serial 有什么用？

用于区域版本标识，辅助判断主从或多权威数据是否同步。

## 易错点

- 只查一个递归 DNS 就下结论。
- 父区 NS 和子区 NS 不一致。
- 邮件域缺少 SPF/DKIM/DMARC 仍认为 DNS 完整。

## 相关命令 / 配置 / 示例

```bash
dig example.com MX
dig example.com NS +norecurse
dig @ns1.example.com example.com SOA
dig +dnssec example.com
nc -vz mail.example.com 25
```
