"""Small, dated projections for the workspace. File contents stay on the server."""

import os
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache

import core as c
import yaml
from fastapi import APIRouter, Query

router = APIRouter(prefix="/api")
_example_env = os.environ.get("TRAINING_EXAMPLE_DATE", "").strip()
example_date = date.fromisoformat(_example_env) if _example_env else None


def local(value):
    if not value:
        return None
    try:
        if len(str(value)) == 10:
            return date.fromisoformat(str(value)).isoformat()
        return (
            datetime.fromisoformat(
                str(value).removesuffix("Z")
                + ("+00:00" if str(value).endswith("Z") else "")
            )
            .astimezone()
            .isoformat()
        )
    except ValueError:
        return None


def clock():
    return example_date or date.today()


@lru_cache(maxsize=16384)
def cached(path, modified, size, inode):
    if path.suffix == ".md":
        with path.open(encoding="utf8") as f:
            start = f.read(1800)
        heading = re.search(r"^# (.+)", start, re.MULTILINE)
        desc = next(
            (
                s.strip()
                for s in start.splitlines()
                if len(s) > 14 and not s.startswith(("#", "|", "-", "[", "!", "\x60"))
            ),
            "",
        )
        return {
            "title": heading[1] if heading else path.stem,
            "preview": re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", desc.replace("**", ""))[
                :110
            ],
        }
    return yaml.safe_load(path.read_text(encoding="utf8")) or {}


def load(p):
    try:
        info = p.stat()
        return cached(p, info.st_mtime_ns, info.st_size, info.st_ino)
    except FileNotFoundError:
        return {}


def documents():
    stamps = load(c.DATA / "timeline.yaml")
    for name, folder in [
        ("reports", c.DATA / "reports"),
        ("profile", c.DATA / "profile"),
        ("legacy", c.LEGACY),
        ("applications", c.APPS),
        ("recruiting", c.DATA / "recruiting"),
    ]:
        pattern = (
            "*/**/*.md"
            if name == "applications"
            else "*/*.md" if name == "recruiting" else "*.md"
        )
        for p in folder.glob(pattern):
            if (
                p.name in ("SCHEMA.md", "resume.md", "market.source.md")
                or not p.resolve().is_relative_to(folder.resolve())
            ):
                continue
            key = name + "/" + p.relative_to(folder).as_posix()
            meta = stamps.get(key, {})
            match = re.search(r"\d{4}-\d{2}-\d{2}", p.name)
            yield (
                key,
                p,
                dict(
                    load(p),
                    key=key,
                    generated=local(
                        meta.get("generated") or (match[0] if match else None)
                    ),
                    through=local(meta.get("through")),
                    summary=meta.get("summary"),
                ),
            )


def events():
    rows = []
    for p in (c.DATA / "questions").glob("*/attempts/*.yaml"):
        row = load(p)
        if row:
            r = load(p.parent.parent / "evaluations" / p.name)
            rows.append(
                dict(
                    row,
                    submitted=local(row["submitted"]),
                    evaluation=dict(r, reviewed=local(r.get("reviewed"))) if r else {},
                )
            )
    return sorted(rows, key=lambda t: (t["submitted"] or "", t["id"]), reverse=True)


def stage(a):
    if a.get("archived"):
        return "已归档"
    if a.get("in_progress"):
        return c.ROLES[a["in_progress"] - 1] + "进行中"
    if a["rounds"]:
        r = a["rounds"][-1]
        if r["decision"] == "pass":
            return ["待经理二面", "待 HR 终面", "模拟通过"][r["round"] - 1]
        return (
            r["role"]
            + {"hold": "待定", "reject": "未通过", "aborted": "中止"}[r["decision"]]
        )
    if a["total"]:
        if a["answered"] >= a["total"]:
            return "待技术一面"
        return "刷题中" if a["answered"] else "待练习"
    return "简历已准备" if a["has_resume"] else "准备中"


