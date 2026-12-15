# Kustomize 解决什么问题，它的 Base / Overlay 模式与 Helm 有什么本质区别？

# 题目：Kustomize 解决什么问题，它的 Base / Overlay 模式与 Helm 有什么本质区别？

## 面试官考察点

- 能否讲清 Kustomize 的核心思路：声明式 YAML 定制，不加模板，不设 lifecycle。
- 是否理解 Base/Overlay 模式如何实现环境分层管理（strategic merge + patches）。
- 能否和 Helm 做准确对比——模板 vs 补丁、release 管理 vs 无状态 build、安装操作 vs kubectl apply。

## 回答思路

1. Kustomize 解决的问题：不想写模板、不想学模板语法、不想管理 release，只想"从基础 YAML 变出环境差异版的 YAML"。
2. Base/Overlay 的工作原理：kustomization.yaml 声明 resources、patches、transformers。
3. Helm vs Kustomize 对比表：各自的适用场景和取舍。

## 标准答案

Kustomize 是 K8s 原生的配置管理工具（从 1.14 起已集成在 kubectl 中 `kubectl apply -k`），解决的核心问题是"如何从一个基础的 K8s YAML 集合生成多个环境变体，而不用写模板"。它的哲学是"声明式叠加"——你维护一份 base 目录（包含完整可部署的 K8s 资源），然后通过 overlay 目录（每个 overlay 包含一个 kustomization.yaml 来描述 base 之上需要改什么）生成特定环境的最终 YAML。和 Helm 的模板引擎不同，Kustomize 不定义占位符，不引入模板语法——它直接用 patches 修改已有的 K8s YAML。

Base/Overlay 模式的结构如下。`base/` 目录：包含 kustomization.yaml（声明有哪些 resources），以及实际的 K8s YAML 文件（deployment.yaml、service.yaml、configmap.yaml 等）。这些文件和普通裸 YAML 完全一样，可以直接 `kubectl apply -f base/` 在测试环境使用。`overlays/prod/` 目录：包含自己的 kustomization.yaml（声明 base 的引用路径、patches、transformers），以及 patch 文件（如 `replicas-patch.yaml`、`env-patch.yaml`）——patch 文件中只写需要覆盖的字段。`kustomize build overlays/prod/` 读取 base YAML → 应用 overlays 中的 patches（strategic merge patch）→ 应用 transformers（如修改镜像 tag、添加 prefix/suffix、替换 namespace）→ 输出完整的最终 YAML 到 stdout。

Kustomize 和 Helm 的本质区别可以从三个维度看。第一，实现思路：Helm 是"模板 + values"——Chart 中的模板用 `{{ }}` 占位，values 填充这些占位口；Kustomize 是"基础 + 补丁"——base 是完整可工作的 YAML，overlay 在上面打补丁修改部分字段。第二，生命周期管理：Helm 有 release 概念——安装、升级、回滚、卸载都有记录和追踪；Kustomize 没有任何 lifecycle——它只是一个 YAML 生成工具，生成后 `kubectl apply` 创建资源，没有 release 状态不说在哪。第三，学习曲线：Helm 需要学习 Go template 语法和 Helm 特定概念（Chart、release、repository）；Kustomize 只需了解 K8s YAML 结构（你打的补丁就是 K8s 字段，语法完全一致）。

适用场景总结：需要"应用商店"、社区 Chart 生态、版本管理和回滚——用 Helm。不希望引入模板语言、喜欢"base 能直接部署"的纯 K8s YAML 工作流、不需要 release 管理——用 Kustomize。两者也可以在 GitOps 工具（如 ArgoCD）中并存：ArgoCD 支持自动构建 Kustomize 或 Helm Chart，它们都是 ArgoCD Application 的源格式。

## 简短回答

