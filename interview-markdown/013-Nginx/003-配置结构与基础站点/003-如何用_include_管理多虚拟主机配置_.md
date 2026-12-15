# 如何用 include 管理多虚拟主机配置？

# 题目：如何用 include 管理多虚拟主机配置？

## 面试官考察点

- 是否能准确说明“include 拆分与多虚拟主机配置管理”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：拆分粒度按业务域名、环境和通用片段划分，不要一个超大 nginx.conf 管所有站点。
- 是否能说清风险边界和验证方式：发布前用 `nginx -T` 看完整展开结果，确认没有重复 server_name 或冲突 location。

## 回答思路

1. 先讲拆分原则：按业务域名和通用片段分离，文件名控制加载顺序。
2. 再讲 include 的工作机制：通配符、嵌套 include、加载顺序对覆盖的影响。
3. 最后落到发布验证：用 `nginx -T` 确认展开结果，避免重复 server_name 和片段改动波及范围。

## 标准答案

`include` 用来拆分配置，核心目标是可维护、可审计和可回滚。生产中通常把全局参数放主配置，把业务 server 放 `conf.d/*.conf` 或 `sites-enabled/*`，把通用 proxy/header/security 片段抽成 snippets，但要避免 include 顺序和重复定义造成隐性覆盖。

生产环境回答时要把这个问题拆成几个可验证的点：

1. 拆分粒度按业务域名、环境和通用片段划分，不要一个超大 nginx.conf 管所有站点。
2. include 支持通配符，加载顺序通常按文件名排序，文件命名要可控。
3. 公共片段适合放 proxy header、gzip、安全头、日志格式，但不要在片段里暗藏 listen/server。
4. 发布前用 `nginx -T` 看完整展开结果，确认没有重复 server_name 或冲突 location。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

`include` 用来拆分配置，核心目标是可维护、可审计和可回滚。生产中通常把全局参数放主配置，把业务 server 放 `conf.d/*.conf` 或 `sites-enabled/*`，把通用 proxy/header/security 片段抽成 snippets，但要避免 include 顺序和重复定义造成隐性覆盖。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

一台入口机托管几十个域名，采用 `conf.d/10-api.conf`、`20-static.conf` 命名控制加载顺序，公共代理头放 `snippets/proxy-common.conf`，发布时只变更单个业务文件。

## 常见追问

### 追问 1：include 文件里能不能再 include？

可以，但要控制层级，避免排查时找不到真实配置来源。

### 追问 2：多个 server_name 重复会怎样？

Nginx 会按匹配和加载规则选择一个，可能出现告警或非预期命中。

### 追问 3：公共片段抽取的风险是什么？

片段改动会影响所有引用站点，必须评估 blast radius 并灰度。

## 易错点

- include 通配符路径写错，文件根本没加载。
- 公共片段包含业务特定配置，导致多站点互相污染。
- 不看 `nginx -T`，只凭文件名判断加载结果。

## 相关命令 / 配置 / 示例

```nginx
http {
    include /etc/nginx/conf.d/*.conf;
    include /etc/nginx/snippets/*.conf;
}
```

```bash
nginx -T | grep -n "server_name"
```
