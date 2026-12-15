# ContainerCreating、ErrImagePull 与镜像策略排查的核心机制和生产边界是什么？

# 题目：ContainerCreating、ErrImagePull 与镜像策略排查的核心机制和生产边界是什么？

## 面试官考察点

- 能否讲清 kubelet 拉取镜像的完整链路：imagePullPolicy 决策逻辑、registry 认证流程（imagePullSecrets / ServiceAccount / node-level creds）、以及 ImagePullBackOff 的指数退避机制。
- 是否理解 ContainerCreating 状态不仅仅是"拉镜像"——它还涵盖 init container 执行、volume 挂载（CSI/ FlexVolume / hostPath / emptyDir）、CNI 网络初始化（sandbox 创建），能按顺序逐个排查。
- 能否区分"镜像不存在 / tag 错误"和"认证失败 / 网络不通"导致的 ErrImagePull，并知道如何在私有 registry 场景下确认凭据是否生效。

## 回答思路

1. 从 `kubectl describe pod` 的 Events 和 containerStatuses.state.waiting.reason 入手，把 ContainerCreating / ErrImagePull / ImagePullBackOff 的因果关系讲清——ImagePullBackOff 是 ErrImagePull 反复失败后的退避状态，不是独立根因。
2. 按"镜像地址 → 认证 → 网络 → 运行时"的顺序画排查链：`image: registry.example.com/team/app:v1.2.3` 里 registry 可达性、tag 是否存在、imagePullSecrets 是否正确挂载到 Pod 的 service account、节点上 `docker login` 或 `crictl pull` 能否手动拉取。
3. 最后说明合理的生产实践：用 digest 而非 tag 固定镜像、配置 registry mirror / pull-through cache、设置 `imagePullPolicy: IfNotPresent` 的适用边界（tag 为 latest 时 Always 是默认行为，这是个常见的坑）。

## 标准答案

kubelet 创建 Pod 的流程是先通过 CRI 调用容器运行时创建 sandbox（pause 容器 + 网络命名空间），然后按 Init Containers 的顺序执行，接着启动普通容器。任何一个环节卡住，Pod 就停留在 ContainerCreating。

镜像拉取失败是最常见的 ContainerCreating 阻塞原因之一。kubelet 根据 imagePullPolicy 的取值决定是否拉取：Always（每次重建都拉）、IfNotPresent（本地没有才拉）、Never（从不拉，要求镜像已在节点上）。很多人不知道的是，当 Pod spec 里没写 imagePullPolicy 而镜像 tag 是 `latest` 时，kubelet 默认将其设为 Always；如果 tag 是具体版本号且没写 policy，默认是 IfNotPresent。

ErrImagePull 出现后，kubelet 会触发 ImagePullBackOff，按指数退避重新尝试——首轮间隔大约 10 秒，之后逐渐拉长到几分钟。这就是为什么刚修正了镜像 tag 后 Pod 不会立刻变 Running：需要等退避周期走完，或者直接删 Pod 让新 Pod 从零开始。

认证是另一个高频坑。私有 registry 的凭证通过 imagePullSecrets 注入，Secret type 必须是 `kubernetes.io/dockerconfigjson`，内容是 `~/.docker/config.json` 的 base64 编码。常见问题包括：Secret 创建在了错误的 namespace、Pod 的 serviceAccount 没有引用该 Secret（K8s 1.24 后不再自动挂载 SA token，但 imagePullSecrets 仍需显式关联）、或者 registry 地址写的是域名但 `docker login` 时登录的是带端口的完整地址，导致凭据里的 registry key 不匹配。

排查的首选手段不是直接登节点，而是用 `kubectl describe pod` 看 Events 和 `containerStatuses`，其次用 `kubectl get events --field-selector involvedObject.name=<pod-name>` 看 kubelet 发出的具体错误信息。如果 Events 显示 `repository does not exist or may require 'docker login'`，问题出在镜像不存在或认证；如果显示 `dial tcp: i/o timeout`，则是网络不通；如果显示 `x509: certificate signed by unknown authority`，则是 registry 使用自签名证书且节点没有信任该 CA。

