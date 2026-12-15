# Projected ServiceAccount Token 的 audience 不匹配？

# 题目：Projected ServiceAccount Token 的 audience 不匹配？

## 使用说明

内部服务 90 个 Pod 近期从长期 Secret 型 ServiceAccount token 迁移到 Projected Token，token 由 TokenRequest 签发、TTL 20 分钟；迁移后 90 个 Pod 调用内部 API 全部返回 401，解码 exp 未过期、RBAC 正常但认证层拒绝，接收方日志提示 audience 校验失败。回答重点不是背诵 JWT 声明或 401/403 含义，而是先解码 token 逐项比对 iss、aud、exp 与 JWKS 契约，再修正签发或验证侧配置，同时保证不恢复长期 Secret token、验证覆盖完整 TTL。

题目中的 Pod 数、401 比例、token TTL 和 audience 取值是为了形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：Kubernetes 投射 ServiceAccount Token 的签发与验证边界
- 难度：高级
- 高频程度：中
- 适合岗位：云原生运维 / SRE / 安全运维 / DevOps / 平台工程
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：候选人需要在「全部 401、token 未过期、RBAC 正常」的反直觉信号下，区分 audience、issuer、TTL/轮换、JWKS 四条可证伪假设，并在「禁止恢复长期 Secret token」的安全约束下完成签发侧与验证侧契约的修正、灰度与跨 TTL 验证；涉及 kube-apiserver、kubelet 投影卷、接收方 JWT 校验的跨组件因果与版本差异。

## 面试官考察点

- 是否理解 Projected ServiceAccount Token 的三个校验要素：iss（issuer）、aud（audience）、exp（过期时间），以及它们分别在哪一侧声明、哪一侧校验。
- 是否理解 401（认证失败）与 403（授权失败）的边界：RBAC 正常只能排除授权层，问题必然在认证层。
- 是否理解短期 token 的轮换机制：kubelet 会在到期前刷新投影卷中的 token 文件，验证必须覆盖完整 TTL 而不是只看一次成功。
- 是否理解「恢复长期 Secret token」不是中性操作，而是回退安全改进、扩大泄露面。
- 是否具备灰度修复、签发/验证契约统一与防复发的治理意识。

## 回答思路

1. 先确认影响面：90 个 Pod、100% 401、内部 API 是否全线不可用；确认 token 本身未过期（解码 exp 验证）。
2. 明确 401 只出现在认证层：RBAC 正常已经排除了授权问题。
3. 解码一个失败请求的 JWT：记录 iss、aud、exp、sub，与接收方的期望值逐项对比。
4. 核对签发侧：kube-apiserver 的 issuer 配置、TokenRequest / 投影卷的 audiences 配置。
5. 核对验证侧：接收方配置的 audience 白名单、issuer 信任、JWKS/OIDC discovery 可达性。
6. 建立假设：aud 不匹配、iss 不匹配、TTL/轮换边界、JWKS 拉取失败。
7. 止损：暂停继续扩散，短期兼容双 audience，修正契约后灰度验证，观察跨完整 TTL。

## 标准答案

全部请求 401、token 未过期、RBAC 正常，这三个条件把问题锁定在认证层，且高度指向「签发与验证的契约不匹配」。不能先怀疑业务代码，也不能恢复长期 Secret token。

### 1. 先确认影响面和紧急程度

90 个 Pod 的调用 100% 返回 401，说明不是个别实例、不是偶发过期。首先要回答：内部 API 是否因此全面不可用？有没有旧配置的副本还在正常服务？如果 90 个 Pod 是全部实例，这是服务级中断，需要立即止损；如果是灰度中的新副本，可以先缩小影响面。

### 2. 建立多个可证伪假设

**假设 H1：audience 不匹配。** 签发侧（TokenRequest/投影卷）声明或默认的 aud 与接收方校验的 audience 不一致。例如签发为 `cluster`，接收方只接受 `internal-api`，或者相反。JWT 的 aud 校验失败会直接 401，与 token 是否过期无关。

**假设 H2：issuer 不匹配。** 接收方信任的 issuer 与 kube-apiserver 实际配置的 issuer（`--service-account-issuer`）不一致。iss 校验失败同样表现为 401。