Kustomize 是 K8s 原生 YAML 定制工具——base（完整 K8s YAML）+ overlay（patches 叠加）+ transformers（修改 tag/name/label） → 生成环境最终 YAML。不做模板、不做 release 管理。vs Helm：Kustomize = 补丁叠加（strategic merge），Helm = 模板占位（Go template）；Kustomize = 无 lifecycle 管理，Helm = release 版本和回滚跟踪。选 Helm 因"版本管理+Chart 生态"，选 Kustomize 因"纯 YAML 工作流+简单叠加"。

## 实战场景

一个团队已有完整可用的 dev 环境 YAML（Deployment+Service+ConfigMap），现在需要新增生产环境——区别只有 replicas 从 1 改为 5、镜像 tag 从 latest 改为 prod-v2。用 Kustomize：新建 `overlays/prod/`，写 replicas-patch.yaml 只包含 `spec.replicas: 5`，kustomization.yaml 中 `images: - name: myapp newTag: prod-v2`。无需学模板语法，无需改变 base 中的任何文件。`kubectl apply -k overlays/prod/` 部署。

## 常见追问

### 追问 1：Kustomize 的 strategic merge patch 和 JSON merge patch 有什么区别？

Strategic merge patch（默认）理解 K8s 对象的语义——比如对 containers 列表中的元素按 `name` 字段合并（而不是按数组索引覆盖），知道 `volumes`、`ports` 的合并策略。JSON merge patch 直接按 JSON 结构覆盖，更简单但容易意外全量替换整个数组。Kustomize 默认使用 strategic merge，也可以指定 `patch: |` 使用 JSON/YAML merge。

### 追问 2：Kustomize 能做到和 Helm 一样的"变量替换"吗？

Kustomize 的 `replacements` 字段（从 v4.1 开始 GA）可以跨资源复制值——类似 Helm 的模板变量但不完全相同。`configMapGenerator` 和 `secretGenerator` 可以从文件生成 ConfigMap/Secret。但如果需要深度条件逻辑和循环，Kustomize 做不了——那是 Helm 模板的优势。

### 追问 3：Kustomize 和 kubectl apply 的 `-k` 有什么区别？

`kubectl apply -k ./overlays/prod/` 是直接部署 Kustomize 的输出——它内部调用了 `kustomize build` 然后 apply 结果。`kustomize build ./overlays/prod/ | kubectl apply -f -` 是分两步——先 build 生成 YAML 再 apply。效果一样，`-k` 更简洁。

## 易错点

- 以为 Kustomize 也管理 release——它有且只做 YAML 生成，和 release 生命周期无关。
- 在 overlay 的 patch 中写了资源类型和名称不完全匹配 base——patch 找目标失败，静默无效。
- 混淆 namespace 的修改方式——namespace 字段不能被 strategic merge patch 修改（会被忽略），要用 `namespace:` 字段在 kustomization.yaml 中统一覆盖。

## 相关命令 / 配置 / 示例

```bash
# Kustomize 项目结构示例
├── base/
│   ├── kustomization.yaml      # resources: [deployment.yaml, service.yaml]
│   ├── deployment.yaml
│   └── service.yaml
├── overlays/
│   ├── dev/
│   │   └── kustomization.yaml  # bases: [../../base], patches: [replicas-patch.yaml]
│   └── prod/
│       ├── kustomization.yaml  # bases: [../../base], patches: [replicas-patch.yaml], images: [newTag=v2], namespace: prod
│       └── replicas-patch.yaml # spec: {replicas: 5}

# 构建并查看最终 YAML
kustomize build overlays/prod/ | head -100

# 直接部署
kubectl apply -k overlays/prod/

# 包含 kubectl 版本
kubectl kustomize overlays/prod/    # kubectl 内置的 build
```

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
bases:
  - ../../base
namespace: prod
images:
  - name: myapp
    newTag: v2.1.0
patchesStrategicMerge:
  - replicas-patch.yaml
  - env-patch.yaml

---
# overlays/prod/replicas-patch.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
spec:
  replicas: 5
```
