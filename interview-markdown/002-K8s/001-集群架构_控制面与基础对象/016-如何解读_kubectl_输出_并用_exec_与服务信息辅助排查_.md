# 如何解读 kubectl 输出，并用 exec 与服务信息辅助排查？

# 题目：如何解读 kubectl 输出，并用 exec 与服务信息辅助排查？

## 面试官考察点

- 能否把 kubectl 输出的列（READY、STATUS、RESTARTS）对应到具体机制。
- 是否会用 Service/Endpoints 排查"服务不通"。
- 能否用 exec 进容器做最后一公里验证。

## 回答思路

1. 先把 get pods 的关键列对应到探针和重启机制。
2. 再用 Service→Endpoints→selector 链路排服务不通。
3. 最后用 exec 验证容器内监听，给出固定排查顺序。

## 标准答案

解读输出的关键是把列含义和对象机制对上。`kubectl get pods` 里 READY 反映就绪探针（readinessProbe）是否通过——比如配了 `tcpSocket: 2017` 的就绪探针，容器起来后要能连上该端口，Pod 才被标 Ready 并被 Service 纳入转发；RESTARTS 增长通常是存活探针（livenessProbe）失败触发重启。排"服务不通"要看服务信息：Service 靠 selector 匹配 Pod 标签生成 Endpoints 才能转发，`kubectl get svc,endpoints` 若 Endpoints 为空，多是 selector 不匹配或 Pod 没 Ready。确认链路后用 `kubectl exec` 进容器验证端口监听。顺序：Ready（探针）→ Endpoints（selector）→ 容器内监听（exec）。

再补充几个常见列和命令的解读。STATUS 是 Pod 阶段加细化原因：Running/Pending/Succeeded/Failed 是 phase，而 ContainerCreating、ImagePullBackOff、CrashLoopBackOff 是更细的状态——CrashLoopBackOff 表示容器反复启动失败被退避重启，要去看容器日志和 RESTARTS。`kubectl describe pod` 底部的 Events 是排障金矿，调度失败、拉镜像失败、挂卷失败都在那里。`kubectl apply -f` 跑一个 manifest 时，对已存在对象做的是差异更新（patch 到期望状态），对不存在的则创建，这就是声明式的"对齐到期望"。exec 用法上要注意多容器 Pod 得 `-c <容器名>` 指定，镜像可能没有 bash 要退而用 sh 或 ephemeral debug 容器。

## 简短回答

READY 看就绪探针是否通过，RESTARTS 增长多是存活探针失败重启，STATUS 里 CrashLoopBackOff/ImagePullBackOff 指向具体故障。排服务不通：`kubectl get svc,endpoints`，Endpoints 为空多半是 selector 不匹配或 Pod 没 Ready。确认后用 `kubectl exec` 进容器验证端口监听。固定顺序：Ready（探针）→ Endpoints（selector）→ 容器内监听（exec）。describe 的 Events 是排障第一线索。

## 实战场景

业务反馈调用某服务 502。按顺序排：`kubectl get pods` 看目标 Pod 是否全 READY（发现有 0/1）；`kubectl get endpoints <svc>` 发现后端为空，正是因为 Pod 没 Ready 没被纳入；`kubectl describe pod` 看到就绪探针失败；`kubectl exec` 进容器 `curl localhost:<port>` 发现应用根本没监听该端口——最终定位是应用配置端口和探针/Service 端口不一致。

## 常见追问

### 追问 1：Endpoints（或 EndpointSlice）为空有哪些原因？

最常见三种：Service 的 selector 和 Pod labels 不匹配；Pod 存在但没 Ready（就绪探针没过，不会被纳入）；Service 端口和 Pod 容器端口/名字对不上。新版本里后端由 EndpointSlice 承载、Endpoints 作为兼容存在，排查两者都可看。

### 追问 2：readiness 和 liveness 探针失败后果有何不同？

readiness 失败：Pod 被标记 NotReady，从 Service 后端摘除，不再接收流量，但容器不重启——用于"暂时不能服务"。liveness 失败：kubelet 认为容器卡死，直接重启容器，体现为 RESTARTS 增长——用于"进程假死需重启自愈"。

### 追问 3：exec 进容器和 SSH 到节点有什么区别？

exec 通过 API Server 转发到 kubelet，再进目标容器，受 RBAC（pods/exec 权限）和审计约束，只能看到容器视角。SSH 是节点级操作，权限和审计走另一套，能看到整台机器。exec 是 K8s 原生、更安全可控的排障入口。

## 易错点

- 看到 0/1 READY 只重启 Pod，不去查探针配置。
- 服务不通只看 Pod，不看 Service/Endpoints 的 selector 匹配。
- 在多容器 Pod 上 exec 不加 `-c` 指定容器，进错容器。

## 相关命令 / 配置 / 示例

```bash
kubectl get pods -o wide                     # READY/STATUS/RESTARTS/NODE
kubectl describe pod <pod>                    # 底部 Events 是首要线索
kubectl get svc,endpoints <svc>               # 后端是否为空
kubectl get endpointslices -l kubernetes.io/service-name=<svc>
kubectl exec -it <pod> -c <container> -- sh -c 'ss -ltnp || netstat -ltnp'
```
