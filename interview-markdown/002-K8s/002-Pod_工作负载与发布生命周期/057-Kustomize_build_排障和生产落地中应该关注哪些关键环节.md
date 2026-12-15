# Kustomize build 排障和生产落地中应该关注哪些关键环节？

# 题目：Kustomize build 排障和生产落地中应该关注哪些关键环节？

## 面试官考察点

- 能否排查 Kustomize build 失败（patch 找不到目标、transformers 配置错误、资源引用错误）的常见原因。
- 是否理解 base 文件变更对所有 overlay 的级联影响——这是 Kustomize 的风险面。
- 能否在生产中使用 `kustomize build` 的校验选项做 CI 流水线检查。

## 回答思路

1. Build 失败的分类排查：路径问题、patch 匹配问题、transformers 配置问题。
2. 生产落地风险：base 联动变更、值未正确覆盖、资源重复定义。
3. CI 流水线中的 Kustomize 检查实践。

## 标准答案

Kustomize build 的排障从错误类型入手。

第一类：路径和引用错误。`bases: [../../base]` 路径写错或 base 目录不存在——build 失败报 `Error: loading generator plugins: ... unable to find one of bases...`。`resources: [deployment.yaml]` 文件不存在——报 `Error: accumulating resources: ...`。排查：确认相对路径正确，Kustomize 的路径是相对于 kustomization.yaml 所在目录的。

第二类：patch 匹配失败。patch 文件中写了 `metadata.name: myapp` 对应 base 中的 Deployment `name: myapp`——如果名字拼写错或 apiVersion/kind 不匹配，build 报 `Error: no matches for Id`。最易错的是：patch 文件的 `apiVersion` 必须和 base 中的完全一致（如 `apps/v1` 不是 `extensions/v1beta1`），name 区分大小写。排查：对比 patch 文件的 GVK（Group/Version/Kind）+ name 四元组与 base 中的资源是否一致。

第三类：transformers 配置错误。`images: [{name: myapp, newTag: v2}]` 中的 `name` 必须和 base deployment 中的 `image: myapp:latest` 的镜像名匹配。如果 base 用了 `image: repo/myapp:v1`，name 写 `myapp` 不包含 repo 前缀也能匹配（按镜像名的最后一段匹配）。`namePrefix` 和 `nameSuffix` 会改变所有资源的名字——可能导致 Service 的 selector 找不到了 Pod（Pod 名加了前缀但 Service selector 不匹配）。排查：`kustomize build` 输出最终 YAML，检查 transform 结果。

生产落地的关键风险。base 是共享的——修改 base 中的任何文件，所有 overlay 的 build 结果都会跟着变。没有"版本锁定"机制（不像 Helm Chart 有语义版本）。这意味着你要么在 CI 中构建并将生成的 YAML 作为 artifact 存储起来（GitOps 方式），要么用 Git commit 来充当版本。另一个风险：overlay 中的 patches 如果写错了但是不报错（如 patch 的字段名写错、patch 未匹配到目标），可能产生"部分隐藏错误"——看起来 build 成功但实际上某些 overlay 值没生效。排查：`kustomize build overlays/prod | grep <expected-value>` 做语义检查。

CI 流水线中推荐：(1) `kustomize build <overlay>` 确保 build 不报错。(2) 将 build 输出 pipe 给 `kubectl apply --dry-run=server` 做 ApiServer 校验。(3) 用 `kubectl diff -k <overlay>` 查看与集群中已部署资源的差异（如果已有 ArgoCD 或 Flux 的 GitOps 流水线就由工具自动做这一步）。(4) 做结构化检查——确认关键字段（如 replicas、image tag、readiness path）不为空。

## 简短回答

分类排障：路径/资源引用错 → build 直接报错；patch 匹配失败（GVK+name 不一致）→ 报 no matches for Id；transformers 配置错（image name 不匹配、prefix 影响 selector 对齐）→ 语法正确但结果不符。生产风险：base 共享 → 改 base 所有 overlay 联动（无版本锁定）；patch 静默无效（build 成功但值不对）。CI 检查：build + dry-run=server + diff + 结构检查。

## 实战场景

生产发布后新版本的镜像 tag 还是旧版本。排查发现 overlay 的 `images` 字段写了 `{name: myapp, newTag: v3}`，但 base deployment 中的 image 是 `myapp:v2`——transform 成功把 tag 从 v2 改成 v3……但是还有个问题：dev overlay 中也修改了 image name 为 `dev-myapp`（加了前缀），prod overlay 继承了这个修改但没有覆盖回去。教训：base 是共享基础，overlay 之间的交互如果用了复杂的 bases 嵌套可能导致意外的继承效果。修复：在 prod overlay 中显式声明 `images` 不管 dev 设了什么。

## 常见追问

### 追问 1：Kustomize 的 `replacements` 和 `vars` 有什么区别？

`vars` 是较旧的方法用来做跨资源变量替换，但自 v3.0 起已弃用，推荐使用 `replacements`。Replacement 比 vars 更强大——可以指定从哪个源字段取什么值，写回另一个资源的哪个字段。如将 Service 的 `spec.clusterIP` 提取写进 ConfigMap。vars 只支持有限的目标字段，replacements 支持任意字段。

### 追问 2：怎么验证 overlay patch 是否真的被应用？

Build 输出和 base 对比：`diff <(kustomize build base) <(kustomize build overlays/prod)`。也可以 `kustomize build overlays/prod | yq eval '.spec.replicas' -` 提取特定字段做精确验证。

### 追问 3：多个 overlay 能不能共享一个 base 的不同版本？

不能直接"版本锁定 base"。Kustomize 不支持 base 版本引用——它总是引用当前目录的 state。如果要版本控制，需要用 Git 子模块或不同分支管理不同 base 版本，overlay 引用特定 commit 的 base。

## 易错点

- 认为 patch 没报错就建成了——有些 patch 没匹配到目标会被静默忽略。
- base 的变更没有对所有 overlay 做全量构建验证——某个 overlay 可能因 base 变更而 build 失败。
- 混淆 `bases`（旧 apiVersion）和 `resources`（新 apiVersion）的用法——新版本推荐用 resources 加 `kustomization.yaml` 做 base 引用。

## 相关命令 / 配置 / 示例

```bash
# Build 排障
kustomize build overlays/prod 2>&1 | head -20     # 看错误
kustomize build overlays/prod | grep -v "^$" | head -50  # 看生成的 YAML

# 对比不同 overlay
diff <(kustomize build overlays/dev) <(kustomize build overlays/prod)

# CI 检查
kustomize build overlays/prod --load-restrictor LoadRestrictionsNone | \
  kubectl apply --dry-run=server -f -

# 结构化验证
kustomize build overlays/prod | yq eval '.spec.replicas' -
kustomize build overlays/prod | yq eval '.spec.template.spec.containers[0].image' -
```
