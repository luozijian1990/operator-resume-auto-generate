# CRD 的使用场景、Operator 选型和 Kubernetes 扩展模式应该怎么系统复盘？

# 题目：CRD 的使用场景、Operator 选型和 Kubernetes 扩展模式应该怎么系统复盘？

## 面试官考察点

- 能否把 K8s 的扩展体系从轻到重系统梳理：标签/注解 → ConfigMap/Secret → CRD → Operator → 聚合 API。
- 是否理解 CRD 的使用场景分类：配置抽象、应用自动化的快捷入口、Operator 的语言基础。
- 能否讲出一个完整的 Operator 从构思到开发到上线的决策流程。

## 回答思路

1. K8s 扩展模式层次：五层从简单到复杂逐一讲解。
2. CRD 的三大使用场景各自举例。
3. Operator 开发的完整流程总结。

## 标准答案

Kubernetes 的扩展体系是一个从轻到重的梯级，每种选择对应不同的复杂度和灵活度权衡。

第一层：标签（Labels）和注解（Annotations）——最轻量的扩展。标签用于对象分组和选择（如 `env: prod`、`version: v2`），是基础的元数据。注解用于附加非标识性信息（如 `kubectl.kubernetes.io/last-applied-configuration`）。不需要任何 CRD 或控制器，原生支持。

第二层：ConfigMap 和 Secret——应用配置的外部化。将配置从容器镜像中分离出来，通过环境变量或 volume 挂载注入。SDK 层：ConfigMap 变更不会自动触发 Pod 重启（除非额外工具，如 Reloader）。

第三层：CRD（CustomResourceDefinition）——扩展 K8s 本身的资源类型。这层有两种使用模式。模式 A——纯数据存储：CRD 只用来"存配置"（类似 ConfigMap 但有 schema 校验和结构）。模式 B——Operator 的语言基础：CRD 为 Operator 提供声明接口——用户通过 kubectl apply CR 来表达"我要什么"，Operator 的 Controller 读 CR 执行运维操作。

第四层：Operator（CRD + Custom Controller）——把运维知识编码为自动化程序。选择了 Operator 意味着选择了"需要持续 reconcile loop"而不是"一次性安装"。Operator 适合：需要管理有状态应用全生命周期（安装、升级、备份、故障恢复）的复杂场景。不适合：简单的配置管理或一次性部署。

第五层：聚合 API（Aggregated API Server）——通过 API Aggregation Layer 扩展 K8s API。这比 CRD 更强大——你可以实现自己的 API Server（带自定义存储、认证、审计），与 K8s 原生 API 无缝衔接。适合需要高级 API 语义的场景（如 metrics-server 实现 `kubectl top`）。绝大多数场景 CRD + Controller 就足够，聚合 API 只有在需要自定义 API 逻辑（非标准 CRUD）时才考虑。

完整的 Operator 开发流程总结。第一步：领域建模——画出该应用的状态机（创建中、运行中、升级中、故障切换中、备份中……），定义每个操作的步骤序列。第二步：CRD 定义——确定 GVK、spec 字段（用户填什么）、status 字段（Controller 汇报什么）、版本规划。第三步：Controller 实现——选择工具（Go 最常用），实现 reconcile loop：输入是 CR spec + K8s 当前状态 + 外部系统状态 → 输出是调谐操作 + status 更新。第四步：添加 finalizer 处理清理逻辑。第五步：RBAC 和安全性——Controller 的 ServiceAccount 需要最小必要权限。第六步：测试——envtest 单元测试 + 真实集群集成测试 + 故障注入验证。第七步：打包和分发——用 OLM + CSV 打包，通过 OperatorHub 或私有 Catalog 分发。第八步：升级策略——定义新的 CSV 版本、升级路径、升级时对集群中 CR 实例的影响。

## 简短回答

扩展体系五层：标签/注解（最轻量）→ ConfigMap/Secret（配置外化）→ CRD（新资源类型，纯存储或 Operator 基础）→ Operator（CRD+Controller，运维自动化）→ 聚合 API（自定义 API Server）。CRD 三大场景：配置 schema 化（如 Kyverno Policy）、快捷入口（一行 kubectl 建集群）、Operator 底座。Operator 开发流程：领域建模 → CRD 定义 → Controller reconcile loop 实现 → finalizer + RBAC → 测试 → OLM 打包分发。

