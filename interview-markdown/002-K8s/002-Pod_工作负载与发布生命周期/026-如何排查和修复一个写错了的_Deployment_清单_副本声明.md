# 如何排查和修复一个写错了的 Deployment 清单？副本声明有哪些常见错误？

# 题目：如何排查和修复一个写错了的 Deployment 清单？副本声明有哪些常见错误？

## 面试官考察点

- 能否快速识别 YAML 中的结构性错误（kind 写错、selector 不匹配、apiVersion 不兼容）。
- 是否知道 Deployment selector 不可变这一关键限制——写错了不能 edit，只能删了重建。
- 能否从 `kubectl apply` 的错误信息或 Events 中定位到 YAML 中具体哪一行有问题。

## 回答思路

1. 先梳理 YAML 常见错误的分类：语法错误、schema 校验错误、逻辑错误（selector 与 labels 不匹配）、版本错误。
2. 每种给出错误信息和排查命令。
3. 重点讲 selector 不可变这一点——为什么错了只能重建，以及重建的正确做法。

## 标准答案

Deployment YAML 清单的常见错误可以分为四类，各有不同的排查手段。

第一类，语法和 kind 错误。`kind: Deploy` 写成了 `kind: Deploy`（少了个 ment）或 apiVersion 写成了不支持的版本（如 `apps/v2`）。ApiServer 的 schema 校验会直接拒绝——`kubectl apply` 报告明确的错误信息：`error: unable to recognize "deploy.yaml": no matches for kind "Deploy" in version "apps/v1"`。这种错误立即可见，不会产生任何对象。

第二类，selector 和 template labels 不匹配。这是最隐蔽的错误——ApiServer 不会拒绝，对象正常创建，但后续行为异常比如滚动更新创建的新 Pod 永远不会被旧 RS 选中。`kubectl create deployment` 命令行帮你自动对齐了 selector 和 labels，但手写 YAML 时经常抄错。排查：`kubectl get deploy <name> -o jsonpath='{.spec.selector.matchLabels}'` 和 `kubectl get deploy <name> -o jsonpath='{.spec.template.metadata.labels}'` 对比是否一致。

第三类，selector 不可变的陷阱。Deployment 一旦创建，`spec.selector.matchLabels` 就不能修改——这是 ApiServer 硬约束。如果你发现 selector 写错了（比如它永远选不中应该选的 Pod），不能 edit 修正，必须删除重建。但删除之前要考虑：删除 Deployment 会级联删除其管理的 Pod。如果这些 Pod 正在服务流量，直接删会导致中断。正确做法是：如果是新创建的 Deployment 还没流量，直接删了重建；如果已有流量，使用 `--cascade=orphan` 删 Deployment 保留 Pod，再创建新 Deployment 让它的 selector 匹配这些 Pod——但这样操作复杂且不稳定，建议用 Service 层面的流量切换做蓝绿部署来规避。

第四类，不合理的字段配置。比如把有状态应用配成 `strategy.type: RollingUpdate`（应该考虑 Recreate 的可能）；`replicas: 0` 忘了改；`minReadySeconds: 0` 导致新 Pod 一 Ready 就继续滚动不给你观察窗口；resource request 比 limit 大（resource request <= limit 是硬约束，但 limit 可以不设）。

## 简短回答

四类错误：语法/kind/apiVersion 错 → ApiServer 直接拒，错误信息明确；selector 和 template labels 不匹配 → 对象创建成功但行为异常，用 `-o yaml` 对比两者；selector 写错不能 edit → 必须删除重建（注意级联影响）；不合理配置（replicas=0、minReadySeconds=0 等）→ 通过 `kubectl explain` 检查字段语义。

## 实战场景

Deployment YAML 中 `matchLabels` 写了 `app: nginx`，但 `template.metadata.labels` 写了 `app: ngnix`（拼写错误）。apply 后 Deployment 和 RS 都创建成功，Pod 也跑起来了——因为 RS 创建 Pod 时用的是 template 里的 labels（含拼写错误）。但 `kubectl get pods -l app=nginx` 找不到任何 Pod。更严重的是，后续滚动更新时新 RS 的 Pod 也带拼写错误的标签，selector 永远选不中任何 Pod——Deployment 一直认为当前副本数为 0，不断尝试新建。排查发现 DESIRED=3 但 CURRENT 一直为 0，describe RS 的 Pod Status 也是 0。最终通过对比 selector 和 template labels 发现拼写不一致，删了重建修正。

## 常见追问

### 追问 1：为什么 Deployment 的 selector 创建后不可修改？

因为 Deployment 的版本管理依赖 selector 来关联 RS。如果 selector 中途变化，已存在的旧 RS 的 Pod 可能不再匹配新 selector——Deployment Controller 无法判断这些 Pod 是否还属于自己。K8s 的设计选择是"宁可让用户删了重建，也不允许中途改变 selector 引入不可逆的混乱状态"。StatefulSet 同样有这个限制。`kubectl apply` 时如果只改了 selector，ApiServer 会报 `field is immutable` 错误。

### 追问 2：`kubectl apply --dry-run=server` 能发现 selector 和 labels 不匹配的问题吗？

不能。selector 和 labels 是逻辑关系，ApiServer 的 schema 校验不检查"selector 是否能选中 template 的标签"。`--dry-run=server` 只校验字段合法性（apiVersion、kind、字段名是否正确）和准入控制，不校验逻辑一致性。这就是为什么这种错误在生产中容易漏过去。

### 追问 3：如果要修复 Deployment 的 selector，但又不想丢 Pod 产生的数据怎么办？

如果 Pod 无状态或数据已持久化到独立 PVC，删除 Deployment 重建即可——Pod 重新产生。如果 Pod 有必须保留的状态，先 `kubectl delete deploy <name> --cascade=orphan`，Pod 保留；然后创建新 Deployment，手写 selector 精确匹配这些 Pod 的现有 labels；待新 Deployment 接管后，再逐个滚动更新 Pod 让 labels 对齐新的命名规范。

## 易错点

- `kind` 写成了 `Deploy` 或 `deployment`（大小写——`Deployment` 正确，首字母大写的驼峰）。
- 在 YAML 中同时在 `selector` 和 `template.metadata` 里写 labels，但只更新了其中一个导致不一致。
- 使用不存在的 apiVersion——可用 `kubectl api-versions | grep apps` 查看集群支持的版本。

## 相关命令 / 配置 / 示例

```bash
# 排查 YAML 错误
kubectl apply -f deploy.yaml --dry-run=server    # 服务端校验
kubectl explain deployment.spec                  # 查看字段文档

# 检查 selector 和 labels 一致性
kubectl get deploy <name> -o jsonpath='selector: {.spec.selector.matchLabels}{"\n"}labels: {.spec.template.metadata.labels}{"\n"}'

# 查看 Deployment 是否识别到 Pod
kubectl get rs -l app=<name>
kubectl describe deploy <name> | grep -A5 "Replicas:"

# 删除并重建（保留 Pod）
kubectl delete deploy <name> --cascade=orphan
kubectl create deploy <name> --image=<img> --dry-run=client -o yaml > fixed-deploy.yaml
# 编辑 fixed-deploy.yaml 使 selector 匹配已有 Pod labels
kubectl apply -f fixed-deploy.yaml
```