def applications(entries):
    groups = defaultdict(list)
    for t in entries:
        groups[t["application"]].append(t)
    result = []
    generated_by_app = defaultdict(list)
    for key, meta in load(c.DATA / "timeline.yaml").items():
        if key.startswith("applications/"):
            generated_by_app[key.split("/")[1]].append(local(meta.get("generated")))
    for path in c.APPS.glob("*/application.yaml"):
        d = path.parent
        a = dict(load(path))
        aid = a["id"]
        plan = load(d / "practice/plan.yaml")
        ids = [q["id"] for g in plan.get("categories", []) for q in g["questions"]]
        history = groups[aid]
        first = {t["question"]: t["submitted"] for t in history if t["question"] in ids}
        rounds = []
        for file in sorted((d / "interviews").glob("[123].yaml")):
            r = load(file)
            rounds.append(
                dict(r, started=local(r.get("started")), ended=local(r.get("ended")))
            )
        drafts = {p.stem: load(p) for p in (d / "practice/drafts").glob("*.yaml")}
        a.update(
            created=local(a.get("created")),
            total=len(ids),
            plan=ids,
            answered=len(first),
            match=load(d / "match.yaml").get("match_score"),
            rounds=rounds,
            planned=local(plan.get("created")),
            first=min(first.values(), default=None),
            last=history[0]["submitted"] if history else None,
            completed=max(first.values()) if ids and len(ids) == len(first) else None,
            reviewed=max(
                (
                    t["evaluation"]["reviewed"]
                    for t in history
                    if t["evaluation"].get("reviewed")
                ),
                default=None,
            ),
            current=load(d / "practice/current.yaml").get("question")
            or next((k for k in ids if k not in first), None),
            workflow=(d / "workflow.md").is_file(),
            has_resume=(d / "resume.md").is_file(),
            draft_times={k: local(v.get("updated")) for k, v in drafts.items()},
            stars=[k for k, v in drafts.items() if v.get("star")],
        )
        generated = generated_by_app[aid]
        starts = [
            local(load(p).get("started"))
            for p in (d / "interviews").glob("start-*.yaml")
        ]
        a["activity"] = max(
            filter(
                None,
                [
                    a["created"],
                    a["planned"],
                    a["last"],
                    a["reviewed"],
                    *generated,
                    *starts,
                    *a["draft_times"].values(),
                    *(r["ended"] for r in rounds),
                ],
            ),
            default=None,
        )
        a["in_progress"] = next(
            (
                n
                for n in (1, 2, 3)
                if (d / f"interviews/start-{n}.yaml").exists()
                and not (d / f"interviews/{n}.yaml").exists()
            ),
            None,
        )
        a["stage"] = stage(a)
        result.append(a)
    return sorted(result, key=lambda a: a["activity"] or "", reverse=True)


def brief_app(a):
    return {
        k: v
        for k, v in a.items()
        if k not in ("rounds", "stars", "draft_times", "plan")
    }


def small(t):
    return {
        **{
            k: t[k]
            for k in ("application", "id", "grade", "question", "assisted", "submitted")
        },
        "evaluation": {
            k: v
            for k, v in t["evaluation"].items()
            if k in ("score", "reviewed", "gaps")
        },
    }


def titles(ids):
    return {
        k: [c.bank()[k]["title"], c.bank()[k]["category"]]
        for k in set(ids)
        if k in c.bank()
    }


def overview():
    return {
        "today": clock().isoformat(),
        "demo": bool(example_date),
        "apps": [],
        "attempts": [],
        "catalog": {},
        "docs": {},
        "available": [
            p.parent.name
            for p in (c.ROOT / "interview-practice").glob("*/plan.yaml")
            if not (c.APPS / p.parent.name).exists()
        ],
    }


def in_window(value, days, start=None, end=None):
    if not value:
        return not (days or start or end)
    left = start or ((clock() - timedelta(days=days - 1)).isoformat() if days else "")
    return (
        left <= value[:10] <= (end or (clock().isoformat() if days else "9999-12-31"))
    )


def independent(entries):
    return list(
        {
            t["question"]: t
            for t in reversed(entries)
            if not t["assisted"] and "score" in t["evaluation"]
        }.values()
    )


