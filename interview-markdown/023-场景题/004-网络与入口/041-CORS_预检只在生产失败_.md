# CORS 预检只在生产失败？

# 题目：CORS 预检只在生产失败？

## 使用说明

浏览器前端跨域调用 API，生产入口新增认证中间件。最近出现：实际 GET 接口可用，但浏览器 OPTIONS 返回 401，页面请求全部被拦。已知预检不携带业务令牌，网关把 OPTIONS 也纳入认证，DNS、TLS 和 API 后端正常，curl 直接 GET 成功。回答重点不是罗列 CORS 头名称，而是理解预检与认证顺序的关系，证明"为什么 curl 能通而浏览器不通"，在"不能使用 `Access-Control-Allow-Origin: *` 配合凭据放宽安全"的约束下单独处理预检、配置精确的 origin/method/header 白名单，并分别验证浏览器与非浏览器路径。

题目中的返回码、成功率、白名单数量和影响比例是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.network-gateway，网络与入口）
- 技术主题：CORS 预检请求被认证拦截与跨域治理
- 难度：中级
- 高频程度：高
- 适合岗位：应用运维工程师 / Web 平台工程师 / SRE
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要在不完整信息下建立多个假设（认证顺序、预检响应头缺失、origin/header 白名单不匹配），独立确定证据优先级，并在"不能使用 `Access-Control-Allow-Origin: *` 配合凭据放宽安全"的约束下完成预检短路、精确白名单配置和浏览器/非浏览器双路径验证，而不是只解释 CORS 概念。

## 面试官考察点

- 是否理解浏览器跨域请求先发 OPTIONS 预检、预检不携带业务令牌、预检失败则实际请求不会发出。
- 是否能解释"curl 直连 GET 成功但浏览器失败"的差异来源——curl 不执行 CORS 同源策略。
- 是否能定位"网关把 OPTIONS 也纳入认证"这一根因，并给出预检短路的最小恢复。
- 是否知道带凭据（credentials）时 `Access-Control-Allow-Origin` 不能用 `*`，以及为什么。
- 是否能设计精确的 origin/method/header 白名单并分别验证浏览器与非浏览器路径。

## 回答思路

1. 先确认影响面和紧急程度：页面请求全部被拦的比例、受影响的 origin 与接口范围，把异常与"新增认证中间件"的时间点对齐。
2. 建立多个可证伪假设：认证顺序问题（预检被认证拦截）、CORS 响应头缺失或白名单不匹配、网关对 OPTIONS 的处理方式。
3. 按"低风险、高价值"顺序取证：用 curl 模拟预检请求复现 401，对比响应头；看网关/中间件日志中 OPTIONS 的处理记录。
4. 在约束内止损：让认证中间件对 OPTIONS 预检短路（不校验令牌直接应答），先恢复页面。
5. 定向处置：在入口层单独处理预检，配置精确的 origin/method/header 白名单，预检返回 2xx 与完整 CORS 头。
6. 恢复验证：curl 模拟预检返回 2xx 且响应头齐全；浏览器无痕窗口实测；curl 直连 GET 仍成功；观察至少一个完整高峰窗口。
7. 区分直接原因、根因和放大因素：直接原因是预检被认证拦截，根因是网关未按 CORS 语义单独处理 OPTIONS，放大因素是缺少浏览器路径的集成测试。
8. 防复发：预检处理与 CORS 头统一在入口层，上线检查单包含浏览器跨域实测，监控 OPTIONS 状态码分布。

## 标准答案

### 结论

这是新增认证中间件把 OPTIONS 预检也纳入认证导致的跨域故障：浏览器跨域请求先发 OPTIONS 预检，预检不携带业务令牌，网关对 OPTIONS 也做认证校验，返回 401，预检失败导致浏览器不发出实际请求，页面请求全部被拦。curl 直接 GET 成功是因为 curl 不实施 CORS 同源策略、不发预检，所以这条路径无法发现该问题。处置上让认证中间件对 OPTIONS 短路放行并返回精确的 CORS 头，且不能为求快使用 `*` 配合凭据。

### 原理

浏览器同源策略下，跨源请求若属于"非简单请求"（携带自定义头、使用非简单方法或非简单 Content-Type），浏览器会先发 OPTIONS 预检，携带 `Access-Control-Request-Method` 和 `Access-Control-Request-Headers`，并且不带业务凭据。服务端必须对预检返回 2xx，并给出 `Access-Control-Allow-Origin/Methods/Headers` 等响应头，浏览器才会发出实际请求；预检返回 401 时没有这些头，浏览器判定跨域失败，实际请求根本不会发出。curl 等非浏览器客户端不执行同源策略，直连 GET 不受影响，因此"curl 通、浏览器不通"正是预检环节的典型特征。带凭据（`Access-Control-Allow-Credentials: true`）时，`Access-Control-Allow-Origin` 必须是明确 origin，`*` 不被接受——这是浏览器的硬性规定，不是可配置的放宽项。

