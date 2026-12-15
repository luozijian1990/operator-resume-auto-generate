# Worker 节点如何加入集群，架构图里应重点说明哪些组件？

# 题目：Worker 节点如何加入集群，架构图里应重点说明哪些组件？

## 面试官考察点

- 能否描述 worker 节点加入集群的完整过程（含 bootstrap 和证书）。
- 是否理解 kubelet 在节点注册中的核心角色。
- 能否说出加入失败时该看哪些点。

## 回答思路

1. 讲节点加入的步骤：装组件→拿凭证→注册→被调度。
2. 突出 kubelet 的注册和心跳职责。
3. 给出加入失败的常见原因和排查方向。

## 标准答案

以 kubeadm 流程为例讲 worker 加入。前提是节点装好容器运行时和 kubelet、kubeadm、kubectl。加入命令形如 `kubeadm join <apiserver>:6443 --token <token> --discovery-token-ca-cert-hash sha256:<hash>`。这里两个参数解决信任问题：token 是 bootstrap token，让节点能向 API Server 证明"我是被允许加入的"；ca-cert-hash 让节点验证"我连的确实是真集群的 API Server，没被中间人劫持"。

加入过程大致是：kubelet 先用 bootstrap token 通过 TLS Bootstrap 机制向 API Server 申请一份属于自己的客户端证书（kubelet 客户端证书），拿到正式身份后，向 API Server 注册一个 Node 对象，把自己的容量（CPU/内存）、地址、运行时信息等上报上去。注册成功后，scheduler 就能往这个节点派 Pod，kubelet 开始 watch 属于自己的 Pod 并干活，同时定期通过 Lease 对象发送心跳维持 Ready 状态。CNI 插件在节点上就绪后，Pod 才能拿到 IP、跨节点通信。

架构图里该重点标的组件：API Server（注册入口）、kubelet（节点代理，注册和心跳的发起者）、容器运行时（跑容器）、kube-proxy（Service 转发）、CNI（Pod 网络）。加入失败常见原因：token 过期（bootstrap token 默认 24 小时有效，过期要 `kubeadm token create` 重建）、节点与 API Server 网络/防火墙不通（6443 端口）、时间不同步导致证书校验失败、CA hash 写错、运行时未就绪或 CNI 没装导致节点 NotReady。

## 简短回答

worker 加入：装好运行时和 kubelet，用 `kubeadm join` 带 bootstrap token 和 CA hash。kubelet 通过 TLS Bootstrap 申请自己的客户端证书，向 API Server 注册 Node 对象、上报容量，之后接收调度并用 Lease 发心跳。架构图重点标 API Server、kubelet、运行时、kube-proxy、CNI。失败多因 token 过期、网络不通、时间不同步或 CNI 未就绪。

## 实战场景

执行 join 报 token 过期。在控制面 `kubeadm token create --print-join-command` 生成新的完整 join 命令再跑。如果 join 成功但节点一直 NotReady，多半是 CNI 没装好——`kubectl describe node` 会看到 `NetworkPluginNotReady` 之类的提示，装好对应 CNI（如 Calico/Flannel）后节点转 Ready。

## 常见追问

### 追问 1：bootstrap token 和 kubelet 客户端证书是什么关系？

bootstrap token 是一次性的"入场券"，仅用于初次申请正式证书。kubelet 拿它走 TLS Bootstrap 申请到长期的客户端证书后，后续就用证书认证，不再依赖 token。token 短期有效正是出于安全考虑。

### 追问 2：节点 NotReady 该从哪查起？

依次看：kubelet 服务是否运行（`systemctl status kubelet`）、节点与 API Server 连通性、容器运行时是否正常、CNI 是否就绪、磁盘/内存是否有压力（disk/memory pressure）。`kubectl describe node` 的 Conditions 和 events 是首要线索。

### 追问 3：kubelet 的作用一句话怎么概括？

kubelet 是每个节点上的代理，负责向 API Server 注册节点、watch 分到本节点的 Pod、调用 CRI 创建并看护容器、执行探针、上报 Pod 和节点状态、发送心跳。它是节点侧唯一直接对 Pod 负责的组件。

## 易错点

- 漏掉 TLS Bootstrap / 证书申请环节，把加入说成"装个 kubelet 就行"。
- 忘了 bootstrap token 有有效期，过期不知道重建。
- join 成功就以为完事，忽略 CNI 未装导致的 NotReady。

## 相关命令 / 配置 / 示例

```bash
# 控制面：生成带 token 和 hash 的完整加入命令
kubeadm token create --print-join-command
# 节点：加入后验证
systemctl status kubelet
kubectl get nodes
kubectl describe node <new-node> | sed -n '/Conditions/,/Events/p'
```
