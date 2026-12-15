# Deployment 回滚机制的底层原理是什么？蓝绿部署在 K8s 中如何实现，和滚动更新有什么区别？

# 题目：Deployment 回滚机制的底层原理是什么？蓝绿部署在 K8s 中如何实现，和滚动更新有什么区别？

## 面试官考察点

- 能否讲清回滚的本质是切换到旧 RS 的 PodTemplate——旧 RS 保留是回滚的前提。
- 是否理解蓝绿部署是通过两个 Service selector 切换流量实现的，和滚动更新的流量混合更新不同。
- 能否对比滚动更新、蓝绿部署、金丝雀发布三者的核心差异。

## 回答思路

1. 回滚机制：旧 RS 保留 + revision history + rollout undo 的执行过程。
2. 蓝绿部署在 K8s 中的实现：两个 Deployment（blue/green）+ Service selector 切换。
3. 对比三者的流量控制、资源消耗、回滚速度和风险面。

## 标准答案

Deployment 回滚的底层原理是"切换 RS 的 PodTemplate 期望"。当执行 `kubectl rollout undo deploy/<name>` 时，Controller 将目标 revision（默认上一个）对应的旧 RS 的 PodTemplate 复制到 Deployment 的当前期望中。由于 PodTemplate 变了，Controller 发现"当前 RS 的 template 和期望 template 不一致"——于是创建另一个新 RS（template 等于回滚目标），并通过 RollingUpdate 逐步把流量切过去。注意：回滚本身也是一个滚动更新——不是切换到那个旧 RS 继续用，而是创建新 RS 来承载旧版本的 PodTemplate。回滚后 revision 历史增加一条（新 revision 的 template 等于旧 revision 的 template）。

回滚的前提是旧 RS 还存在——revisionHistoryLimit 控制了旧 RS 的保留数。如果设为 0，回滚失败。如 revisionHistoryLimit 设为 3，且有 5 个 revision 历史，undo --to-revision=1 会失败（因为 revision 1 的 RS 已被清理）。

蓝绿部署在 K8s 中通常通过两个独立的 Deployment 实现：蓝色 Deployment（当前版本，标签 `version: blue`）和绿色 Deployment（新版本，标签 `version: green`）。关键在 Service——最初 selector 为 `app: myapp, version: blue`，流量全打到蓝色。绿色 Deployment 部署就绪后，改 Service selector 或改标签使流量切换到绿色。流量切换是一瞬间的（改 selector 后 kube-proxy 更新 iptables 规则的延迟是几秒）。

蓝绿与滚动更新的核心区别：(1) 流量切换方式——滚动更新是新旧 Pod 混合接收流量（渐进），蓝绿是全部流量在蓝绿之间整体切换（一次性）。费用——蓝绿需要两倍资源同时运行新旧版本，滚动更新只需要 maxSurge 的额外资源。回滚速度——蓝绿瞬间切回，滚动需要按反方向滚动一次（更慢但更省钱）。风险面——蓝绿如果新版本有问题，100% 流量瞬间全受影响；滚动更新中只有部分流量受影响。连接保持——蓝绿切换时已有连接可能被中断（如果应用是有状态连接），滚动更新靠 preStop 和优雅关断减少影响。

## 简短回答

回滚本质：切换 Deployment 期望 template 到旧 RS 的 template → 创建新 RS（带旧 template）→ 滚动更新到旧版本。前提：旧 RS 未被 revisionHistoryLimit 清理。蓝绿部署：两个 Deployment（blue/green）+ Service selector 切换流量（全体瞬间切换），需要两倍资源。对比：滚动（渐进混合、费用低、回滚慢）、蓝绿（瞬间整体、费用高、回滚快）。

## 实战场景

某服务因新版本严重 bug 需要紧急回滚。`kubectl rollout undo deploy/api-server` 执行后 2 分钟内所有 Pod 回退到上一个版本，服务报警消失。同在集群中有另一个团队用蓝绿部署出问题——新版本有内存泄漏，切换 Service selector 过去后所有 Pod 同时泄漏，5 分钟后 OOM 导致全站不可用。教训：蓝绿部署虽然回滚快但风险集中——如果新版本有系统性缺陷，100% 流量全受影响，不像滚动更新只影响部分流量。

## 常见追问

### 追问 1：回滚操作产生的 revision 和原 revision 是一回事吗？

不是。Undo 创建一个全新 revision（如 revision=8），其 template 等于被回滚目标（如 revision=5）的 template。Revision 5 的 RS 不会被复用——revision=8 的新 RS 承载了旧 template。Revision 链变成 1→2→3→4→5→6→7→8(等于5)，是一个累加的增长链。

### 追问 2：蓝绿部署的 Service selector 切换有延迟吗？

有但极短——kube-proxy 通过 watch Endpoints（或 EndpointSlice）更新 iptables/IPVS 规则。切换 selector 后，新 Endpoints 列表会在 1-5 秒内生效（取决于 kube-proxy 的 syncPeriod 和 iptables 规则大小）。已有连接不受影响（conntrack 表继续转发），但新连接会在规则更新后路由到新后端。

### 追问 3：蓝绿部署和 K8s 的 Service sidecar 透明升级有什么不同？

蓝绿是 K8s 原生（两个 Deployment + Service selector），不需要额外工具。Service mesh（如 Istio）可以做到更精细的流量拆分——比如 10% 到新版本、90% 到旧版本，基于 HTTP header 或权重。蓝绿做不到这种粒度——它是"全有或全无"的切换。金丝雀发布正是利用这个能力实现渐进式流量迁移。

## 易错点

- 多次 undo → undo → undo 导致 revision 链很复杂，忘记哪条是哪个版本。
- revisionHistoryLimit 设为 0 或 1——等于放弃回滚能力。
- 蓝绿部署时只换 Service selector 不验证新绿色 Pod 是否全部 Ready——旧 selector 全打了新版本可能部分 Pod 未就绪。

## 相关命令 / 配置 / 示例

```bash
# 回滚操作
kubectl rollout history deploy/<name> -n <ns>
kubectl rollout undo deploy/<name> --to-revision=3 -n <ns>
kubectl rollout status deploy/<name> --timeout=5m

# 蓝绿部署示意
# 蓝色：原 Deployment（版本 v1），标签 version: blue
# 绿色：新 Deployment（版本 v2），标签 version: green
kubectl apply -f green-deploy.yaml          # 创建新绿色 Deployment
kubectl get pods -l version=green -w        # 等待全部 Ready
# 切换 Service selector
kubectl patch svc myapp -p '{"spec":{"selector":{"app":"myapp","version":"green"}}}'
# 快速回滚
kubectl patch svc myapp -p '{"spec":{"selector":{"app":"myapp","version":"blue"}}}'
```