### 实战

1. 确认影响面和时间线：确认页面请求全部被拦（100% 跨域用户，模拟构造值，衡量影响面）、受影响接口和 origin 范围，把异常与"新增认证中间件"的变更时间对齐。
2. 取证（证据优先级）：用 curl 模拟预检（带 Origin、Access-Control-Request-Method/Headers）复现 OPTIONS 100% 返回 401（模拟构造值，确认预检被拦）；看网关日志确认 OPTIONS 走到了认证逻辑；确认 GET 直连 100% 成功（模拟构造值，排除后端故障）。
3. 假设验证：预检被认证拦截是主假设；同时核对响应中 CORS 头是否缺失、origin/header 白名单是否与预检请求匹配；DNS、TLS、后端正常（排除条件）缩小了范围。
4. 止损：让认证中间件对 OPTIONS 预检短路——不校验令牌、直接返回 2xx 与 CORS 头，页面立即恢复；这是最小且可逆的变更。
5. 处置：在入口层统一处理预检：按请求 origin 回显精确的 `Access-Control-Allow-Origin`（白名单 3 个 origin，模拟构造值，约束安全边界），配置与业务实际使用一致的 `Access-Control-Allow-Methods` 和 `Access-Control-Allow-Headers`，可加 `Access-Control-Max-Age` 降低预检频率；禁止用 `*` 配合凭据。
6. 恢复验证：curl 模拟预检返回 2xx 且头齐全；浏览器无痕窗口实测跨域请求成功；curl 直连 GET 仍成功（非浏览器路径未受影响）；观察至少一个完整高峰窗口，确认 OPTIONS 状态码分布正常。
7. 根因与防复发：直接原因是预检请求被认证中间件拦截；根因是网关未按 CORS 语义单独处理 OPTIONS，认证与跨域处理顺序错误；放大因素是发布前只有 curl 直连测试、没有浏览器跨域实测。防复发：预检短路与 CORS 头模板统一放在入口层，上线检查单加入浏览器跨域实测，监控 OPTIONS 的状态码与 CORS 头完整性。

### 注意事项

- 不能使用 `Access-Control-Allow-Origin: *` 配合凭据：浏览器会直接拒绝，这也是本题的安全约束。
- 预检短路只放行 OPTIONS，实际请求仍走认证，不构成安全降级；具体实现（网关/中间件顺序）需按实际产品与版本验证。

## 简短回答

先对齐影响面：页面请求全被拦，异常与新增认证中间件的时间点一致。核心线索是"curl 直连 GET 成功、浏览器 OPTIONS 401"——curl 不发预检，浏览器跨域要先发 OPTIONS，预检不携带业务令牌，网关把 OPTIONS 也纳入认证，401 导致浏览器不发出实际请求。

取证用 curl 带 Origin 和 Access-Control-Request-Method/Headers 模拟预检，复现 401 并核对 CORS 响应头。止损：让认证中间件对 OPTIONS 短路，直接返回 2xx 和 CORS 头，页面立刻恢复。处置：在入口层统一应答预检，按请求 origin 精确回显白名单 origin（不能是 `*`，因为带凭据时不合法），methods/headers 与业务实际匹配。恢复验证：curl 预检 2xx、浏览器无痕实测、直连 GET 仍成功，观察一个高峰窗口。防复发：预检处理统一在入口层，上线检查单加浏览器跨域实测。

## 实战场景

### 环境

- 浏览器前端与 API 不同源（跨域调用）。
- 生产入口近期新增认证中间件。
- 页面请求需要携带业务令牌和自定义头调用 API。

### 异常现象

- 实际 GET 接口直连可用，但浏览器页面请求全部被拦。
- 浏览器网络面板显示 OPTIONS 返回 401。
- 100% 跨域用户页面请求失败。

### 已知条件

- 预检请求不携带业务令牌。
- 网关把 OPTIONS 请求也纳入认证校验。
- OPTIONS 100% 返回 401；GET 直连 100% 成功。
- 允许的跨域 origin 白名单有 3 个。

### 排除条件

- DNS、TLS 和 API 后端正常。
- curl 直接 GET 成功，排除后端接口本身故障。

### 业务约束

- 不能使用 `Access-Control-Allow-Origin: *` 配合凭据放宽安全。
- 需按请求 origin 配置精确的 origin/method/header 白名单。
- 恢复后必须分别验证浏览器路径与非浏览器（curl）路径。

### 要求做出的处理判断

