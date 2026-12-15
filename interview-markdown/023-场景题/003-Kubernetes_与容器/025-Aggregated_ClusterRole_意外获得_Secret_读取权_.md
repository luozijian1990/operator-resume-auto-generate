# Aggregated ClusterRole 意外获得 Secret 读取权？

# 题目：Aggregated ClusterRole 意外获得 Secret 读取权？

## 使用说明

平台维护一个聚合 ClusterRole 作为只读角色，绑定给 240 个主体、覆盖 35 个命名空间；近期为一个新业务添加了带聚合 label 的自定义 ClusterRole，审计随即发现只读角色解析后的 rules 里出现了 secrets 条目，18 分钟窗口内记录了 12 次 Secret read。回答重点不是背诵 RBAC 聚合机制，而是先撤销新增规则收敛权限，再审计访问记录、轮换已读 Secret 并修复最小权限，同时保证 240 个主体的正常只读能力不受影响。

题目中的受影响主体数 240、覆盖命名空间 35、异常权限窗口 18 分钟和 Secret 读取次数 12 是为形成面试判断而构造的条件，不代表固定的生产阈值。

## 元信息

- 分类目录：场景题（章节 UID：scenario.kubernetes-container，Kubernetes 与容器）
- 技术主题：Kubernetes RBAC 聚合 ClusterRole 权限收敛与凭据轮换
- 难度：高级
- 高频程度：中
- 适合岗位：云原生运维 / SRE / 安全运维 / DevOps / 平台工程
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：候选人需要在「审计显示聚合生效、无账号泄露」的安全事故语境下，区分错误 label、选择器过宽、生效延迟三类假设，并按安全优先级执行「先收敛 → 审计 → 轮换 → 修复 → 回归」的不可逆风险处置；同时必须保证 240 个主体的正常只读能力不中断，涉及权限爆炸半径评估与安全治理责任。

## 面试官考察点

- 是否理解 ClusterRole 的 `aggregationRule.clusterRoleSelectors` 如何通过 label 选择器把其他 ClusterRole 的 rules 自动并入。
- 是否理解「添加一个带聚合 label 的 Role」会瞬间放大既有只读角色的权限，且生效时间取决于 controller 与授权缓存，不是即时的也不是可忽略的。
- 是否具备安全事故的标准处置顺序：先收敛权限止损，再审计已发生的访问，再轮换已暴露的凭据，最后修复配置并回归验证。
- 是否理解「Secret 被读过后必须轮换」：删除权限不能让已经读走的值失效。
- 是否能区分聚合规则、RoleBinding 主体、审计日志三者各自回答的问题。

## 回答思路

1. 先确认影响面：哪 240 个主体、35 个命名空间、18 分钟窗口内发生了多少次 Secret 读取。
2. 立即收敛：先移除聚合源（去掉新 Role 的聚合 label 或删除该 Role），观察权限是否收缩。
3. 审计：拉取 audit log，核对 12 次 Secret read 的发起主体、对象和时间，判断是否数据泄露。
4. 轮换：对 35 个命名空间内被读取过的 Secret（凭据、证书、令牌）逐一轮换并通知业务方。
5. 定位根因：对比新 Role 的 labels 与既有只读角色的 clusterRoleSelectors，确认是哪一条选择器把 rules 聚了进来。
6. 修复：移除错误的聚合 label，收紧选择器，按最小权限重建；用 `kubectl auth can-i` 按主体身份回归「只读能力保留、Secret 读取拒绝」。

## 标准答案

这是一个安全事件，不是普通的配置错误。处理顺序必须是「收敛 → 审计 → 轮换 → 修复 → 回归」，先止血再找原因，不能先慢慢研究配置。

### 1. 先确认影响面和紧急程度

240 个主体（用户、组或 ServiceAccount）在 18 分钟窗口内获得了跨 35 个命名空间的 Secret 读取权限，审计记录显示发生了 12 次 Secret read。紧急程度取决于三点：被读的 Secret 是否包含凭据（token、证书、密码）、读取者是正常业务还是可疑行为、以及窗口是否已关闭。无论怎样，Secret 类对象的意外读取都按潜在泄露处置。

### 2. 建立多个可证伪假设

