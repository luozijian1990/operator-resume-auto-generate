# MTTF、MTTR 能衡量什么，如何提升恢复能力？

# 题目：MTTF、MTTR 能衡量什么，如何提升恢复能力？

## 面试官考察点

- 围绕"MTTF、MTTR 与恢复能力评估"，是否能把发布结果和 SLO、错误预算、MTTR、监控、追踪、复盘联系起来。
- 是否知道用户影响指标比单纯进程存活更重要。
- 能否把 Toil、混沌工程和复盘行动项转化为自动化改进。

## 回答思路

1. 先区分 MTTF（平均故障间隔，衡量可靠性）、MTTR（平均恢复时间，衡量可恢复性）和 MTBF（MTTF+MTTR，完整故障周期）。说明互联网场景下降低 MTTR 的投入产出比通常优于提升 MTTF。
2. 将 MTTR 拆解为四段：MTTD（检测）、MTTI（定位）、MTTF（修复）、MTTV（验证），每段对应不同的优化手段——检测靠监控告警，定位靠日志追踪，修复靠回滚和降级开关，验证靠自动化测试和灰度。
3. 解释 CI/CD 如何直接降低 MTTR：小批量变更缩小故障范围、制品哈希快速定位版本、一键回滚缩短修复时间。

## 标准答案

MTTF 表示平均故障间隔，反映多久故障一次；MTTR 表示平均恢复时间，反映故障后多久恢复。互联网系统很难完全不故障，降低 MTTR 往往比单纯追求更高 MTTF 更实际。

提升 MTTR 的手段包括准确告警、Runbook、一键回滚、灰度发布、降级开关、备份恢复演练和事故指挥机制。CI/CD 的小批量变更和可追溯制品能显著缩小故障范围。

## 简短回答

MTTF 衡量"多久坏一次"，MTTR 衡量"坏了多久能恢复"。互联网系统做不到零故障，所以精力应该更多放在降低 MTTR 上：从 1 小时恢复到 5 分钟，用户体验差别巨大。做法就是把 MTTR 拆成四段——检测时间靠告警、定位时间靠日志和 trace、修复时间靠一键回滚和降级开关、验证时间靠自动化测试。CI/CD 的小批量变更是降低 MTTR 的根本方法：一次发布只改一个东西，出问题能秒级定位到具体 commit，回滚也不会牵连其他变更。

## 实战场景

一次发布后错误率升高，监控标签显示问题集中在新 image digest。团队先回滚止血，再在复盘中把缺失的发布前校验补进流水线。

## 常见追问

### 追问 1：MTTR 和 MTTF 哪个更值得优先优化？为什么？

MTTR 通常更值得优先优化。互联网系统 100% 不故障不现实，但 MTTR 从 1 小时降到 5 分钟，用户体验改善立竿见影。做法是投资自动化回滚、灰度发布、一键降级开关和 Runbook——这些直接缩短恢复时间。MTTF 的提升更依赖长期工程投入（架构韧性、测试覆盖），见效慢但根基更深。

### 追问 2：MTTR 这一个数字其实可以拆成几段？拆开后对优化有什么帮助？

可以拆成检测时间（MTTD，故障发生到被发现）、响应/定位时间（被发现到找到原因）、修复时间（开始处理到恢复）。拆开后能精准发现瓶颈：如果大头在 MTTD，要补监控告警；在定位阶段，要补日志、追踪和 Runbook；在修复阶段，要建一键回滚和降级开关。只看总 MTTR 容易盲目优化，拆段后才知道钱该花在哪。

### 追问 3：算 MTTR 时只统计了大故障，零散小故障不计入，这样的数字可信吗？

不太可信，容易给人"恢复很快"的错觉。MTTR 的统计口径必须事先约定清楚：哪些算 incident、按什么严重级别分桶、是否包含未达 SLO 影响的小抖动。更有意义的是按严重等级分别统计 MTTR，并看分布（P50/P90）而非单一平均值——一两次超长恢复会把平均拉高或被忽略。口径不统一的 MTTR 跨团队、跨时间对比都没有意义。

## 易错点

- 回答"MTTF、MTTR 与恢复能力评估"时只背定义，没有落到生产约束。
- 只看机器存活，不看用户成功率。
- 追求 100% 可用性但不考虑成本。

## 相关命令 / 配置 / 示例

```promql
# 按严重级别分桶的 MTTR 查询（Prometheus recording rule）
groups:
- name: mttr_metrics
  rules:
  - record: incident:duration_seconds
    expr: |
      max by (incident_id, severity) (incident_end_time - incident_start_time)

# P50/P90/P99 恢复时间分布
histogram_quantile(0.50,
  sum by (le) (rate(incident_duration_seconds_bucket[30d])))
```
```bash
# 从 PagerDuty/Alertmanager 统计近 30 天 incident 的 MTTR 分布
curl -s -H "Authorization: Token token=YOUR_KEY" \
  "https://api.pagerduty.com/incidents?since=$(date -d '30 days ago' +%Y-%m-%d)T00:00:00Z&statuses[]=resolved&limit=100" \
  | jq '[.incidents[] | {id: .id, duration: (.resolved_at[:19] + "Z" | fromdate) - (.created_at[:19] + "Z" | fromdate)}]'
```
