# 如何解释 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的核心机制和生产限制？

# 题目：如何解释 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的核心机制和生产限制？

## 面试官考察点

- 能否准确区分四个检测/防护服务：Inspector（漏洞）、GuardDuty（威胁检测）、Shield（DDoS）、WAF（七层 Web 防护）。
- 能否说清各服务的数据来源和作用层：GuardDuty 看日志、Inspector 扫资产、WAF 在请求层、Shield 在网络/传输层。
- 能否给出 WAF 的具体用例（速率限制、SQLi/XSS、地理/IP 规则）和可绑定的资源。

## 回答思路

1. 用"它在哪一层、看什么数据、产出什么"把四个服务一次性区分清。
2. 重点给 WAF 的可绑定资源（CloudFront、ALB、API Gateway、AppSync）和典型规则。
3. 落到协同：四者各管一段，组成纵深防御。

## 标准答案

这四个服务常被混淆，关键是看它们工作在哪一层、吃什么数据、产出什么。Inspector 是漏洞管理：自动持续扫描 EC2、ECR 容器镜像、Lambda 的软件漏洞（CVE）和网络可达性，产出按 CVSS 排序的 findings。GuardDuty 是威胁检测：不装 agent，分析 CloudTrail、VPC Flow Logs、DNS Logs（以及 S3、EKS、RDS 等数据源）发现异常行为（如凭证异常使用、与恶意 IP 通信、加密货币挖矿），产出威胁 findings。

Shield 是 DDoS 防护：Standard 默认对所有客户免费、防常见网络/传输层（L3/L4）攻击；Advanced 付费，提供更强的 L3/L4/L7 防护、24×7 响应团队和费用兜底。WAF 是七层 Web 应用防火墙：在 HTTP/HTTPS 请求层按规则过滤，能挡 SQL 注入、XSS，用 rate-based 规则限速防撞库/CC，用 IP set、地理匹配、托管规则组做策略，可绑定到 CloudFront、ALB、API Gateway 和 AppSync。

一个 WAF 用例：登录接口被撞库，建一条 rate-based 规则对单 IP 5 分钟内超过阈值的请求计数并阻断，再叠加 AWS 托管的常见漏洞规则组挡注入类攻击，先用 Count 模式观察误伤再切 Block。它能绑的就是上面那几类面向公网的 Web 入口。

落到生产：四者组成纵深防御——Shield 兜 DDoS、WAF 过滤恶意请求、GuardDuty 盯账户和网络异常、Inspector 持续找资产漏洞接补丁流程；都委派到安全账号集中看板（Security Hub 聚合），并配响应闭环。

## 简短回答

Inspector 扫 EC2/ECR/Lambda 的漏洞 CVE；GuardDuty 分析 CloudTrail/VPC Flow/DNS 日志做威胁检测、不装 agent；Shield 防 L3/L4（Advanced 含 L7）DDoS；WAF 在七层按规则挡 SQLi/XSS、限速、IP/地理过滤，绑 CloudFront/ALB/API Gateway/AppSync。四者各管一层组成纵深防御。

## 实战场景

一个公网 API 同时面临 DDoS、注入和漏洞风险：用 Shield Advanced 兜底容量攻击，CloudFront + WAF 在边缘挡注入并对异常 IP 限速，GuardDuty 监测是否有凭证被异常调用，Inspector 持续扫描后端 ECR 镜像 CVE，findings 全汇到 Security Hub 统一处置。

## 常见追问

### 追问 1：GuardDuty 和 Inspector 的根本区别是什么？

GuardDuty 是基于日志的行为威胁检测（看 CloudTrail/Flow/DNS 等发现"正在发生的异常"），Inspector 是基于资产的漏洞扫描（看 EC2/ECR/Lambda 找"存在的已知漏洞"），一个查行为、一个查弱点。

### 追问 2：Shield Standard 和 Advanced 有什么差别？

Standard 默认免费、防常见 L3/L4 攻击；Advanced 付费，提供更强的 L3/L4/L7 防护、专属 DRT 响应团队、攻击可见性和因攻击产生扩容费用的兜底。

### 追问 3：WAF 能绑定到哪些资源？

可绑定到 CloudFront 分配、Application Load Balancer、API Gateway REST API 和 AppSync，对这些面向公网的入口在请求层做规则过滤。

## 易错点

- 把 GuardDuty 当漏洞扫描器、把 Inspector 当威胁检测，二者用反。
- 以为 WAF 能挡 DDoS——容量型攻击要靠 Shield，WAF 只在请求层做规则。
- WAF 规则不经 Count 直接 Block，误伤正常用户造成可用性事故。

## 相关命令 / 配置 / 示例

```bash
aws inspector2 list-findings --filter-criteria '{"severity":[{"comparison":"EQUALS","value":"CRITICAL"}]}'
aws guardduty get-findings --detector-id <id> --finding-ids <fid>
aws wafv2 get-web-acl --scope CLOUDFRONT --name web-acl --id <id>
```