**假设 H1：错误的聚合 label。** 新添加的自定义 ClusterRole 被标上了类似 `rbac.authorization.k8s.io/aggregate-to-view: "true"` 的 label——这类 label 原本就是为「把自定义只读规则聚合进平台 view 角色」设计的。如果这个 Role 的 rules 里包含 secrets 的 get/list/watch，平台只读角色就会立即获得 Secret 读取权。

**假设 H2：聚合选择器过宽。** 平台只读角色的 `clusterRoleSelectors.matchLabels` 写得太宽（例如按 `kind=readonly` 这种通用 label 选择），任何标上该 label 的 Role 都会被聚合，包括包含敏感 rules 的 Role。

**假设 H3：缓存/传播延迟的误读。** 权限变化通过 RBAC controller 生效，API Server 授权还有缓存。有人可能把「延迟生效」误判成「没生效」而重复部署了多个类似 Role，扩大了聚合面。需要核对生效时间与对象创建时间的先后。

### 3. 按风险、概率和验证成本排证据优先级

安全事件下优先级与常规排障不同：先执行可逆性最强、速度最快的收敛动作（移除聚合源），再取证。顺序是：

1. 定位新添加的 Role 对象并立即移除其聚合 label（或临时删除该 Role）——收敛爆炸半径；
2. 拉取 audit log 核实 12 次读取的发起主体与对象；
3. 对比只读角色的 `clusterRoleSelectors` 与新 Role 的 labels，确认聚合路径；
4. 用 `kubectl auth can-i` 验证收敛效果。

### 4. 获取能区分假设的证据

- `kubectl get clusterrole <platform-readonly-role> -o yaml`：查看 `aggregationRule.clusterRoleSelectors`，确认选择器写的是什么 label。
- `kubectl get clusterrole <new-role> -o yaml`：查看其 labels 是否命中上述选择器，以及 rules 里是否含 secrets。
- audit log：把 12 次 Secret read 与 240 个主体的身份、时间对齐，确认是否全部发生在 18 分钟窗口内、是否为授权后的正常读取。
- 授权缓存确认：在收敛后立即执行 can-i，若仍显示有权限，说明有缓存延迟，要等到授权状态刷新后再确认，避免误判「没修好」。

### 5. 在业务约束内止损或恢复

约束是「不能破坏正常只读能力」：240 个主体依赖这个只读角色做日常查询，直接删掉只读角色会造成大面积业务中断。止损动作：

- 只移除聚合源：去掉新 Role 的聚合 label（或删除该 Role），让聚合出来的 rules 收缩回原状，只读角色本身不动。
- 核对 12 次读取：确认读取者是业务系统还是异常主体；如果有任何读取无法解释，按泄露处理。
- 轮换：对 35 个命名空间内被读取过的 Secret（尤其是 token、证书、私钥）逐一轮换；删除权限不会让已读走的值失效，轮换是唯一能让旧值失效的手段。轮换要通知业务方并验证依赖这些凭据的服务仍正常。
- 修复：修正新 Role 的 label（如果它本不该被聚合），或收紧只读角色的 `clusterRoleSelectors` 到更具体的 label 值；重建最小权限规则。
- 回归：用 `kubectl auth can-i` 模拟一个只读主体身份，确认「pods/deployments 等只读能力仍为 yes，secrets 读取为 no」。

### 6. 验证服务、数据和依赖恢复

- 240 个主体的正常只读操作无报错（监控 403 突增）。
- can-i 回归通过：secrets 相关 verbs 为 no，其余只读资源为 yes。
- 轮换后的 Secret 已更新到所有消费方（Pod 重新挂载、证书重新分发），无服务因凭据失效而异常。
- audit log 在收敛后不再出现新的 Secret read 记录。

### 7. 区分直接原因、根因和放大因素

- 直接原因：新 ClusterRole 带上了命中只读角色聚合选择器的 label，其 secrets rules 被并入平台只读角色。
- 根因：聚合 label 的使用没有治理——把「聚合源」与「普通 Role」混在同一套 label 命名空间里，且选择器过宽，导致任何带 label 的 Role 都能改变平台角色的权限。
- 放大因素：240 个主体共享同一个只读角色（绑定面过大），一次聚合失误就把权限扩散到全部主体；18 分钟窗口内没有权限变更告警，发现靠事后审计。

### 8. 防复发

