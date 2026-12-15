# 如何设计 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的权限、安全和访问边界？

# 题目：如何设计 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的权限、安全和访问边界？

## 面试官考察点

- 能否明确 DDoS 攻击不属于被允许的渗透测试活动，而是受限/禁止行为。
- 能否回答多账户集中治理用 AWS Organizations（统一计费、SCP、合规、安全委派）。
- 能否回答托管 DDoS 防护用 AWS Shield（Advanced），并说清它和 WAF 的协同边界。

## 回答思路

1. 先纠正"DDoS 是允许的渗透测试"这个错误判断。
2. 用 Organizations 回答"集中管理多账户的计费、访问、合规、安全"。
3. 用 Shield 回答"托管 DDoS 防护"，并把它放进组织级安全治理里。

## 标准答案

先纠错：DDoS 攻击不是被允许的渗透测试活动。AWS 渗透测试政策明确把 DDoS、模拟 DDoS、各类洪泛和资源耗尽列为受限/禁止行为，不能以"安全测试"为名对自己的（更不能对他人的）资源发起 DDoS。要验证抗 DDoS 能力应走 AWS 批准的压测渠道或与 AWS 协调，而非自行打流量。

多账户的集中治理用 AWS Organizations。它把多个账户编成组织和 OU，提供合并计费（统一账单和批量折扣）、用 SCP 做账户级权限护栏、把 GuardDuty/Security Hub/Config/CloudTrail 委派到专门的安全账号集中管理、用集中策略落实合规。所以"集中管理多账户的计费、访问控制、合规与安全"这道题答案就是 Organizations，它是多账户安全治理的骨架。

托管 DDoS 防护用 AWS Shield。Shield Standard 对所有客户默认开启、免费防常见 L3/L4 攻击；需要更强防护时用 Shield Advanced——它提供增强的 L3/L4/L7 防护、专属响应团队、攻击可见性和因攻击导致扩容的费用兜底，并和 WAF 协同：Shield 负责容量型攻击、WAF 在七层按规则挡应用层攻击，二者配合保护公网入口（CloudFront、ALB 等）。

落到生产：把安全访问边界建在组织层——用 Organizations + SCP 设护栏、安全服务委派到安全账号、合规集中取证；公网入口用 Shield（必要时 Advanced）+ WAF 做 DDoS 与应用层纵深防御；任何"测试 DDoS"的诉求走官方授权渠道，绝不自行发起。

## 简短回答

DDoS 不是被允许的渗透测试，属受限/禁止行为，验证抗 DDoS 走官方授权渠道。集中管理多账户的计费、访问、合规与安全用 AWS Organizations（合并计费 + SCP + 安全服务委派）。托管 DDoS 防护用 AWS Shield，Standard 免费、Advanced 增强并有响应团队，和 WAF 协同保护公网入口。

## 实战场景

集团要统一治理几十个账户：用 Organizations 编 OU、合并计费、铺基础 SCP（锁区域、保护审计、防离组），把 GuardDuty/Security Hub 委派到安全账号集中看板；对外业务入口订 Shield Advanced + WAF 做 DDoS 和七层防护，抗压测试通过 AWS 授权渠道进行，不自行发起 DDoS。

## 常见追问

### 追问 1：想验证服务的抗 DDoS 能力，正确做法是什么？

不能自行发起 DDoS（违反政策），应走 AWS 批准的压力测试/模拟渠道或与 AWS 协调，在授权和限定范围内评估，必要时结合 Shield Advanced 的响应团队。

### 追问 2：为什么多账户治理首选 Organizations 而不是在每个账户单独配？

Organizations 提供合并计费、SCP 账户级护栏、安全与审计服务的委派管理和集中合规，避免在每个账户重复配置、口径不一，是规模化多账户治理的统一控制面。

### 追问 3：Shield 和 WAF 在 DDoS 防护上怎么分工？

Shield 负责网络/传输层（及 Advanced 的应用层）容量型 DDoS 防护，WAF 在七层按规则过滤恶意请求和限速，二者绑同一公网入口协同——Shield 扛流量、WAF 挡请求。

## 易错点

- 误以为可以对自有资源"合法地"发起 DDoS 做渗透测试。
- 多账户治理在每个账户各自为政，不用 Organizations 统一计费、护栏和安全委派。
- 以为单靠 WAF 就能防 DDoS，忽略容量型攻击需要 Shield 兜底。

## 相关命令 / 配置 / 示例

```bash
aws organizations list-accounts
aws organizations list-policies --filter SERVICE_CONTROL_POLICY
aws shield describe-subscription          # 查看是否订阅 Shield Advanced
aws shield list-protections               # 列出受保护的资源
```
