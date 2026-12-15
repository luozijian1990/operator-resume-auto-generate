# 如何解释 Lambda、API Gateway 与无服务器运行模型 的核心机制和生产限制？

# 题目：如何解释 Lambda、API Gateway 与无服务器运行模型 的核心机制和生产限制？

## 面试官考察点

- 能不能讲清执行环境的生命周期：冷启动、热复用、INIT 阶段、并发与执行环境的一一对应关系。
- 能不能把并发模型说透：账号并发配额、Reserved Concurrency、Provisioned Concurrency 三者的区别和用途。
- 能不能把"按 GB-秒计费"和性能、成本联系起来，理解内存档位同时决定 CPU。

## 回答思路

1. 从执行环境生命周期切入，解释为什么会有冷启动以及冷启动发生在哪个阶段。
2. 讲并发的本质——一个执行环境同一时刻只处理一个请求，并发数等于同时存活的执行环境数。
3. 区分三种并发控制手段，说明各自解决什么问题。
4. 把内存、CPU、计费、超时这几个旋钮串起来讲生产取舍。

## 标准答案

Lambda 的核心机制是执行环境（execution environment）的复用。一次调用进来，如果没有空闲环境，平台会新建一个：下载代码、启动运行时、执行 handler 外的初始化代码（INIT 阶段），这就是冷启动。之后这个环境会被保留一段时间复用，后续命中它的请求是热启动，没有初始化开销。所以把数据库连接、SDK 客户端放在 handler 外初始化，可以被热请求复用。VPC 内的函数因为要绑定 ENI，过去冷启动很慢，现在用 Hyperplane ENI 已大幅改善。

并发是理解 Lambda 最关键的一点：一个执行环境同一时刻只处理一个请求，所以并发数就是同时存活的执行环境数量。账号在每个区域有一个默认并发配额（常见为 1000，可申请提升），所有函数共享。Reserved Concurrency 给某个函数划一块专属配额，既保证它有容量，又限制它最多占用多少（防止它打爆下游）。Provisioned Concurrency 则是预热好一批环境常驻待命，专治冷启动——对延迟敏感的同步接口才值得花这个钱，因为它即使没请求也按时长计费。

计费和性能由内存档位统一控制：你只配内存（128MB~10GB），CPU 和网络带宽随内存等比例分配。所以提高内存往往同时变快，单次时长缩短后总成本反而可能下降——这是 Lambda 调优里反直觉但很实用的一点，可以用 Lambda Power Tuning 找性价比最优档位。

生产限制要记牢：单次最长 15 分钟、同步调用 payload 6MB / 异步 256KB、`/tmp` 默认 512MB（可扩到 10GB）、部署包 zip 解压后 250MB（容器镜像 10GB）。同步链路里这些限制叠加冷启动，会直接反映到用户侧延迟和 4xx/5xx 上。Athena、Lambda 这类是真正的无服务器服务（Athena 按扫描数据量计费），而 RDS/EC2 不是，回答"哪些服务无服务器"时要能说出判断标准：有没有常驻实例和容量管理。

## 简短回答

Lambda 靠执行环境复用工作：新建环境跑 INIT 就是冷启动，复用就是热启动。并发数等于同时存活的环境数，受账号配额限制；Reserved Concurrency 划专属并预防打爆下游，Provisioned Concurrency 预热环境消除冷启动。内存档位同时决定 CPU，调大内存常常更快更省。硬限制是 15 分钟、payload 6MB、`/tmp` 最大 10GB。

## 实战场景

一个面向用户的查询接口 P99 延迟周期性飙到 3 秒，排查发现是冷启动叠加 VPC ENI 初始化。短期对该函数开 Provisioned Concurrency 预热 20 个环境压住冷启动尖刺；中期把放在 handler 内的 DynamoDB 客户端初始化挪到 handler 外复用连接，P99 稳定回落到 200ms 以内，并发预热也能随 Application Auto Scaling 按时段调整省成本。

## 常见追问

### 追问 1：Reserved Concurrency 和 Provisioned Concurrency 到底差在哪？

Reserved 是"配额管理"——给函数划一块专属并发上限，不预热，冷启动照旧，主要用于隔离和限流；Provisioned 是"预热实例"——提前把 N 个环境初始化好常驻，专门消除冷启动，但即使没流量也按时长收费。两者可叠加：先划 Reserved 再在其中开 Provisioned。

### 追问 2：函数偶发超时但下游很快，可能是什么？

常见是并发被限流（Throttles 指标上升）导致请求排队、冷启动 INIT 阶段过重（大依赖、同步拉远程配置）、或 VPC 内 DNS/ENI 解析慢。先看 Throttles 和 Init Duration，再决定是提并发配额还是优化初始化代码。

### 追问 3：为什么有人把 Lambda 内存从 512MB 调到 1769MB 反而更省钱？

1769MB 约对应 1 个完整 vCPU，CPU 密集型任务在这个档位执行时间可能缩短一半多。计费是内存 × 时长，时长降幅超过内存涨幅时总成本就下降，所以盲目压低内存不一定省钱。

## 易错点

- 在 handler 函数体内每次都重新创建数据库连接/SDK 客户端，浪费热环境复用的红利。
- 误以为 Provisioned Concurrency 能"省钱"，其实它是花钱买延迟确定性，空闲也计费。
- 只调小内存追求单价低，忽略执行时间变长后总成本和超时风险反而上升。

## 相关命令 / 配置 / 示例

```bash
aws lambda put-provisioned-concurrency-config --function-name query-api \
  --qualifier live --provisioned-concurrent-executions 20
aws lambda put-function-concurrency --function-name query-api \
  --reserved-concurrent-executions 100
aws cloudwatch get-metric-statistics --namespace AWS/Lambda --metric-name Throttles \
  --dimensions Name=FunctionName,Value=query-api --start-time 2026-06-23T00:00:00Z \
  --end-time 2026-06-24T00:00:00Z --period 300 --statistics Sum
```
