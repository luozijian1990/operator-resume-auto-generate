# 如何解释 CloudFormation 模板、Stack、Change Set、StackSet 与宏 的核心机制和生产限制？

# 题目：如何解释 CloudFormation 模板、Stack、Change Set、StackSet 与宏 的核心机制和生产限制？

## 面试官考察点

- 能否讲清 CloudFormation 引擎的执行机制：依赖图排序、原子事务、状态机（CREATE/UPDATE/ROLLBACK 等状态）。
- 能否说出真实存在的配额与限制：模板大小、资源数、参数/输出数、Export 数、嵌套深度。
- 能否解释漂移（drift）产生的根因，以及为什么"控制台手改"会破坏 IaC 的可复现性。

## 回答思路

1. 从引擎怎么把模板变成资源讲起：解析、建依赖图、按拓扑顺序并发创建、写入栈状态。
2. 再讲 Parameter/Output/Condition/Fn 这些模板语言机制如何在编译期生效。
3. 最后落到限制：配额上限、漂移、自定义资源与宏的不可预测性。

## 标准答案

CloudFormation 引擎拿到模板后，先做语法/类型校验，再根据 `Ref`、`Fn::GetAtt`、`DependsOn` 构建资源依赖图，按拓扑顺序并发创建相互无依赖的资源。整个栈是一个事务：任一资源创建失败，按 OnFailure 策略整体回滚到上一个稳定状态，栈状态机在 `CREATE_IN_PROGRESS`、`UPDATE_ROLLBACK_COMPLETE` 等状态间流转，每一步都落到 Stack Events 里可追溯。

模板语言层面，Parameter 是部署入口（同一模板靠参数适配多环境）、Output 是产出（可 Export 供跨栈 `Fn::ImportValue`），Condition 用 `Fn::Equals`/`Fn::If` 在编译期决定整个资源或输出是否存在——注意它只能控制"资源在不在"，不能动态拼某个属性值，那要用 `Fn::If`。这些都在执行前求值，运行期不会再变。

生产限制是这题的重点：单个模板有大小上限（直接传 body 约 51KB，走 S3 可放更大、上限约 1MB），单栈资源数、参数数、输出数、Export 数都有配额（如每栈 Export 上限较大但 Region 内唯一），嵌套栈有层级限制。更隐蔽的是漂移——有人绕过 CloudFormation 直接在控制台改了安全组或标签，栈状态和真实状态就不一致，必须靠 `detect-stack-drift` 定期巡检。自定义资源和宏依赖外部 Lambda，行为无法被引擎完全预测，回滚能力取决于你自己实现的幂等性。

## 简短回答

引擎=解析模板→建依赖图→按拓扑序并发创建→事务化回滚，全程状态写进 Stack Events。模板语言里 Parameter 进、Output 出、Condition 控制资源存废，都在编译期求值。生产硬限制：模板大小（body ~51KB / S3 ~1MB）、单栈资源与 Export 配额、嵌套深度，以及最容易翻车的"控制台手改导致漂移"和"自定义资源/宏不可回滚"。

## 实战场景

一个 200+ 资源的大模板逼近单栈配额、更新越来越慢。把它按生命周期拆成网络栈、数据栈、应用栈，用 Export/ImportValue 串联，应用栈频繁发布也不会触碰稳定的网络栈，单次变更范围和耗时都显著下降。

## 常见追问

### 追问 1：模板太大触达 51KB 限制怎么办？

把模板上传到 S3、用 `--template-url` 引用，上限提到约 1MB；如果还不够，说明该拆嵌套栈或按职责拆分多个栈，靠跨栈引用组合，而不是堆在一个文件里。

### 追问 2：漂移是怎么产生的，怎么治理？

根因是有人绕过 CloudFormation 直接改了资源。治理上定期跑 `detect-stack-drift` + `describe-stack-resource-drifts`，对生产栈开 Stack Policy 限制改动，并用 SCP/IAM 收紧"控制台直接改"的权限，从源头堵住带外修改。

### 追问 3：Condition 能不能动态改一个属性的值？

不能。Condition 只决定"整个资源或输出是否被创建"。要在属性层面二选一，得用 `Fn::If [条件, 值A, 值B]`，它和 Condition 配合，但作用粒度不同。

## 易错点

- 以为 `DependsOn` 总是必需，其实多数依赖靠 `Ref`/`GetAtt` 隐式建立，滥用 `DependsOn` 反而串行化拖慢创建。
- 忽略模板 body 直接上传的大小上限，到生产才发现传不上去。
- 在控制台手改栈内资源，制造漂移却不做巡检，下次更新被覆盖回去才发现。

## 相关命令 / 配置 / 示例

```bash
# 大模板走 S3 引用绕开 body 大小限制
aws cloudformation create-stack \
  --stack-name big-platform \
  --template-url https://s3.amazonaws.com/my-tpl/platform.yaml
# 巡检漂移
DRIFT_ID=$(aws cloudformation detect-stack-drift --stack-name prod-app --query StackDriftDetectionId --output text)
aws cloudformation describe-stack-resource-drifts --stack-name prod-app \
  --stack-resource-drift-status-filters MODIFIED DELETED
```
