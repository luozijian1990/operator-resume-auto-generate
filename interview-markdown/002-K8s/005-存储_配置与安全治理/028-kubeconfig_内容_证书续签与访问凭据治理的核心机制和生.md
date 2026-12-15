# kubeconfig 内容、证书续签与访问凭据治理的核心机制和生产边界是什么？

# 题目：kubeconfig 内容、证书续签与访问凭据治理的核心机制和生产边界是什么？

## 面试官考察点

- 能否讲清 kubeconfig 的文件结构：clusters（API Server 地址和 CA）、users（客户端凭据：证书/Token/exec 插件）、contexts（cluster+user+namespace 的绑定）、current-context。
- 是否理解证书续签对集群可用性的影响——不仅仅是 kubectl，kubelet、controller-manager、scheduler、etcd 都有证书且都会过期。
- 能否说清 kubeadm 证书续签的标准流程：check-expiration -> renew -> 重启组件（或移走旧静态 Pod manifest 让其重建）。

## 回答思路

1. 先拆解 kubeconfig 的四部分结构，每部分用 `kubectl config view --minify` 的输出举例。
2. 讲证书过期的影响链：API Server 证书过期 -> kubelet 连不上 -> 节点 NotReady -> controller-manager 停止调度。
3. 讲 kubeadm 续签和非 kubeadm 场景（二进制部署、托管集群）的不同处理方式。

## 标准答案

kubeconfig 是 kubectl 和其他 K8s 客户端访问 API Server 的配置文件。它由四个部分组成。clusters 定义你要连接的目标集群——API Server 地址（server）和 CA 证书（certificate-authority-data），用来验证 API Server 的 TLS 证书是否由可信 CA 签发。users 定义你的客户端凭据——可以是 client-certificate-data 和 client-key-data（mTLS 认证）、token（Bearer Token 认证）、或者 exec 插件（动态获取凭据，如 aws eks get-token、gcloud、oidc-login）。contexts 把 cluster、user 和 namespace 捆绑成一个可命名的操作上下文。current-context 决定 kubectl 默认用哪个 context。理解了这个结构，就能处理"怎么同时管理多个集群"、"怎么切换身份"、"怎么排查连不上集群"的问题。

证书过期是 K8s 运维的高频事故。使用 kubeadm 部署的集群有两种证书：一种是 CA 证书（有效期 10 年），一种是组件证书（apiserver、apiserver-kubelet-client、front-proxy-client 等，默认有效期 1 年）。证书过期的后果很严重：API Server 的客户端证书过期 -> kubelet 无法向 API Server 认证 -> 节点变成 NotReady -> 调度器不再往上面调度 Pod。Controller-manager 和 scheduler 的证书过期 -> 控制面组件无法和 API Server 通信 -> 集群管理功能逐渐失效。etcd 的证书过期 -> API Server 连不上 etcd -> 整个集群不可用。

续签流程取决于部署方式。kubeadm 部署：`kubeadm certs check-expiration` 检查哪些证书快过期。`kubeadm certs renew all` 续签所有证书（运行在控制面节点上）。续签后 kubeadm 会更新 `/etc/kubernetes/` 下的证书文件。然后需要重启控制面组件——kubeadm 的方式是把 `/etc/kubernetes/manifests/` 下的静态 Pod 定义文件临时移走再放回来，kubelet 会自动重启它们。新证书生效后，需要把新的 admin.conf（kubeconfig）分发给管理员。二进制部署的集群：证书通常在部署时手动生成，路径和续签方式取决于当时怎么配的——一般要用 openssl 或 cfssl 重新签发证书，然后重启相关组件。托管集群（EKS/GKE/AKS）：控制面证书由云厂商管理，用户看不到也不需要处理；只需要关注 kubeconfig 中用户凭据的过期。

## 简短回答

kubeconfig 四部分：clusters（地址+CA）、users（凭据）、contexts（cluster+user+ns 组合）、current-context。证书过期会导致节点 NotReady、控制面组件失效、最严重时集群不可用。kubeadm 续签：check-expiration -> renew -> 重启组件 -> 分发新 kubeconfig。托管集群控制面证书由云商管理。

## 实战场景

周一早上研发投诉"kubectl 连不上集群了"。排查：`kubectl version` 报 `x509: certificate has expired or is not yet valid`。`kubeadm certs check-expiration` 显示 admin.conf 里的客户端证书刚好在周日过期。用 `kubeadm certs renew admin.conf` 续签，然后把 master 节点上的 `/etc/kubernetes/admin.conf` 更新到跳板机上。教训：证书过期监控缺失——应该提前 30 天告警，而不是等用户投诉才知道。

## 常见追问

### 追问 1：怎么知道当前 kubeconfig 连接的是哪个集群？

`kubectl config current-context` 显示当前 context 名。`kubectl config view --minify` 显示当前 context 的完整配置（cluster 地址、user 名、namespace）。`kubectl cluster-info` 确认实际连接状态。

### 追问 2：kubeadm certs renew all 续签会影响正在运行的服务吗？

续签本身不会——它只更新证书文件。但续签后需要重启控制面组件才能加载新证书。重启 API Server 的瞬间会导致短暂的 API 不可用（秒级，kubelet 会重试）。所以生产和非生产控制面都要做高可用（多个 API Server + LB），这样重启一个不会影响整体。

### 追问 3：kubeconfig 里的 exec 插件有什么实际用途？

exec 插件让 kubectl 每次执行命令时动态获取凭据。最典型的是 EKS 用 `aws eks get-token` 动态生成 AWS STS Token，GKE 用 `gcloud auth print-access-token`。好处是凭据是临时的、自动刷新、不需要把长期证书或 Token 写入 kubeconfig 文件——安全性提升了一个数量级。

## 易错点

- 多集群操作前不确认 current-context，在 staging 集群上执行了生产操作。
- 证书续签后只重签了 apiserver.crt 忘了 apiserver-kubelet-client.crt，导致 kubelet 认证失败。
- 续签证书后没分发新的 kubeconfig 给团队成员——管理员自己能连但大家都连不上。

## 相关命令 / 配置 / 示例

```bash
# 查看 kubeconfig 结构
kubectl config view
kubectl config get-contexts
kubectl config current-context

# 切换 context
kubectl config use-context prod-cluster

# 证书过期检查（kubeadm）
kubeadm certs check-expiration
kubeadm certs renew all

# 证书续签后重启控制面组件
mv /etc/kubernetes/manifests/kube-apiserver.yaml /tmp/
mv /etc/kubernetes/manifests/kube-apiserver.yaml /tmp/   # 等几秒
mv /tmp/kube-apiserver.yaml /etc/kubernetes/manifests/
# kubelet 自动检测并重启 apiserver

# 查看证书详情
openssl x509 -in /etc/kubernetes/pki/apiserver.crt -text -noout | grep -E "Not Before|Not After"
```
