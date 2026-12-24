"""Local versioned preferences, project evidence and application-specific resume drafts."""

import json
import re
from datetime import date, timedelta
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import uuid4

import browse
import core as c
import recruiting
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/api/career")
lock = Lock()
catalog = c.read(Path(__file__).resolve().parents[1] / "Project-Skills/catalog.yaml")
registry = c.read(
    Path(__file__).resolve().parents[1] / "shared/recruiting/data/skill-registry.json"
)["skills"]
Style = Literal["结合", "技术", "业务"]
Mode = Literal["基础", "方向", "岗位"]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_max_length=12000
    )


class Profile(Input):
    name: str = ""
    role: str = ""
    years: str = ""
    degree: str = ""
    history: str = ""
    target: str = Field(min_length=1)
    adjacent: str = ""
    cities: str = ""
    minimum: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    expected: str = ""
    reject: list[Literal["外包", "长期驻场", "夜班", "轮值", "异地"]] = []
    directions: list[str] = []
    preferences: str = ""
    goal: str = ""
    style: Style = "结合"
    days: int = Field(default=30, ge=1, le=365)
    previous: str = ""


class Project(Input):
    id: str = ""
    previous: str = ""
    title: str = Field(min_length=1)
    company: str = ""
    period: str = ""
    origin: Literal["工作", "个人实践", "实验", "计划"] = "工作"
    area: str
    problem: str = ""
    role: str = ""
    action: str = ""
    result: str = ""
    skills: list[str] = []
    source: str = ""
    boundary: str = ""
    confirmed: bool = False


class Draft(Input):
    title: str = Field(min_length=1)
    mode: Mode
    style: Style
    projects: list[str] = Field(min_length=1)
    skills: list[str] = Field(max_length=8)
    run: str = ""
    n: int | None = Field(default=None, ge=1)
    profile: str
    versions: dict[str, str]
    confirmed: bool = False


def records(kind):
    return [
        c.read(p)
        for p in sorted((c.DATA / "career" / kind).glob("*.yaml"), reverse=True)
    ]


def store(kind, values):
    version = (
        c.now().replace(":", "").replace(".", "").split("+")[0] + "-" + uuid4().hex[:8]
    )
    row = {**values, "version": version, "saved": browse.clock().isoformat()}
    c.write(c.DATA / "career" / kind / (version + ".yaml"), row, new=True)
    return row


def active():
    return next(iter(records("profiles")), None)


def current_projects():
    items = {}
    for row in records("projects"):
        items.setdefault(row["id"], row)
    return items


def remaining(profile):
    return (
        (date.fromisoformat(profile["expires"]) - browse.clock()).days if profile else 0
    )


@router.post("/profile")
def profile(body: Profile):
    with lock:
        last = active()
        c.check(
            body.previous == (last or {}).get("version", ""),
            "画像有新版本，请刷新后核对",
        )
        return store(
            "profiles",
            {
                **body.model_dump(),
                "expires": (browse.clock() + timedelta(days=body.days)).isoformat(),
            },
        )


@router.post("/project")
def project(body: Project):
    with lock:
        items = current_projects()
        c.check(body.area in catalog, "请选择能力方向")
        if body.id:
            c.check(
                body.id in items and body.previous == items[body.id]["version"],
                "项目已变化，请刷新",
            )
        else:
            c.check(
                not any(
                    p["title"] == body.title and p["company"] == body.company
                    for p in items.values()
                ),
                "同公司已有同名项目，请更新原项目",
            )
        if body.confirmed:
            c.check(
                body.origin != "计划"
                and all(
                    [body.problem, body.role, body.action, body.result, body.source]
                ),
                "仅确认有来源、行动和结果的已完成项目",
            )
        return store(
            "projects", {**body.model_dump(), "id": body.id or uuid4().hex[:12]}
        )


