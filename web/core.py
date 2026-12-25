"""Shared local storage and Skill commands. Run with .venv/bin/python web/core.py -h."""

import argparse
import os
import re
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from statistics import mean
from uuid import uuid4

import insights
import yaml

REPO = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("TRAINING_ROOT", REPO)).resolve()
sys.path.insert(0, str(REPO / "skills/sre-interview-practice/scripts"))
import practice

DATA = Path(os.environ.get("TRAINING_DATA", ROOT / "data")).resolve()
APPS = DATA / "applications"
LEGACY = ROOT / "interviews"
ROLES = ["技术一面", "经理二面", "HR 终面"]
check = practice.require
bank = lru_cache(maxsize=1)(practice.catalog)


def now():
    return datetime.now().astimezone().isoformat()


def ident(value):
    check(
        isinstance(value, str) and re.fullmatch("[A-Za-z0-9_-]{1,96}", value), "无效 ID"
    )
    return value


def appdir(a):
    return APPS / ident(a)


def read(path, default=None):
    if not path.exists() and default is not None:
        return default
    return yaml.safe_load(path.read_text(encoding="utf8"))


def write(path, value, *, new=False):
    """Atomic replace for drafts. Publish immutable records via exclusive hard link."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        value
        if isinstance(value, str)
        else yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=120)
    )
    with tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf8"
    ) as f:
        tmp = Path(f.name)
        f.write(text)
    try:
        if new:
            os.link(tmp, path)
        else:
            tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def create(company, position, jd, mode="realistic", aid=None):
    check(all(practice.nonempty(s) for s in (company, position, jd)), "请填写完整岗位")
    check(mode in ("training", "realistic"), "未知模式")
    aid = aid or "jd-" + uuid4().hex[:12]
    folder = appdir(aid)
    folder.mkdir(parents=True, exist_ok=False)
    write(folder / "jd.md", jd)
    write(
        folder / "application.yaml",
        {
            "id": aid,
            "company": company,
            "position": position,
            "mode": mode,
            "created": now(),
        },
    )
    return aid


def attach(path):
    plan = read(path)
    practice.resolve(plan, bank(), False)
    a = plan["id"]
    folder = appdir(a)
    if not folder.exists():
        create(plan["company"], plan["position"], plan["jd"], aid=a)
    meta = read(folder / "application.yaml")
    check(
        all(plan[k] == meta[k] for k in ("company", "position"))
        and plan["jd"].strip() == (folder / "jd.md").read_text().strip(),
        "岗位或 JD 与现有申请不一致",
    )
    target = folder / "practice/plan.yaml"
    if target.exists():
        check(read(target) == plan, "计划已存在，请使用新申请 ID")
    else:
        write(target, plan, new=True)
    return a


def refs(a):
    plan = read(appdir(a) / "practice/plan.yaml", {})
    return {
        q["id"]: dict(q, reason=q.get("reason", g["reason"]))
        for g in plan.get("categories", [])
        for q in g["questions"]
    }


def questions(a):
    result = []
    for key, ref in refs(a).items():
        check(key in bank() and ref["path"] == bank()[key]["path"], f"请检查题库 {key}")
        result.append(dict(bank()[key], **ref))
    return result


def history(qid):
    for p in sorted((DATA / "questions" / ident(qid) / "attempts").glob("*.yaml")):
        attempt = read(p)
        attempt["evaluation"] = read(p.parent.parent / "evaluations" / p.name, {})
        yield attempt


def save(a, qid, record, submit):
    check(qid in refs(a), "题目不在本计划")
    p = appdir(a) / "practice" / "drafts" / (qid + ".yaml")
    old = read(p, {})
    check(
        record["revision"] == old.get("revision", 0),
        "此题已在其他页面更新，请先复制输入并刷新",
    )
    record["revision"] += 1
    record["updated"] = now()
    if record["note"] != old.get("note", ""):
        record["note_updated"] = record["updated"]
    elif old.get("note_updated"):
        record["note_updated"] = old["note_updated"]
    record["assisted"] |= old.get("assisted", False)
    if submit:
        check(record["answer"].strip(), "请先填写回答")
        stamp = datetime.now().strftime("%Y%m%d%H%M%S%f") + "-" + uuid4().hex[:8]
        attempt = dict(record, id=stamp, application=a, question=qid, submitted=now())
        write(
            DATA / "questions" / qid / "attempts" / (stamp + ".yaml"), attempt, new=True
        )
        record.update(answer="", assisted=False)
    write(p, record)
    write(appdir(a) / "practice/current.yaml", {"question": qid})
    return record


def evaluate(payload, application=None):
    q = ident(payload["question"])
    name = ident(payload["attempt"]) + ".yaml"
    folder = DATA / "questions" / q
    source = read(folder / "attempts" / name)
    check(source["question"] == q and source["id"] == payload["attempt"], "题号不匹配")
    if application is not None:
        check(source["application"] == application, "提交不属于指定申请")
    weights = {
        "accuracy": 35,
        "coverage": 20,
        "application": 20,
        "boundaries": 15,
        "expression": 10,
    }
    scores = payload["scores"]
    check(
        scores.keys() == weights.keys()
        and all(
            type(scores[k]) is int and 0 <= scores[k] <= v for k, v in weights.items()
        ),
        "分项超出评分范围",
    )
    for k in ("evidence", "strengths", "gaps", "next"):
        check(practice.nonempty(payload[k]), f"缺少 {k}")
    payload.update(score=sum(scores.values()), reviewed=now())
    write(folder / "evaluations" / name, payload, new=True)


def gate(a, n):
    check(n in (1, 2, 3), "轮次应为 1 到 3")
    folder = appdir(a)
    meta = read(folder / "application.yaml")
    previous = []
    for i in range(1, n):
        result = read(folder / f"interviews/{i}.yaml", {})
        if meta["mode"] == "realistic":
            check(result.get("decision") == "pass", f"第 {i} 轮尚未通过")
        previous.append(result or {"round": i, "decision": "未进行"})
    check(not (folder / f"interviews/{n}.yaml").exists(), "该轮已冻结")
    return previous


def finish(a, n, result):
    gate(a, n)
    check(result["decision"] in ("pass", "hold", "reject", "aborted"), "未知结论")
    completed = result["decision"] != "aborted"
    check(
        isinstance(result["qa"], list) and (result["qa"] or not completed),
        "缺少原始问答",
    )
    for item in result["qa"]:
        for k in ("dimension", "question", "answer", "reason"):
            check(practice.nonempty(item[k]), f"缺少 {k}")
        check(
            type(item["score"]) is int and 1 <= item["score"] <= 5, "单题分数应为 1–5"
        )
    for k in ("strengths", "concerns", "focus"):
        check(practice.nonempty(result[k]), f"缺少 {k}")
    start_file = appdir(a) / f"interviews/start-{n}.yaml"
    started = read(start_file, {}).get("started") or result.get("started")
    if started:
        value = datetime.fromisoformat(str(started))
        check(value.tzinfo and value <= datetime.now().astimezone(), "面试开始时间无效")
        result["started"] = value.isoformat()
    result.update(
        application=a,
        round=n,
        role=ROLES[n - 1],
        ended=now(),
        source="mock",
        score=round(mean(t["score"] for t in result["qa"]), 2) if completed else None,
    )
    write(appdir(a) / f"interviews/{n}.yaml", result, new=True)


def records():
    for d in sorted(APPS.glob("*/application.yaml")):
        meta = read(d)
        folder = d.parent
        meta["rounds"] = [
            read(p) for p in sorted((folder / "interviews").glob("[123].yaml"))
        ]
        meta["total"] = len(refs(meta["id"]))
        meta["reports"] = {
            str(p.relative_to(folder)): p.read_text()
            for p in folder.glob("**/*.md")
            if p.name not in ("resume.md", "jd.md")
        }
        yield meta


def attempts():
    for folder in (DATA / "questions").glob("*"):
        yield from history(folder.name)


def profile(submissions=None, applications=None):
    submissions = list(attempts()) if submissions is None else submissions
    applications = list(records()) if applications is None else applications
    groups = defaultdict(list)
    interviews = defaultdict(list)
    for t in submissions:
        q = bank()[t["question"]]
        groups[q["topic"] if q["category"] == "场景题" else q["category"]].append(t)
    for a in applications:
        for r in a["rounds"]:
            if r["decision"] != "aborted":
                for i, item in enumerate(r["qa"], 1):
                    interviews[item["dimension"]].append(
                        {
                            "source": f"{a['id']}/R{r['round']}/Q{i}",
                            "score": item["score"],
                        }
                    )
    result = {}
    for name, rows in groups.items():
        latest = {}
        for t in sorted(rows, key=lambda x: x["submitted"]):
            if not t["assisted"] and t["evaluation"]:
                latest[t["question"]] = t
        scores = [t["evaluation"]["score"] for t in latest.values()]
        result[name] = {
            "submitted": len(rows),
            "independent": len(scores),
            "average": round(mean(scores), 1) if scores else None,
            "mastered": sum(s >= 80 for s in scores),
            "evidence": [
                {
                    "question": q,
                    "attempt": t["id"],
                    "score": t["evaluation"]["score"],
                    "gaps": t["evaluation"]["gaps"],
                }
                for q, t in latest.items()
            ],
        }
    return {
        "practice": result,
        "interviews": dict(interviews),
        "dimensions": insights.summarize(submissions, applications, bank()),
    }


def round_stats(applications):
    stats = []
    for mode in ("realistic", "training"):
        cohort = [a for a in applications if a["mode"] == mode]
        if not cohort:
            continue
        for n, role in enumerate(ROLES, 1):
            outcomes = [
                r["decision"] for a in cohort for r in a["rounds"] if r["round"] == n
            ]
            stats.append(
                dict(
                    mode=mode,
                    role=role,
                    absent=len(cohort) - len(outcomes),
                    **{
                        k: outcomes.count(k)
                        for k in ("pass", "reject", "hold", "aborted")
                    },
                )
            )
    return stats


def recommend(names, count):
    snapshot = profile()
    stats = {
        e["question"]: e["score"]
        for row in snapshot["practice"].values()
        for e in row["evidence"]
    }
    categories = [n.strip() for n in names.split(",")]
    candidates = [q for q in bank().values() if q["category"] in categories]
    check(candidates and count > 0, "请指定有效分类和题量")
    # Keep coverage, then prefer weak and untested material with a small review quota.
    weak = {
        n
        for n, x in snapshot["dimensions"].items()
        if any(r["score"] <= 2 for r in x["rounds"])
    }

    def priority(q):
        return stats.get(q["id"], 75) - (
            8 if weak.intersection(insights.dimensions(q["title"])) else 0
        )

    ordered = sorted(candidates, key=priority)
    chosen = {}
    for cat in categories:
        first = next((q for q in ordered if q["category"] == cat), None)
        if first:
            chosen[first["id"]] = first
    for q in [v for v in ordered if stats.get(v["id"], 0) >= 80][
        : count // 10
    ] + ordered:
        chosen[q["id"]] = q
    return [
        {
            "id": q["id"],
            "title": q["title"],
            "category": q["category"],
            "last": stats.get(q["id"]),
        }
        for q in list(chosen.values())[:count]
    ]


def pending(application=None):
    if application:
        read(appdir(application) / "application.yaml")
    return [
        {
            "application": t["application"],
            "question": t["question"],
            "attempt": t["id"],
            "assisted": t["assisted"],
            "path": bank()[t["question"]]["path"],
        }
        for t in attempts()
        if (application is None or t["application"] == application)
        and not t["evaluation"]
    ]


def brief(application):
    """Application-scoped evidence index. Never supply prior answers to the interviewer."""
    folder = appdir(application)
    meta = read(folder / "application.yaml")
    check(meta["id"] == application, "申请目录与 ID 不一致")
    plan = read(folder / "practice/plan.yaml", {})
    if plan:
        check(
            plan["id"] == application
            and plan["jd"].strip() == (folder / "jd.md").read_text().strip(),
            "计划与当前申请不匹配",
        )
    questions_by_id = refs(application)
    records_by_id = defaultdict(list)
    for t in attempts():
        if t["application"] == application:
            records_by_id[t["question"]].append(t)
    drills = []
    for qid in dict.fromkeys([*questions_by_id, *records_by_id]):
        items = sorted(records_by_id[qid], key=lambda t: t["submitted"])
        graded = [t for t in items if not t["assisted"] and "score" in t["evaluation"]]
        last = graded[-1] if graded else None
        drills.append(
            {
                "question": qid,
                "reason": questions_by_id.get(qid, {}).get("reason"),
                "attempts": len(items),
                "pending": sum(not t["evaluation"] for t in items),
                "assisted": sum(t["assisted"] for t in items),
                "last_independent": last["id"] if last else None,
                "score": last["evaluation"]["score"] if last else None,
                "gap": last["evaluation"]["gaps"] if last else None,
                "self_grade": last["grade"] if last else None,
            }
        )
    rounds = []
    for n in (1, 2, 3):
        r = read(folder / f"interviews/{n}.yaml", {})
        rounds.append(
            {
                "round": n,
                "decision": r.get("decision", "未进行"),
                "focus": r.get("focus"),
            }
        )
    return {
        "application": application,
        "mode": meta["mode"],
        "files": sorted(
            str(p.relative_to(folder)) for p in folder.rglob("*.md") if p.is_file()
        ),
        "planned": len(questions_by_id),
        "answered": sum(bool(records_by_id[k]) for k in questions_by_id),
        "drills": drills,
        "rounds": rounds,
        "risks": read(folder / "risks.yaml", []),
    }


def mark_start(application, n):
    gate(application, n)
    path = appdir(application) / f"interviews/start-{n}.yaml"
    if not path.exists():
        write(path, {"started": now()}, new=True)
    return read(path)["started"]


def stamp(key, through=None):
    path = DATA / key
    check(
        path.is_file()
        and path.suffix == ".md"
        and path.resolve().is_relative_to(DATA.resolve())
        and key == path.relative_to(DATA).as_posix(),
        "无效的报告路径",
    )
    timeline = DATA / "timeline.yaml"
    meta = read(timeline, {})
    if through:
        value = datetime.fromisoformat(through)
        check(value.tzinfo and value <= datetime.now().astimezone(), "覆盖时间无效")
        through = value.astimezone().isoformat()
    meta[key] = {"generated": now(), "through": through}
    write(timeline, meta)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, fields in {
        "attach": "file",
        "evaluate": "file",
        "pending": "",
        "brief": "application",
        "profile": "",
        "recommend": "categories count",
        "start": "application round",
        "stamp": "key",
        "gate": "application round",
        "finish": "application round file",
    }.items():
        p = sub.add_parser(name)
        if name == "stamp":
            p.add_argument("--through")
        if name in ("pending", "evaluate"):
            p.add_argument("--application", type=ident)
        for key in fields.split():
            p.add_argument(key, type=int if key in ("round", "count") else str)
    args = parser.parse_args()
    if args.cmd == "attach":
        print(attach(Path(args.file)))
    elif args.cmd == "pending":
        print(
            yaml.safe_dump(
                pending(args.application), allow_unicode=True, sort_keys=False
            )
        )
    elif args.cmd == "brief":
        print(
            yaml.safe_dump(brief(args.application), allow_unicode=True, sort_keys=False)
        )
    elif args.cmd == "evaluate":
        evaluate(read(Path(args.file)), args.application)
    elif args.cmd == "profile":
        write(DATA / "profile/competencies.yaml", profile())
    elif args.cmd == "recommend":
        print(
            yaml.safe_dump(recommend(args.categories, args.count), allow_unicode=True)
        )
    elif args.cmd == "start":
        print(mark_start(args.application, args.round))
    elif args.cmd == "stamp":
        stamp(args.key, args.through)
    elif args.cmd == "gate":
        print(yaml.safe_dump(gate(args.application, args.round), allow_unicode=True))
    else:
        finish(args.application, args.round, read(Path(args.file)))


if __name__ == "__main__":
    try:
        cli()
    except FileExistsError as exc:
        raise SystemExit(f"该记录已保存，拒绝覆盖：{exc.filename2 or exc.filename}")
    except (
        ValueError,
        KeyError,
        AttributeError,
        TypeError,
        OSError,
        yaml.YAMLError,
    ) as exc:
        raise SystemExit(f"操作失败：{exc}")
