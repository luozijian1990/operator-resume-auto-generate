# 如何控制 Deployment 滚动更新的快慢？回滚操作有什么注意事项？滚动更新、蓝绿、金丝雀三种策略各自适合什么场景？

# 题目：如何控制 Deployment 滚动更新的快慢？回滚操作有什么注意事项？滚动更新、蓝绿、金丝雀三种策略各自适合什么场景？

## 面试官考察点

- 能否给出控制滚动速度的四个参数（maxSurge、maxUnavailable、minReadySeconds、progressDeadlineSeconds）及其配合关系。
- 是否理解回滚的本质也是滚动更新——也需要时间、受同样参数控制。
- 能否用一个决策矩阵把三种发布策略的适用场景讲清楚。

## 回答思路

1. 四个速度控制参数逐个解释，给数值建议。
2. 回滚注意事项（undo 是 roll forward 到旧版本、耗时和滚动一样长）。
3. 三种策略的决策矩阵：滚动（日常首选）、蓝绿（需要瞬间切换）、金丝雀（需要逐步验证）。

## 标准答案

滚动更新的速度由四个参数联合控制。`maxSurge`：允许超出的 Pod 数量——影响"能同时创建多少新 Pod"，值大则新 Pod 批量创建快。`maxUnavailable`：允许不可用的 Pod 数量——影响"能同时终止多少旧 Pod"，值大则旧 Pod 批量杀快。`minReadySeconds`：新 Pod Ready 后等待时间——值大则对新 Pod 稳定性的验证更充分但整体变慢。`progressDeadlineSeconds`：这是"总超时"而非速度参数，但设小了可能导致正常的慢启动被误判为卡住。

速度调优的策略取决于你追求什么。追求"可用时间最大化"→ maxUnavailable=0（永不主动降级），滚动慢但有保障。追求"发布速度"→ maxSurge 和 maxUnavailable 都设为较高值（如 replicas=10 时 maxSurge=3、maxUnavailable=2）。追求"观察充分"→ minReadySeconds=60-120，每个新 Pod 至少要跑一分钟不出问题才继续。实际中这三个参数是矛盾的——没有"又快又稳"的配置，必须在速度和安全性之间做权衡。

回滚注意事项：第一点，`kubectl rollout undo` 本身也是一个滚动更新——如果你 replicas=100、maxSurge=1，回滚也需要滚动几十次才能完成。回滚不是"瞬间切换回旧版本"，耗时和正向滚动相似。第二点，回滚只回滚 Kubernetes 资源（Pod 镜像、配置等），不回滚外部状态——如果新版本做了数据库 schema 更新，回滚 Pod 但 schema 还是新的，下次旧 Pod 连数据库可能报错。第三点，确保旧 RS 还在——revisionHistoryLimit 设太小时可能已经清理了目标 revision。第四点，如果 HPA 正在管理这个 Deployment，回滚后 HPA 设置的 replicas 不会被回滚影响（replicas 不是 PodTemplate 的一部分）。

三种策略的决策矩阵：(1) 滚动更新——适合绝大多数日常发布，尤其频繁发布、无状态服务、多副本的场景。风险性中等，成本低。(2) 蓝绿部署——适合需要"瞬间切换+瞬间回滚"的场景，如金融交易系统每一次发布都需要可即时回退。需要两倍资源，成本高。(3) 金丝雀发布——适合高风险发布（重大版本升级、数据库变更）或用户体验敏感的服务。需要监控指标观测能力，实施中等成本。实际团队应该至少熟悉滚动更新和金丝雀两种方式，蓝绿部署在大流量场景中因成本过高较少单独使用。

## 简短回答

速度控制四参数：maxSurge（多建 Pod 数）↑=快但资源消耗↑，maxUnavailable（可降级 Pod 数）↑=快但可用性↓，minReadySeconds（Ready 后观察时间）↑=安全但慢，progressDeadlineSeconds（超时上限）。回滚=一次新滚动更新（耗时相同），不回滚外部状态（如数据库 schema）。矩阵：滚动=日常首选（低成本、渐进）、蓝绿=需瞬间切换/回滚（高成本、0 混合）、金丝雀=需逐步验证（中成本、可观测）。

## 实战场景

某服务 replicas=50，团队日常发布只敢一圈一圈手动调副本数——因为怕滚动太快万一新版本有问题没人来得及响。分析后发现是对滚动三个参数不信任——修复方案：maxUnavailable=1（最多只 1 个 Pod 被删），maxSurge=1（缓慢建新 Pod），minReadySeconds=60（新 Pod 必须稳定 60 秒才继续）。首次全自动滚动完成后，50 个 Pod 的更新用了约 25 分钟——虽然慢，但每步都有缓冲。团队建立信任后逐渐把 minReadySeconds 调为 30，最终发布耗时约 15 分钟——既可控又不会太慢。

## 常见追问

### 追问 1：回滚后 revision 历史会怎样？

如前所述，回滚创建一个新 revision（内容等于目标旧 revision）。旧 revision 的 RS 仍然保留。例如 revision=5 回滚到 revision=3，创建 revision=6（template=3）。Revision 3 的 RS 保留不变，它和 revision=6 的 RS 是两个独立 RS（template 相同但 hash 可能不同因为创建时间戳不同）。

### 追问 2：蓝绿部署的"瞬间切换"真的瞬间吗？

Service selector 修改 → kube-proxy 更新 iptables/IPVS 规则之间有延迟——通常 1-5 秒。但 DNS 缓存、客户端连接池、keep-alive 连接都可能让请求在新规则生效后仍一段时间内打到旧 Pod。所以"瞬间"是指控制面切换的瞬间，数据面有一定"尾巴"时间。要做到真正零中断，需要应用配合优雅关机。

### 追问 3：能不能不删除旧 RS 一直保留所有历史版本？

技术上可以设 revisionHistoryLimit 为很大数字，但代价是 etcd 占用增长——每个旧 RS 对象约几 KB，累积 1000 个旧 RS 就有数 MB。对 etcd 压力不算大但也不该无限积累。生产上通常保持 5-10 个 revision 就够了——回滚很少需要超过 5 个版本。

## 易错点

- 以为回滚不需要时间——回滚也是一次滚动更新，replicas 多时耗时可观。
- 蓝绿部署只关心 K8s 资源切换，忽略外部依赖（数据库、缓存）的兼容性问题。
- 金丝雀发布只看 Pod 级别错误率，不看业务指标（如订单转化率）——技术没问题是基础，业务表现正常才是最终验证。

## 相关命令 / 配置 / 示例

```yaml
# 慢速安全滚动配置
spec:
  replicas: 50
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 1
  minReadySeconds: 30
  progressDeadlineSeconds: 600
  revisionHistoryLimit: 10
```

```bash
# 发布操作
kubectl apply -f deploy.yaml
kubectl rollout status deploy/<name> -w --timeout=30m

# 回滚（等同一次新滚动，耗时相似）
kubectl rollout undo deploy/<name> --to-revision=3
kubectl rollout status deploy/<name> -w

# 检查 revision 存储
kubectl get rs -l app=<name> --sort-by=.metadata.creationTimestamp | wc -l
```