**假设 H3：TTL 与轮换边界问题。** token TTL 只有 20 分钟，客户端如果缓存 token、代理层持有连接、或应用读取 token 文件后不再刷新，跨 TTL 边界后的请求会因 exp 过期而 401。但题面说 token 未过期，所以 H3 更可能是「边界未验证」的隐患而非当前直接原因。

**假设 H4：验证侧基础设施问题。** 接收方拉不到 JWKS（OIDC discovery 端点不可达、公钥未同步、缓存陈旧），无法完成签名验证，从而拒绝所有 token。

### 3. 按风险、概率和验证成本排证据优先级

第一步是零成本的 payload 解码：拿一个失败请求携带的 token 解码（不解码敏感信息，只看 iss/aud/exp/sub 声明），与接收方的期望配置逐项对比，确认 aud 差异落在哪一侧。第二步看接收方 401 的详细日志或错误码（是 audience 校验失败、issuer 不信任还是签名验证失败）。第三步核对签发侧配置：kube-apiserver 的 issuer 参数、Pod 中投影卷的 audience 设置（TokenRequest 配置）以及实际挂载出来的 token 文件内容，并结合近期的变更记录判断哪一侧先发生漂移。最后验证 JWKS 可达性。

### 4. 获取能区分假设的证据

- 解码后 aud 字段与接收方白名单不一致：H1 成立。
- iss 字段与接收方信任的 issuer 不一致：H2 成立。
- 接收方日志明确报「audience mismatch」「invalid audience」：直接锁定 H1；报「failed to fetch keys / JWKS unavailable」：H4。
- 用 `kubectl create token` 手工构造一个带正确 aud 的 token 调同一 API：如果 401 消失，说明问题只在签发配置（H1）；如果仍 401，问题在接收方配置或 JWKS（H2/H4）。
- 观察 token 文件的 mtime 是否在 20 分钟内被 kubelet 刷新：评估 H3 的轮换链路是否健康。

### 5. 在业务约束内止损或恢复

约束是不能恢复长期 Secret token（静态存储、无时效、泄露面大，是安全策略明确禁止的回退）。止损与恢复顺序：

- 暂停把更多工作负载迁移到投射 token 的变更，防止 401 扩散。
- 短期兼容：让接收方同时接受两个 audience（新旧并存），或让签发侧暂时按接收方当前接受的 audience 签发，先恢复流量。
- 修正契约：明确唯一的 audience 契约值（例如统一为 `internal-api`），签发侧（TokenRequest/投影卷）与验证侧（接收方 audience 白名单）同时对齐；确认 issuer 与 JWKS 配置一致。
- 灰度验证：先切 1～2 个 Pod 验证，再批量推进。
- 长期回切计划：兼容期结束后移除旧 audience，回到单一契约。

### 6. 验证服务、数据和依赖恢复

- 401 归零，内部 API 调用成功率回到基线。
- 验证 token 轮换：观察至少一个完整 TTL（20 分钟）以上的窗口，确认 kubelet 在到期前刷新了投影卷中的 token 文件，应用读取新 token 后请求继续成功——不能只看一次成功就宣布恢复。
- 确认没有任何 Pod 残留长期 Secret token 的挂载或使用。
- 监控 401 指标与 token 刷新失败指标，确认不再有跨 TTL 的失败尖刺。

### 7. 区分直接原因、根因和放大因素

- 直接原因：token 的 aud（或 iss）与接收方校验配置不一致，认证层拒绝全部请求。
- 根因：迁移短期 token 时，签发侧与验证侧没有先统一契约——audience/issuer 没有明确的唯一权威定义，也没有迁移前联合验证。
- 放大因素：TTL 只有 20 分钟，如果轮换链路再有问题，短 TTL 会放大失败面；接收方 JWKS 缓存与刷新策略可能让修复延迟生效。

### 8. 防复发

- 建立令牌契约文档：iss、aud、TTL、JWKS 端点的唯一权威定义，签发侧与验证侧共同维护。
- 迁移清单化：任何从长期 token 到短期 token 的迁移必须包含「联合验证两个 TTL 周期」的步骤。
- 监控 401 分类：把 audience/issuer/exp 校验失败分开统计，快速定位契约漂移。
- 审计残留：定期扫描 Secret 型 token 的挂载与使用，逐步清零。