def target_reason(row, p):
    if not p or remaining(p) <= 0 or not row.get("group"):
        return ""
    if p["directions"] and row["group"] not in p["directions"]:
        return "不在所选方向"
    if p["minimum"] and row.get("monthly_k") and row["monthly_k"][1] < p["minimum"]:
        return "月薪上限低于底线"
    if (
        "异地" in p["reject"]
        and p["cities"]
        and row["city"]
        and row["city"].removesuffix("市")
        not in [s.removesuffix("市") for s in re.split(r"[，,、\s]+", p["cities"])]
    ):
        return "工作城市不符"
    body = row["job_name"] + " " + row["description"]
    body = re.sub(
        r"(?:不需要|无需|不是|并非|不属于|不要求|不必|非)(?:长期驻场|上夜班|轮值|外包|参与.{0,8}值班轮换)",
        "",
        body,
    )
    for rule, pat in {
        "外包": "是外包岗位|岗位为外包|外包编制",
        "长期驻场": "(?:需要|要求|岗位)长期驻场",
        "夜班": "（夜班）|必须上夜班",
        "轮值": "必须轮值|参与.{0,8}值班轮换",
    }.items():
        if rule in p["reject"] and re.search(pat, body):
            return rule
    return ""


def match_projects(items, rows):
    # Rank by evidence of work in the job, retaining every candidate for review.
    result = []
    for p in items.values():
        hits = []
        direct = set()
        material = " ".join([p["action"], p["role"], *p["skills"]]).lower()
        for skill in registry:
            if any(
                re.search(
                    r"(?<![a-z0-9])" + re.escape(word.lower()) + r"(?![a-z0-9])",
                    material,
                )
                for word in [skill["name"], *skill["aliases"]]
            ):
                direct.add(skill["id"])
        for j in rows:
            words = [
                v["id"]
                for v in j["screening"]["skillEvidence"]
                if v["id"] in direct and "description" in v["sources"]
            ]
            if words:
                hits.append((j["n"], words))
        result.append(
            {
                "id": p["id"],
                "count": len(hits),
                "overlap": sorted(
                    {
                        j["n"]
                        for j in rows
                        if any(
                            x in j["description"] and x in material
                            for x in [
                                "发布",
                                "告警",
                                "回滚",
                                "采集",
                                "大促",
                                "调度",
                                "故障",
                                "治理",
                                "扩容",
                                "排查",
                                "交付",
                                "变更",
                            ]
                        )
                    }
                ),
                "skills": sorted({w for _, words in hits for w in words}),
                "jobs": [n for n, _ in hits],
            }
        )
    return sorted(
        result,
        key=lambda r: (
            not items[r["id"]]["confirmed"],
            -len(r["skills"]) if len(rows) == 1 else -r["count"],
            -len(r["overlap"]),
        ),
    )


def job_rows(run):
    if not run:
        return []
    return [r for r in recruiting.result(run)["rows"] if r.get("group")]


@router.post("/resume")
def resume(body: Draft):
    with lock:
        p = active()
        c.check(
            p and p["version"] == body.profile and remaining(p) > 0,
            "请先确认有效的求职画像",
        )
        items = current_projects()
        c.check(len(set(body.projects)) == len(body.projects), "同一项目只可使用一次")
        selected = []
        for key in body.projects:
            item = items.get(key)
            c.check(
                item
                and item["confirmed"]
                and item["version"] == body.versions.get(key),
                "仅可使用当前已确认版本",
            )
            selected.append(item)
        index = {
            s: [v["id"] for v in selected if s in v["skills"]] for s in body.skills
        }
        c.check(
            len(index) == len(body.skills) and all(index.values()) and all(index),
            "技能必须来自入选项目，不能重复",
        )
        job = None
        if body.mode == "岗位":
            job = next((r for r in job_rows(body.run) if r["n"] == body.n), None)
            c.check(job, "请选择有效目标岗位")
        lines = ["# " + (p["name"] + " · " if p["name"] else "") + body.title]
        if p["history"]:
            lines += ["## 工作经历", p["history"]]
        if index:
            lines += ["## 个人技能", "\n".join("- " + s for s in index)]
        lines += ["## 项目经历"]
        for v in selected:
            lines.append(
                "### "
                + " · ".join(
                    filter(
                        None,
                        [
                            v["title"],
                            v["period"],
                            v["origin"] if v["origin"] != "工作" else "",
                        ],
                    )
                )
            )
            star_labels = {
                "problem": "**背景与痛点（S）**",
                "role": "**目标与职责（T）**",
                "action": "**核心动作与方案（A）**",
                "result": "**量化结果与沉淀（R）**",
            }
            order = {
                "技术": ["action", "role", "problem", "result"],
                "业务": ["problem", "result", "role", "action"],
                "结合": ["problem", "role", "action", "result"],
            }[body.style]
            lines.append(
                "\n".join(f"- {star_labels[k]}：{v[k]}" for k in order if v.get(k))
            )
        row = store(
            "resumes",
            {
                **body.model_dump(),
                "body": "\n\n".join(lines) + "\n",
                "evidence": index,
                "job_hash": job["job_hash"] if job else None,
                "company": job["company_name"] if job else "",
            },
        )
        c.write(
            c.DATA / "career/resumes" / (row["version"] + ".md"), row["body"], new=True
        )
        return row


