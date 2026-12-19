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
            target="SRE / 平台运维",
            cities="上海",
            directions=["业务稳定性", "云平台运维", "平台工程"],
            goal="跟进生产事件从发现、恢复到复盘与整改的全过程",
            history="六年运维经验，近三年参与零售平台运维、结算服务发布检查和线上值班。",
        )
    )

    def item(
        title,
        area,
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
        "结算发布与大促回滚演练",
        "gitops",
        "发布时需要辨别副本就绪与结算业务恢复之间的差异。",
        "参与维护 72 个节点的 Kubernetes 集群，按当班负责人的决定执行回滚并检查恢复。",
        "按版本核对副本、结算成功率和订单量，将失败样本交给支付研发确认。",
        "与支付研发、客服完成两次回滚预演，第二次把按版本检查结算成功率纳入发布清单。",
        [
            "参与 Kubernetes 工作负载滚动发布检查。",
            "按版本对比结算成功率与请求量，判断业务恢复情况。",
            "执行经批准的回滚并复查交易结果。",
            "组织值班同事记录告警、回滚决定与恢复时点。",
        ],
        "A、B、E",
        "无最终审批权，不能声称独立建设集群、自动回滚或缩短恢复时间。",
    )
    b = item(
        "Prometheus 采集与告警路由",
        "telemetry",
        "值班期间需要核对看板缺失指标和通知对象。",
        "负责采集检查和告警路由维护。",
        "检查目标状态，在 Exporter 主机核对进程、端口和指标返回。",
        "按服务核对告警是否发给对应值班人员。",
        [
            "使用 Prometheus 检查采集目标状态。",
            "通过进程、端口及指标返回核对 Exporter 本机状态。",
            "按服务维护告警路由和值班通知对象。",
        ],
        "C",
        "未独立建设监控平台。",
    )
    item(
        "指标标签清理",
        "alerts",
        "待核实标签影响范围。",
        "参与标签清理。",
        "",
        "",
        [],
        "D",
        "缺少活跃序列与内存变化记录，先核对操作日志。",
        False,
    )

    def draft(title, mode, style, ordered, run="", n=None):
        return career.resume(
            career.Draft(
                title=title,
                mode=mode,
                style=style,
                projects=[x["id"] for x in ordered],
                skills=[s for x in ordered for s in x["skills"]][:6],
                profile=p["version"],
                versions={x["id"]: x["version"] for x in ordered},
                run=run,
                n=n,
                confirmed=True,
            )
        )

    draft("平台运维工程师", "基础", "结合", [a, b])
    draft("可观测性运维", "方向", "技术", [b, a])
    run = "shanghai-ops"
    if (core.DATA / "recruiting" / run / "result.yaml").is_file():
        draft("业务保障 SRE", "岗位", "业务", [a, b], run, 1)
        draft("高级运维工程师", "岗位", "结合", [a, b], run, 58)