## 简短回答

ContainerCreating 不只是拉镜像，还包括 init containers 执行、volume 挂载和 CNI 网络初始化。ErrImagePull 优先排查三件事：镜像地址和 tag 是否正确（推荐用 digest）、imagePullSecrets 是否正确创建且关联到 Pod 的 serviceAccount、kubelet 所在节点能否访问 registry 的域名和端口。ImagePullBackOff 是退避状态不是根因，修正后删 Pod 重建比等退避结束更快。生产建议：用 digest 替代 tag、私有 registry 统一走 imagePullSecrets + 节点级 cache。

## 实战场景

发布新版本后 Pod 一直 ImagePullBackOff。describe 看到 `pull access denied`，但 CI 里 docker push 成功。排查发现：imagePullSecrets 引用的 Secret 存在于 staging namespace，但新 Pod 部署到了 production namespace。Secret 是 namespace-scoped 资源，跨 namespace 不可见。修复：在 production namespace 重建同 content 的 Secret，更新 Deployment 的 imagePullSecrets 引用，重建 Pod。

## 常见追问

### 追问 1：imagePullPolicy: IfNotPresent 但节点上已有镜像，为什么还是被拉取了？

情况一是镜像 tag 被设为 `latest`，kubelet 会强制将 imagePullPolicy 改为 Always。情况二是节点上镜像的 digest 和 registry 最新 digest 不一致——即使 tag 相同，registry 可能已经推了新的 digest。情况三是 kubelet 的 `--serialize-image-pulls` 和 `--max-parallel-image-pulls` 默认配置导致的排队感知——你看似镜像在节点上，实际上它在前一个 Pod 被拉取后因 kubelet GC（image garbage collection）被清理了。

### 追问 2：为什么不在每个节点上 docker login 来避免配 imagePullSecrets？

node 级登录耦合了节点状态和凭据生命周期：节点被替换时凭据丢失；凭据泄漏范围是整台节点而非一个 namespace；轮换凭据需要遍历所有节点操作，不可审计。imagePullSecrets 是声明式、namespace-scoped、可被 RBAC 控制的方案。

### 追问 3：ContainerCreating 但 Events 里没任何错误怎么办？

说明 kubelet 已经接受了 Pod，卡在运行时层面的某个操作上。此时要到节点上执行 `crictl pods` 找对应 sandbox 状态，`crictl pull` 测试镜像拉取，`journalctl -u kubelet` 看 kubelet 日志。常见原因：CSI driver 挂载卷时 gRPC 超时、CNI 插件未准备好、节点磁盘满了导致 sandbox 创建失败。

## 易错点

- 误解 ImagePullBackOff 是根因而非退避状态，反复修同一个镜像而不知道重建 Pod 加速恢复。
- 把 imagePullSecrets 配在和 Pod 不同的 namespace，Secret 跨 namespace 不可见。
- 用 `latest` tag 却设 `imagePullPolicy: IfNotPresent`——kubelet 会强制覆写为 Always，造成每重建必拉镜像。

## 相关命令 / 配置 / 示例

```bash
# 核心排查三板斧
kubectl describe pod <pod> -n <ns> | grep -A 20 "Events:"
kubectl get pod <pod> -n <ns> -o jsonpath='{.status.containerStatuses[*].state.waiting}'
kubectl get events --field-selector involvedObject.name=<pod> -n <ns> --sort-by=.lastTimestamp

# 在节点上手动验证拉取（绕过 kubelet）
crictl pull registry.example.com/team/app:v1.2.3
# 检查节点上的 kubelet 日志
journalctl -u kubelet --since "5 minutes ago" | grep -i pull

# 创建 docker registry secret
kubectl create secret docker-registry regcred \
  --docker-server=registry.example.com \
  --docker-username=bot \
  --docker-password=<token> \
  --docker-email=bot@example.com \
  -n <ns>
```

```yaml
# Pod spec 中正确引用 imagePullSecrets
apiVersion: v1
kind: Pod
spec:
  imagePullSecrets:
    - name: regcred
  containers:
    - name: app
      image: registry.example.com/team/app@sha256:abc123...
```