def gaps(run, items, resumes, rows):
    result = []

    def add(kind, topic, basis, action, href):
        result.append(
            {
                "type": kind,
                "topic": topic,
                "basis": basis,
                "action": action,
                "href": href,
            }
        )

    draft = next((r for r in resumes if r["confirmed"]), None)
    for v in items.values():
        if not v["confirmed"]:
            missing = [
                label
                for key, label in [
                    ("problem", "背景痛点"),
                    ("role", "职责边界"),
                    ("action", "核心动作"),
                    ("result", "量化结果"),
                    ("source", "原始来源"),
                ]
                if not v.get(key)
            ]
            basis_parts = []
            if v.get("problem"):
                basis_parts.append(f"背景：{v['problem']}")
            if v.get("role"):
                basis_parts.append(f"已记职责：{v['role']}")
            basis_parts.append(
                f"当前边界风险：{v['boundary'] or '项目尚未确认，暂不进入投递简历。'}"
            )
            steps = []
            if v.get("source"):
                steps.append(f"1）先回查原始材料：{v['source']}")
            else:
                steps.append("1）先定位可回查的工单、变更单、监控截图或复盘文档")
            if missing:
                steps.append(f"2）逐项补齐缺失字段（{'、'.join(missing)}），写清前后基线口径与分母")
            steps.append(
                "3）确认“谁拍板、谁执行、有无副作用”后再在项目素材库勾选确认入库；若确实缺少实证，继续留在草稿池，不写入投递简历"
            )
            add(
                "项目证据",
                v["title"],
                "\n".join(basis_parts),
                "\n".join(steps),
                "projects",
            )
        elif (
            draft
            and v["id"] in draft["projects"]
            and draft["versions"][v["id"]] != v["version"]
        ):
            add(
                "简历表达",
                v["title"],
                f"当前最新简历《{draft['title']}》引用的仍是旧版项目素材，与素材库最新核对的职责边界或量化结果不一致。",
                "1）打开项目素材库核对最新修改的动作、结果与边界；\n2）在简历管理中基于新版素材重新组合并导出投递稿，避免面试口述与简历文本打架。",
                "resumes",
            )
    if draft and rows:
        mentioned = {}
        hit_jobs = {}
        for j in rows:
            for v in j["screening"]["skillEvidence"]:
                if "description" in v["sources"]:
                    mentioned[v["id"]] = mentioned.get(v["id"], 0) + 1
                    hit_jobs.setdefault(v["id"], []).append(
                        f"#{j['n']} {j['company_name']}·{j['job_name']}"
                    )
        for k, count in sorted(mentioned.items(), key=lambda pair: -pair[1])[:6]:
            skill = next((s for s in registry if s["id"] == k), None)
            if not skill:
                continue
            words = [skill["name"], *skill["aliases"]]

            def has_term(text, terms=words):
                return any(
                    re.search(
                        r"(?<![a-z0-9])" + re.escape(t.lower()) + r"(?![a-z0-9])",
                        text.lower(),
                    )
                    for t in terms
                )

            if has_term(draft["body"]):
                continue
            matches = [
                p["title"]
                for p in items.values()
                if p["confirmed"] and has_term(" ".join([p["action"], *p["skills"]]))
            ]
            pct = round(100 * count / len(rows))
            sample_jobs = "、".join(hit_jobs.get(k, [])[:3])
            basis = (
                f"目标市场正文提及率 {count}/{len(rows)}（{pct}%），代表岗位包括：{sample_jobs}。\n"
                f"但最近核实的简历《{draft['title']}》中未明确出现 `{skill['name']}` 相关的具体实操证据。"
            )
            if matches:
                action = (
                    f"1）素材库已有相关已确认项目：{'、'.join(matches)}，说明并非不会，而是当前版本简历未前置；\n"
                    f"2）回到简历管理，把上述项目中与 `{skill['name']}` 直接相关的动作与可核实结果补充到技能栏或 STAR 核心动作中，同时标清本人操作权限边界。"
                )
            else:
                action = (
                    f"1）先回查历史工单、Git 提交、日常排障脚本或运维文档，确认是否有真实 `{skill['name']}` 实操经历（未查实前不推定不会，也不虚构写进简历）；\n"
                    f"2）若目标岗位首问确认该项属于入职核心必需，再针对性设计最小隔离实验补齐可验证证据；若属加分项，则暂缓投入。"
                )
            add(
                "简历表达" if matches else "项目证据",
                skill["name"],
                basis,
                action,
                "resumes" if matches else "projects",
            )
    if run:
        report = recruiting.result(run)
        for stage in report["roadmap"][:3]:
            if set(stage.get("jobs", [])) & {j["n"] for j in rows}:
                job_tags = "、".join(f"#{n}" for n in stage.get("jobs", []))
                ref_tags = "、".join(stage.get("refs", []))
                basis_lines = [f"核心短板：{stage['why']}"]
                if stage.get("target"):
                    basis_lines.append(f"阶段目标：{stage['target']}")
                if job_tags or ref_tags:
                    extra = []
                    if job_tags:
                        extra.append(f"直接影响岗位：{job_tags}")
                    if ref_tags:
                        extra.append(f"历史失分引用：{ref_tags}")
                    basis_lines.append("；".join(extra) + "。")
                action_lines = []
                if stage.get("action"):
                    action_lines.append(f"1）实操训练：{stage['action']}")
                action_lines.append(f"2）验收标准：{stage['verify']}")
                if stage.get("deliverable"):
                    action_lines.append(f"3）必须产出：{stage['deliverable']}")
                add(
                    "能力验证",
                    stage["title"],
                    "\n".join(basis_lines),
                    "\n".join(action_lines),
                    "market/" + run + "/roadmap",
                )
        for n, dive in report["dives"].items():
            if n not in {j["n"] for j in rows}:
                continue
            job_meta = next((j for j in rows if j["n"] == n), None)
            job_label = (
                f"岗位 #{n} · {job_meta['company_name']}（{job_meta['job_name']}）"
                if job_meta
                else f"岗位 #{n}"
            )
            if dive.get("resume_change"):
                basis_lines = [f"岗位契合度：{dive['fit']}"]
                if dive.get("risk"):
                    basis_lines.append(f"关键投递风险：{dive['risk']}")
                add(
                    "简历表达",
                    job_label,
                    "\n".join(basis_lines),
                    f"1）简历调整重点：{dive['resume_change']}\n2）投前核实：{dive['plan'][0] if dive.get('plan') else '先核实岗位实际职责分工后再定制投递。'}",
                    f"market/{run}/dive-{n}",
                )
            if dive.get("probes"):
                probe_q, probe_a = dive["probes"][0]
                add(
                    "面试表达",
                    f"{job_label} · {probe_q}",
                    f"历史实战证据：{dive['progress']}",
                    f"1）面试官验收要点：{probe_a}\n2）训练建议：脱离参考答案，用 30 秒核心结论 + 90 秒排障/决策链路完整口述，并主动亮明权限与数据边界。",
                    f"market/{run}/dive-{n}",
                )
    if not result:
        add(
            "待核实",
            "缺少可比较证据",
            "未找到相关材料，不能据此判定能力不足。",
            "先核实项目来源，再分析目标岗位。",
            "projects",
        )
    return result


