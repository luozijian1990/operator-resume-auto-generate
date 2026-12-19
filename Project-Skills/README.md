# 项目能力参考

原目录 44 份材料保留原有组织成熟度语境。下列能力卡是项目自行整理的工程实践扩展（2026-12），并非任何机构的官方更新。工具只用于举例和匹配，不能据此确认个人能力。

组织按单次人工操作、团队流程、标准化验证、指标驱动治理、跨团队持续改进观察 1–5 级。只有资料能够支撑时才判断。个人 L0 表示明确未接触，L1 能解释对象，L2 常规操作，L3 独立解决，L4 设计优化。缺证时未评估，不能把企业级别换算给个人。

方向映射见 [catalog.yaml](catalog.yaml)。dimension 对应 shared/competencies.yaml，skills 对应本地技能词典，示例项目用于回忆。更新时核对真实岗位、工程资料与面试反例，写明日期，不将行业判断作为候选人经历。

| 能力卡 | 回忆起点 | 证据维度 |
| --- | --- | --- |
| [Kubernetes 集群治理](modern/cluster.md) | 集群升级时业务副本无处调度 | 集群治理 |
| [云原生应用治理](modern/workloads.md) | 副本就绪后请求仍失败 | 工作负载 |
| [可靠性目标与错误预算](modern/slo.md) | 团队争议是否应暂停发布 | 可用性设计 |
| [可观测性工程](modern/telemetry.md) | 看板正常却无法解释用户超时 | 指标采集 |
| [告警治理工程](modern/alerts.md) | 告警风暴掩盖独立故障 | 告警治理 |
| [平台工程与开发者体验](modern/platform.md) | 新服务上线依赖平台人员逐项审批 | 跨团队协作 |
| [基础设施即代码](modern/iac.md) | 人工变更造成环境差异 | 云与自动化 |
| [GitOps 与渐进交付](modern/gitops.md) | 发布版本与实际状态不一致 | 发布恢复 |
| [运维研发与工程化](modern/engineering.md) | 批量任务超时重试导致重复执行 | 故障定位 |
| [FinOps 与云成本治理](modern/finops.md) | 成本下降但单位业务成本上涨 | 决策与收益 |
| [AI 辅助运维与 AIOps](modern/aiops.md) | 故障摘要遗漏关键信号 | 告警治理 |
| [AI Infra 与 GPU 运维](modern/gpu.md) | 训练排队长且设备利用不均 | 调度与资源 |
| [LLMOps 与模型服务治理](modern/llmops.md) | 模型版本升级后费用和尾延迟上升 | 容量规划 |
| [DevSecOps 与软件供应链](modern/supply.md) | 无法证明运行制品与审批版本一致 | 风险控制 |
| [高可用与韧性工程](modern/resilience.md) | 备用链路可连接但业务无法恢复 | 可用性设计 |
| [高级性能与内核诊断](modern/kernel.md) | 尾延迟波动但主机均值正常 | 系统资源 |

## 方法参考

- [Google SRE Workbook](https://sre.google/workbook/implementing-slos/) 与 [OpenTelemetry](https://opentelemetry.io/docs/concepts/signals/) 用于可靠性目标和观测维度。
- [CNCF 平台工程白皮书](https://tag-app-delivery.cncf.io/whitepapers/platforms/) 与 [FinOps Framework](https://www.finops.org/framework/) 用于平台服务和单位成本视角。
- [DORA 2025](https://dora.dev/research/2025/dora-report/) 用于 AI 辅助工程实践的背景。个人等级、访谈和示例由本项目设计。
