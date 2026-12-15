# CloudFront、Global Accelerator 与边缘加速 在生产运维中应该怎么设计、配置和排障？

# 题目：CloudFront、Global Accelerator 与边缘加速 在生产运维中应该怎么设计、配置和排障？

## 面试官考察点
- 是否理解 CloudFront CDN 的缓存层级（边缘站点 / 区域边缘 / Origin Shield）、签名 URL/Cookie 鉴权体系，以及失效（invalidation）机制在生产发布流程中的位置。
- 是否能准确区分 Global Accelerator（网络层静态 Anycast IP + AWS 骨干网加速）与 CloudFront（应用层 CDN 缓存 + 边缘计算）的适用场景与组合方式。
- 是否具备边缘加速排障的完整链路意识：DNS 解析 → CDN 缓存命中/未命中 → 源站回源 → 安全策略（WAF、OAC）→ 日志与指标（CloudFront 标准日志 / Real-time Logs / GA 流日志）。

## 回答思路
1. 先画出端到端请求路径，明确 CloudFront 作为 CDN 的缓存节点位置、Global Accelerator 作为入口锚点的位置，以及两者在架构中共存时的流量走向。
2. 分别说明 CloudFront 的生产运维关键配置项：源站类型（S3 / ALB / 自定义源）、缓存策略（managed/ custom policy）、TTL 层级、Origin Shield 开启条件、失效操作和日志分析。
3. 分别说明 Global Accelerator 的核心机制：Anycast IP 入口、与 AWS 骨干网对接、Endpoint Group 和流量拨号（traffic dial），并在排障中说明如何对比 TCP 健康检查和 CloudWatch 指标。

## 标准答案
CloudFront 的核心机制是：在全球 600+ 边缘站点（Point of Presence）构建 CDN 缓存层。用户请求先到达最近的边缘站点，如果缓存命中（cache hit）则直接返回，缓存未命中（cache miss）则回源到配置的 Origin——可以是 S3、ALB、EC2、API Gateway 或外部 HTTP 源。CloudFront 通过 Distribution 配置分发行为，基于 Behavior 匹配路径模式，为不同路径指定不同的源站、缓存策略（managed-caching 或 custom policy）、TTL（minimum / maximum / default）。针对动态和静态内容混在一起的场景，可以通过 Cache Policy + Origin Request Policy 分离缓存键和回源头信息。

在生产运维中，关键的配置点包括：1) Origin Shield 作为额外的集中缓存层，减少对源站的回源压力（尤其当源站在单区域时）；2) 失效操作（invalidation）用于发布时主动清除特定路径的缓存，注意每月 1,000 个免费失效路径的限制和并发失效配额；3) 签名 URL / 签名 Cookie 用于限制对私有内容的访问，绑定过期时间和源 IP 范围；4) OAC（Origin Access Control）替代已弃用的 OAI，精细控制 CloudFront 到 S3 的访问；5) CloudFront 标准日志或实时日志接入 Athena / OpenSearch 用于排障和审计。

Global Accelerator 是一个独立的网络层服务：它向全球用户提供两个 Anycast 静态 IP，用户流量通过这些 IP 进入最近的 AWS 边缘站点，然后走 AWS 全球骨干网（而非公共互联网）到达目标应用所在的区域。核心概念是 Accelerator → Listener（TCP/UDP 端口）→ Endpoint Group（区域）→ Endpoint（ALB、NLB、EC2、EIP）。通过 Traffic Dial 可以按百分比将流量导向不同区域的 Endpoint Group，用于蓝绿部署或故障转移。健康检查在 Listener 层面进行，基于配置的协议和端口，决定是否将流量路由到对应 Endpoint Group。

两者的组合场景：CloudFront 负责应用层（HTTP/HTTPS）缓存加速和边缘计算；Global Accelerator 负责网络层 TCP/UDP 固定入口和骨干网加速。对于需要固定 IP 出口同时又有 CDN 缓存需求的全球应用，可以 CloudFront → ALB → (同时 ALB 作为 GA 的 Endpoint)，但不推荐 GA → CloudFront 的嵌套——GA 本身不缓存，没必要放在 CDN 前面。

## 简短回答
CloudFront 是 AWS 的 CDN 服务，通过全球 600+ 边缘站点缓存内容（静态/动态/流媒体），支持 S3、ALB、EC2 等作为源站。核心运维操作包括设置 Cache Policy 控制缓存行为、使用 invalidation 在发布时清除缓存、通过 OAC 限制私有内容访问。Global Accelerator 是网络层加速服务，提供两个 Anycast 静态 IP，用户流量走 AWS 骨干网到后端，不做内容缓存，适合需要固定 IP 和跨区域故障转移的 TCP/UDP 场景。两者可以组合，但定位不同：CF 是七层 CDN，GA 是四层网络加速。

