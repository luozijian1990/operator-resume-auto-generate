# 如何解释 CloudWatch、CloudTrail、Config、SSM 与审计监控 的核心机制和生产限制？

# 题目：如何解释 CloudWatch、CloudTrail、Config、SSM 与审计监控 的核心机制和生产限制？

## 面试官考察点

- 能否讲清 CloudWatch 指标的命名空间/维度/分辨率模型，以及告警状态机的工作方式。
- 是否理解数据从产生到可查/可告警之间的延迟、采样和投递机制，这些直接影响排障和告警可靠性。
- 能否说出每个服务的硬性限制和计费陷阱：日志保留、自定义指标维度、Config 评估频率、SSM Agent 依赖。

## 回答思路

1. 从 CloudWatch 的数据模型讲起：指标如何组织、告警状态机如何流转、日志如何转指标。
2. 补充 CloudTrail 投递延迟、Config 评估触发方式这些容易被误解的时序机制。
3. 收口到生产限制：高基数维度爆炸、日志永不过期的成本、INSUFFICIENT_DATA 误报、SSM Agent 失联。

## 标准答案

CloudWatch 指标的数据模型是命名空间 + 指标名 + 维度。命名空间是逻辑容器（如 AWS/EC2 或自定义的 MyApp/Orders），维度是键值对（如 InstanceId=i-123）用来区分同名指标的不同来源。关键点是：每一组唯一的维度组合都是一条独立的指标线，维度基数高会让自定义指标数量和账单爆炸。指标有分辨率之分，标准分辨率 1 分钟、高分辨率可到 1 秒，但高分辨率指标和高频 PutMetricData 都更贵。

告警本质是一个状态机，在 OK、ALARM、INSUFFICIENT_DATA 三态间流转。你定义「N 个评估周期里有 M 个突破阈值」，触发后通过 SNS 通知、触发 Auto Scaling 或 EC2 动作。INSUFFICIENT_DATA 是生产里最容易踩的状态：当指标在某周期内没有数据点（如低流量接口、实例停了），告警进入这个状态，要专门配置 treatMissingData 决定它算正常、缺失还是告警，否则会出现「没流量被当成异常」或「真出事却不报警」。日志侧，CloudWatch Logs 可以用 Metric Filter 从日志行里提取关键字（如 ERROR）转成指标再叠告警，把非结构化日志接入告警体系。

时序机制要讲清两点。CloudTrail 不是实时的，管理事件通常在调用发生后几分钟（一般 15 分钟内）才投递到 S3/CloudWatch Logs，因此它适合事后审计而非实时告警，要实时拦截得靠 EventBridge 直接订阅事件。Config 的规则评估有两种触发方式：配置变更触发（资源一变就评估）和周期触发（按固定周期跑），知道这个才能解释「为什么改完资源没立刻看到合规状态变化」。

生产限制清单：CloudWatch Logs 默认保留是「永不过期」，不显式设保留期会让日志成本无限增长，这是最常见的浪费；Config 按记录的配置项和规则评估次数计费，全量记录所有资源类型可能很贵，应按需缩小记录范围；SSM 的所有操作都依赖 Agent 在线和实例角色权限，Agent 进程挂了或网络断了实例就会显示 Connection Lost，此时 Session Manager 和 Run Command 全部失效。

## 简短回答

CloudWatch = 命名空间/维度组织的指标 + OK/ALARM/INSUFFICIENT_DATA 状态机告警 + Metric Filter 把日志转指标。要记住 CloudTrail 有几分钟投递延迟不适合实时告警、Config 评估分变更触发和周期触发、日志默认永不过期会烧钱、SSM 全靠 Agent 在线。

## 实战场景

某低流量内部接口的可用性告警频繁误报 INSUFFICIENT_DATA。排查发现该接口夜间无请求，指标无数据点导致告警进入缺数状态又触发通知。把 treatMissingData 从默认改为 notBreaching、并把评估周期从 1 个拉长到 3 个中 2 个突破，误报消失。这正是告警状态机机制不理解时的典型坑。

## 常见追问

### 追问 1：CloudWatch 怎么从日志里产生告警？

用 Metric Filter：在日志组上定义一个过滤模式（如匹配 "ERROR" 或 JSON 字段 `$.statusCode = 5*`），命中的日志行被计成一个自定义指标，再对这个指标建普通的 Metric Alarm。这样非结构化日志也能驱动告警。

### 追问 2：自定义指标为什么会让账单暴涨？

CloudWatch 按唯一指标数计费，每一组不同的维度组合都是一条独立指标。如果把 userId、requestId 这类高基数字段塞进维度，指标数会随用户量线性甚至爆炸式增长。高基数应该用日志 + Logs Insights 查询，而不是塞进指标维度。

### 追问 3：实例在 SSM 里显示 Connection Lost 怎么排查？

按依赖链查：SSM Agent 进程是否运行、实例角色是否带 AmazonSSMManagedInstanceCore、到 ssm/ssmmessages/ec2messages 三个端点是否连通（公网或 VPC Endpoint）、实例时间是否漂移导致签名失败。任一环断都会失联。

## 易错点

- 把高基数字段塞进 CloudWatch 维度，指标数和账单失控。
- 用 CloudTrail 做实时告警，忽略它有数分钟投递延迟，实时拦截应改用 EventBridge。
- 不设 treatMissingData，低流量指标频繁误报或真故障漏报。

## 相关命令 / 配置 / 示例

```bash
# 自定义指标上报
aws cloudwatch put-metric-data --namespace MyApp/Orders --metric-name FailedCount --value 3 --unit Count
# 从日志建 Metric Filter
aws logs put-metric-filter --log-group-name /app/order --filter-name errors --filter-pattern "ERROR" --metric-transformations metricName=AppErrors,metricNamespace=MyApp/Orders,metricValue=1
# 告警处理缺失数据，避免低流量误报
aws cloudwatch put-metric-alarm --alarm-name app-errors --namespace MyApp/Orders --metric-name AppErrors --statistic Sum --period 300 --evaluation-periods 3 --datapoints-to-alarm 2 --threshold 5 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
# 给日志组设保留期，避免永不过期
aws logs put-retention-policy --log-group-name /app/order --retention-in-days 30
```