## 实战场景

某团队评估要不要给 Elasticsearch 集群写 Operator。决策过程：当前用 Helm Chart 部署，但升级时经常需要手动调整节点顺序、设置集群配置、处理滚动重启中分片恢复的问题——这些是 Helm 做不了的。选择写一个 Go Operator：CRD spec 包含节点数、版本、存储配置、JVM 选项等；Controller 将 ES 运维经验（升级时先 disable shard allocation、节点按顺序重启、等集群健康变 green 再继续下一个节点）翻译成 reconcile 操作。部署后 ES 集群的扩缩容从原来的 2 小时手动操作变为 15 分钟自动完成。验证了 Operator 模式在有状态应用管理中的价值。

## 常见追问

### 追问 1：CRD 和聚合 API 怎么选？

如果需要自定义 CRUD 逻辑（如对不同 namespace 的同一操作有不同的鉴权规则）→ 聚合 API。如果是"CR 作为数据结构，Controller 来驱动"→ CRD 足够。现实中 95% 的扩展需求用 CRD 就够了，聚合 API 只在 K8s 原生项目（如 metrics-server、service-catalog）中出现。

### 追问 2：Operator 写错了导致 Pod 被循环创建/删除怎么紧急停止？

最快速的方式：`kubectl scale deploy <operator-deploy> --replicas=0`——停止 Controller。然后手动处理陷入循环的资源（删除错误状态下的 CR、清理混乱的 Pod）。待修复 Operator 代码后重新 scale up。如果 Controller 是通过 OLM 管理的，可能需要暂停 Subscription 而非直接 scale。

### 追问 3：怎么判断"该不该写 Operator"？

三个问题自我检测：(1) 这个应用是否需要 Day 2 操作（升级、备份、扩缩、故障转移）？(2) 这些操作能否用脚本标准化描述？(3) 团队是否有 Go 编码和维护能力？如果三个都是"是"——写 Operator。如果只是"想用 kubectl 管理一些自定义配置"——CRD 就够了。如果"有 Helm Chart 已够用且不需要升级过程中的特殊处理"——继续用 Helm。

## 易错点

- 在 CRD 中定义了 spec 但没有定义 status——Controller 无法汇报状态，用户看不到 CR 是否成功应用。
- 把 Operator 的 Deployment 资源和它管理的业务 Pod 放在同一命名空间——Operator 升级或重启时不影响已运行的业务 Pod。
- 写 Operator 时忽略了幂等性——reconcile 会被重复调用，任何操作的多次重放应该是安全的。

## 相关命令 / 配置 / 示例

```bash
# K8s 扩展体系完整查探
kubectl api-resources | wc -l              # 集群中有多少 API 资源类型（含 CRD）
kubectl get crd | wc -l                    # 其中有多少是 CRD
kubectl get pods -A | grep operator        # 找集群中运行的 Operator Pod
kubectl get clusterserviceversion -A       # OLM 管理的 Operator 列表

# 查看 CRD 层级关系
kubectl get crd -o custom-columns='NAME:.metadata.name,GROUP:.spec.group,KIND:.spec.names.kind,SCOPE:.spec.scope'

# Operator 紧急停止
kubectl scale deploy <operator-deploy> --replicas=0 -n <ns>
# 排查问题
kubectl logs deploy/<operator-deploy> --tail=200
# 修复后恢复
kubectl scale deploy <operator-deploy> --replicas=1 -n <ns>
```

```yaml
# Operator 的 RBAC 最小权限示例（ClusterRole）
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: mydb-operator
rules:
  - apiGroups: ["database.example.com"]
    resources: ["mydbs", "mydbs/status"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: ["apps"]
    resources: ["statefulsets"]
    verbs: ["get", "list", "watch", "create", "update", "delete"]
  - apiGroups: [""]
    resources: ["pods", "services", "configmaps"]
    verbs: ["get", "list", "watch", "create", "update", "delete"]
```
