# Helm 的部署、版本控制与发布管理的核心机制和边界是什么？

# 题目：Helm 的部署、版本控制与发布管理的核心机制和边界是什么？

## 面试官考察点

- 能否讲清 Helm 发布管理的三个核心操作（install/upgrade/rollback）的完整机制和涉及的资源对象。
- 是否理解 release 的版本记录（revision）如何存储，以及 rollback 不覆盖外部状态这一关键边界。
- 能否说清 Helm 模板引擎和 values 注入的配合如何实现"一套 Chart 适配多个环境"。

## 回答思路

1. 发布生命周期：install → upgrade → rollback → uninstall，每个操作的实质。
2. 版本控制：revision 的存储和操作——`helm history`、`helm rollback`。
3. 边界：Helm 管理什么不管什么——K8s 资源内、外部状态外。

## 标准答案

Helm 的发布管理围绕 release 这个概念展开。release 是 Chart 在一个集群中的一次安装实例，包含名字、revision 版本号、chart 引用、values 和 manifest。核心操作有三：`helm install` 创建第一个 release（revision=1），将 Chart 渲染成 K8s YAML 并通过 ApiServer 创建所有资源。`helm upgrade` 在已有 release 上应用变更——Helm 对比新旧 manifest 的差异，通过 ApiServer 的 apply/patch 操作只更新变化的部分，创建新 revision（revision=N+1）。`helm rollback` 将 release 回退到指定 revision——读取目标 revision 存储的 values + manifest，重新 apply 到集群，创建新 revision。

版本控制机制是 Helm 区别于纯 kubectl apply 的核心能力。每次 install 或 upgrade 都产生一个新 revision，包含：当时使用的 chart 引用、合并后的 values、渲染后的完整 manifest、变更记录等。这些 revision 存储在 release 所在命名空间的 Secret 中（v3）。`helm history <release>` 列出所有 revision 及其状态——deployed（当前）、superseded（被新版本替代）、failed（升级失败）。一个 release 可以同时只有一个是 deployed 状态，其余为 superseded。

关键边界——Helm 管理的是 K8s 资源，不管外部状态。Helm 的 install/upgrade/rollback 完全在 K8s 对象级别操作——它确保 Deployment、Service、ConfigMap 等资源被创建、更新或删除。但 Helm 不管理：数据库 schema 迁移（需要 init container 或 migration Job 配合）、PVC 中的数据（PV 的生命周期独立于 release）、云资源（如 RDS 实例、S3 桶——需要 Terraform/Crossplane 管理）、应用内存中的运行时状态（如缓存、会话）。Rollback 只回滚 K8s 对象的配置，不回滚数据库——如果新版本做了 schema 变更，回滚 Pod 但 schema 还是新的，需要额外的迁移策略。

多环境部署的核心是同一 Chart + 不同 values 文件。通过 `-f values-dev.yaml`、`-f values-staging.yaml`、`-f values-prod.yaml` 注入环境特定值，同一套模板渲染出适配不同环境的 K8s 资源配置。CI/CD 流程中通常先跑 `helm template` 校验渲染结果，再 `helm upgrade --install` 执行。

## 简短回答

发布三操作：install（创建 release，revision=1）、upgrade（差异更新，创建新 revision）、rollback（读取历史 revision 重新 apply，也创建新 revision）。版本控制：每个 revision 存储在 Secret 中，helm history 查看。边界：Helm 只管 K8s 对象，不管外部状态（DB schema、云资源、PVC 数据等）——rollback 不回滚数据库。多环境：同一 Chart 配合不同 values 文件。

## 实战场景

CI 流程：`helm upgrade --install myapp ./chart -f values-prod.yaml --set image.tag=$CI_COMMIT_SHA --wait --timeout 5m`。--wait 选项让 Helm 等待所有资源就绪（Deployment 的 Pod Ready、Job 完成等）才返回成功。如果镜像有问题 Pod 起不来，--wait 超时后 Helm 报 failed，CI 流水线失效，不会继续后续步骤。

## 常见追问

### 追问 1：`helm upgrade --install` 和分别执行 install + upgrade 有什么区别？

`--install` 选项使 Helm 在 release 不存在时自动创建（install），存在时升级（upgrade）。这使 CI/CD 管线可以用同一条命令处理首次部署和后续更新，不用判断是否存在。有且 release 状态是 failed 时，`--install` 可能失败——需要先 `helm uninstall` 清理或 `helm rollback` 恢复到一个可工作的状态。

### 追问 2：Helm 怎么处理 immutable 字段的变更？

K8s 有些字段是 immutable 的（如 Deployment 的 selector、StatefulSet 的 serviceName）。Helm upgrade 尝试 update 这些字段时 ApiServer 会拒绝——Helm 会报错。此时需要 `helm uninstall && helm install`（或 `helm upgrade --force`，它做了 recreate），不是 Helm 的 bug，是 K8s 的约束。

### 追问 3：`helm rollback` 和 `helm upgrade` 在底层有什么区别？

都是创建新 revision 并 apply manifest。区别在于 values 的来源——rollback 从目标 revision 的存储 values 读取，upgrade 从当前提供的 -f/--set 和 Chart 中的默认值合并。rollback 之后，helm history 中增加一条新 revision（如 revision=10，其 manifest 等于 revision=5）。

## 易错点

- 误以为 rollback 也回滚了数据库——Helm 只管理 K8s 对象，数据库迁移错需要手动或 Job 处理。
- 直接 `kubectl delete` Helm 管理的 Secret——导致 Helm 无法跟踪 release 状态。
- 使用 `--force` 做日常升级——--force 实际上是 delete + recreate（重建所有资源），有短暂中断。

## 相关命令 / 配置 / 示例

```bash
# 发布生命周期
helm install myapp ./chart -f values-prod.yaml --create-namespace
helm upgrade myapp ./chart -f values-prod.yaml --set image.tag=v1.2.3
helm rollback myapp 3                          # 回滚到 revision 3
helm uninstall myapp                           # 删除 release 及所有 K8s 资源

# 版本历史查看
helm history myapp -n prod
helm get values myapp -n prod --revision=3     # 查看 revision 3 的 values
helm get manifest myapp -n prod --revision=3   # 查看 revision 3 的 manifest

# CI/CD 推荐命令
helm upgrade --install myapp ./chart \
  -f values-prod.yaml \
  --set image.tag=$CI_COMMIT_SHA \
  --wait --timeout 5m \
  --atomic                                # 失败时自动回滚
```
