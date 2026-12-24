"""Validate personal conclusions and project the same evidence into readable reports."""

from market_report import ratio, table

DIMENSIONS = ["职业方向", "技能", "经验与职责", "薪资", "工作偏好", "JD 清晰度"]
STATES = {"已验证", "部分验证", "存在风险", "已改善", "待复测", "证据不足", "证据冲突"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, keys):
    for key in keys.split():
        require(
            isinstance(obj.get(key), str) and obj[key].strip(), f"缺少有效字段 {key}"
        )


def numbers(ids):
    return "、".join(f"#{i}" for i in ids)


def blocks(lines):
    return "\n\n".join(line for line in lines if line) + "\n"


def validate_level(levels, reviews, evidence, resume):
    index = {v["id"]: v for v in levels}
    for key, review in reviews.items():
        require(key in index, f"技能不在样本内 {key}")
        fields(review, "level status basis limit")
        require(
            review["status"] in STATES
            and review["level"] in ("unknown", "L0", "L1", "L2", "L3", "L4"),
            "未知能力状态或等级",
        )
        require(
            review.get("quote") and review["quote"] in resume,
            f"{key} 的简历引文无法定位",
        )
        require(all(ref in evidence for ref in review["refs"]), f"{key} 的面试引用无效")
        require(
            index[key]["candidate_level"] in ("unknown", review["level"]),
            f"{key} 等级与画像冲突，请先复核",
        )
        require(
            review["status"] != "证据不足" or review["level"] == "unknown",
            "缺证不能定级",
        )
        index[key].update(candidate_level=review["level"], assessment=review)
    return index


def ranking_report(data, valid):
    ranked, blocked = data["ranking"], data["blocked"]
    context = data["selection"]
    fields(context, "scope comparison gaps")
    for r in ranked + blocked:
        fields(r, "reason risk ask confidence")
        require(r["confidence"] in ("高", "中", "低"), "无效置信度")
    require(
        len({tuple(r["missing"]) for r in ranked}) <= 1,
        "评分口径不同，请统一未评维度后再比较",
    )
    lines = [
        "# 投递决策",
        f"目标：{data['profile']['goal']}",
        f"有效 {len(valid)} 个，已复核 {len(ranked) + len(blocked)} 个，参与排序 {len(ranked)} 个，硬性冲突 {len(blocked)} 个，待复核 {len(data['pending'])} 个。",
        context["scope"],
        "## 优先行动",
        *[
            f"{i}. #{r['n']} {valid[r['n']]['job_name']} · {r['ask']}"
            for i, r in enumerate([r for r in ranked if r["score"] >= 55][:3], 1)
        ],
        context["comparison"],
    ]
    if ranked:
        lines += [
            "## 同口径比较",
            f"已评权重 {ranked[0]['base']}/100。未评项：{'、'.join(ranked[0]['missing']) or '无'}。按可评满分折算，不能据此预测录用概率。",
            table(
                ["顺序", "岗位", "标价", "结论", "折算分", "置信度"],
                [
                    [
                        i,
                        f"#{r['n']} {valid[r['n']]['job_name']}",
                        valid[r["n"]]["salary"],
                        r["label"],
                        r["score"],
                        r["confidence"],
                    ]
                    for i, r in enumerate(ranked, 1)
                ],
            ),
            "## 判断依据",
        ]
    for r in ranked + blocked:
        j = valid[r["n"]]
        if blocked and r is blocked[0]:
            lines.append("## 硬性冲突 · 单独列出")
        lines.extend(
            [
                f"### #{r['n']} {j['company_name']} · {j['job_name']}",
                r["reason"],
                "停止原因：" + r["stop"]
                if r.get("stop")
                else "　".join(
                    f"{k} {v}" for k, v in zip(DIMENSIONS, r["scores"]) if v is not None
                ),
                f"风险：{r['risk']} 需确认：{r['ask']}",
            ]
        )
    lines.extend(
        [
            "## 多个岗位反复出现的缺口",
            context["gaps"],
            "## 待复核",
            numbers(data["pending"]) or "没有遗漏岗位。",
        ]
    )
    return blocks(lines)


