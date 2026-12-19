"""Compute report tables from the same accepted rows as the dashboard."""

import re
from collections import Counter
from statistics import median


def table(header, rows):
    def line(values):
        return (
            "| "
            + " | ".join(str(v).replace("|", r"\|").replace("\n", " ") for v in values)
            + " |"
        )

    return "\n".join(
        [line(header), line(["---"] * len(header)), *(line(row) for row in rows)]
    )


def ratio(n, total):
    return f"{n}/{total}（{100 * n / total:.1f}%）" if total else "无样本"


def stats(facts):
    rows = [r for r in facts["rows"] if r.get("group")]
    size = len(rows)
    tables = {}
    for key, label in [
        ("group", "实际方向"),
        ("industry", "行业标签"),
        ("company_scale", "公司人数"),
        ("company_stage", "公司阶段"),
        ("district", "区县"),
        ("degree", "学历标签"),
        ("experience", "经验标签"),
    ]:
        counts = Counter(r.get(key) or "未知" for r in rows)
        tables[key] = table(
            [label, "岗位数", "占有效样本"],
            [(k, n, ratio(n, size)) for k, n in counts.most_common()],
        )
    excluded = Counter(r["excluded"] for r in facts["rows"] if r.get("excluded"))
    tables["excluded"] = table(
        ["排除理由", "占原始记录", "原始编号"],
        [
            (
                k,
                ratio(n, len(facts["rows"])),
                "、".join(str(r["n"]) for r in facts["rows"] if r.get("excluded") == k),
            )
            for k, n in excluded.most_common()
        ],
    )
    groups = {
        g: [r for r in rows if r["group"] == g]
        for g in dict.fromkeys(r["group"] for r in rows)
    }
    bands = {
        label: [r for r in rows if r["monthly_k"] and low <= r["monthly_k"][0] < high]
        for label, low, high in [
            ("低于 15K", 0, 15),
            ("15K 至不足 25K", 15, 25),
            ("25K 及以上", 25, float("inf")),
        ]
    }

    def salary(subset):
        wages = [r["monthly_k"] for r in subset if r["monthly_k"]]
        if not wages:
            return ["0", "—", "—"]
        return [
            len(wages),
            *(f"{median(pair[i] for pair in wages):g}K" for i in (0, 1)),
        ]

    for key, sets in [("directions", groups), ("bands", bands)]:
        tables[key + "_salary"] = table(
            ["分组", "月薪样本", "下限中位数", "上限中位数"],
            [[g, *salary(rr)] for g, rr in sets.items()],
        )
        tables[key + "_axes"] = table(
            ["分组", *facts["axes"]],
            [
                [
                    g,
                    *[
                        ratio(sum(a in r["axes"] for r in rr), len(rr))
                        for a in facts["axes"]
                    ],
                ]
                for g, rr in sets.items()
            ],
        )
    skill_rows = []
    for s in facts["demand"]["skills"]:
        hits = [
            (r["n"], v["sources"])
            for r in rows
            for v in r["screening"]["skillEvidence"]
            if v["id"] == s["id"]
        ]
        if len(hits) != s["count"]:
            raise ValueError("技能统计不一致")
        skill_rows.append(
            [
                s["name"],
                ratio(len(hits), size),
                *[
                    sum(k in sources for _, sources in hits)
                    for k in ("description", "skills", "job_name")
                ],
                "、".join(f"#{n}" for n, _ in hits[:3]),
            ]
        )
    tables["skills"] = table(
        ["归一名称", "任一来源", "正文", "标签", "标题", "示例"], skill_rows
    )
    tables["ledger"] = table(
        ["编号", "职位", "方向", "标价", "经验", "学历"],
        [
            [
                f"#{r['n']}",
                r["job_name"],
                r["group"],
                r["salary"],
                r["experience"],
                r["degree"],
            ]
            for r in rows
        ],
    )
    return tables


def render(source, facts):
    tables = stats(facts)
    result = re.sub(
        r"^\{\{([a-z_]+)\}\}$", lambda m: tables[m[1]], source, flags=re.MULTILINE
    )
    if "{{" in result:
        raise ValueError("未解析的市场报告表格")
    ids = {r["n"] for r in facts["rows"]}
    for ref in re.findall(r"#(\d+)\b", result):
        if int(ref) not in ids:
            raise ValueError(f"未知岗位 #{ref}")
    return result


def offline(markdown, static):
    """Export a self-contained research document without embedding raw job data."""
    from html import escape

    import mistune

    class TextOnly(mistune.HTMLRenderer):
        def image(self, text, url, title=None):
            return text

        def link(self, text, url, title=None):
            return text

    markdown = markdown.replace(
        "点击编号可核对原始 JD", "可在工作台深度报告中点击编号核对原始 JD"
    ).replace("可点开对应正文", "可在工作台点开对应正文")
    body = mistune.create_markdown(
        renderer=TextOnly(escape=True), plugins=["table", "strikethrough"]
    )(markdown)
    css = (static / "study.css").read_text(encoding="utf8")
    js = (static / "study.js").read_text(encoding="utf8")
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
<title>{escape(markdown.splitlines()[0].lstrip("# "))}</title><style>{css}</style>
<body class="standalone"><div class="hiring-study"><article>{body}</article></div>
<script>{js}
enhanceStudy(document.querySelector('.hiring-study'));</script></body></html>"""
