# 织云协作 · 逐题复习

以控制变更影响面为主，最后练习共享组件升级。

| 原答 | 方式 | 批改 | 需要验证 |
|---|---|---:|---|
| [事故中多个团队同时操作扩大故障？](../../../questions/023-010-001/attempts/20261128090000-demo.yaml) | 独立 | [83](../../../questions/023-010-001/evaluations/20261128090000-demo.yaml) | 决策人缺席时的替补机制不清 |
| [备份存在但恢复演练失败？](../../../questions/023-010-002/attempts/20261128091500-demo.yaml) | 独立 | [75](../../../questions/023-010-002/evaluations/20261128091500-demo.yaml) | 没有核对可接受的数据损失窗口和实际恢复耗时 |
| [容器 CPU Throttling 但宿主机 CPU 不高？](../../../questions/023-003-004/attempts/20261128093000-demo.yaml) | 独立 | [84](../../../questions/023-003-004/evaluations/20261128093000-demo.yaml) | 还需核算节点余量和回退条件 |
| [Nginx 502 是连接拒绝还是错误响应？](../../../questions/023-004-027/attempts/20261129090000-demo.yaml) | 独立 | [85](../../../questions/023-004-027/evaluations/20261129090000-demo.yaml) | 补上摘除前剩余容量判断 |
| [Docker 日志撑满根盘？](../../../questions/023-001-001/attempts/20261129091500-demo.yaml) | 独立 | [82](../../../questions/023-001-001/evaluations/20261129091500-demo.yaml) | 没有验证已删除但仍被占用的文件 |
| [ImagePullBackOff 仅生产命名空间失败？](../../../questions/023-003-006/attempts/20261129093000-demo.yaml) | 独立 | [82](../../../questions/023-003-006/evaluations/20261129093000-demo.yaml) | 未验证节点到仓库的连通性 |
| [Admission Webhook 拖慢 APIServer？](../../../questions/023-003-015/attempts/20261130090000-demo.yaml) | 独立 | [54](../../../questions/023-003-015/evaluations/20261130090000-demo.yaml) | 没有划分必须执行的校验和允许降级的范围 |
| [StatefulSet 故障接管与副本数据安全？](../../../questions/023-003-018/attempts/20261130091500-demo.yaml) | 独立 | [68](../../../questions/023-003-018/evaluations/20261130091500-demo.yaml) | 如何证明旧写入者已隔离仍不清楚 |
| [Jenkins 队列积压但 Agent 看似在线？](../../../questions/023-008-019/attempts/20261130093000-demo.yaml) | 参考后 | [79](../../../questions/023-008-019/evaluations/20261130093000-demo.yaml) | 还要检查互斥锁和并发限制 |
| [共享库升级让大量 Pipeline 失败？](../../../questions/023-008-021/attempts/20261201090000-demo.yaml) | 独立 | [86](../../../questions/023-008-021/evaluations/20261201090000-demo.yaml) | 补充版本兼容策略 |
| [多可用区容量不足导致故障转移失败？](../../../questions/023-009-011/attempts/20261201091500-demo.yaml) | 独立 | [47](../../../questions/023-009-011/evaluations/20261201091500-demo.yaml) | 未核算副本预热速度与剩余区域容量 |

## 独立表现

计划 12 题，已提交 11 题，未答 1 题。独立 10 题，均分 74.6，达标 6 题。参考后作答单列，待评 0。

共享库回退已经能按项目试跑；准入异常却仍会全局跳过检查。能否控制影响范围取决于是否识别出了共享依赖。

## 复测 · 023-009-011

承接区只能提供六成容量，如何避免把第二个区域也压垮？

**验收依据**　按业务分层核算优先负载，加上预热和故障余量，列出放量暂停阈值。