@router.get("/dashboard")
def dashboard(resume: str = ""):
    rows = events()
    apps = applications(rows)
    recent = [a for a in apps if in_window(a["activity"], 30)]
    active = [a for a in apps if a["total"] and not a.get("archived")]
    current = (
        next((a for a in active if a["id"] == resume), None)
        or next((a for a in active if a["total"] > a["answered"]), None)
        or next(iter(active), None)
    )
    if current:
        current = dict(
            brief_app(current), current=current["current"] or current["plan"][0]
        )
    weak = sorted(
        (small(t) for t in independent(rows) if t["evaluation"]["score"] < 80),
        key=lambda x: x["evaluation"]["score"],
    )
    upcoming = [
        a["id"]
        for a in apps
        if a["stage"] in ("待技术一面", "待经理二面", "待 HR 终面")
    ]
    return dict(
        overview(),
        apps=[brief_app(a) for a in recent[:5]],
        currentJob=current,
        upcoming=upcoming,
        guides=[brief_app(a) for a in apps if a["workflow"]][:5],
        pending=sum(not t["evaluation"] for t in rows),
        weak=weak[:3],
        weakTotal=len(weak),
        points=Counter(
            t["submitted"][:10] for t in rows if in_window(t["submitted"], 30)
        ),
        catalog=titles(
            [t["question"] for t in weak[:3]]
            + ([current["current"]] if current else [])
        ),
    )


