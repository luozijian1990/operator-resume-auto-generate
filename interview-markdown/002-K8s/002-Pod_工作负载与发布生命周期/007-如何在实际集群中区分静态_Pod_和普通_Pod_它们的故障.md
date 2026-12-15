# 如何在实际集群中区分静态 Pod 和普通 Pod，它们的故障排查思路有何不同？

# 题目：如何在实际集群中区分静态 Pod 和普通 Pod，它们的故障排查思路有何不同？

## 面试官考察点

- 能否用 kubectl 命令手段（ownerReferences、labels、名称模式）快速判断 Pod 类型。
- 是否理解静态 Pod 的故障排查需要 SSH 到对应节点，而不仅仅在 ApiServer 侧操作。
- 能否区分 kubelet 层面故障和镜像 Pod 层面故障的排查路径。

## 回答思路

1. 先讲三条鉴别规则：ownerReferences 类型、命名格式、特定标签。
2. 展开静态 Pod 独有的排查维度：清单文件语法、节点本地日志、kubelet 状态。
3. 对比两类 Pod 在"Pod 起不来"场景下的不同排查入口。

## 标准答案

鉴别静态 Pod 有三条规则，从代码级到肉眼级依次递进。最可靠的是 `kubectl get pod <name> -o jsonpath='{.metadata.ownerReferences[*].kind}'`——静态 Pod 的 ownerReferences.kind 是 `Node`（指向所在节点），普通 Pod 的 ownerReferences.kind 是 `ReplicaSet`、`StatefulSet`、`DaemonSet` 或 `Job`。裸 Pod 没有 ownerReferences。其次是名称模式：静态 Pod 的镜像 Pod 名称总是 `<yaml定义的pod名>-<节点名>`，比如 `etcd-master-1` 说明 etcd 是 master-1 上的静态 Pod。第三是看注解：kubelet 会给镜像 Pod 打上 `kubernetes.io/config.source: file` 注解，表示配置来源是本地文件。

静态 Pod 的排障路径和普通 Pod 有两个关键不同。第一，排障入口不在 ApiServer 而在节点。普通 Pod 创建失败可以先从 ApiServer 侧的 Events 看调度和准入结果，而静态 Pod 如果清单文件语法错误或镜像拉不下来，ApiServer 可能根本没有这个镜像 Pod——kubelet 在成功启动容器后才会创建镜像 Pod。所以排查时必须先 SSH 到目标节点，检查清单文件语法是否正确（`cat xxx.yaml | python3 -c 'import sys,yaml; yaml.safe_load(sys.stdin)'`），然后看 kubelet 日志（`journalctl -u kubelet | grep <pod-name>`）获取容器创建失败的根本原因。第二，修改流程不同。普通 Pod 改 Deployment YAML 然后 apply 就行，静态 Pod 必须改节点上的清单文件——kubelet 检测到文件变化后会重建 Pod。

常见故障模式：清单文件写错了容器名导致 kubelet 解析失败——ApiServer 中不会创建镜像 Pod，表现为"节点上进程没跑但 kubectl 也看不到"。清单文件引用了不存在的 Secret——kubelet 无法创建容器但镜像 Pod 会出现在 ApiServer 中，status 显示 ContainerCreating 且 Events 报 secret 找不到。

## 简短回答

三条鉴别规则：ownerReferences.kind 为 `Node`（静态）vs `ReplicaSet`/`StatefulSet` 等（普通）；名称以 `-<node-name>` 结尾；有 `kubernetes.io/config.source: file` 注解。排障关键不同：静态 Pod 必须先 SSH 到节点检查清单文件语法和 kubelet 日志，仅靠 ApiServer Events 可能看不到任何信息；修改必须改节点上的清单文件而非 ApiServer 对象。

## 实战场景

控制面节点重启后发现 kube-scheduler 没起来。`kubectl get pods -n kube-system | grep scheduler` 没有输出——镜像 Pod 都没有。SSH 到对应控制面节点，`crictl ps | grep scheduler` 也没有容器在跑。检查 `/etc/kubernetes/manifests/kube-scheduler.yaml`，发现文件存在但内容不完整（vim 异常退出留下的 swap 文件覆盖了内容）。从备份恢复 YAML 后 kubelet 自动检测到文件变化，重新启动了 scheduler 容器，镜像 Pod 随即出现在 ApiServer 中。

## 常见追问

### 追问 1：节点上的清单文件被删了但容器还在跑，什么情况？

kubelet 检测到清单文件被删除后应该停止对应的容器。如果容器没停，说明 kubelet 的 inotify 没工作或 kubelet 挂了。检查 kubelet 进程状态和日志。极端情况：kubelet 正常运行但没清理是因为容器运行时（containerd）和 kubelet 的通信出问题——kubelet 发出了 StopContainer 但 CRI 没执行。

### 追问 2：静态 Pod 的镜像 Pod 可以和普通 Pod 一样用 `kubectl logs` 看日志吗？

可以。只要镜像 Pod 在 ApiServer 中存在，`kubectl logs` 会转发到对应节点 kubelet，kubelet 再通过 CRI 获取容器日志。日志流和普通 Pod 完全一样，因为最终都是从容器的 stdout/stderr 读。区别在于如果容器还没创建成功，镜像 Pod 不存在的场合，你根本没法用 kubectl logs。

### 追问 3：静态 Pod 能做滚动更新吗？

不能。静态 Pod 没有控制器管理版本，没有 ReplicaSet 提供新旧版本切换。更新方式就是改清单文件，kubelet 检测到变化后销毁旧容器、创建新容器——本质上是单节点的重建，不是滚动。控制面组件的升级需要借助 kubeadm 这类工具协调多节点上的静态 Pod 更新顺序。

## 易错点

- 看不到镜像 Pod 就以为 Pod 不存在——可能是清单文件写错了导致 kubelet 没创建成功，必须去节点上看 kubelet 日志。
- 试图 kubeclt edit 或 delete 静态 Pod——镜像 Pod 不能用来控制实体的生命周期。
- 忘记控制面组件的排障需要节点权限——`kubectl` 依赖 apiserver，当 apiserver 本身挂了时，必须用 `crictl` 和 `journalctl`。

## 相关命令 / 配置 / 示例

```bash
# 三条鉴别规则
kubectl get pod <name> -o jsonpath='{.metadata.ownerReferences[0].kind}{"\n"}'
kubectl get pod <name> -o jsonpath='{.metadata.annotations}{"\n"}' | grep config.source
kubectl get pod <name> -o yaml | grep -E 'ownerReferences|config.source'

# SSH 到节点排查静态 Pod
ssh <node>
journalctl -u kubelet --since "10 min ago" | grep -i <pod-name>
crictl ps -a | grep <pod-name>
cat /etc/kubernetes/manifests/<pod>.yaml | python3 -c 'import sys,yaml; yaml.safe_load(sys.stdin)'
# 检查清单文件是否有语法错误

# 回 Apiserver 侧查看镜像 Pod
kubectl describe pod <mirror-pod> -n kube-system | tail -30
```
