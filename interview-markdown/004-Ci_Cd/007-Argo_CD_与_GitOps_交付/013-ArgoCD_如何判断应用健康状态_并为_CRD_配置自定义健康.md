# ArgoCD 如何判断应用健康状态，并为 CRD 配置自定义健康检查？

# 题目：ArgoCD 如何判断应用健康状态，并为 CRD 配置自定义健康检查？

## 面试官考察点

- 能否列举 ArgoCD 的六种健康状态（Healthy/Progressing/Degraded/Suspended/Missing/Unknown）并说明每种状态的含义和转换条件——例如 Deployment 什么时候从 Progressing 变 Healthy 或 Degraded。
- 能否说明 ArgoCD 内置健康检查对标准 K8s 资源（Deployment/StatefulSet/DaemonSet/Ingress/Service/PVC）的判断逻辑——不是只看 Pod Running，而是综合期望副本数、可用副本数、更新状态和 rollout 条件。
- 能否用 Lua 脚本为自定义 CRD（如 Rollout/Certificate/ExternalSecret/IngressRoute）编写健康检查并在 argocd-cm 中配置，说明 status 字段中哪些条件对应 Healthy/Degraded/Progressing。

## 回答思路

1. 先讲 ArgoCD 默认健康判断的资源覆盖范围：内置支持的标准 K8s 资源（Deployment/StatefulSet/DaemonSet/Service/Ingress/PVC/Job 等）的健康逻辑在源码中硬编码，不需要额外配置；CRD 默认返回 Unknown。
2. 再说明自定义健康检查的配置方式：在 argocd-cm 的 resource.customizations.health 中按 group/kind 配置 Lua 脚本，脚本解析资源的 status 字段，返回 health_status（Healthy/Progressing/Degraded）和 health_message。
3. 最后强调健康检查不是业务层健康——ArgoCD 的 Healthy 只表示 K8s 资源层面正常（Pod Running、副本数达标、Ingress 有后端），不等于用户请求不报 5xx，发布门禁应该是 ArgoCD Healthy + 业务指标（Prometheus error_rate）双重确认。

## 标准答案

ArgoCD 健康状态包括 Healthy、Progressing、Degraded、Suspended、Missing、Unknown 等。Deployment 健康不只是 Pod Running，还要看期望副本、可用副本和 rollout 状态；Ingress 可看 loadBalancer ingress；CRD 默认可能 Unknown，需要自定义 health check。

健康检查会影响自动化发布和告警。关键 CRD 如 Rollout、ExternalSecret、Certificate、IngressRoute 应配置准确健康判断，避免显示 Synced 但业务不可用。

## 简短回答

ArgoCD 六种健康状态：Healthy（资源完全符合预期且运行正常）、Progressing（正在向预期状态过渡，如 Deployment 滚动中）、Degraded（状态达不到预期，如 CrashLoopBackOff）、Suspended（暂停，如 CronJob suspended）、Missing（集群中找不到该资源）、Unknown（ArgoCD 无法判断，常见于 CRD）。CRD 默认 Unknown 需要自定义 Lua 健康检查：在 argocd-cm 中按 resource.customizations.health.<group>/<kind> 配置脚本，解析 CRD status 返回 Healthy/Degraded。注意 ArgoCD 健康不等于业务可用——可能 Pod 全 Running 但业务回报 5xx，发布门禁要 ArgoCD Healthy + 业务指标双确认。

## 实战场景

某团队使用 cert-manager 管理 TLS 证书，ArgoCD 中 Certificate 资源默认显示 Unknown。某次部署后，ArgoCD 显示 Synced 且 Healthy（因为 Deployment 正常），但证书实际签发失败，用户访问域名看到证书错误。改造方案：为 cert-manager Certificate CRD 配置自定义健康检查——Lua 脚本解析 `status.conditions[?type=='Ready']` 字段，condition 为 True 返回 Healthy，False 返回 Degraded 并附原因。配置后，下次证书签发失败时 ArgoCD 正确显示 Degraded，配合 argocd-notifications 发送 Slack 告警，避免了 Healthy 假象掩盖真实故障。

## 常见追问

### 追问 1：Synced 但 Degraded 的应用能上线吗？为什么只看 Synced 不够？

不能。Synced 只表示集群资源与 Git 一致，Degraded 说明 Pod 可能 CrashLoopBackOff、Ingress 没有后端、PVC 未绑定等。上线前必须确认 Healthy，关键 CRD 要配置自定义健康检查，否则 ArgoCD 显示绿色但用户看到的是 502。

### 追问 2：自定义健康检查是用什么写的？写错了会有什么后果？

ArgoCD 用 Lua 脚本写自定义 health check，在 argocd-cm 里按资源 group/kind 配置，脚本根据资源的 status 字段返回 Healthy/Progressing/Degraded。写错的后果很危险：判得太松会把实际坏的 CRD 报成 Healthy，掩盖故障还可能让自动放量误以为通过继续推进；判得太严会把正常资源卡在 Progressing/Degraded，阻塞同步和发布。所以健康脚本要针对该 CRD 真实的 status 语义来写，并在测试环境验证各种状态。

### 追问 3：健康状态能直接用来触发回滚或告警吗？怎么接进发布流程？

可以，但要选对信号。ArgoCD 的 Degraded/Healthy 是资源层健康，适合接 argocd-notifications 发告警、或作为 Rollout/流水线判断发布是否继续的依据之一；但它不等于业务可用——可能 Healthy 了但接口在报 5xx。所以发布门禁应是"ArgoCD 健康 + 业务指标（错误率/延迟）双重确认"，关键 CRD 配准健康检查保证第一层不漏判，业务层用 Prometheus/Analysis 兜住第二层。

## 易错点

- 回答"ArgoCD 健康状态与自定义健康检查"时只背定义，没有落到生产约束。
- 把 ArgoCD 当构建工具。
- 手工改集群后不回写 Git。

## 相关命令 / 配置 / 示例

```yaml
# argocd-cm 中为 cert-manager Certificate 配置自定义健康检查
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
  namespace: argocd
data:
  resource.customizations.health.cert-manager.io_Certificate: |
    hs = {}
    if obj.status ~= nil then
      if obj.status.conditions ~= nil then
        for _, condition in ipairs(obj.status.conditions) do
          if condition.type == "Ready" then
            if condition.status == "True" then
              hs.status = "Healthy"
              hs.message = "Certificate is ready"
            else
              hs.status = "Degraded"
              hs.message = condition.reason or "Certificate not ready"
            end
            return hs
          end
        end
      end
    end
    hs.status = "Progressing"
    hs.message = "Waiting for certificate"
    return hs
```
```bash
# 查看某个 Application 中所有资源各自的健康状态
argocd app get web-prod --show-health
# 输出示例：
#  Deployment/web  → Healthy
#  Certificate/tls → Degraded  (Certificate not ready: pending ACME challenge)
```
