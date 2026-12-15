# 生产环境中如何处理ConfigMap、Secret 作用与配置注入场景？

# 题目：生产环境中如何处理ConfigMap、Secret 作用与配置注入场景？

## 面试官考察点

- 能否说清 ConfigMap 和 Secret 在设计意图上的根本区别：前者解决配置与镜像解耦，后者解决敏感信息的最小暴露通道。
- 是否理解三种注入方式（环境变量、Volume 挂载、subPath）各自的更新行为和适用场景。
- 能否在回答中自然带出"base64 不等于加密、etcd 静态加密、外部密钥系统"这条安全纵深。

## 回答思路

1. 先用"非敏感 vs 敏感"划清 ConfigMap 和 Secret 的职责边界，点出 Secret 默认只是 base64 编码而非真加密。
2. 展开三种注入方式，重点讲 Volume 挂载能热更新文件但应用不一定感知、env 注入启动后不变、subPath 不更新的坑。
3. 用"配置变更触发 Pod 滚动"这条主线，带出 checksum annotation、Stakater Reloader 和 helm upgrade 三种常见手段。

## 标准答案

ConfigMap 解决的是"把应用配置从镜像里拆出来"这个基本需求。你可以改配置而不重新构建镜像，这在多环境部署时尤其重要。Secret 的设计目标类似，但它额外做了两层保护：数据以 base64 存储避免在 kubectl 输出里直接暴露明文，挂载到节点时使用 tmpfs（内存文件系统），不会写到节点磁盘。

但 Secret 默认不是加密的。base64 只是一种编码，etcd 里存的就是 base64 编码后的原文——任何有 etcd 读取权限的人都能解码。真正的加密需要三层配合：第一层，启用 etcd 静态加密（EncryptionConfiguration），让数据落盘时以 AES-CBC 或 AES-GCM 加密；第二层，RBAC 控制谁能 get/list/watch secret；第三层，外部密钥管理系统（HashiCorp Vault、Sealed Secrets、External Secrets Operator、云厂商 KMS）接管密钥的生成、分发和轮转，让集群本身不持有密钥原文。

注入方式各有利弊。环境变量最简单，但容器启动后不会变——改了 ConfigMap 后已经在跑的 Pod 读到的还是旧值。Volume 挂载是目前推荐的方式：文件内容在 ConfigMap/Secret 更新后会由 kubelet 同步到节点上的挂载点，文件会变化（通常有几十秒到一分钟的延迟，取决于 kubelet 的 sync-frequency）。但要注意两件事：一是你的应用是否能监听文件变化做热加载，大部分老应用不会，所以最终还是要靠 Pod 重建；二是 subPath 挂载是独立文件而非整个目录，它不会随 ConfigMap 更新而更新——这是最常见的"改了配置没生效"的原因。另外，从 1.21 开始，ConfigMap 和 Secret 支持 immutable 字段，设为 true 后 kubelet 不再 watch 它的变化，在大规模集群中可以显著减轻 API Server 的 watch 压力。

生产里触发配置生效的标准做法有三种。最简单的：手动 `kubectl rollout restart deploy/xxx`。更自动化的：在 Deployment 的 pod template annotation 里塞一个 ConfigMap/Secret 的 sha256 hash，每次配置内容变了 hash 跟着变，Deployment controller 检测到 template 变化就会触发一次滚动更新。第三种是引入 Stakater Reloader 或类似控制器，它能 watch ConfigMap/Secret 的变化并按配置自动 restart 或 rolling update 关联的工作负载。

## 简短回答

ConfigMap 存非敏感配置，Secret 存敏感数据但默认只是 base64 编码，不等于自动加密——生产需要 etcd 加密 + RBAC + 外部密钥管理多层防护。三种注入方式里，Volume 挂载能热更新但应用不一定感知，env 注入启动后不变，subPath 不更新。配置变更后通常靠 checksum annotation 或 reloader 触发 Pod 滚动。

## 实战场景

线上一个 Java 应用，运维改了 ConfigMap 里的数据库连接池大小，等了 5 分钟配置没生效。排查发现：配置通过环境变量注入，而 env 只在容器启动时读取。另外几个应用用 Volume 挂载，但日志显示它们也没有重新加载文件——因为它们根本没有实现文件监听。最终方案：在 CI pipeline 里计算挂载的 ConfigMap hash，写入 Deployment annotation，每次配置变更自动触发滚动更新。

## 常见追问

### 追问 1：Secret 在节点上真的安全吗？

有限度。kubelet 把 Secret 挂载为 tmpfs（内存文件系统），不会落盘。但同一节点上的 root 用户可以通过 `/proc` 或其他方式读到 tmpfs 内容。所以节点本身的安全加固、禁止 root 登录、限制特权容器是 Secret 安全的前提。

### 追问 2：ConfigMap 体积有上限吗？

单个 ConfigMap 不能超过 1MiB（etcd 的对象大小限制）。超过的话要考虑拆分成多个 ConfigMap，或者把大配置文件放到持久卷、对象存储上，ConfigMap 只存一个路径引用。

### 追问 3：什么时候应该用 immutable ConfigMap？

当你的 ConfigMap 内容从不变化（或变化很少），而集群中 watch 它的 Pod 数量很大时，immutable 能减轻 API Server 的 watch 负载。典型场景是 DaemonSet 的公共配置、证书 CA bundle 等。缺点是改内容时必须删除重建，要配合 Deployment 的重建策略。

## 易错点

- 把 Secret 当成天然安全，不在 etcd 层做加密，也不限制 RBAC。
- 用 subPath 挂载单个配置文件，然后发现改 ConfigMap 内容不更新。
- 改了 ConfigMap 后不确认应用是否感知变化，以为"改了就能生效"。

## 相关命令 / 配置 / 示例

```bash
# 创建 ConfigMap 和 Secret
kubectl create configmap app-config --from-file=app.properties -n prod
kubectl create secret generic db-secret --from-literal=password=xxx -n prod

# 查看 secret 的 base64 内容并解码
kubectl get secret db-secret -n prod -o jsonpath='{.data.password}' | base64 -d

# 检查 etcd 加密是否启用
kubectl get encryptionconfig -o yaml 2>/dev/null || echo "check --encryption-provider-config on API Server"

# 触发配置变更后的 Pod 滚动
kubectl rollout restart deploy/myapp -n prod
```

```yaml
# Deployment 中用 annotation 实现配置变更自动滚动
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
spec:
  template:
    metadata:
      annotations:
        checksum/config: "{{ include (print $.Template.BasePath \"/configmap.yaml\") . | sha256sum }}"
```
