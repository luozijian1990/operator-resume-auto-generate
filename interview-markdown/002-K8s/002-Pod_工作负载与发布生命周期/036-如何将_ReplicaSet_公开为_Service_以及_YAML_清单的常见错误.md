# 如何将 ReplicaSet 公开为 Service，以及 YAML 清单的常见错误怎么排查修复？

# 题目：如何将 ReplicaSet 公开为 Service，以及 YAML 清单的常见错误怎么排查修复？

## 面试官考察点

- 能否用 `kubectl expose rs` 创建 Service，理解 Service 类型（ClusterIP/NodePort/LoadBalancer）的选择依据。
- 能否识别 YAML 中 kind 拼写错误（如 ReplicaCet 写成了错字）和 selector-labels 不一致。
- 是否理解为什么 apiVersion 的选择很重要——apps/v1 vs extensions/v1beta1。

## 回答思路

1. expose rs 命令的核心参数和生成的 Service 对象结构。
2. YAML 常见错误清单和快速定位方法。
3. apiVersion 的演进历史和当前应用的版本选择。

## 标准答案

将 RS 公开为 Service 的最快方式是 `kubectl expose rs <rs-name> --name=<svc-name> --port=<service-port> --target-port=<container-port> --type=<type>`。这个命令会创建一个 Service 对象，selector 自动从 RS 的 selector 复制过来，port 映射设置 Service 端口和 targetPort。如果不指定 `--type`，默认 ClusterIP（集群内可访问）。生产上对外暴露用 `--type=NodePort` 或 `--type=LoadBalancer`。

关键细节：expose rs 创建的 Service 直接绑定 RS 的 selector——如果这个 RS 是 Deployment 滚动更新中创建的新 RS，滚动完成后旧 RS 被缩为 0 删掉，新 RS 的 selector 可能和旧 RS 不同，Service 就断了。这就是为什么推荐 expose 对象是 Deployment 而非 RS。

YAML 清单的常见错误分为物理错误和逻辑错误。物理错误：`kind: ReplicaCet`（拼写错误）、`apiVersion: extensions/v1beta1`（已弃用的 API 版本，1.16+ 不再可用，必须用 `apps/v1`）、`spec.replicas: "3"`（写成了字符串而非数字，YAML 解析器可能不会报错但 ApiServer 会拒）。这些错误在 `kubectl apply --dry-run=server` 时会被发现。

逻辑错误：selector 和 template labels 不匹配（如 selector 写 `tier: cache` 但 template labels 写 `tier: cachy`）——ApiServer 不报错但运行时行为异常。排查这类错误最有效的方法是 `kubectl get rs <name> -o yaml | diff - <(kubectl apply -f rs.yaml --dry-run=client -o yaml)`——对比集群中存在的对象和你的 YAML 渲染结果。

apiVersion 的演进：RS 最初在 `extensions/v1beta1`，1.8 移到 `apps/v1beta2`，1.9 开始 GA 为 `apps/v1`。1.16 移除了旧版本。当前（1.22+）唯一支持的是 `apps/v1`。写 YAML 时务必用 `apps/v1`。可以用 `kubectl api-resources | grep replicaset` 查看当前集群支持的版本。

## 简短回答

`kubectl expose rs <name> --port=80 --target-port=8080 --type=ClusterIP` 创建 Service，selector 自动取 RS selector。推荐 expose Deployment 而非 RS（因 RS 可能在滚动更新中被替换）。YAML 常见错误：kind 拼写（如 ReplicaCet）、apiVersion 用废弃版本（extensions/v1beta1）、selector 和 template labels 不一致。用 `--dry-run=server` 校验物理错误，用 diff 检查逻辑一致性。

## 实战场景

生产 YAML 中 RS 的 kind 写成了 `ReplicaCet`（末尾少个 s），apply 报错 `no matches for kind "ReplicaCet"`。修复后 apply 成功。但随后发现新 RS 一直不创建 Pod——selector 是 `tier: cache`，template labels 复制粘贴时没改干净留了 `tier: cachy`。selector 匹配不到 Pod，RS Controller 认为 current=0，开始创建 Pod，但创建的 Pod 仍带 `tier: cachy` 标签……死循环。正确修复：对齐 selector 和 template labels 后重新 apply。

## 常见追问

### 追问 1：`kubectl expose rs` 创建的 Service 端口是怎么映射的？

`--port` 是 Service 的监听端口（集群内其他 Pod 访问用的端口），`--target-port` 是容器的端口（Service 把流量转到容器的这个端口）。如果不指定 `--target-port`，默认等于 `--port`。如果 RS 的 template 中没有声明 containerPort，expose 也能创建 Service，但 targetPort 需要显式指定。

### 追问 2：expose 后的 Service 怎么对外暴露？

ClusterIP 只在集群内可访问（Pod 间、Node 上通过 ClusterIP 访问）。NodePort 在每个 Node 上开一个高端口（30000-32767）转发到 Service，外部通过 `<NodeIP>:<NodePort>` 可达。LoadBalancer 调用云厂商 API 创建外部 LB，自动分配公网 IP。Ingress 是七层路由（HTTP Host/Path 匹配到不同 Service），和 expose 无关——expose 只创建 Service，不创建 Ingress。

### 追问 3：怎么删除 expose 创建的 Service 不影响 RS 和 Pod？

`kubectl delete svc <name>` 只删 Service，对 RS 和 Pod 零影响。它们之间的关联是松散耦合的——Service 只是"看"Pod labels 决定路由，不持有对 Pod 的生命周期控制。

## 易错点

- 用废弃的 apiVersion `extensions/v1beta1`——直接 apply 报错，1.16+ 不支持。
- expose 时 `--port` 和 `--target-port` 搞反——`--port` 是 Service 端口，`--target-port` 是容器端口。
- expose RS 后 RS 被替换，Service 指向失效——排查时发现 Endpoints 突然为空。

## 相关命令 / 配置 / 示例

```bash
# 将 RS 公开为不同类型 Service
kubectl expose rs web-rs --name=web-svc --port=80 --target-port=8080 --type=ClusterIP
kubectl expose rs web-rs --name=web-nodeport --port=80 --target-port=8080 --type=NodePort
kubectl expose rs web-rs --name=web-lb --port=80 --target-port=8080 --type=LoadBalancer

# YAML 校验
kubectl apply -f rs.yaml --dry-run=server      # 服务端校验
kubectl api-resources | grep -i replicaset      # 查支持的 apiVersion

# Service 验证
kubectl get svc web-svc -o yaml | grep -A5 "spec:"
kubectl get endpoints web-svc
```
