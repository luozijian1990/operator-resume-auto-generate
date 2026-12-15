# 多集群场景下 kubectl 如何切换上下文和发现资源类型？

# 题目：多集群场景下 kubectl 如何切换上下文和发现资源类型？

## 面试官考察点

- 是否掌握 kubeconfig 的三段结构和 context 切换。
- 能否安全地在多集群间切换，避免误操作生产。
- 是否知道如何发现集群支持的所有对象类型。

## 回答思路

1. 讲清 kubeconfig 的 clusters/users/contexts 结构。
2. 给出切换 context 和命名空间的命令。
3. 讲多集群下防误操作的实践，以及 api-resources 的用途。

## 标准答案

多集群管理的核心是 kubeconfig。它由三部分组成：clusters（每个集群的 API Server 地址和 CA 证书）、users（访问凭据，如证书、token）、contexts（把某个 cluster + 某个 user + 默认 namespace 绑成一组）。kubectl 任何时候只作用于"当前 context"指向的集群。切换集群本质就是切 context：`kubectl config get-contexts` 看有哪些、`kubectl config use-context <name>` 切换、`kubectl config current-context` 确认当前在哪。还可以 `kubectl config set-context --current --namespace=<ns>` 固定默认命名空间，省得每条命令都带 `-n`。

发现资源类型用 `kubectl api-resources`，它列出当前集群所有可操作的对象类型，包括内置的和 CRD 注册的，还能看到每种资源的简称（如 po/svc/deploy）、所属 API 组、是否 namespaced。这是"这个集群到底支持什么对象"的权威来源——尤其装了 Operator/CRD 的集群，能看到自定义资源。`kubectl explain <资源>` 再进一步查字段含义。

多集群下最大的风险是把命令打到错的集群（典型事故：本想在测试删 Deployment，结果当前 context 是生产）。实践上：每次危险操作前先 `current-context` 确认；用带集群名的 shell 提示符（kube-ps1 之类）实时显示当前 context；为生产配独立的、权限受限的 context；危险命令先 `--dry-run=client/server` 或 `--dry-run` 预演。多个工具链也可以用 kubectx/kubens 加速切换并降低出错率。

## 简短回答

kubeconfig 三段：clusters（地址+CA）、users（凭据）、contexts（集群+用户+命名空间）。切集群就是切 context：get-contexts 看、use-context 切、current-context 确认，set-context 设默认命名空间。`kubectl api-resources` 发现集群支持的所有对象类型（含 CRD）。多集群防误操作：先确认 current-context、用提示符显示当前集群、危险操作先 dry-run。

## 实战场景

同时管 dev/staging/prod 三套集群。配好三个 context 后，用 kube-ps1 在终端提示符实时显示当前集群和命名空间，再给 prod 的 context 配一个只读为主、变更需走流程的账号。这样切换快，且一眼能看出自己正站在哪个环境，大幅降低误删生产的概率。

## 常见追问

### 追问 1：context 和 cluster 是一回事吗？

不是。cluster 只描述"连哪个 API Server、用什么 CA 验证它"；context 是"用哪个 cluster + 哪个 user + 默认哪个 namespace"的组合。同一个 cluster 可以配多个 context（比如不同用户或不同默认命名空间）。

### 追问 2：怎么快速发现一个陌生集群装了哪些自定义资源？

`kubectl api-resources` 列全部资源类型，CRD 注册的自定义资源也在里面，可结合 `--api-group` 过滤；`kubectl get crd` 直接列出所有 CRD。这能快速摸清集群被哪些 Operator/扩展接管了。

### 追问 3：如何临时对单条命令指定别的集群而不切 context？

用 `--context=<name>` 参数，例如 `kubectl --context=dev get pods`，只对这一条命令生效，不改变全局当前 context。适合脚本里对多个集群批量操作。

## 易错点

- 混淆 cluster 和 context 的概念。
- 不确认 current-context 就执行变更，误操作其他集群。
- 以为内置 `kubectl api-resources` 只列内置资源，忽略它也列 CRD。

## 相关命令 / 配置 / 示例

```bash
kubectl config get-contexts
kubectl config use-context prod
kubectl config current-context
kubectl config set-context --current --namespace=team-a
kubectl api-resources --namespaced=true --api-group=apps
kubectl --context=dev get pods           # 单命令临时指定集群
```
