# 飞梭物流 · 逐题复习

复测慢请求链路和连接问题，再追问限流决策。

| 原答 | 方式 | 批改 | 需要验证 |
|---|---|---:|---|
| [Load 90 但 CPU 仍空闲？](../../../questions/023-001-002/attempts/20261116090000-demo.yaml) | 独立 | [84](../../../questions/023-001-002/evaluations/20261116090000-demo.yaml) | 还需确认存储侧限速 |
| [CoreDNS 延迟导致全链路偶发超时？](../../../questions/023-004-008/attempts/20261116091500-demo.yaml) | 独立 | [88](../../../questions/023-004-008/evaluations/20261116091500-demo.yaml) | 缺少跨区复现 |
| [Nginx 504 与上游超时边界？](../../../questions/023-004-028/attempts/20261116093000-demo.yaml) | 独立 | [84](../../../questions/023-004-028/evaluations/20261116093000-demo.yaml) | 需补偿对调用方的错误提示 |
| [MySQL 连接数耗尽？](../../../questions/023-005-005/attempts/20261117090000-demo.yaml) | 独立 | [79](../../../questions/023-005-005/evaluations/20261117090000-demo.yaml) | 没有说明限流解除条件 |
| [MySQL 主从延迟持续增长？](../../../questions/023-005-006/attempts/20261117091500-demo.yaml) | 独立 | [89](../../../questions/023-005-006/evaluations/20261117091500-demo.yaml) | 需要观察追平后的稳定性 |
| [MySQL 故障切换后的数据丢失边界？](../../../questions/023-005-007/attempts/20261117093000-demo.yaml) | 独立 | [83](../../../questions/023-005-007/evaluations/20261117093000-demo.yaml) | 缺少回切演练证据 |
| [事故中多个团队同时操作扩大故障？](../../../questions/023-010-001/attempts/20261118090000-demo.yaml) | 独立 | [51](../../../questions/023-010-001/evaluations/20261118090000-demo.yaml) | 并行操作会破坏因果判断 |
| [云盘 await 升高导致应用慢？](../../../questions/023-001-009/attempts/20261118091500-demo.yaml) | 独立 | [83](../../../questions/023-001-009/evaluations/20261118091500-demo.yaml) | 对照邻近节点排除应用变更 |
| [Kafka ISR 持续缩小与生产延迟？](../../../questions/023-002-002/attempts/20261118093000-demo.yaml) | 参考后 | [74](../../../questions/023-002-002/evaluations/20261118093000-demo.yaml) | 没有说明写入确认级别对可用性的影响 |
| [Kafka 磁盘满与 Retention 失效？](../../../questions/023-002-004/attempts/20261119090000-demo.yaml) | 独立 | [51](../../../questions/023-002-004/evaluations/20261119090000-demo.yaml) | 未核对分区倾斜和消费者积压，可能提前丢失所需数据 |
| [conntrack 表满导致新连接丢失？](../../../questions/023-004-012/attempts/20261119091500-demo.yaml) | 独立 | [72](../../../questions/023-004-012/evaluations/20261119091500-demo.yaml) | 缺少回收速率与流量增长的对照 |
| [AOF Rewrite 撑满磁盘？](../../../questions/023-006-005/attempts/20261119093000-demo.yaml) | 独立 | [69](../../../questions/023-006-005/evaluations/20261119093000-demo.yaml) | 还需计算增长速度和临时文件峰值 |

## 独立表现

计划 12 题，已提交 12 题，未答 0 题。独立 11 题，均分 75.7，达标 6 题。参考后作答单列，待评 0。

上次 DNS 题只说重启，本次先做内外域名对照。不过 Kafka 磁盘告警时仍想缩短全局保留时间，忽略落后消费者。

## 复测 · 023-002-004

同一主题有一个消费组落后两小时，改保留策略前需要什么证据？

**验收依据**　给出可回放窗口、最慢消费进度与磁盘增长速度，解释无法满足窗口时如何升级。
