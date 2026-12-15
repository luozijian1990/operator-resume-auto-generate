# 如何解释 CodeDeploy、Elastic Beanstalk、CDK、Quick Starts 与交付平台 的核心机制和生产限制？

# 题目：如何解释 CodeDeploy、Elastic Beanstalk、CDK、Quick Starts 与交付平台 的核心机制和生产限制？

## 面试官考察点

- 能否讲清三种部署策略（滚动/蓝绿/金丝雀）的机制差异，以及各自的回滚速度与资源成本。
- 能否说出自动回滚靠什么触发：CloudWatch Alarm、部署生命周期 Hook 的健康校验。
- 能否点出"应用能回滚但数据库 schema 回不去"这类核心生产限制。

## 回答思路

1. 先把发布策略的机制讲清：流量怎么切、旧版本何时下线、失败怎么察觉。
2. 再讲自动回滚的触发链路：Hook 健康校验 + CloudWatch Alarm。
3. 最后落到生产限制：数据库向前兼容、容量预留、灰度可观测性。

## 标准答案

发布策略的机制差异决定了回滚速度和成本。滚动（Rolling）是按批替换实例，省资源但回滚也要逐批退，期间新旧版本并存、要求接口兼容；蓝绿（Blue/Green）是另起一套完整新环境，健康后整体切流量，回滚就是把流量切回旧环境、几乎瞬时，代价是部署期双倍资源；金丝雀（Canary，CodeDeploy 里如 `Canary10Percent5Minutes`）先切一小部分流量观察一段时间再放全量，能在小爆炸半径内发现问题。CodeDeploy 在 ECS/Lambda 上常配两个目标组或 Lambda 别名权重来实现蓝绿/金丝雀。

自动回滚不是凭感觉，而是有触发链路。CodeDeploy 的部署生命周期 Hook（如 `BeforeAllowTraffic`、`AfterAllowTraffic`、EC2 上的 `ValidateService`）跑健康校验脚本，校验失败即回滚；同时可绑定 CloudWatch Alarm（5xx 率、p99 延迟、错误数），告警进入 ALARM 立即触发回滚。Beanstalk 自身也有环境健康（Enhanced Health）和不可变/滚动部署的自动回退。所以一个完整的发布要把"健康探针 + 业务指标告警 + 自动回滚"串起来，否则部署状态 SUCCEEDED 但业务其实已挂。

生产限制是这题的分水岭。最经典的是数据库：应用能秒切回旧版本，但已执行的 schema 迁移（删列、改类型）回不去——所以迁移必须向前兼容、分阶段（先加列再切流量再清理）。其次是容量：蓝绿要预留双份资源，配额或成本不够会卡在部署中。再就是灰度的可观测性：金丝雀窗口期内如果没有按版本切分的指标，根本看不出新版本是否变差，等于白灰度。

## 简短回答

三策略机制：滚动=按批换（省资源、回滚慢、需新旧兼容）；蓝绿=另起整环境整体切流（回滚瞬时、双倍资源）；金丝雀=先切一小部分观察再放量（小爆炸半径）。自动回滚靠生命周期 Hook 健康校验 + CloudWatch Alarm（5xx/延迟）触发。核心生产限制：DB schema 迁移不可逆（必须向前兼容、分阶段）、蓝绿要双份容量、灰度要有按版本切分的指标否则白灰度。

## 实战场景

ECS 服务上线一个改了响应结构的版本。用 CodeDeploy 蓝绿接两个目标组，先金丝雀切 10% 流量 5 分钟，绑定 ALB 5xx 与 p99 延迟两个 CloudWatch Alarm；数据库改动拆成"先加新列（兼容旧版）→ 切流量 → 下个发布再删旧列"，确保任一时刻回滚都不破坏数据。

## 常见追问

### 追问 1：蓝绿和金丝雀都能快速回滚，为什么还要分？

蓝绿是"全量新环境健康后一次性切"，回滚是整体切回，但问题要等切了全量才暴露；金丝雀先切一小部分流量、用真实流量在小爆炸半径内验证，能更早、更便宜地发现问题。对高风险变更优先金丝雀。

### 追问 2：部署显示成功但业务不可用，问题出在哪？

多半是发布流程缺少业务级健康校验：只判断进程起来了就算成功。要在 `ValidateService`/`AfterAllowTraffic` Hook 里做真实接口探活，并绑定 5xx/延迟的 CloudWatch Alarm，让指标异常直接触发回滚，而不是只看部署状态。

### 追问 3：应用回滚了，但数据库已经改了表结构，怎么办？

这正是不能只回应用的原因。迁移必须设计成向前兼容、可分阶段：先做加列等兼容性变更并部署、确认稳定后再切流量、再用后续发布清理旧结构。破坏性变更（删列/改类型）绝不和切流量放同一次发布。

## 易错点

- 部署脚本只判断进程启动、不做业务探活，状态成功但接口实际报错。
- 蓝绿发布没预留双份容量，部署中途因配额/成本不足卡死。
- 把破坏性 schema 迁移和应用发布绑在一起，应用一回滚数据就对不上。

## 相关命令 / 配置 / 示例

```yaml
# CodeDeploy appspec：用生命周期 Hook 做发布前后的业务健康校验
version: 0.0
os: linux
hooks:
  ApplicationStart:
    - location: scripts/start.sh
      timeout: 180
  ValidateService:                 # 真实接口探活，失败即触发回滚
    - location: scripts/healthcheck.sh
      timeout: 120
```

```bash
# ECS 蓝绿 + 金丝雀，绑定告警自动回滚
aws deploy create-deployment \
  --deployment-group-name ecs-bluegreen \
  --deployment-config-name CodeDeployDefault.ECSCanary10Percent5Minutes
```
