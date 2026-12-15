# Kubernetes 各组件如何通过 API Server 通信，kubectl exec 又走哪条链路？

# 题目：Kubernetes 各组件如何通过 API Server 通信，kubectl exec 又走哪条链路？

## 面试官考察点

- 是否理解所有组件通过 API Server 的 list-watch 机制协作，而非直接 RPC。
- 能否说清 list-watch 的工作方式和它为何高效。
- 能否把 exec 这种"流式代理"链路和普通对象读写区分开。

## 回答思路

1. 讲组件间通信的统一模式：API Server 为中枢的 list-watch。
2. 解释 list-watch 比轮询好在哪。
3. 单独讲 exec/logs/port-forward 这类流式代理与对象 CRUD 的不同。

## 标准答案

K8s 各模块和 API Server 的通信统一走 list-watch 机制，API Server 是唯一中枢，组件之间从不直接互相调用。模式是：组件先 list 一次拿到某类对象的全量快照和当前 resourceVersion，然后从这个版本号开始 watch，API Server 通过长连接把后续的增量变更（增、删、改事件）持续推给它。比如 scheduler watch 未绑定的 Pod、kubelet watch 绑定到本节点的 Pod、controller-manager 里各控制器 watch 各自负责的对象。每个组件只关心自己那部分，收到事件就触发本地逻辑（调度、起容器、调谐），处理结果再写回 API Server，又成为别人 watch 到的事件。

list-watch 比轮询高效得多。轮询要周期性全量拉取、延迟高且浪费带宽；list-watch 只在初次 list 全量，之后只推增量，近实时、低开销。配合断线后用 resourceVersion 续传，避免漏事件;客户端侧通常还有 informer + 本地缓存（store/indexer）减少对 API Server 的直接读压。这套机制是 K8s 能横向扩展组件、且让自定义控制器用同样方式接入的基础。

kubectl exec 走的是另一条链路，不是对象 CRUD，而是流式代理。它请求 API Server 的 `pods/exec` 子资源，API Server 认证鉴权审计后，把连接代理转发到目标节点的 kubelet，kubelet 经 CRI 在容器内开进程，stdin/stdout/stderr 通过 SPDY/WebSocket 这类流式协议双向转发回来。logs（流式）、port-forward 也是类似的"API Server 代理到 kubelet/容器"的流式链路。要点是：普通对象读写是"改 etcd 里的状态 + list-watch 扩散"，而 exec/logs/port-forward 是"API Server 当代理打通一条到容器的实时通道"，两类链路机制不同。

## 简短回答

组件间不直接通信，统一走 API Server 的 list-watch：先 list 全量拿到 resourceVersion，再 watch 增量事件，近实时低开销，断线靠 resourceVersion 续传，客户端用 informer + 本地缓存减压。处理结果写回 API Server 又成为别人 watch 的事件。exec 走的是另一类——流式代理：请求 pods/exec 子资源，API Server 认证鉴权后代理到节点 kubelet，kubelet 经 CRI 进容器，用 SPDY/WebSocket 双向转发 IO。logs、port-forward 同理。

## 实战场景

排查一个自定义控制器"不响应资源变化"。按 list-watch 模型想：要么它的 watch 连接断了没重连、要么 informer 缓存没同步、要么 RBAC 没给 watch 权限导致 list-watch 起不来。最终发现是 ServiceAccount 缺 watch 权限，`kubectl auth can-i watch <资源>` 一测就定位了——理解通信机制让排障有的放矢。

## 常见追问

### 追问 1：list-watch 比定时轮询好在哪？

轮询周期性全量拉，延迟取决于周期、还浪费带宽和 API Server CPU。list-watch 只首次全量、之后服务端推增量，近实时且开销小，能支撑成千上万对象的集群规模。这是 K8s 控制循环高效的关键。

### 追问 2：watch 连接断了会漏事件吗？

不会无脑漏。客户端记着上次的 resourceVersion，断线重连后从该版本继续 watch；若版本太旧已被 etcd 压缩，会收到 410 Gone，客户端就重新 list 一次再 watch（relist）。informer 框架自动处理这套，保证最终一致。

### 追问 3：exec 和普通 get/apply 的链路本质区别是什么？

get/apply 是对 etcd 中对象状态的读写，靠 list-watch 把变化扩散给关心的组件，是异步、状态驱动的。exec/logs/port-forward 是 API Server 作为代理，临时打通一条到节点 kubelet 再到容器的实时双向流，不改 etcd 状态，是同步、连接驱动的。

## 易错点

- 以为组件之间直接 RPC 调用，忽略 API Server 中枢和 list-watch。
- 把 exec/logs 当成普通对象读写，混淆流式代理和状态 CRUD。
- 忽略自定义控制器需要 watch 权限，导致 list-watch 起不来。

## 相关命令 / 配置 / 示例

```bash
# 观察 watch 事件流（本质就是 list-watch 的体现）
kubectl get pods -w
kubectl get events -A -w
# 校验 list-watch 所需权限
kubectl auth can-i watch pods -n default
# exec/logs/port-forward 三类流式代理
kubectl logs -f <pod>
kubectl port-forward pod/<pod> 8080:80
```