允许的不确定性：签发侧 aud 的默认值与接收方的具体校验实现随版本和平台不同，必须以实际集群与接收方文档为准；20 分钟 TTL 为构造条件。

## 简短回答

先解码失败请求的 JWT，对比 iss/aud/exp 与接收方期望：最可能是 audience 契约不匹配，签发侧（TokenRequest/投影卷）与接收方校验白名单不一致，所以 token 没过期也全部 401；RBAC 正常恰好说明问题在认证层不在授权层。止损是暂停继续迁移并短期兼容双 audience，然后统一契约、双侧对齐、灰度验证；必须观察超过一个完整 TTL 的窗口确认 kubelet 刷新链路有效，而不是看一次成功。不能恢复长期 Secret token，那是回退安全改进。

## 实战场景

### 环境

- 一个内部服务有 90 个 Pod，近期从长期 Secret 型 ServiceAccount token 迁移到 Projected ServiceAccount Token（短期投射 token）。
- token 由 kube-apiserver 的 TokenRequest 机制签发，kubelet 投影卷挂载到 Pod 内，TTL 为 20 分钟。
- 内部 API 网关/服务端对请求做 JWT 校验，校验配置包括 audience 白名单、issuer 信任和 JWKS 拉取。
- RBAC 配置已核对，权限规则正常。

### 异常现象

- 90 个 Pod 调用内部 API 全部返回 401，比例 100%。
- 检查 token 的 exp 字段，token 尚未过期。
- 用同一 token 直接调用 API 同样 401，排除业务代码加头问题。
- RBAC 授权检查正常，但请求在认证层被拒绝。

### 已知条件

- 接收方日志提示 audience 校验失败，具体 aud 值待解码 token 核对。
- issuer、JWKS 与签名验证状态待核实。
- token 未过期（exp 声明在有效期内）且 RBAC 授权正常。
- token 文件由 kubelet 正常刷新，mtime 在 TTL 内更新。

### 排除条件

- 不是 RBAC 问题：权限规则核对正常，且 401 发生在授权之前。
- 不是 token 过期：exp 声明在有效期内。

### 业务约束

- 安全策略禁止恢复长期 Secret token：静态 token 无时效、泄露面大，回退即违反安全基线。
- 内部 API 停机影响多个下游服务，必须尽快恢复流量。
- 允许短期双 audience 兼容，但兼容期结束后必须回到单一契约。

### 要求做出的处理判断

请说明：为什么 token 未过期、RBAC 正常仍会 401；如何把问题定位到 audience 契约；如何在禁止恢复长期 token 的约束下止损与恢复；如何修正签发侧与验证侧边界；以及为什么验证必须覆盖一个完整 TTL（20 分钟）以上。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 受影响 Pod 90 | 构造条件 | 定义影响面，说明是系统性契约问题而非个别实例。 |
| 401 比例 100% | 构造条件 | 排除偶发、排除部分配置差异，指向统一的认证层拒绝。 |
| token TTL 20 分钟 | 构造条件 | 决定验证窗口：恢复必须覆盖完整 TTL 以证明轮换链路可靠。 |
| 实际 aud=cluster、期望 aud=internal-api | 待核实线索 | 提示 audience 契约差异方向，需解码 token 与接收方配置对比后才能确认，是 H1 的核心取证对象。 |
| 旧长期 token 能否通过验证 | 待核实线索 | 若旧 token 通过而新 token 失败，可区分“接收方整体故障”与“新 token 签发属性问题”，需在取证阶段核对。 |

这些数据仅定义本题的诊断条件。实际处置必须以生产集群的 issuer/audience 配置、接收方校验实现和官方文档为准，不能照搬数值。

## 常见追问

### 追问 1：为什么 token 没过期也会 401？

JWT 校验不是只看过期时间。接收方通常会校验签名（JWKS）、iss、aud、exp 等多个声明，任何一个不匹配都会 401。本题中是 aud 契约不一致：签发为 `cluster`，接收方只接受 `internal-api`。所以「没过期」只能排除 exp 类原因，不能排除 audience/issuer/签名类原因。

