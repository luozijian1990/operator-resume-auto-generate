# Terraform 更新资源时如何决定原地修改或替换，lifecycle 怎么控制风险？

# 题目：Terraform 更新资源时如何决定原地修改或替换，lifecycle 怎么控制风险？

## 面试官考察点

- 是否理解 provider diff 决定资源原地更新还是替换。
- 是否掌握 `create_before_destroy`、`prevent_destroy`、`ignore_changes` 的风险边界。
- 是否能在生产变更前识别替换顺序、依赖和服务中断风险。

## 回答思路

1. 先说明 Terraform 根据配置、state 和 provider schema 计算变更动作。
2. 再解释默认替换顺序以及 lifecycle 如何改变创建、销毁或忽略策略。
3. 最后结合生产资源说明 plan 审核、保护项和回滚限制。

## 标准答案

Terraform 更新资源时会比较当前配置、state 中的资源属性和 provider 从云 API 刷新的真实状态。provider schema 会标明哪些字段可以原地更新，哪些字段变化必须替换资源。例如标签、描述、部分规格可能能原地改；子网、磁盘类型、启动模板等字段在某些资源上可能触发 destroy/create。plan 中的 `~`、`-/+`、`+/-` 等符号就是面试时必须看懂的风险信号。

默认替换通常是先销毁旧资源再创建新资源，具体顺序还受依赖图影响。`lifecycle` 可以改变 Terraform 对单个资源的处理策略：`create_before_destroy = true` 会先建新资源再删旧资源，适合减少中断，但要求名称、配额和依赖允许并存；`prevent_destroy = true` 会阻止删除关键资源，适合数据库、核心网络等高价值对象；`ignore_changes` 会忽略指定属性漂移，适合云平台或外部系统会自动改写的字段，但滥用会隐藏真实配置漂移。

生产中 lifecycle 不是万能保险。设置 `create_before_destroy` 可能导致短时间双份资源成本或命名冲突；`prevent_destroy` 会让正常重构失败，需要显式评估后调整；`ignore_changes` 会让 Terraform 放弃管理一部分字段。正确流程是先读 plan，识别替换原因，再按资源类型决定是否改配置、加 lifecycle、拆分资源或安排维护窗口。

## 简短回答

Terraform 由 provider diff 判断字段变化是原地更新还是替换。`lifecycle` 能控制替换顺序、防止删除或忽略指定字段，但它改变的是执行策略，不能替代 plan 审核和生产风险评估。

## 实战场景

一次 Auto Scaling Group 启动模板变更会替换实例。团队给启动模板使用 `create_before_destroy`，同时确认名称唯一、容量配额足够，并让负载均衡健康检查通过后再删除旧实例，避免服务窗口内无可用节点。

## 常见追问

### 追问 1：`create_before_destroy` 为什么会失败？

新旧资源需要并存，如果资源名称全局唯一、配额不足、IP/CIDR 冲突或上游依赖不能同时指向两份资源，先创建就会失败。使用前要检查命名和容量。

### 追问 2：`ignore_changes` 适合忽略哪些字段？

适合忽略由云平台或外部控制器持续改写、且团队明确不想由 Terraform 管理的字段，例如某些自动标签。不能用它掩盖安全组规则、数据库规格等核心配置漂移。

### 追问 3：`prevent_destroy` 卡住正常发布怎么办？

先确认 plan 中删除的原因和影响范围。如果确实需要删除，应通过代码评审临时移除保护或改造资源，而不是绕过 Terraform 直接手工删除。

## 易错点

- 只看到 plan 有更新，没有识别 `-/+` 代表替换。
- 滥用 `ignore_changes = all`，让 Terraform 失去管理意义。
- 给有固定名称的资源加 `create_before_destroy`，结果新资源无法创建。

## 相关命令 / 配置 / 示例

```hcl
resource "aws_launch_template" "web" {
  name_prefix   = "web-"
  image_id      = var.ami_id
  instance_type = var.instance_type

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_db_instance" "main" {
  identifier = "orders-prod"

  lifecycle {
    prevent_destroy = true
  }
}
```

```bash
terraform plan -out=change.tfplan
terraform show change.tfplan
```