## 实战场景
某电商秒杀活动上线后，海外用户反馈首页加载超 5 秒。排查路径：1) CloudFront Console 查看对应 Distribution 的 Cache Hit Rate——发现 Cache Miss 率高达 80%，且大量请求指向同一个回源源站；2) 检查缓存策略发现 TTL 设置过短（Min TTL=0），动态产品价格模块频繁回源；3) 解法：将静态资源（图片/CSS/JS）独立 Behavior 设置更长 TTL，为动态 API 路径开启 API Gateway 边缘缓存；4) 同时将源站从单区域 EC2 改为 Global Accelerator → ALB → 多区域 ASG，让海外用户走最近边缘节点 + 骨干网直连；5) 开启 CloudFront Real-time Logs 推送到 Kinesis Data Streams → Lambda → CloudWatch Dashboard 做实时缓存命中率监控。

## 常见追问
### 追问 1：CI/CD 发布场景下，CloudFront 缓存失效（invalidation）的最佳实践是什么？
CloudFront 的失效操作通过 `CreateInvalidation` API 发起，指定要清除的路径模式（如 `/*` 或 `/static/*`）。最佳实践：1) 不要每次发布都使用 `/*` 全量失效——消耗配额且没有意义；2) 用文件指纹（content hash in filename，如 `app.a1b2c3d.js`）彻底避免失效操作，因为新文件名天然绕过缓存；3) 如果必须失效，在部署流水线中根据实际变更文件列表精确指定路径；4) 利用 versioned origin path（如 S3 前缀带版本号）实现原子切换，然后更新 CloudFront Origin Path 而非做失效；5) 监控失效队列深度，避免同时提交过多失效请求（默认并发 3,000 个路径）。

### 追问 2：Global Accelerator 与 CloudFront 的选型决策树是什么？
从业务需求出发：如果需要**固定的静态 IP 作为服务入口**（供客户做白名单/防火墙规则），选 GA；如果核心需求是**缓存和减少源站负载**，选 CloudFront；如果是**HTTP/HTTPS 且需要 URL 级路由、头处理、边缘 Lambda**，选 CloudFront；如果是**TCP/UDP 协议（游戏、IoT、VoIP）**，只能用 GA；如果同时需要固定 IP + CDN 缓存，可以用 GA 的 Endpoint 指向 CloudFront Distribution 的域名，但这是不常见的嵌套——更推荐将 GA 放在 ALB 前面，CloudFront 放 ALB 前面。

### 追问 3：CloudFront 的 Origin Shield 和区域边缘缓存（Regional Edge Cache）分别是做什么的？什么时候该开启？
Regional Edge Cache 是边缘站点和源站之间的中间缓存层，默认启用，用来提高 Cache Hit 比例——当多个边缘站点请求相同内容时，只需回源一次到 Region Edge，再由 Region Edge 分发给各个边缘站点。Origin Shield 是一个额外的集中缓存层，仅在一个区域内运行（如 us-east-1），所有 Regional Edge Cache 都从这里取内容。开启 Origin Shield 的条件：源站是单区域部署且不堪重负（如一个小型 EC2 实例）、需要大幅降低 S3 源站的 GET 请求成本、或者希望全部分发的回源流量集中到同一个位置做流控。代价是多了一层转发带来的微小延迟增加。

## 易错点
- 混淆 Global Accelerator 和 CloudFront 的定位：GA 不缓存内容，不能替代 CDN；CF 不提供固定 IP，不适合需要白名单固定入口的场景。
- 发布后忽略缓存失效：更新了源站文件但未做 invalidation，导致用户仍然看到旧版本，而 TTL 设置的 max-age 可能是 24 小时以上。
- 只检查源站可达性，不检查 CloudFront 与源站之间的安全组/防火墙：尤其在自定义源场景下，需要确保 CloudFront 的 IP 范围被允许入站（建议用 Lambda 定期更新安全组中的 CloudFront IP prefix）。

## 相关命令 / 配置 / 示例
```bash
# 查看所有 CloudFront Distribution
aws cloudfront list-distributions --query "DistributionList.Items[*].[Id,DomainName,Status]" --output table

# 创建失效请求
aws cloudfront create-invalidation --distribution-id EXXXXXXXXXXXXX --paths "/index.html" "/static/*"

# 查看失效状态
aws cloudfront list-invalidations --distribution-id EXXXXXXXXXXXXX

# 查看 Global Accelerator
aws globalaccelerator list-accelerators
aws globalaccelerator list-listeners --accelerator-arn arn:aws:globalaccelerator::...

# 查看 Endpoint Group 健康状态
aws globalaccelerator describe-endpoint-group --endpoint-group-arn ...
```

```json
// CloudFront Cache Policy: 分离静态资源缓存键
{
  "MinTTL": 86400,
  "MaxTTL": 31536000,
  "DefaultTTL": 604800,
  "ParametersInCacheKeyAndForwardedToOrigin": {
    "CookiesConfig": { "CookieBehavior": "none" },
    "HeadersConfig": { "HeaderBehavior": "none" },
    "QueryStringsConfig": { "QueryStringBehavior": "none" }
  }
}
```
