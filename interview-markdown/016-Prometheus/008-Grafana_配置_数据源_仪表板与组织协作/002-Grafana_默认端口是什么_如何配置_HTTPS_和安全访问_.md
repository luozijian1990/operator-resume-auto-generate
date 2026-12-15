# Grafana 默认端口是什么，如何配置 HTTPS 和安全访问？

# 题目：Grafana 默认端口是什么，如何配置 HTTPS 和安全访问？

## 面试官考察点

- 是否知道 Grafana 默认 HTTP 端口通常是 3000。
- 是否能说明内置 HTTPS 和反向代理 TLS 两种方式。
- 是否知道 root_url、cookie_secure、认证和网络暴露风险。

## 回答思路

1. 先说明默认端口和基础配置。
2. 再讲直接 TLS 与反向代理。
3. 最后补充生产安全项。

## 标准答案

Grafana 默认监听 HTTP 3000 端口，生产通常不直接暴露到公网。HTTPS 可以由 Grafana 自身配置 `protocol = https`、`cert_file`、`cert_key`，也可以放在 Nginx/Ingress/Traefik 后面，由反向代理终止 TLS。反向代理场景要正确配置 `root_url`，否则登录跳转、共享链接和 OAuth 回调可能异常。

安全访问还包括强密码或外部 SSO、关闭匿名访问、设置 `cookie_secure`、限制管理端入口、最小权限、审计、插件治理和备份。Grafana 数据源凭据、API key、service account token 都属于敏感信息，需要 Secret 管理和权限隔离。

## 简短回答

Grafana 默认端口是 3000。生产建议通过反向代理或 Grafana 内置 TLS 提供 HTTPS，并配置 root_url、cookie_secure、SSO/权限和网络访问控制。

## 实战场景

Grafana 部署在 Kubernetes Ingress 后，外部地址是 `https://grafana.example.com`，必须设置 `root_url`，否则 OAuth 登录回调会跳回内部地址。

## 常见追问

### 追问 1：直接用 Grafana 做 HTTPS 还是用反向代理？

小规模可直接配置证书，生产常用 Ingress/Nginx/Traefik 统一 TLS、证书轮换和访问控制。

### 追问 2：root_url 配错有什么表现？

登录回调失败、分享链接错误、子路径部署资源加载异常。

### 追问 3：只加 HTTPS 就安全吗？

不是。还要禁匿名、接 SSO、最小权限、保护数据源凭据和限制管理入口。

## 易错点

- 公网裸露 3000 且默认账号未治理。
- 反向代理后不配置 root_url。
- HTTPS 配了但 cookie 和 OAuth 回调不安全。

## 相关命令 / 配置 / 示例

```ini
[server]
http_port = 3000
root_url = https://grafana.example.com/
protocol = http

[security]
cookie_secure = true
allow_embedding = false
```