def dive_report(n, d, job, profile, decision):
    fields(d, "verdict role fit gate risk progress resume_change confidence")
    require(
        d["mapping"] and all(len(row) == 3 and all(row) for row in d["mapping"]),
        "要求、证据与判断不可缺失",
    )
    require(
        len(d["plan"]) == 3 and all(d["plan"]), "需要今天、三天内、一周内的准备策略"
    )
    require(
        d["probes"] and all(len(row) == 2 and all(row) for row in d["probes"]),
        "需要追问与验收点",
    )
    if decision and (decision.get("stop") or d.get("stop")):
        require(
            d.get("stop") == decision.get("stop"),
            f"岗位 #{n} 深析未对齐硬性冲突，请同步 ranking 和 dives 的 stop",
        )
    lines = [
        f"# #{n} · {job['job_name']}",
        d["verdict"],
        f"{job['company_name']} · {job['salary']} · 经验标签 {job['experience']} · {job['degree']} · 置信度{d['confidence']}",
        "## 真实职责与职业方向",
        d["role"],
        f"求职目标：{profile['goal']}",
        d["fit"],
        "## 投递前先核实",
        d["gate"],
        d["risk"],
    ]
    if decision:
        lines.extend(
            [
                decision.get("stop")
                or f"批量决策：{decision['label']}，已评权重 {decision['base']}/100。",
                decision["ask"],
            ]
        )
    lines += [
        "## 简历能证明什么",
        profile["resume"],
        table(["岗位要求", "经历", "判断"], d["mapping"]),
        "## 相似岗位与可迁移范围",
        *[f"**{app}**　{note}" for app, note in d["relations"].items()],
    ]
    if d["evidence"]:
        lines.append(
            table(
                ["时间", "面试原题", "能力", "表现", "评分依据"],
                [
                    [
                        r["date"][:10],
                        f"{r['company']} 第{r['round']}轮 Q{r['index']}",
                        r["dimension"],
                        f"{r['score']}/5",
                        r["reason"],
                    ]
                    for r in d["evidence"]
                ],
            )
        )
    else:
        lines.append("未找到可复用的面试记录，准备度待验证。")
    if d["practice"]:
        lines += [
            "## 训练变化",
            table(
                ["日期", "题号", "方式", "得分", "剩余风险"],
                [
                    [
                        r["date"][:10],
                        r["question"],
                        "参考后" if r["assisted"] else "独立",
                        f"{r['score']}/100",
                        r["gaps"],
                    ]
                    for r in d["practice"]
                ],
            ),
        ]
    lines += [
        "## 证据变化与反例",
        d["progress"],
        "## 简历怎么调整",
        d["resume_change"],
        "## 面试追问",
        table(["模拟问题", "回答应覆盖"], d["probes"]),
        "## 按剩余时间准备",
        table(
            ["可用时间", "下一步"], list(zip(["今天", "三天内", "一周内"], d["plan"]))
        ),
    ]
    return blocks(lines)


def roadmap_report(data, valid, skills, refs):
    plan = data["roadmap"]
    fields(data, "defer")
    require(len(plan) == len({s["title"] for s in plan}), "重复学习阶段")
    lines = ["# 学习路线", data["profile"]["goal"], "## 当前优先事项"]
    for i, s in enumerate(plan, 1):
        fields(s, "title priority why target action deliverable verify")
        require(s["priority"] in ("必须补齐", "职业增长"), "学习任务优先级不明确")
        require(s.get("jobs") and set(s["jobs"]) <= valid.keys(), "必须绑定有效岗位")
        require(s.get("skills") and set(s["skills"]) <= skills.keys(), "技能不在样本内")
        require(set(s.get("refs", [])) <= refs.keys(), "训练任务引用无效")
        if i <= 3:
            lines.append(f"{i}. **{s['title']}**　{s['why']}")
    lines.extend(
        [
            "## 暂缓",
            data["defer"],
            "## 逐项执行与复测",
            "按求职优先级组织。计划完成与能力验证分开记录。",
        ]
    )
    for i, s in enumerate(plan, 1):
        lines.extend(
            [
                f"### {i}. {s['title']} · {s['priority']}",
                f"目标岗位：{numbers(s['jobs'])}。{s['why']}",
                "相关技能：" + "、".join(skills[k]["name"] for k in s["skills"]),
                "历史证据："
                + "；".join(f"{ref} {refs[ref]['reason']}" for ref in s["refs"])
                if s.get("refs")
                else "",
                "目标：" + s["target"],
                s["action"],
                "交付：" + s["deliverable"],
                "独立验收：" + s["verify"],
                "训练题：" + "、".join(s["questions"]) if s.get("questions") else "",
            ]
        )
    lines += [
        "## 技能差距矩阵",
        "入门和成长等级来自词典，未定级项需先验证。",
        table(
            ["技能", "样本需求", "个人", "入门", "成长"],
            [
                [
                    v["name"],
                    ratio(v["demand_count"], len(valid)),
                    v["candidate_level"]
                    if v["candidate_level"] != "unknown"
                    else "未定级",
                    v["entry_target"],
                    v["growth_target"],
                ]
                for v in skills.values()
            ],
        ),
    ]
    for key, r in data["assessments"].items():
        lines.extend(
            [
                f"### {skills[key]['name']} · {r['status']}",
                r["basis"],
                r["limit"],
                "简历原文：" + r["quote"],
                "、".join(r["refs"]),
            ]
        )
    return blocks(lines)