def page_of(items, page, size):
    pages = max(1, (len(items) + size - 1) // size)
    page = min(page, pages)
    return {
        "items": items[(page - 1) * size : page * size],
        "page": page,
        "pages": pages,
        "total": len(items),
    }


@router.get("/list/{kind}")
def listing(
    kind: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    days: int = Query(30, ge=0, le=36600),
    start: date | None = None,
    end: date | None = None,
    term: str = "",
    scope: str = "",
    order: str = "",
    role: str = "",
):
    c.check(not (start and end and end < start), "结束时间不能早于开始时间")
    if start or end:
        days = 0

    def visible(value):
        return in_window(
            value,
            days,
            start.isoformat() if start else None,
            end.isoformat() if end else None,
        )

    term = term.strip().casefold()
    entries = events()
    apps = applications(entries)
    names = {a["id"]: a["company"] + " " + a["position"] for a in apps}
    result = overview()
    rows = []
    if kind in ("jobs", "plans", "reports"):
        result["stages"] = sorted({a["stage"] for a in apps})
        for a in apps:
            if term not in names[a["id"]].casefold() or (scope and a["stage"] != scope):
                continue
            if kind == "plans" and not a["total"]:
                continue
            active = not a.get("archived") and not a["stage"].endswith(
                ("未通过", "中止", "模拟通过")
            )
            if not visible(a["activity"]) and not (
                kind != "reports" and days == 30 and active
            ):
                continue
            row = brief_app(a)
            if kind == "reports":
                row["rounds"] = [
                    {k: r[k] for k in ("round", "decision", "ended")}
                    for r in a["rounds"]
                ]
            rows.append(row)
        if order == "match":
            rows.sort(key=lambda a: a["match"] or 0, reverse=True)
        if order == "created":
            rows.sort(key=lambda a: a["created"] or "", reverse=True)
        if kind == "reports":
            result["stats"] = c.round_stats(
                [
                    dict(a, rounds=[r for r in a["rounds"] if visible(r["ended"])])
                    for a in apps
                    if term in names[a["id"]].casefold()
                    and (
                        visible(a["activity"])
                        or any(visible(r["ended"]) for r in a["rounds"])
                    )
                ]
            )
    elif kind == "interviews":
        for a in apps:
            for r in a["rounds"]:
                if (
                    not visible(r["ended"])
                    or (scope and r["decision"] != scope)
                    or (role and r["role"] != role)
                ):
                    continue
                if term not in (names[a["id"]] + r["role"] + r["focus"]).casefold():
                    continue
                rows.append(
                    dict(
                        {k: v for k, v in r.items() if k != "qa"},
                        company=a["company"],
                        position=a["position"],
                    )
                )
        rows.sort(key=lambda r: r["ended"] or "", reverse=True)
    elif kind in ("history", "errors"):
        counts = Counter(t["question"] for t in entries)
        if kind == "errors" and scope == "star":
            for a in apps:
                for q in a["stars"]:
                    if (
                        visible(a["draft_times"][q])
                        and term in (names[a["id"]] + c.bank()[q]["title"]).casefold()
                    ):
                        rows.append(
                            {
                                "application": a["id"],
                                "question": q,
                                "submitted": a["draft_times"][q],
                            }
                        )
        else:
            for t in independent(entries) if kind == "errors" else entries:
                score = t["evaluation"].get("score")
                if kind == "errors":
                    if not {
                        "high": t["grade"] == 3 and score < 70,
                        "low": t["grade"] in (1, 2) and score >= 85,
                    }.get(scope, score < 80):
                        continue
                elif not {
                    "pending": score is None,
                    "solo": not t["assisted"],
                    "assisted": t["assisted"],
                    "repeat": counts[t["question"]] > 1,
                }.get(scope, True):
                    continue
                if not visible(t["submitted"]):
                    continue
                if (
                    term
                    and term
                    not in (
                        names.get(t["application"], "")
                        + t["question"]
                        + c.bank()[t["question"]]["title"]
                        + t["answer"]
                        + t["note"]
                    ).casefold()
                ):
                    continue
                rows.append(small(t))
        rows.sort(key=lambda t: t["submitted"] or "", reverse=True)
    elif kind == "documents":
        for key, _, doc in documents():
            if (
                key.startswith(scope + "/")
                and visible(doc["generated"])
                and term in doc["title"].casefold()
            ):
                rows.append(doc)
        rows.sort(key=lambda d: d["generated"] or "", reverse=True)
    else:
        raise ValueError("未知列表")
    result.update(page_of(rows, page, size))
    if kind in ("history", "errors"):
        result["catalog"] = titles(t["question"] for t in result["items"])
        result["apps"] = [
            brief_app(a)
            for a in apps
            if a["id"] in {t["application"] for t in result["items"]}
        ]
    return result


def changes(doc, entries, apps, aid=None):
    cutoff = doc.get("through")
    if not cutoff:
        return {}

    def after(t):
        return bool(t and t[: len(cutoff)] > cutoff)

    own = [t for t in entries if not aid or t["application"] == aid]
    return {
        "submitted": sum(after(t["submitted"]) for t in own),
        "reviewed": sum(after(t["evaluation"].get("reviewed")) for t in own),
        "rounds": sum(
            after(r["ended"])
            for a in apps
            if not aid or a["id"] == aid
            for r in a["rounds"]
        ),
    }


@router.get("/document")
def document(key: str):
    for k, p, doc in documents():
        if k == key:
            aid = k.split("/")[1] if k.startswith("applications/") else None
            entries = events() if doc["through"] else []
            return dict(
                doc,
                body=p.read_text(encoding="utf8"),
                changes=changes(
                    doc, entries, applications(entries) if doc["through"] else [], aid
                ),
            )
    raise ValueError("报告不存在")


@router.get("/view/{kind}")
def view(kind: str, id: str = "", tab: str = ""):
    result = overview()
    entries = events()
    apps = applications(entries)
    if kind in ("app", "report"):
        a = next((x for x in apps if x["id"] == id), None)
        c.check(a, "未找到岗位")
        if kind == "app":
            result["apps"] = [brief_app(a)]
            result["attempts"] = [small(t) for t in entries if t["application"] == id]
            return result
        folder = c.appdir(id)
        a["risks"] = load(folder / "risks.yaml") or []

        a["rounds"] = [
            r if tab.startswith("round") else dict(r, qa=[], count=len(r["qa"]))
            for r in a["rounds"]
        ]
        if tab == "jd":
            a["jd"] = (folder / "jd.md").read_text()
        if tab == "plan":
            result["catalog"] = titles(a["plan"])
        own = [t for t in entries if t["application"] == id]
        scores = [t["evaluation"]["score"] for t in independent(own)]
        a["mean"] = round(sum(scores) / len(scores), 2) if scores else None
        a["pending"] = sum(not t["evaluation"] for t in own)
        a["submitted"] = len(own)
        a["started_rounds"] = {
            i: load(folder / f"interviews/start-{i}.yaml").get("started")
            for i in (1, 2, 3)
        }
        result["apps"] = [a]
    elif kind == "compare":
        result["attempts"] = [t for t in entries if t["question"] == id]
        result["apps"] = [
            brief_app(a)
            for a in apps
            if a["id"] in {t["application"] for t in result["attempts"]}
        ]
        result["catalog"] = titles([id])
        result["notes"] = {
            a["id"]: {id: d.get("note", "")}
            for a in apps
            if (
                d := load(
                    c.appdir(a["id"]) / "practice/drafts" / (c.ident(id) + ".yaml")
                )
            )
        }
        return result
    elif kind == "profile":
        result["profile"] = {
            "dimensions": c.insights.summarize(entries, apps, c.bank())
        }
        result["apps"] = [brief_app(a) for a in apps]
        result["attempts"] = [small(t) for t in entries]
        result["catalog"] = titles(t["question"] for t in entries)
    elif kind == "question":
        result["catalog"] = titles([id])
        return result
    elif kind != "read":
        raise ValueError("未知页面")
    for k, _, doc in documents():
        if kind == "report" and not k.startswith(
            (f"applications/{id}/", "profile/", "reports/")
        ):
            continue
        if kind == "profile" and not k.startswith("profile/"):
            continue
        if kind == "read" and not (
            k.rpartition("/")[0] == id.rpartition("/")[0] or k.endswith("/workflow.md")
        ):
            continue
        result["docs"][k] = doc
        if kind == "profile" and doc["through"]:
            cutoff = doc["through"]
            before = [
                t
                for t in entries
                if t["submitted"] <= cutoff
                and (t["evaluation"].get("reviewed") or "9999") <= cutoff
            ]
            latest = independent(before)
            doc["snapshot"] = {
                "independent": len(latest),
                "mastered": sum(t["evaluation"]["score"] >= 80 for t in latest),
                "rounds": sum(
                    r["ended"] <= cutoff
                    for a in apps
                    for r in a["rounds"]
                    if r["ended"]
                ),
            }
            doc["changes"] = changes(doc, entries, apps)
    return result


@router.get("/search")
def search(term: str = Query(min_length=1, max_length=200), page: int = Query(1, ge=1)):
    from urllib.parse import quote

    term = term.casefold()
    hits = []

    def add(label, body, target):
        if term in (label + body).casefold():
            hits.append({"label": label, "target": target})

    entries = events()
    for a in applications(entries):
        key = a["id"]
        add("岗位 · " + a["company"] + " " + a["position"], "", "report/" + key)
        for q in a["draft_times"]:
            note = load(c.appdir(key) / "practice/drafts" / (q + ".yaml")).get("note")
            if note:
                add("笔记 · " + c.bank()[q]["title"], note, "app/" + key + "/" + q)
        for r in a["rounds"]:
            for i, item in enumerate(r["qa"], 1):
                add(
                    a["company"] + " · " + item["question"],
                    item["answer"] + item["reason"],
                    f"report/{key}/round-{r['round']}-{i}",
                )
    for t in entries:
        add(
            t["submitted"][:10] + " · " + c.bank()[t["question"]]["title"],
            t["answer"] + str(t["evaluation"]),
            f"compare/{t['question']}/{t['id']}",
        )
    for k, p, doc in documents():
        add("文档 · " + doc["title"], p.read_text(), "read/" + quote(k, safe=""))
    for k, q in c.bank().items():
        add("题库 · " + q["title"], k + q["category"], "question/" + k)
    return page_of(hits, page, 20)
