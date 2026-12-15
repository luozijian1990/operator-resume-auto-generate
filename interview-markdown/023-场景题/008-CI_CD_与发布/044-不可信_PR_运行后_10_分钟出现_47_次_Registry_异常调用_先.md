# 不可信 PR 运行后 10 分钟出现 47 次 Registry 异常调用，先停什么？

# 题目：不可信 PR 运行后 10 分钟出现 47 次 Registry 异常调用，先停什么？

## 使用说明

本题考察 CI 供应链安全事件中的信任边界、凭据止损、证据保全和发布链核验。题目明确给出“高信任 PR 元数据 Workflow 错误执行贡献者分支代码”，不能泛化为所有 PR 事件都会暴露 Secret，也不要求候选人描述窃取凭据的方法。

异常调用数、项目数、流水线数和时间线均为教学构造，不是平台默认告警阈值。

## 元信息

- 分类目录：scenario
- 技术主题：不可信 PR、高权限 Runner 与 Registry 凭据响应
- 难度：高级
- 高频程度：中
- 适合岗位：DevSecOps / CI/CD 平台工程师 / SRE / 安全工程师 / 平台工程师
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：涉及 CI 事件语义、Runner 信任边界、长期凭据吊销、6 个仓库项目的爆炸半径、制品和集群完整性、证据保全与 5 条关键流水线连续性的冲突，需要承担安全事件和架构治理责任。

## 面试官考察点

- 是否在证据尚未完整时先撤销高风险凭据和发布通路。
- 是否区分 Workflow 触发上下文、实际 checkout ref 和被执行代码的信任级别。
- 是否能从 Registry 新 tag 追踪到 manifest、签名、GitOps 变更和运行集群。
- 是否能在保全 Runner 证据的同时恢复关键 CI，并用短期身份替代共享 token。

## 回答思路

1. 按疑似凭据失陷定级，先吊销 token、禁用高风险 Workflow、冻结新 tag 晋级。
2. 隔离而非清理 Runner，保全 CI、主机、Registry 和 Git 证据。
3. 盘点 6 个仓库项目、1 个新 tag、5 条依赖流水线和全部可能部署目标。
4. 为关键流水线签发范围更小的临时或短期身份，受控恢复交付。
5. 验证制品与集群完整性，重构不可信代码、高信任事件和 Runner 的边界。

## 标准答案

47 次非 Runner 出口调用与 PR Job 时间重合，又出现生产仓库新 tag，已经足以按疑似凭据滥用事件处理。虽然尚未证明 token 一定从该 PR 泄露，也不能等待完整归因后才止损。第一动作应是撤销或禁用长期 Registry token，同时禁用错误执行贡献者代码的高信任 Workflow，冻结新 tag 的复制、晋级和自动部署。

吊销 token 会影响 5 条关键流水线，但继续让覆盖 6 个项目的长期凭据有效，爆炸半径更大。可以同步准备按项目、仓库和操作拆分的临时凭据或基于 OIDC 的短期身份，让必要流水线在新 Runner 和受保护分支上逐条恢复。不能为了保持 CI 连续性只修改 Workflow 而保留旧 token。

self-hosted Runner 应从网络和任务调度中隔离，但不要登录后直接删除文件或“杀毒清理”。应保全 Runner 镜像/快照、进程、网络连接、Job workspace、Actions/CI 日志、事件 payload、checkout ref、被调用脚本版本和 Secret 注入配置。CI 平台、Registry 和 Git 审计要使用统一时间线，且复盘材料只记录凭据标识和指纹，绝不复制 token 值。

调查要保留多个假设：高信任 Workflow 执行了不可信分支并访问凭据；Runner 在此前已失陷；token 从日志、缓存或其他流水线泄漏；异常出口是合法自动化配置漂移；新 tag 由授权发布误推。证据包括 Workflow 事件与权限、实际 checkout commit、Secret 可见性、Runner 出站记录、Registry token 审计、manifest/digest、签名/provenance 和 tag 推送主体。

制品核验不能因“原有 digest 未覆盖”就结束。需要检查 6 个项目内是否存在新 manifest、tag、附件或删除操作；隔离 1 个新 tag，验证其 digest、签名、SBOM、来源提交和构建 provenance；搜索环境仓、Argo CD/Application、Deployment/Pod imageID 和拉取审计，确认它是否已进入任何集群。若已部署，应冻结相关发布，按最后可信 digest 回滚，并提高事件等级。

恢复标准包括：旧 token 后续调用全部失败；6 个项目完成横向审计；新 tag 被隔离且证据保存；5 条流水线只使用范围收敛的新身份；集群运行 digest 与批准记录一致；高风险 Runner 由可信镜像重建而非原地清理。长期应将不可信 PR 检查放到无生产 Secret、最小只读权限的临时 Runner；高信任元数据操作绝不 checkout/执行贡献者代码；使用受保护环境审批、短期身份、Workflow CODEOWNERS、制品签名和部署准入。

## 简短回答

