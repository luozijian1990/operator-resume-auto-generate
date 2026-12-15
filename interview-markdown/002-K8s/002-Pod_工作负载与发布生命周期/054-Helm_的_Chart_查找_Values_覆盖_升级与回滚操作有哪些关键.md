# Helm 的 Chart 查找、Values 覆盖、升级与回滚操作有哪些关键点？

# 题目：Helm 的 Chart 查找、Values 覆盖、升级与回滚操作有哪些关键点？

## 面试官考察点

- 是否知道如何搜索 Chart（`helm search hub` vs `helm search repo`）的区别和使用场景。
- 能否讲清 values 覆盖的三种方式（-f 文件、--set 单值、--set-file 文件内容）及其优先级。
- 能否在回滚时指定 revision 并解释为什么回滚是幂等的。

## 回答思路

1. Chart 查找：hub（公共Artifact Hub）vs repo（已添加的 repo 本地搜索）。
2. Values 覆盖三种方式及实战建议（文件 > --set 用于结构化值）。
3. 回滚的幂等性和 revision 指定。

## 标准答案

Chart 查找有两个层次的命令。`helm search hub <keyword>` 在 Artifact Hub（公共 Chart 仓库聚合）中搜索——不需要 `helm repo add`，直接面向全球社区，适合"找有没有现成的 Redis/Cassandra/Prometheus Chart"。`helm search repo <keyword>` 在已 `helm repo add` 的本地 repo 列表中搜索——速度快，搜索结果限定在自己信任的仓库。`helm repo list` 查看当前添加了哪些仓库，`helm repo update` 更新本地缓存。

Values 覆盖有三种方式，优先级从低到高。`-f values-prod.yaml`（或 `--values`）：通过外部 YAML 文件覆盖 Chart 的默认 values——适合覆盖大量结构化配置。`--set image.tag=v2,service.port=8080`：命令行单个点覆盖——适合少量值的紧急修改，不适合大量值（易出错、难维护）。`--set-file config.data=./config.ini`：将文件内容作为字符串值注入——适合 ConfigMap from file 场景。优先级：内置 values.yaml < -f 文件 < --set。实践中推荐：大部分环境特定值放 -f 文件中，只在 CI/CD 中需要动态注入的（如 image tag = commit sha）用 --set。不要把所有配置都堆在 --set 参数中——这样"值来自哪里"无法追溯。

升级的关键点：`helm upgrade <release> ./chart -f values-prod.yaml --set image.tag=v2`。Helm 会比较新旧 manifest，通过 K8s API 做差异更新（类似 kubectl apply 的三路合并）。如果资源没有变化则不产生更新。如果升级失败（超时、准入拒绝、--atomic 检测到 Pod 不健康），用 `helm rollback` 恢复。用 `helm upgrade --install` 可以同时处理首次安装和后续升级。

回滚的关键点：`helm rollback <release> [revision]` 将 release 回到指定 revision。不指定 revision 时默认回滚到上一个。回滚是幂等的——多次回滚到同一 revision 产生相同结果。回滚本身创建新 revision（等于回滚目标的 manifest）。`helm rollback --dry-run` 可以预览回滚会改什么。回滚的典型场景：新版本有 bug → 立即回滚到前一个稳定版本。

## 简短回答

Chart 查找：`helm search hub`（Artifact Hub 全社区搜索）vs `helm search repo`（已添加仓库搜索）。Values 覆盖：-f 文件（结构覆盖）< --set 单值（简单覆盖），--set-file 用于文件内容。回滚：`helm rollback <release> [revision]`，回滚创建新 revision（值等于目标 revision），幂等操作。

## 实战场景

生产执行 `helm upgrade myapp ./chart --set replicaCount=0` 的操作错误——把 replicas 从 5 临时改成了 0 但没改回来。用户立即开始报 503。值班员 `helm history myapp` 看到 revision 6 的操作，`helm rollback myapp 5`，10 秒后恢复。教训：在 CI 流程中加 hook 防止 `--set replicaCount=0` 的误操作。

## 常见追问

### 追问 1：`helm search hub` 和 `helm search repo` 的结果不一样正常吗？

正常。hub 是 Artifact Hub 的全量索引（社区贡献的所有 Chart），repo 是你本地添加的特定仓库。hub 找到的 Chart 需要先 `helm repo add <name> <url>` 再 `install`。repo 只有你已经添加的仓库。

### 追问 2：--set 的值如果嵌套很深怎么写？

用点分隔符：`--set controller.service.annotations."service\.beta\.kubernetes\.io/aws-load-balancer-internal"="true"`。嵌套和含特殊字符的 key 需要转义——如果太复杂，用 -f 文件更清晰。

### 追问 3：`helm rollback` 后怎么知道回滚到了哪个版本？

`helm history <release>` 会显示一个新 revision（如 revision=7），其 manifest 等于回滚目标的 revision（如 revision=5）。`helm get values <release>` 显示的是回滚后生效的 values。

## 易错点

- 把 `--set` 的值写在部署脚本里硬编码——某天改了脚本后无法知晓发布时的 values 是什么。应存储在 Git 中，用 -f 引用。
- 升级时忘记加 `-f values-prod.yaml`——Helm 会用 Chart 的默认 values 可能把之前覆盖的配置重置为默认值。
- `helm rollback` 后不做 verify——应该跑 `helm history` + `kubectl get pods` 确认。

## 相关命令 / 配置 / 示例

```bash
# Chart 查找
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update
helm search repo nginx

# Values 覆盖
helm install myapp ./chart -f base.yaml -f prod-overrides.yaml
helm upgrade myapp ./chart --set image.tag=v2.0.1

# 回滚操作
helm history myapp -n prod
helm rollback myapp 5 -n prod
helm rollback myapp -n prod --dry-run   # 预览回滚效果
```