- 聚合 label 与选择器白名单化：只有经过评审的 Role 才允许携带 `aggregate-to-*` 类 label，选择器改成带命名空间前缀的专属 label 值。
- 权限变更监控：对 ClusterRole/Role 的 rules 变化、aggregationRule 变化做实时告警与 diff 审计。
- 定期权限审计：按主体做最小权限评审，缩小共享只读角色的绑定面。
- 平台角色变更流程化：任何影响平台级 ClusterRole 的变更必须走评审与灰度。

允许的不确定性：12 次读取是否构成实际泄露需要审计上下文判断；聚合生效的具体延迟随 RBAC controller 与授权缓存实现变化，以实际观察为准。

## 简短回答

先止损：定位新添加的 ClusterRole，去掉它的聚合 label（或删除该 Role），让平台只读角色的 rules 收缩回原状，不动只读角色本身。然后拉 audit log 核对 18 分钟窗口内的 12 次 Secret read，无法解释的读取按泄露处理；对 35 个命名空间里被读过的 Secret 全部轮换——权限删除不能让已读走的值失效。根因是聚合选择器过宽 + 新 Role 带上了命中选择器的 label，修复是收紧选择器、治理聚合 label 白名单，最后用 can-i 回归验证只读能力保留、Secret 读取拒绝。

## 实战场景

### 环境

- 平台维护一个聚合 ClusterRole 作为「平台只读角色」，通过 `aggregationRule.clusterRoleSelectors` 聚合多个自定义只读 ClusterRole 的 rules。
- 该只读角色绑定给 240 个主体（用户、组和 ServiceAccount），覆盖 35 个命名空间的日常只读查询。
- 近期为某个新业务添加了一个自定义 ClusterRole，带有聚合 label，rules 中包含 secrets 的 get/list/watch。
- 集群已开启 API Server audit log，Secret 读取有审计记录。

### 异常现象

- 审计发现：平台只读角色在某个时间点之后突然可以读取多个命名空间的 Secret。
- 权限聚合已生效：只读角色解析后的 rules 中出现了 secrets 相关条目。
- 18 分钟窗口内，audit log 记录了 12 次 Secret read。
- 无账号泄露事件：没有发现主体凭据被盗用的迹象。

### 已知条件

- 新 Role 的 labels 与聚合 ClusterRole 的 `clusterRoleSelectors` 是否命中待核对。
- 聚合后的实际 rules 需通过 can-i / 审计验证。
- 平台只读角色的绑定主体共 240 个，覆盖 35 个命名空间。
- 聚合规则是 Kubernetes RBAC 的标准行为：命中的 rules 自动并入，无需改 RoleBinding。

### 排除条件

- 不是 RoleBinding 被直接修改：绑定关系没有变化，权限来自聚合。
- 不是集群管理员账号滥用：audit log 中 12 次读取的来源是既有只读主体的正常查询行为。
- 不是 Secret 命名空间权限被逐个放开：受影响是聚合生效后的统一行为。

### 业务约束

- 不能删除或清空平台只读角色：240 个主体依赖它做日常只读，直接删除会造成大面积 403。
- 必须尽快关闭 Secret 读取权限，但不能破坏 pods/deployments/services 等正常只读能力。
- Secret 一旦被读过，删除权限不能让旧值失效，凭据类 Secret 需要轮换。

### 要求做出的处理判断

请说明：如何在不破坏只读能力的前提下最快收敛权限；如何用 audit log 评估 18 分钟窗口内的 12 次读取是否构成泄露；为什么必须轮换被读过的 Secret；如何定位聚合路径并修复；以及如何用 can-i 完成权限回归。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 受影响主体 240 | 构造条件 | 定义权限扩散的爆炸半径，说明共享只读角色绑定面过大是放大因素。 |
| 覆盖命名空间 35 | 构造条件 | 界定 Secret 读取的横向范围，决定轮换与通知的工作量。 |
| 异常权限窗口 18 分钟 | 构造条件 | 限定泄露窗口，用于与 audit log 中的读取记录对齐。 |
| Secret read 12 次 | 构造条件 | 决定事件定性：需要逐条核对发起主体，判断是否构成实际泄露。 |
| 新 Role 的 labels 是否命中选择器、rules 是否含 secrets（待核对） | 待核实线索 | 提供聚合路径的排查方向，需对比选择器与 can-i 结果确认（允许候选人先假设后取证）。 |

这些数据仅定义本题的诊断条件。实际处置必须以生产集群的 RBAC 配置、审计策略和历史记录为准，不能照搬数值。

## 常见追问

### 追问 1：为什么删掉新 Role 的 label 之后，权限不会立刻消失？

