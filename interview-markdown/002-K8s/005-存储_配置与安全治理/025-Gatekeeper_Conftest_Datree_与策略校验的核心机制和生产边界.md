# Gatekeeper、Conftest、Datree 与策略校验的核心机制和生产边界是什么？

# 题目：Gatekeeper、Conftest、Datree 与策略校验的核心机制和生产边界是什么？

## 面试官考察点

- 能否讲清 OPA Gatekeeper 的架构：ConstraintTemplate（定义 Rego 策略模板）-> Constraint（实例化模板，配置参数）-> Audit/Enforcement。
- 是否理解 Rego 语言的基本模型——它是基于规则的策略语言，不是命令式编程，数据和策略分离。
- 能否对比 Conftest（CI 侧静态扫描）、Datree（在线规则引擎）和 Gatekeeper（集群侧 Admission Webhook）的定位差异。

## 回答思路

1. 先讲 Gatekeeper 的三层模型：ConstraintTemplate 是"策略类"、Constraint 是"策略实例"、Admission Review 触发执行。
2. 用 Regal 的基本语法（input.review.object、violation、deny）讲一个最简单的"禁止 latest tag"策略。
3. 对比 Conftest/Datree/Gatekeeper 的适用场景：shift-left（CI 阶段拦截）vs shift-right（集群侧拦截）。

## 标准答案

OPA Gatekeeper 是 K8s 生态中最成熟的外部策略引擎。它的架构分三层。ConstraintTemplate：相当于策略的"类定义"——用 Rego 语言编写校验逻辑，定义输入参数和校验规则。Constraint：是 ConstraintTemplate 的实例化——你给模板填入具体参数（比如"禁止的镜像仓库列表"）。Gatekeeper Controller 中的 Audit 模式周期性地扫描集群中所有已有资源，标记违规；Enforcement 模式通过 ValidatingWebhookConfiguration 拦截所有创建/更新请求，不符合 Constraints 的直接拒绝。

Rego 是 OPA 的策略查询语言，核心思想是策略即规则。一个简单的"禁止使用 :latest tag 镜像"的 Rego 规则大概是这样：定义 `violation` 规则，从 `input.review.object.spec.containers` 遍历，如果 `image` 不以 `@sha256` 结束且 tag 是 `latest`，就生成一个 violation。Rego 的难点在于它不是命令式——你需要理解它的数据流和部分求值特性。面试里你不必完整写出 50 行 Rego，但要说清楚 Rego 怎么拿到 K8s API 对象的数据（input.review.object）、怎么输出违规（violation[{msg: ...}]）、怎么用参数（input.parameters）。

三种策略工具定位不同。Gatekeeper 在集群侧做 Admission Webhook 拦截——应用部署到集群的那一刻才校验，不符合策略的直接拒绝。这是"最后一道防线"。Conftest 在 CI 侧做静态 YAML 扫描——在代码提交或构建时，用和 Gatekeeper 相同的 Rego 策略扫描 YAML 文件，不符合策略的 CI 直接失败。这是"shift-left"——把问题在进入集群前就捕获。Datree 更进一步，提供了一套预定义的规则库和在线校验服务，配置更简单但灵活性不如 Gatekeeper/Conftest。三者不互斥：生产上通常是 Conftest 在 CI 做第一道校验，Gatekeeper 在集群侧做第二道保障。

## 简短回答

Gatekeeper 三层：ConstraintTemplate（Rego 策略模板）-> Constraint（实例化参数）-> Audit/Enforcement（扫描/拦截）。Rego 是声明式策略语言，用 input.review.object 拿 K8s 对象、violation 输出违规。Conftest 做 CI 静态扫描（shift-left），Datree 提供预定义规则，Gatekeeper 做集群侧 Admission 拦截——三者互补。

## 实战场景

安全团队要求所有容器镜像必须来自公司私有仓库 `registry.company.com`。在 Gatekeeper 创建了 ConstraintTemplate 和 Constraint，设了 enforcementAction: deny。第二天开发发现所有 Deployment 都部署失败——因为基础中间件镜像（nginx、redis）还在 Docker Hub 上。修改策略：改成 enforcementAction: dryrun，先把违规列表发给团队整改，同时搭建了镜像同步 pipeline 把 Docker Hub 的中间件镜像同步到私有仓库。整改完毕后切回 deny 模式。

## 常见追问

### 追问 1：Gatekeeper 的 Audit 和 Enforcement 模式有什么区别？

Audit 只扫描不拦截——Gatekeeper 定时检查已有资源是否符合所有 Constraints，不符合的标记在 Constraint 的 status.violations 中。Enforcement 通过 Admission Webhook 拦截创建/更新操作，不符合的直接拒绝。生产先用 audit 理解影响面，再用 enforcement 正式拦截。

### 追问 2：如果 Gatekeeper 挂了，集群还能部署吗？

取决于 ValidatingWebhookConfiguration 的 failurePolicy。如果是 Fail（默认），Gatekeeper 挂了的期间所有部署都会被拒绝——因为它无法返回校验结果，API Server 保守地拒绝。如果是 Ignore，Gatekeeper 挂了就跳过校验直接放行——有安全绕过风险。生产通常把 failurePolicy 设为 Ignore 且保证 Gatekeeper 高可用（多副本 + PDB）。

### 追问 3：Conftest 和 Gatekeeper 能用同一套 Rego 策略吗？

可以。Conftest 的输入格式和 Gatekeeper 的 admission review 格式不完全一样，但可以包装适配层。社区有工具（如 Gatekeeper 的 gator CLI）可以把 Constraint 和 ConstraintTemplate 用于本地测试，相当于 Conftest 的功能。

## 易错点

- ConstraintTemplate 改了但已有 Constraint 不自动更新——Constraint 引用的是模板的某个版本，要不删了重建。
- Gatekeeper 的 failurePolicy 设 Fail，controller 挂了全集群部署受阻——这是生产事故的经典剧本。
- 策略写太严，连 kube-system 的系统组件 Deployment 也拦截——要给系统 namespace 加 exclusion。

## 相关命令 / 配置 / 示例

```bash
# 查看 Gatekeeper 约束和违规
kubectl get constrainttemplates
kubectl get constraints -A
kubectl describe k8srequiredlabels

# Conftest 本地测试 Rego 策略
conftest test deployment.yaml -p policy/

# 用 gator 测试 Gatekeeper 策略
gator verify -f constraint.yaml -f template.yaml deployment.yaml
```

```rego
# Rego: 禁止 latest tag 示例
package k8sdisallowedtags
violation[{"msg": msg}] {
  container := input.review.object.spec.containers[_]
  not endswith(container.image, "@sha256")
  image_parts := split(container.image, ":")
  count(image_parts) == 1
  msg := sprintf("container <%v> uses an image without a tag", [container.name])
}
```