### 追问 2：为什么不能临时恢复长期 Secret token？

长期 token 是静态凭据：没有时效、泄露后无法自动失效、以 Secret 形式长期存储在 etcd 与节点挂载中，暴露面远大于短期投射 token。恢复它等于把刚完成的安全改进整体回退，而且问题本身不在 token 形态，而在 audience 契约——恢复长期 token 只是绕开问题，不是解决问题。短期兼容可以双 audience，但必须计划内回到单一契约。

### 追问 3：TTL 20 分钟会对这种迁移带来什么额外风险？

短期 token 要求存在可靠的刷新链路：kubelet 在到期前重签 token 并更新投影卷文件，应用必须重新读取。如果应用只在启动时读一次 token、或缓存 token 对象，跨 TTL 后请求会在 exp 处 401。所以验证恢复必须观察至少一个完整 TTL 窗口，确认「刷新 + 重新读取」整条链路都工作，只看单次成功会漏掉轮换问题。

### 追问 4：如何区分认证失败和授权失败，为什么这题里 RBAC 正常仍然没有用？

认证（authentication）回答「你是谁」，失败通常返回 401；授权（authorization）回答「你能不能做」，失败通常返回 403。RBAC 属于授权层，只在认证通过后才生效。本题请求在认证层就被 401 拒绝，授权层根本轮不到，所以 RBAC 正常无法改变结果——这恰好把排查方向锁定在 token 本身的签发与验证边界。

## 易错点

- 把 401 与 403 混为一谈，先怀疑 RBAC 配置，忽略「认证失败发生在授权之前」。
- 认为「token 没过期」就等于「token 应该被接受」，忽略 iss/aud/签名校验。
- 修改接收方 audience 白名单时忘了同时检查签发侧配置，导致修一侧再漂移一次。
- 只做一次成功验证就宣布恢复，没有覆盖完整 TTL 的轮换窗口。
- 用恢复长期 Secret token 快速止损，造成安全回退且没有解决契约问题。

## 相关命令 / 配置 / 示例

```bash
# 解码 JWT 的 payload 部分，核对 iss/aud/exp（不要把敏感信息写入日志或共享终端）
kubectl exec <debug-pod> -n <namespace> -- sh -c 'cat /var/run/secrets/tokens/api-token | cut -d. -f2 | base64 -d 2>/dev/null || base64 -D'

# 手工签发一个指定 audience 的 token，用于对照测试（仅限排障，用完即弃）
kubectl create token <service-account> -n <namespace> --audience=internal-api --duration=5m

# 核对签发侧配置（kube-apiserver 参数）
kubectl -n kube-system get pod -l component=kube-apiserver -o yaml | grep -E "service-account-issuer|service-account-audiences"

# 观察 token 文件刷新时间，验证轮换链路
kubectl exec <pod> -n <namespace> -- stat -c '%y %n' /var/run/secrets/tokens/api-token
```

```yaml
# 投射卷示例：audience 必须与接收方校验契约一致
apiVersion: v1
kind: Pod
metadata:
  name: projected-token-demo
spec:
  containers:
  - name: app
    image: registry.example.com/app:v1
    volumeMounts:
    - name: api-token
      mountPath: /var/run/secrets/tokens
      readOnly: true
  volumes:
  - name: api-token
    projected:
      sources:
      - serviceAccountToken:
          path: api-token
          expirationSeconds: 1200
          audience: internal-api
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：协议交互 / 状态变化
- 动画说明：展示「kube-apiserver 签发 token（iss/aud/exp）→ 投影卷挂载 → 应用携带 token 调用内部 API → 接收方逐项校验 iss/aud/签名 → aud 不匹配返回 401」的链路，并对比修正契约后通过校验、TTL 到期前 kubelet 刷新、应用读取新 token 的完整循环。

## Desktop 复用说明

Desktop 可将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例与动画讲解预留映射到现有预览与草稿审核界面；「401 vs 403」的区分可作为候选人的关键评分点。不要求新增前端字段，完整正文仍作为 body_markdown 保存。