RBAC 聚合由 controller 调谐 ClusterRole 对象，API Server 侧还有授权缓存（authorization cache）与 watch 传播。聚合源移除后，ClusterRole 的 rules 会先收缩，但已经建立的授权决定可能按缓存 TTL 继续生效一段时间。所以收敛后要用 can-i 反复验证直到确认生效，并在这段时间内持续监控 Secret 访问，不能假设「改完配置立刻安全」。

### 追问 2：权限已经删掉了，为什么还要轮换 Secret？

因为读取是「复制」，不是「借用」。12 次读取发生在 18 分钟窗口内，被读到的 token、证书、密码等值可能已经离开集群（被业务系统存储、被日志记录、被外部工具拉走）。删除权限只能阻止未来的读取，无法让已经读走的值失效。轮换（重新签发）是唯一能让旧值作废的手段，所以凭据类 Secret 一旦被越权读取，就必须轮换并通知依赖方。

### 追问 3：能不能把只读角色的 clusterRoleSelectors 直接删掉来止损？

如果只读角色完全依赖聚合规则提供权限，删掉选择器会让 240 个主体失去全部只读能力，等于制造大面积业务中断。止损应该只移除「违规的聚合源」（新 Role 的 label），让聚合结果收缩回原状；选择器的收紧（改成更具体的 label 值）属于修复动作，要在收敛之后、验证可再执行。

### 追问 4：这个事件里，「绑定面过大」为什么是放大因素？

240 个主体共享同一个平台只读角色，任何一次聚合失误都会把权限扩散到全部主体，而不是少数人。如果按团队拆分角色、按 namespace 拆分绑定，单次失误的爆炸半径会小很多。这是安全设计问题：聚合机制本身是对的，错误的是「一个高绑定面角色可以被任意 label 命中」的治理缺失。

## 易错点

- 直接删除平台只读角色止损，导致 240 个主体大面积 403，事故扩大。
- 认为「删除权限」等于「消除泄露」，忽略 Secret 已被读走、必须轮换的事实。
- 只看新 Role 的 rules，不对比只读角色的 clusterRoleSelectors，无法定位聚合路径。
- 把「聚合未立即生效/收缩」当成配置错误，忽略 controller 调谐与授权缓存延迟。
- 修复后不做 can-i 回归，导致只读能力被误伤或 Secret 权限残留。

## 相关命令 / 配置 / 示例

```bash
# 查看平台只读角色的聚合选择器与新 Role 的 labels
kubectl get clusterrole <platform-readonly-role> -o yaml
kubectl get clusterrole <new-role> -o yaml

# 立即移除新 Role 上的聚合 label（先收敛）
kubectl label clusterrole <new-role> rbac.example.com/aggregate-to-view-

# 按主体身份回归验证（只读保留、Secret 拒绝）
kubectl auth can-i list secrets --all-namespaces --as system:serviceaccount:<namespace>:<readonly-sa>
kubectl auth can-i get pods --namespace=<namespace> --as system:serviceaccount:<namespace>:<readonly-sa>
```

```yaml
# 平台只读角色的聚合选择器：选择器应尽量具体，避免过宽命中
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: platform-readonly
aggregationRule:
  clusterRoleSelectors:
  - matchLabels:
      rbac.example.com/aggregate-to-platform-readonly: "true"
rules: []

---
# 新增自定义 Role：label 必须经过评审，且不得包含敏感资源 rules
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: custom-metrics-reader
  labels:
    rbac.example.com/aggregate-to-platform-readonly: "true"
rules:
- apiGroups: ["metrics.example.com"]
  resources: ["metrics"]
  verbs: ["get", "list", "watch"]
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 流程
- 动画说明：展示「新 ClusterRole 携带聚合 label → 命中只读角色的 clusterRoleSelectors → rules 自动并入 → 240 个主体的授权集合突然包含 secrets → audit 记录 12 次读取」的权限扩散链；再展示「移除 label → rules 收缩 → 轮换 Secret → can-i 回归」的收敛流程。

## Desktop 复用说明

Desktop 可将元信息、标准答案、简短回答、场景六要素、追问、易错点、命令示例与动画讲解预留映射到现有预览与草稿审核界面；「先收敛、再审计、后轮换」的安全处置顺序可作为候选人的关键评分点。不要求新增前端字段，完整正文仍作为 body_markdown 保存。