- 请说明为什么"curl 通、浏览器不通"指向预检环节，以及如何取证。
- 请说明如何单独处理预检并配置精确白名单，同时不降低实际请求的认证强度。
- 请说明浏览器与非浏览器双路径的恢复验证方式。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| OPTIONS 100% 返回 401 | 模拟构造值 | 确认预检被认证拦截，是所有页面请求失败的共同前置。 |
| GET 直连 100% 成功 | 模拟构造值 | 排除后端接口与认证本身故障，聚焦浏览器预检路径。 |
| 允许 Origin 3 个 | 模拟构造值 | 约束安全边界：必须精确回显白名单 origin，不能用 `*`。 |
| 页面失败 100% 跨域用户 | 模拟构造值 | 衡量影响面，决定止损优先级。 |

这些数据只定义本题的诊断条件。实际处置必须以生产环境的网关/中间件产品与版本、CORS 配置、监控口径和业务 SLO 为准。

## 常见追问

### 追问 1：为什么 curl 直接 GET 成功，浏览器却失败？

curl 等非浏览器客户端不执行同源策略，不检查 CORS 响应头，也不发预检；浏览器在跨域且请求为非简单请求时，必须先发 OPTIONS 预检并等待服务端返回 2xx 和 CORS 头，预检 401 时浏览器直接拦截实际请求。所以 curl 成功只能证明后端可用，不能证明浏览器路径可用。

### 追问 2：什么请求会触发预检？简单请求不发预检吗？

简单请求（GET/POST/HEAD 且只带简单头、Content-Type 为表单编码等）不触发预检，但响应仍需带 `Access-Control-Allow-Origin`，否则浏览器还是会拦。携带自定义头（如 Authorization、业务签名头）、非简单方法（PUT/DELETE 等）或非简单 Content-Type 时才会先发预检——本题页面请求带自定义头，所以 100% 触发预检。

### 追问 3：为什么带凭据时不能 `Access-Control-Allow-Origin: *`？

浏览器规范要求：响应带 `Access-Control-Allow-Credentials: true` 时，`Access-Control-Allow-Origin` 必须是具体的源，不能是 `*`，否则浏览器直接拦截。`*` 语义是"任意源匿名访问"，与"携带凭据"的安全要求冲突；即使服务端返回 `*`，浏览器也不会接受。所以白名单必须精确到具体 origin。

### 追问 4：预检响应里 Allow-Headers 写少了会怎样？

浏览器会把实际请求要携带的自定义头与 `Access-Control-Allow-Headers` 比对，不匹配则预检失败，实际请求同样不会发出。常见的坑是业务加了新请求头但白名单没同步更新，表现为"发版后跨域突然失败"。处置时要把业务实际使用的请求头完整列入白名单，而不是只写几个常见头。

## 易错点

- 看到"GET 能通"就认为后端没问题，忽略浏览器预检路径与 curl 路径的差异。
- 为快速恢复直接返回 `Access-Control-Allow-Origin: *`，既违背安全约束，带凭据时浏览器也不接受。
- 只修网关不核对 Allow-Headers/Methods 与业务实际请求的匹配，预检仍可能失败。
- 预检短路时把所有 OPTIONS 都放行且不校验来源，或在网关层未保留实际请求的认证强度。
- 上线前只做 curl 直连测试，没有浏览器跨域实测，把 100%、3 个 origin 等模拟值当成通用配置。

## 相关命令 / 配置 / 示例

```bash
# 模拟浏览器预检请求，观察状态码与 CORS 响应头（核心取证命令）
curl -i -X OPTIONS \
  -H "Origin: https://app.example.com" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: Authorization, X-Custom" \
  https://api.example.com/v1/data

# 对比：非浏览器直连（不发预检，也不检查 CORS 头）
curl -i -H "Authorization: Bearer <token>" https://api.example.com/v1/data

# 观察网关/中间件对 OPTIONS 的处理与状态码分布
grep -iE "OPTIONS|preflight" /var/log/gateway/access.log | tail -20
```

```nginx
# 入口层预检短路示例：先应答 OPTIONS 再进入认证（具体实现按网关/中间件产品调整）
location /v1/ {
    if ($request_method = OPTIONS) {
        add_header Access-Control-Allow-Origin $http_origin always;
        add_header Access-Control-Allow-Methods "GET,POST,PUT,DELETE,OPTIONS" always;
        add_header Access-Control-Allow-Headers "Authorization,Content-Type,X-Custom" always;
        add_header Access-Control-Allow-Credentials true always;
        add_header Access-Control-Max-Age 600 always;
        return 204;
    }
    proxy_pass http://backend;
}
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：协议交互 / 故障恢复
- 动画说明：可以展示"浏览器跨域请求 → 先发 OPTIONS 预检（不带业务令牌）→ 认证中间件返回 401 → 无 CORS 响应头 → 浏览器拦截实际请求 → 预检短路放行并返回精确 CORS 头 → 实际请求携带令牌正常通过 → 页面恢复"的完整状态链。

## Desktop 复用说明

Desktop 可以将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例和动画讲解预留映射到现有预览与草稿审核界面。本题不要求新增前端字段，完整正文仍作为 `body_markdown` 保存。
