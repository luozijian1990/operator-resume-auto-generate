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
            add(
                "项目证据",
                v["title"],
                v["boundary"] or "项目尚未确认",
                "先查原始记录，核实本人动作与结果。",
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
                "引用该项目的简历早于现有素材。",
                "核对新旧职责边界，按需生成新版本。",
                "resumes",
            )
    if draft and rows:
        mentioned = {}
        for j in rows:
            for v in j["screening"]["skillEvidence"]:
                if "description" in v["sources"]:
                    mentioned[v["id"]] = mentioned.get(v["id"], 0) + 1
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
            add(
                "简历表达" if matches else "项目证据",
                skill["name"],
                f"目标正文 {count}/{len(rows)} 条提及。最近核实的《{draft['title']}》未明确呈现。",
                ("回查项目：" + "、".join(matches))
                if matches
                else "先查是否有相关工作记录。未找到前不推定不会，也不自动列入学习任务。",
                "resumes" if matches else "projects",
            )
    if run:
        report = recruiting.result(run)
        for stage in report["roadmap"][:3]:
            if set(stage.get("jobs", [])) & {j["n"] for j in rows}:
                add(
                    "能力验证",
                    stage["title"],
                    stage["why"],
                    stage["verify"],
                    "market/" + run + "/roadmap",
                )
        for n, dive in report["dives"].items():
            if n not in {j["n"] for j in rows}:
                continue
            if dive.get("resume_change"):
                add(
                    "简历表达",
                    f"岗位 #{n}",
                    dive["fit"],
                    dive["resume_change"],
                    f"market/{run}/dive-{n}",
                )
            if dive.get("probes"):
                add(
                    "面试表达",
                    dive["probes"][0][0],
                    dive["progress"],
                    dive["probes"][0][1],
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
