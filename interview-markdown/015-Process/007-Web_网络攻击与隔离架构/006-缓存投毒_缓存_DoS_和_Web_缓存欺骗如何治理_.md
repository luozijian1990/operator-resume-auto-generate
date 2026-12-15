# 缓存投毒、缓存 DoS 和 Web 缓存欺骗如何治理？

# 题目：缓存投毒、缓存 DoS 和 Web 缓存欺骗如何治理？

## 面试官考察点

- 是否能区分缓存投毒、CPDoS 和 Web 缓存欺骗的触发条件。
- 是否能解释缓存键、Vary 头、错误响应缓存和静态扩展名匹配的风险。
- 是否能制定 CDN、反向代理和源站之间一致的缓存策略与清除流程。

## 回答思路

1. 先说明攻击者如何让共享缓存存下错误页、恶意内容或敏感响应。
2. 再拆解缓存键设计、响应头、路径归一化、错误码缓存和鉴权页缓存控制。
3. 最后说明监控命中率、异常状态码、快速 purge 和配置回滚。

## 标准答案

缓存投毒是让缓存层保存攻击者构造的错误响应，影响后续用户。缓存拒绝服务可能通过制造大量不可复用缓存键或大对象撑爆缓存。Web 缓存欺骗是诱导缓存保存本应私有的敏感内容。

关键在缓存键设计：Host、Path、Query、Header、Cookie 哪些参与缓存，哪些不参与。若应用依据某个 Header 返回不同内容，但缓存键不包含它，就可能污染缓存。

防护包括明确 Cache-Control、私有页面禁止缓存、规范化 URL、限制可变 Header、按用户态区分缓存、限制对象大小和缓存键数量，并监控命中率和异常状态码。

排查和验证要回到运行时证据：入口日志、进程监听端口、出站连接、防火墙策略、异常请求和补丁版本都要能被检查。

来源题覆盖的问法包括：什么是缓存中毒拒绝服务？；解释"Web缓存欺骗攻击"。最终回答要把这些问法合并成一个生产视角，既说明概念，也说明落地、验证和风险控制。

## 简短回答

三类缓存攻击要区分清楚：缓存投毒是攻击者让 CDN 缓存里存了恶意响应（比如通过 X-Forwarded-Host 注入让缓存内容指向攻击者域名），后续所有用户都拿到被污染的页面；CPDoS 是发一个超大请求头让源站返回 400 错误，CDN 把这个错误页缓存了，导致正常用户全看到错误页；Web 缓存欺骗是利用 CDN 对 .css/.json 后缀的缓存策略，诱骗已登录用户访问 `profile.json`，CDN 把含敏感信息的响应当静态资源缓存了。治理核心是缓存键设计——确保影响响应的 Header 都纳入缓存键，私密页面设置 Cache-Control: no-store。

## 实战场景

CDN 突然大量命中 400 错误页时，先按 URL、Host、Header 和边缘节点定位缓存键污染来源，临时 purge 后修正源站错误响应和 Vary 策略。

## 常见追问

### 追问 1：如何通过监控缓存命中率异常来发现缓存投毒攻击？

关注缓存命中率的异常下降——正常内容被污染后不再命中，或特定路径的命中率突变为 0。监控缓存层返回非预期状态码的比例，如果某个缓存键下大量返回了异常状态码或内容类型，可能是投毒。在 CDN 或缓存层记录缓存键的首次填充来源 IP 和内容哈希，便于事后溯源和确定攻击入口。

### 追问 2：CDN 和源站缓存键不一致时会产生哪些安全隐患？

CDN 可能根据 URL 路径缓存，但源站的响应依赖于某个未被 CDN 纳入缓存键的 Header（如 User-Agent 或 Cookie），导致不同用户收到相同的缓存内容，产生信息泄露或功能异常。反过来如果 CDN 缓存键比源站粒度更细，可能导致缓存效率低下或缓存 DoS。需要确保缓存键覆盖所有影响响应的请求属性。

### 追问 3：缓存投毒攻击发生后，除了清理缓存，还需要在哪些层面做根因修复？

在源站修正导致投毒的应用逻辑或服务端配置；在缓存层调整缓存键设计让攻击者无法污染到其他用户的缓存；审视哪些未规范化处理的输入被原样引入缓存键或缓存内容；对不可缓存的路径和包含敏感数据的响应强制设置 Cache-Control: no-store。同时审计同一缓存集群中是否有其他路径也存在类似的投毒风险。

## 易错点

- 只在源站判断权限，却允许 CDN 缓存带用户身份的动态响应。
- 忽略异常 Header、路径后缀和错误响应也可能参与缓存决策。
- 没有准备快速清缓存和回滚流程，导致一次投毒影响持续放大。

## 相关命令 / 配置 / 示例

```bash
# Test cache poisoning: send unkeyed header and check if response poisons cache
curl -sI "https://example.com/" -H "X-Forwarded-Host: evil.com" | grep -iE 'x-cache|age'

# Trigger CPDoS by sending an oversized header that forces an error page into cache
curl -sI "https://example.com/" -H "X-Oversized: $(python3 -c 'print("A"*10000)')" | grep -i 'x-cache'

# Web cache deception test: check if an authenticated .json response is cached
curl -sI "https://example.com/profile.json" -H "Cookie: session=test" | grep -iE 'cache-control|set-cookie'
```