@router.get("/target")
def target(run: str):
    p = active()
    if not p or remaining(p) <= 0:
        return None
    return {r["n"]: target_reason(r, p) for r in job_rows(run)}


@router.get("")
def view(run: str = "", n: int = 0):
    profiles = records("profiles")
    p = profiles[0] if profiles else None
    items = current_projects()
    runs = recruiting.catalog()
    run = run or (runs[0] if runs else "")
    rows = job_rows(run)
    reasons = {j["n"]: target_reason(j, p) for j in rows}
    target = [j for j in rows if not reasons[j["n"]]]
    focus = [j for j in rows if j["n"] == n] if n else target
    batches = []
    for k in runs:
        d = recruiting.result(k)
        group = job_rows(k)
        status = c.read(c.DATA / "recruiting" / k / "status.yaml", {})
        batches.append(
            {
                "run": k,
                "target": d["target"],
                "date": d["exported_at"][:10],
                "count": len(group),
                "source": d.get("source", "boss"),
                "counts": {a: sum(a in j["axes"] for j in group) for a in d["axes"]},
                "states": [v for key, v in status.items() if key.startswith("job-")],
            }
        )
    matches = match_projects(items, focus)
    selected = []
    covered = set()
    for match in matches:
        if not items[match["id"]]["confirmed"]:
            continue
        signals = set(match["skills"])
        if (signals - covered or (not selected and match["overlap"])) and len(
            selected
        ) < 3:
            selected.append(match["id"])
            covered.update(signals)
    return {
        "hasRanking": bool(run and recruiting.result(run)["reports"].get("ranking")),
        "recommended": selected,
        "imports": [
            path.parent.name
            for path in (c.DATA / "recruiting").glob("import-*/input.json")
            if not (path.parent / "result.yaml").exists()
        ],
        "gaps": gaps(run, items, records("resumes"), focus),
        "comparison": recruiting.result(run).get("comparison", {}) if run else {},
        "profiles": profiles,
        "days": remaining(p),
        "projects": list(items.values()),
        "history": records("projects"),
        "resumes": records("resumes"),
        "catalog": catalog,
        "runs": batches,
        "run": run,
        "reasons": reasons,
        "demo": bool(browse.example_date),
        "task": next(
            (
                s["title"]
                for s in recruiting.result(run)["roadmap"]
                if c.read(c.DATA / "recruiting" / run / "status.yaml", {}).get(
                    "step-" + str(s.get("id"))
                )
                != "已验证"
            ),
            None,
        )
        if run
        else None,
        "matches": matches,
        "jobs": [
            {
                k: j[k]
                for k in [
                    "n",
                    "job_name",
                    "company_name",
                    "group",
                    "job_hash",
                    "salary",
                ]
            }
            for j in rows
        ],
    }


@router.post("/import")
def import_batch(documents: list[dict]):
    from tempfile import TemporaryDirectory

    from run import prepare

    c.check(documents, "请选择同批次 JSON 文件")
    run = "import-" + uuid4().hex[:10]
    folder = c.DATA / "recruiting" / run
    with TemporaryDirectory() as directory:
        files = []
        for i, doc in enumerate(documents):
            path = Path(directory) / f"{i}.json"
            path.write_text(json.dumps(doc), encoding="utf8")
            files.append(path)
        try:
            prepare(folder, files)
        except (KeyError, TypeError, AttributeError, IndexError) as exc:
            raise ValueError("JSON 字段或批次格式无效") from exc
    return {"run": run, "count": sum(len(d["jobs"]) for d in documents)}
