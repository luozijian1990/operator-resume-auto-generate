# DNS 解析、resolv.conf 与解析失败如何排查？

# 题目：DNS 解析、resolv.conf 与解析失败如何排查？

## 面试官考察点

- 是否能讲清应用、本机解析器、hosts、缓存、递归 DNS、根/TLD/权威 DNS 的解析链路。
- 是否理解 `/etc/resolv.conf`、`/etc/nsswitch.conf`、systemd-resolved、search domain 和 TTL。
- 是否能排查 `Could not resolve host`，并区分解析失败和 TCP 连接失败。

## 回答思路

1. 先确认报错域名、机器、容器内外、时间窗口和影响范围。
2. 用 `getent hosts` 看系统解析路径，用 `dig/nslookup` 对比递归 DNS 和权威链路。
3. 检查 hosts、nsswitch、resolv.conf、resolved、DNS 服务器连通性、TTL 和缓存。

## 标准答案

Linux 应用通常通过系统解析库把域名转换为 IP。解析顺序由 `/etc/nsswitch.conf` 的 `hosts:` 决定，常见是先查 `/etc/hosts`，再查 DNS；如果启用了 systemd-resolved、nscd、dnsmasq 或容器内 DNS，还会有本地缓存或 stub resolver。`/etc/resolv.conf` 配置解析器使用的 `nameserver`、`search`、`domain` 和 `options`，但它可能是 NetworkManager、systemd-resolved、dhclient 或容器运行时生成的文件。

递归 DNS 未命中缓存时，会向根 DNS 查询 TLD，再向 TLD 查询权威 DNS，最后从权威 DNS 获得 A、AAAA、CNAME、MX 等记录。`dig` 输出中 ANSWER SECTION 里的数字，例如 `3515 IN A 185.199.109.153` 的 `3515` 是 TTL，表示这条结果还能缓存 3515 秒。TTL 会影响域名切换生效时间；NXDOMAIN 这类负响应也可能缓存。生产切换域名前要提前降低 TTL，验证多个递归 DNS 和不同地域返回。

`Could not resolve host` 表示解析阶段失败，还没有进入 TCP 建连。排查先确认域名拼写、是否带了非法字符、是否误把 URL 当域名、是否依赖 search domain。然后在同一运行环境执行 `getent hosts domain`，因为它走 nsswitch，更接近应用的 glibc 解析路径；再用 `dig domain A`、`dig @<dns> domain A`、`dig +trace domain` 对比默认递归 DNS、指定 DNS 和权威链路。容器场景必须进入容器看 `/etc/resolv.conf`，Kubernetes 中还要看 CoreDNS、Service DNS、NetworkPolicy 和 `ndots`。

如果解析正常但访问失败，才进入网络层排查：`ip route get <resolved_ip>` 看路由，`nc -vz <ip> <port>` 看 TCP 端口，`curl -v` 看 HTTP/TLS，`tcpdump -i any -nn port 53` 看 DNS 请求是否发出和返回。临时验证应用路径可以用 `curl --resolve example.com:443:1.2.3.4 https://example.com/`，但长期修复应回到 DNS 配置、权威记录、递归 DNS 可用性和缓存治理。

## 简短回答

DNS 排查先用 `getent hosts` 看系统解析结果，再用 `dig`、`nslookup`、`resolvectl status` 检查 DNS 服务器、TTL、权威记录和缓存。`Could not resolve host` 是解析失败，不是端口不通；解析成功后再用 `nc`、`curl`、`tcpdump` 看 TCP/IP 链路。

## 实战场景

应用发布后访问 `payment.service` 报 `Could not resolve host`，宿主机 `dig` 正常。进入容器后发现 `/etc/resolv.conf` 指向集群 DNS，CoreDNS 到上游内网 DNS 的网络策略被新规则拦截。放通 CoreDNS 出口并验证 `getent hosts payment.service` 后恢复。

## 常见追问

### 追问 1：`getent hosts` 和 `dig` 为什么结果可能不同？

`getent` 走系统 nsswitch，会考虑 `/etc/hosts`、DNS、LDAP、缓存等；`dig` 默认直接查 DNS，不看 `/etc/hosts`。应用解析问题优先看 `getent`。

### 追问 2：`dig +trace` 有什么用？

它从根、TLD 到权威 DNS 展示迭代解析链路，适合判断权威记录、委派和公网解析是否正确；但它不等同于本机应用实际使用的递归 DNS。

### 追问 3：为什么 DNS 改了还有用户访问旧 IP？

递归 DNS、客户端、本地缓存或负载均衡都可能按旧 TTL 缓存结果。切换前 TTL 高时，要等待缓存过期或保持新旧服务兼容一段时间。

## 易错点

- 只用 ping 域名判断 DNS 和业务连通性。
- 手工改 `/etc/resolv.conf`，忽略文件由网络管理组件生成。
- 忽略 AAAA 记录、search domain、`ndots` 和容器内 DNS 与宿主机不同。

## 相关命令 / 配置 / 示例

```bash
grep '^hosts:' /etc/nsswitch.conf
cat /etc/hosts
cat /etc/resolv.conf
resolvectl status
getent hosts example.com
dig example.com A
dig example.com AAAA
dig @8.8.8.8 example.com A
dig +trace example.com
nslookup example.com
tcpdump -i any -nn port 53
curl -v https://example.com/
curl --resolve example.com:443:1.2.3.4 https://example.com/
```