先按凭据疑似失陷止损：吊销覆盖 6 个项目的长期 token，禁用错误执行贡献者代码的高信任 Workflow，冻结新 tag 的晋级和部署。5 条依赖流水线不能成为保留旧 token 的理由，可以用范围更小的临时或短期身份逐条恢复。

Runner 要隔离并保全证据，不要原地清理。对齐 Workflow 事件、checkout ref、Secret 注入、Runner 网络和 Registry 审计；核查新 tag 的 digest、签名和 provenance，并沿 GitOps 到集群 imageID 搜索影响。长期彻底分离不可信代码与高权限上下文，使用临时 Runner、最小权限和 OIDC 短期凭据。

## 实战场景

### 环境

- 公开仓库允许外部 PR。
- 一个处理 PR 元数据的高信任 Workflow 运行在 self-hosted Runner，并错误检出、执行贡献者分支代码。
- Runner 使用覆盖 6 个 Registry 项目的长期 token。

### 异常现象

- PR Job 后 10 分钟内，Registry 从非 Runner 出口收到 47 次 API 调用。
- 一个生产仓库出现 1 个新 tag。
- 同一 token 仍被另外 5 条关键流水线使用。

### 已知条件

- PR 修改了 Workflow 会执行的构建脚本。
- 异常调用时间与该 Job 重合。
- 原有不可变 digest 未被覆盖，当前尚未发现集群拉取新 tag。

### 排除条件

- 原 digest 未覆盖只排除旧制品被原地替换，不能排除新恶意 tag 或 token 外泄。
- 尚未发现集群拉取记录，不等于未来不会自动部署。
- 时间重合提高 PR 链路优先级，但不能排除 Runner 既有失陷或合法自动化误用。

### 业务约束

- 必须立即阻止 token 继续使用，又要尽快恢复 5 条关键流水线。
- 不能删除 Runner、日志、PR ref 或新 tag 等证据。
- 不得在复盘和工单中复制 token 或敏感输出。

### 要求做出的处理判断

说明事件定级、止损顺序、证据链、凭据恢复、6 个项目的爆炸半径、制品与集群核验，以及长期信任模型改造。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 47 次调用、10 分钟窗口 | 模拟构造值 | 将普通配置问题提升为需立即止损的异常使用迹象。 |
| 1 个生产新 tag | 模拟构造值 | 给出需要隔离和追踪的制品对象。 |
| token 覆盖 6 个项目 | 模拟构造值 | 决定横向审计的爆炸半径。 |
| 5 条依赖流水线 | 模拟构造值 | 引入安全止损与交付连续性冲突。 |

这些数值只定义本题。真实定级还要依据凭据权限、审计基线、制品去向、数据敏感度和组织响应标准。

## 常见追问

### 追问 1：为什么不能先改 Workflow，等调查后再轮换 token？

Workflow 修改只能阻止同一路径再次触发，不能使已经外泄的 token 失效。异常调用来自非 Runner 出口，必须先撤销凭据。

### 追问 2：如何恢复 5 条关键流水线？

在可信的临时 Runner 上，为每条流水线按仓库和动作签发短期或范围收敛的身份，先恢复最关键流程；保留旧 token 的撤销状态，不能发放另一个同范围长期共享 token。

### 追问 3：如果新 tag 已经部署到一个集群怎么办？

立即冻结该发布链，按可信 digest 回退，保全运行 Pod、镜像和准入记录，检查凭据、网络和数据访问影响，并将事件升级为已进入运行环境的供应链安全事件。

### 追问 4：为什么高信任 PR Workflow 特别危险？

某些事件用于在目标仓权限上下文处理 PR 元数据。如果在该上下文检出并执行贡献者控制的代码，就把不可信输入与高权限凭据放到同一执行边界。安全做法是只处理受信逻辑和元数据，不执行 PR 分支代码。

## 易错点

- 把所有 fork PR 都笼统描述为能读取 Secret，忽略事件和 checkout 语义。
- 为保持 CI 可用而延迟吊销 token。
- 登录 Runner 清理文件，破坏证据。
- 原有 digest 未覆盖就宣布制品安全。
- 只查 Registry，不沿环境仓、Argo CD 和集群 imageID 追踪。
- 再次发放同范围长期 token，未修复根本信任模型。

## 相关命令 / 配置 / 示例

```bash
# 示例仅用于防御性盘点；实际平台命令按组织流程执行
kubectl get deployment,pod -A -o jsonpath='{range .items[*]}{.metadata.namespace}{"\t"}{.metadata.name}{"\t"}{.spec.template.spec.containers[*].image}{"\n"}{end}'
kubectl get pods -A -o jsonpath='{range .items[*]}{.metadata.namespace}{"\t"}{.metadata.name}{"\t"}{.status.containerStatuses[*].imageID}{"\n"}{end}'
git log --all --oneline -- <environment-manifest-path>
```

```yaml
# 原则示意：不可信 PR 检查保持只读且不注入生产凭据。
permissions:
  contents: read
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：流程 / 网络路径 / 故障恢复
- 动画说明：展示不可信代码进入高权限 Runner、凭据异常使用、Registry 新 tag、GitOps/集群传播路径，以及吊销、隔离、核验和短期身份恢复。
