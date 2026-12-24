"""Replay the fictional candidate. Use only in the disposable preview workspace."""

import career
import core


def seed():
    if career.active():
        return
    p = career.profile(
        career.Profile(
            name="林舟",
            role="平台运维工程师",
            years="6 年",
            degree="本科",
            target="SRE / 业务稳定性 / 平台运维",
            adjacent="应用运维、云平台运维、可观测性运维",
            cities="上海",
            minimum=25,
            expected="28-38K",
            reject=["外包", "长期驻场", "夜班"],
            directions=["业务稳定性", "云平台运维", "平台工程"],
            preferences="看重清晰的值班轮换、变更审批边界与事故复盘闭环，希望从发布执行与排障延伸到容量治理与 SLO 建设。",
            goal="跟进生产事件从发现、恢复到复盘与整改的全过程，并向容量规划、全链路观测与稳定性治理延伸",
            history="六年互联网与零售平台运维经验（2020.07 – 2026.11）：前三年负责 CentOS/Ubuntu 服务器、Nginx、MySQL/Redis 常规维护与 Jenkins 应用发布；近三年在零售平台运维组参与维护 72 节点生产 Kubernetes 集群（约 1,400 Pod），负责结算与订单核心链路发布护航、Prometheus 采集排障、告警路由维护及 7×24 On-call 轮值。",
            style="结合",
            days=30,
        )
    )

    def item(
        title,
        area,
        period,
        problem,
        role,
        action,
        result,
        skills,
        source,
        boundary,
        confirmed=True,
    ):
        return career.project(
            career.Project(
                title=title,
                area=area,
                company="零售平台",
                period=period,
                problem=problem,
                role=role,
                action=action,
                result=result,
                skills=skills,
                source="潮汐集市 / preparation/02-materials.md · " + source,
                boundary=boundary,
                confirmed=confirmed,
            )
        )

    a = item(
        "核心结算链路发布护航与大促回滚演练体系",
        "gitops",
        "2024.06 – 2026.10",
        "零售平台结算服务承载日均 180 万笔订单、大促峰值 4,200 TPS，运行在 72 节点生产 Kubernetes 集群。历史发布仅依赖 Deployment Ready 探针判定成功，曾出现新版本 Pod 全部就绪但支付回调签章异常、结算失败率飙升至 4.8% 的漏判事件；大促前急需建立“技术就绪≠业务恢复”的发布验收与回滚预演标准。",
        "担任结算链路核心值班运维与发布执行接口人：在当班负责人批准下执行灰度冻结与回滚操作，独立负责发布期间的版本流量对比、失败样本抽样、合成订单验证及跨研发/客服的预演清单迭代。",
        "1）拆分版本维度观测：在灰度 10% 阶段通过 Ingress/网关日志与 Prometheus 按 release version 拆解结算成功率、P99 耗时与订单量，避免被全量均值掩盖异常；2）界定回滚前数据兼容核查：回滚前与支付研发核对本次变更是否涉及 DB Schema 或消息体不兼容，确认可逆后再执行 `kubectl rollout undo` 并冻结 ArgoCD/流水线自动同步；3）建立双端业务验收：回滚后不只看 Pod Running，而是结合合成测试订单与客服实时失败单量做恢复复核；4）沉淀复盘闭环：首次预演暴露“仅看容器健康会漏判交易失败”后，第二次将“按版本对照结算成功率、明确告警/审批/恢复三时点”写入团队标准发布检查清单。",
        "联合支付研发与客服团队完整落地两次双十一/618 级大促回滚预演，覆盖结算、优惠券、支付回调 3 条核心链路；发布检查清单被纳入零售平台运维组 12 个核心服务的上线必检项，近一年重大发布中未再发生因误判健康状态导致的回滚延迟。",
        [
            "参与 72 节点 Kubernetes 核心交易链路的灰度发布护航与版本对照。",
            "按版本拆解结算成功率与订单量，建立“技术就绪与业务恢复分离”的验收标准。",
            "规范执行经批准的回滚操作，完成数据兼容性确认与合成订单恢复复核。",
            "跨支付研发与客服协同开展大促回滚预演，迭代团队标准发布检查清单。",
        ],
        "A、B、E（大促演练记录、发布检查清单 v2、值班交接日志）",
        "无最终生产回滚审批权（由当班负责人拍板）；未独立建设自动化回滚平台；因两次演练故障注入复杂度不同，不声称无同口径基线支撑的 MTTR 缩短百分比。",
    )
    b = item(
        "Prometheus 生产指标采集治理与 Alertmanager 告警路由维护",
        "telemetry",
        "2024.03 – 2026.11",
        "生产环境部署双副本 Prometheus 采集 72 节点及 160+ 核心微服务指标，值班期间频繁出现“看板指标突然断流但 Exporter 主机进程正常”以及“告警发错值班组或被重复噪声淹没”两类痛点，导致排障初期经常在 Grafana 查询语句上浪费 15–20 分钟。",
        "负责业务线 Prometheus 指标采集可用性巡检、采集链路断流定界，以及 Alertmanager 告警路由、抑制规则与值班表维护。",
        "1）建立采集端倒推排障路径：遇到看板断流先核对 Prometheus Targets 列表、Service Discovery 服务发现结果与 `relabel_configs` 规则，区分“目标已消失（SD/relabel 丢弃或分片迁移）”与“目标存在但抓取失败（查 `lastError`、网络 ACL、TLS 与抓取超时）”，再登 Exporter 主机验证进程与 `/metrics` 返回；2）规范恢复验收口径：修复后强制观察连续 2 个 scrape_interval（60s）确认 `up == 1`、关键指标时间戳新鲜度及告警规则评估恢复；3）治理 Alertmanager 路由树：按 `service / env / severity` 重构 28 条路由规则，将核心交易 P0 告警与测试环境噪声分离，配置 `inhibit_rules` 抑制节点宕机引发的派生 Pod 告警并校验钉钉/企微通知回执。",
        "保障结算、订单、库存三大核心业务线 160+ 服务的采集连续性与告警准确送达，消除多起值班组错配导致的漏报；沉淀《Prometheus 采集断流分段排查 SOP》供值班团队复用。",
        [
            "熟练从 Prometheus Service Discovery、relabel、Target lastError 定位采集断流。",
            "掌握 Exporter 本机进程、端口、TLS 与抓取超时排查及双周期恢复验收。",
            "按业务域维护 Alertmanager 路由树、静默窗口与告警抑制规则。",
        ],
        "C（采集排障工单、Alertmanager 路由配置变更记录）",
        "未从零搭建公司级监控平台，也未主导全量告警降噪重构项目；多租户共享采集任务下的单租户限流隔离尚缺生产实操证据。",
    )
    c = item(
        "72 节点 Kubernetes 集群日常稳定性维护与调度故障排查",
        "cluster",
        "2023.11 – 2026.11",
        "零售平台生产集群包含 72 台物理/云主机节点、约 1,400 个在线 Pod，业务大促扩容与日常宿主机内核/硬件维护期间，多次出现“集群整体 CPU 利用率仅 30% 但新 Pod 持续 Pending”以及节点排水导致短时连接中断的问题。",
        "作为平台运维核心成员，负责集群日常巡检、Pod 调度与启动异常排障、节点维护窗口上下线及资源 Requests/Limits 合理性复核。",
        "1）标准化 Pending 排障链路：通过 `kubectl describe pod` 与事件日志核对 `PodScheduled` 失败原因，逐节点对比 `Allocatable` 与已分配 `Requests` 识别内存碎片与大规格 Pod 装不下问题，同时检查 `nodeAffinity / podAntiAffinity / Taints` 拓扑约束是否把候选节点锁死在单一可用区；2）排查 CrashLoopBackOff 根因：结合 `lastState.terminated.exitCode`（137 区分 cgroup OOMKilled 与 livenessProbe 误杀）、`dmesg` 内核日志与启动耗时，推动业务调整探针 `initialDelaySeconds` 与内存 Limit；3）规范节点维护操作：节点下线前核对 PDB（PodDisruptionBudget）与副本分布，执行 `cordon` 阻断新调度后分批 `drain` 并实时观察网关 5xx 与 Pod 优雅终止（preStop）。",
        "近两年累计完成 40+ 次生产节点硬件/系统维护窗口平滑排水，未引发核心交易级中断；编写 Pod Pending 与 CrashLoopBackOff 排查手册，帮助 3 名新值班成员独立承接常规容器工单。",
        [
            "结合 Kubernetes Events、Requests/Allocatable 碎片与亲和性定位 Pod 调度失败。",
            "区分 ExitCode 137 的 OOMKilled 与探针误杀，定位 CrashLoopBackOff 根因。",
            "结合 PDB 与优雅终止规范执行节点 cordon/drain 维护并验证流量平滑切换。",
        ],
        "A、F（集群巡检记录、节点维护变更单、排障 SOP 文档）",
        "并非集群底层架构设计者；未独立主导跨大版本控制面升级、etcd 灾备重建或底层 CNI/CSI 插件源码级改造。",
    )
    d = item(
        "大促订单链路连接池抖动应急定界与跨团队止损",
        "resilience",
        "2025.10 – 2026.06",
        "大促晚高峰期间订单创建接口 P99 耗时从 120ms 骤增至 3.8s、超时率升至 6.2%，但订单服务 Pod 的 CPU（35%）与内存（52%）均在安全水位，传统“看宿主机负载或直接全量重启”不仅无法定位问题，还可能引发缓存雪崩。",
        "担任当班应急运维接口人，负责 15 分钟内完成故障影响面定界、指标与日志取证、协同研发确认止损方案并执行分批摘流与恢复验证。",
        "1）排除基础设施与单点发布：按发布版本与所在节点拆分超时日志分布，对比宿主机网络重传、DNS 延迟与 Ingress 排队时间，迅速排除单节点硬件与新版本引入；2）锁定应用连接池与下游等待：调取 JVM/应用指标与链路日志，发现数据库连接池活跃占比达 100% 且伴随大量 `getConnection timeout`，同时核对 MySQL 慢查询日志与行锁等待时间窗完全吻合；3）克制止损避免雪崩：反对直接全量重启 Pod，协同订单研发与 DBA 在网关层对非核心查询接口执行临时限流，对受影响严重的 4 个实例分批摘流重启释放僵尸连接；4）事后补齐观测盲区：复盘后将“数据库连接池活跃占比 >85%”与“下游 RPC 超时率”纳入大促核心巡检看板与预警规则。",
        "在 22 分钟内控制订单超时扩散并恢复核心下单通道，避免了盲目全量重启导致的二级故障；新增的 6 项连接池与慢查询联动指标在后续两次大促中提前捕获 1 次潜在慢 SQL 风险。",
        [
            "面对 CPU/内存正常但业务超时场景，能按版本、节点与上下游链路快速定界。",
            "结合应用连接池指标、超时日志与 MySQL 慢查询日志协同研发定位根因。",
            "具备克制止损意识，通过网关限流与分批摘流避免盲目全量重启引发雪崩。",
        ],
        "G（大促故障复盘报告、巡检看板新增指标记录）",
        "SQL 索引优化与连接池参数代码修复由研发和 DBA 完成，本人职责边界在于现场快速定界、多维指标举证、止损执行与事后观测补齐。",
    )
    item(
        "高基数指标标签清理（待核实基线日志）",
        "alerts",
        "2025.08 – 2025.11",
        "部分业务接口将动态 `order_id / user_id` 写入 Prometheus Label，引发 TSDB 活跃时间序列（head series）膨胀及内存水位偏高，需评估清理范围与内存收益。",
        "协助监控组排查高基数指标来源并参与配置 `metric_relabel_configs` 清理部分动态标签。",
        "",
        "",
        [],
        "D（个人值班笔记草稿，尚缺清理前后变更单）",
        "缺少清理前后的活跃序列数（`prometheus_tsdb_head_series`）、Prometheus 内存 RSS 降幅及 `metric_relabel_configs` 变更单记录；仅凭口头记忆无法在面试中证明收益口径与是否误伤下游看板，核实原始操作日志前不写入任何投递简历。",
        False,
    )

    def draft(title, mode, style, ordered, run="", n=None):
        picked = []
        for x in ordered:
            picked.extend(x["skills"][:2])
        return career.resume(
            career.Draft(
                title=title,
                mode=mode,
                style=style,
                projects=[x["id"] for x in ordered],
                skills=picked[:5],
                profile=p["version"],
                versions={x["id"]: x["version"] for x in ordered},
                run=run,
                n=n,
                confirmed=True,
            )
        )

    draft("平台运维工程师（基础版 · STAR 结合）", "基础", "结合", [a, b, c])
    draft("可观测性与稳定性运维（方向版 · 技术演进）", "方向", "技术", [b, c, d])
    run = "shanghai-ops"
    if (core.DATA / "recruiting" / run / "result.yaml").is_file():
        draft("高级运维工程师（#58 青禾互动科技 · 定制版）", "岗位", "结合", [a, b, d], run, 58)
        draft("业务保障 SRE（#1 星穹智算科技 · 定制版）", "岗位", "业务", [a, d, b], run, 1)
