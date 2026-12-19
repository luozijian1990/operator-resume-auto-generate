"""Local recruiting workflow. See workflow.md for inputs and repeatable commands."""

import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.append(str(HERE))
EXAMPLE = ROOT / "Example/interview-workspace"
DEMO = os.getenv("RECRUIT_EXAMPLE") == "1"
DATA = (
    EXAMPLE / "data"
    if DEMO
    else Path(os.getenv("TRAINING_DATA", ROOT / "data")).resolve()
)
BASE = EXAMPLE / "local-market" if DEMO else DATA / "recruiting"
AXES = {
    "云原生": r"kubernetes|(?<![a-z0-9])(?:k8s|pods?)(?![a-z0-9])|容器|docker|云原生",
    "可观测性": r"监控|prometheus|grafana|可观测|告警|链路追踪",
    "发布交付": r"发布|回滚|灰度|流水线|持续交付|ci\s*/?\s*cd|jenkins",
    "自动化": r"自动化|脚本|python|shell|ansible|terraform|golang",
    "故障响应": r"故障|应急|排障|排查|值班|on[ -]?call",
    "容量治理": r"容量|扩缩容|成本优化|资源规划|高基数",
}
LIMITS = [25, 25, 20, 15, 10, 5]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf8"))


def save(path, value):
    raw = (
        json.dumps(value, ensure_ascii=False, indent=2)
        if path.suffix == ".json"
        else yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=120)
    )
    tmp = path.with_suffix(".tmp")
    tmp.write_text(raw, encoding="utf8")
    tmp.replace(path)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def prepare(folder, files):
    from job_imports import normalize

    docs = [
        normalize(json.loads(Path(f).expanduser().read_text(encoding="utf-8-sig")))
        for f in files
    ]
    check(docs, "请提供导出文件")
    first = docs[0]
    check(first["schema_version"] == 1, "需要 v1 导出")
    check(
        sorted(d["part"] for d in docs) == list(range(1, len(docs) + 1)),
        "缺少或重复分片",
    )
    rows = []
    seen = {}
    near = []
    grams = []
    for d in sorted(docs, key=lambda x: x["part"]):
        check(
            all(
                d[k] == first[k]
                for k in ("source", "batch_id", "exported_at", "schema_version")
            )
            and d["parts"] == len(docs)
            and 0 < d["count"] == len(d["jobs"]) <= 1000,
            "批次或数量不一致",
        )
        for job in d["jobs"]:
            check(job["batch_id"] == d["batch_id"] and job["job_hash"], "岗位归属异常")
            row = {
                k: job[k]
                for k in (
                    "job_hash",
                    "job_name",
                    "company_name",
                    "city",
                    "salary",
                    "experience",
                    "degree",
                    "industry",
                    "skills",
                    "description",
                    "captured_at",
                )
            }
            # Keep the district only. Street and building details stay in the original export.
            district = job.get("district", "")
            if not district:
                match = re.match(
                    re.escape(job["city"]) + r"(?:市)?([\u4e00-\u9fff]{1,5}?[区县])",
                    job.get("address", ""),
                )
                district = match.group(1) if match else ""
            row.update(
                district=district,
                company_scale=job.get("company_scale", ""),
                company_stage=job.get("company_stage", ""),
            )
            row["n"] = n = len(rows) + 1
            rows.append(row)
            text = re.sub(r"\W", "", row["description"].lower())
            if row["job_hash"] in seen:
                row["duplicate"] = seen[row["job_hash"]]
            seen.setdefault(row["job_hash"], n)
            tokens = set(zip(text, text[1:], text[2:]))
            for i, other in enumerate(grams, 1):
                if tokens and min(len(tokens), len(other)) >= 0.8 * max(
                    len(tokens), len(other)
                ):
                    common = len(tokens & other)
                    ratio = common / (len(tokens) + len(other) - common)
                    if ratio >= 0.8:
                        near.append([i, n, round(ratio, 3)])
            grams.append(tokens)
    folder.mkdir(parents=True, exist_ok=False)
    save(
        folder / "input.json",
        {
            "source": first["source"],
            "batch_id": first["batch_id"],
            "exported_at": first["exported_at"],
            "near": near,
            "rows": rows,
        },
    )
    print(folder, len(rows), "近重复", near)


def axes(text):
    return [
        k
        for k, v in AXES.items()
        if re.search(v, unicodedata.normalize("NFKC", text), re.IGNORECASE)
    ]


def evidence(data):
    out = {}
    for app in sorted((data / "applications").glob("*/application.yaml")):
        info = load(app)
        jd = (app.parent / "jd.md").read_text(encoding="utf8")
        questions = {}
        for path in sorted((app.parent / "interviews").glob("[123].yaml")):
            interview = load(path)
            if interview.get("decision") == "aborted":
                continue
            for i, q in enumerate(interview.get("qa", []), 1):
                key = f"{app.parent.name}/{path.stem}/{i}"
                questions[key] = {
                    "date": interview["ended"],
                    "dimension": q["dimension"],
                    "score": q.get("score"),
                    "reason": q.get("reason"),
                }
        if questions:
            out[app.parent.name] = {
                "company": info["company"],
                "position": info["position"],
                "job_hash": info.get("job_hash"),
                "jd": jd,
                "axes": axes(jd),
                "questions": questions,
            }
    return out


def input_version(folder):
    return digest(
        [
            (folder / name).read_text(encoding="utf8")
            if (folder / name).exists()
            else ""
            for name in ("input.json", "scope.yaml", "profile.yaml")
        ]
    )


def build(folder):
    batch = json.loads((folder / "input.json").read_text(encoding="utf8"))
    scope = load(folder / "scope.yaml")
    profile = (
        load(folder / "profile.yaml") if (folder / "profile.yaml").exists() else {}
    )
    rows = batch["rows"]
    assigned = {}
    for field in ("groups", "excluded"):
        for label, ids in scope.get(field, {}).items():
            for n in ids:
                check(n not in assigned and label, f"重复分类或缺标签 {n}")
                assigned[n] = (field, label)
    check(set(assigned) == set(range(1, len(rows) + 1)), "每条岗位都需要分类")
    for row in rows:
        field, label = assigned[row["n"]]
        row["group" if field == "groups" else "excluded"] = label
        row["axes"] = axes(row["description"])
        match = re.fullmatch(
            r"(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)K(?:·\d+薪)?", row["salary"], re.IGNORECASE
        )
        row["monthly_k"] = list(map(float, match.groups())) if match else None
    valid = [r for r in rows if r.get("group")]
    check(
        valid
        and all(r["description"].strip() for r in valid)
        and len({r["job_hash"] for r in valid}) == len(valid),
        "有效样本为空、缺正文或重复",
    )
    result = subprocess.run(
        ["node", str(HERE / "analyze.cjs")],
        input=json.dumps({"rows": rows, "profile": profile}).encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    facts = json.loads(result.stdout)
    history = evidence(DATA) if profile else {}
    if profile:
        path = (DATA / profile["resume"]).resolve()
        check(
            path.is_relative_to(DATA) and path.suffix == ".md",
            "简历路径应位于当前工作台",
        )
        from recruit_sources import fingerprints

        facts["sources"] = fingerprints(DATA, profile["resume"])
        if profile.get("career_version"):
            from datetime import date

            check(
                date.fromisoformat(profile["expires"]) > date.today(),
                "画像已过期，请重新确认",
            )
            profiles = sorted((DATA / "career/profiles").glob("*.yaml"))
            check(
                profiles and load(profiles[-1])["version"] == profile["career_version"],
                "求职画像已更新，需要新快照",
            )
        profile["version"] = digest(path.read_text(encoding="utf8"))
    for r, screen in zip(rows, facts.pop("screening")):
        r["screening"] = screen
        r["related"] = {}
        if r.get("group"):
            for key, app in history.items():
                same = r["job_hash"] == app["job_hash"] or (
                    r["company_name"],
                    r["job_name"],
                ) == (app["company"], app["position"])
                overlap = sorted(set(r["axes"]) & set(app["axes"]))
                if same or overlap:
                    r["related"][key] = {"same": same, "overlap": overlap}
    save(folder / "evidence.json", history)
    facts.update(
        batch,
        target=scope["target"],
        input_version=input_version(folder),
        profile=profile,
        axes=list(AXES),
        schema_version=1,
    )
    facts["revision"] = digest([facts, history])
    save(folder / "facts.json", facts)
    print(folder, len(valid), facts["revision"])


def decision(entry):
    from personal import DIMENSIONS

    if entry.get("stop"):
        check(
            isinstance(entry["stop"], str) and entry["stop"].strip(), "需给出排除依据"
        )
        return dict(
            entry, gate="FAIL", label="不建议投递", score=None, base=0, scores=[]
        )
    scores = entry["scores"]
    check(
        len(scores) == 6
        and all(
            x is None or type(x) is int and 0 <= x <= limit
            for x, limit in zip(scores, LIMITS)
        ),
        "六维得分越界",
    )
    base = sum(limit for x, limit in zip(scores, LIMITS) if x is not None)
    check(base > 0, "至少一个可评分维度")
    score = round(sum(x or 0 for x in scores) * 100 / base)
    label = next(
        label
        for threshold, label in [
            (85, "优先投递"),
            (70, "值得投递"),
            (55, "选择性投递"),
            (0, "暂缓"),
        ]
        if score >= threshold
    )
    missing = [k for k, v in zip(DIMENSIONS, scores) if v is None]
    check(all(x is not None for x in scores[:3]), "方向、技能和职责未评时应留在待复核")
    check(entry.get("gate", "FLAG") in ("PASS", "FLAG"), "硬性排除需提供 stop")
    return dict(
        entry,
        score=score,
        base=base,
        label=label,
        missing=missing,
        gate=entry.get("gate", "FLAG"),
    )


def practice_records(ids):
    records = []
    for qid in ids:
        check(re.fullmatch(r"[0-9]{3}-[0-9]{3}-[0-9]{3}", qid), "无效训练题号")
        topic = DATA / "questions" / qid
        for file in (topic / "attempts").glob("*.yaml"):
            attempt = load(file)
            evaluation = topic / "evaluations" / file.name
            if not evaluation.exists():
                continue
            review = load(evaluation)
            check(
                review["attempt"] == file.stem and review["question"] == qid,
                "批改记录不匹配",
            )
            records.append(
                {
                    "question": qid,
                    "attempt": file.stem,
                    "date": attempt["submitted"],
                    "score": review["score"],
                    "assisted": attempt["assisted"],
                    "gaps": review.get("gaps", ""),
                }
            )
    return sorted(records, key=lambda r: r["date"])


def publish(folder):
    facts = json.loads((folder / "facts.json").read_text(encoding="utf8"))
    history = json.loads((folder / "evidence.json").read_text(encoding="utf8"))
    check(
        digest([{k: v for k, v in facts.items() if k != "revision"}, history])
        == facts["revision"],
        "事实快照已变化，请重新 build",
    )
    review = load(folder / "review.yaml")
    check(review["revision"] == facts["revision"], "输入版本已变化，请复核")
    valid = {r["n"]: r for r in facts["rows"] if r.get("group")}
    from personal import dive_report, ranking_report, roadmap_report, validate_level
    from recruit_sources import fingerprints

    profile = facts["profile"]
    if "input_version" in facts:
        check(
            facts["input_version"] == input_version(folder),
            "输入或偏好变更，请重新 build",
        )
    if profile:
        check(
            facts.get("sources") == fingerprints(DATA, profile["resume"]),
            "证据已变更，请重新 build 并复核",
        )
    ranking = [decision(entry) for entry in review.get("ranking", [])]
    dives = review.get("dives", {})
    roadmap = review.get("roadmap", [])
    if (
        ranking
        or dives
        or roadmap
        or review.get("comparison")
        or review.get("assessments")
    ):
        check(facts["profile"], "个人分析需要简历")
    if ranking:
        ids = {r["n"] for r in ranking}
        check(
            len(ranking) == len(ids) >= 2 and ids <= valid.keys(),
            "投递列表需至少两条不同有效岗位",
        )
    blocked = [r for r in ranking if r.get("stop")]
    by_id = {r["n"]: r for r in ranking}
    ranking = [r for r in ranking if not r.get("stop")]
    facts.update(
        ranking=ranking,
        blocked=blocked,
        pending=sorted(valid.keys() - by_id.keys()),
        selection=review.get("selection", {}),
        assessments=review.get("assessments", {}),
        defer=review.get("defer", ""),
        roadmap=roadmap,
    )
    all_refs = {k: q for a in history.values() for k, q in a["questions"].items()}
    resume = (DATA / profile["resume"]).read_text(encoding="utf8") if profile else ""
    skills = validate_level(facts["levels"], facts["assessments"], all_refs, resume)
    reports = {}
    if by_id:
        reports["ranking"] = ranking_report(facts, valid)
    questions = {
        qid for item in [*dives.values(), *roadmap] for qid in item.get("questions", [])
    }
    if questions:
        bank = {
            "-".join(part.split("-", 1)[0] for part in path.parts[-3:])
            for path in (ROOT / "interview-markdown").glob("*/*/*.md")
        }
        check(questions <= bank, "题库引用不存在")

    for n, d in dives.items():
        check(n in valid, "深度分析需要有效岗位")
        check(set(d["relations"]) <= history.keys(), "申请引用无效")
        check(
            len(set(d["refs"])) == len(d["refs"])
            and all(note.strip() for note in d["relations"].values()),
            "重复引用或缺少关系说明",
        )
        check(
            set(d["relations"]) == {ref.split("/")[0] for ref in d["refs"]},
            "关联申请和题目不匹配",
        )
        d["practice"] = practice_records(d.get("questions", []))
        refs = []
        for ref in d["refs"]:
            app, round_no, index = ref.split("/")
            check(
                app in d["relations"] and ref in history[app]["questions"],
                "引用题目不存在",
            )
            refs.append(
                dict(
                    history[app]["questions"][ref],
                    app=app,
                    company=history[app]["company"],
                    round=int(round_no),
                    index=int(index),
                )
            )
        d["evidence"] = sorted(refs, key=lambda x: x["date"])
        reports[f"dive-{n}"] = dive_report(n, d, valid[n], profile, by_id.get(n))
    if roadmap:
        check(len(valid) >= 5, "路线至少需要五个目标岗位")
        for stage in roadmap:
            stage["id"] = digest([stage["title"], stage["verify"]])[:16]
        reports["roadmap"] = roadmap_report(facts, valid, skills, all_refs)
    if review.get("market"):
        from market_report import render

        source = folder / "market.source.md"
        reports["market"] = (
            render(source.read_text(encoding="utf8"), facts)
            if source.is_file()
            else (folder / "market.md").read_text(encoding="utf8")
        )
    check(reports, "未发现分析结果")
    if review.get("comparison"):
        check(review["comparison"].keys() == AXES.keys(), "请逐轴提供参考岗位")
    for axis, detail in review.get("comparison", {}).items():
        check(
            axis in AXES
            and detail["n"] in valid
            and detail["target"] is not None
            and all(
                x in [None, 1, 2, 3, 4] for x in [detail["target"], detail["current"]]
            ),
            "能力对比需绑定有效岗位且使用 1–4 级或未知",
        )
    facts.update(
        market=review.get("market", []),
        comparison=review.get("comparison", {}),
        ranking=ranking,
        dives=dives,
        roadmap=roadmap,
        reports=reports,
    )
    facts["revision"] = digest(facts)
    from market_report import offline

    exports = {
        name: offline(body, ROOT / "web/static") for name, body in reports.items()
    }
    previous = folder / "result.yaml"
    if previous.exists():
        old = load(previous)
        if old["revision"] != facts["revision"]:
            archive = folder / "versions" / old["revision"][:16]
            archive.mkdir(parents=True, exist_ok=True)
            if not (archive / "result.yaml").exists():
                save(archive / "result.yaml", old)
    for name, body in reports.items():
        (folder / (name + ".md")).write_text(body, encoding="utf8")
        (folder / (name + ".html")).write_text(exports[name], encoding="utf8")
    save(folder / "result.yaml", facts)
    (folder / "report.md").write_text("\n\n".join(reports.values()), encoding="utf8")
    print(folder, "已发布", list(reports))


def main(action, run, *files):
    check(re.fullmatch("[A-Za-z0-9_-]{1,96}", run), "无效运行名")
    folder = BASE / run
    if action == "prepare":
        prepare(folder, files)
    elif action == "profile":
        from job_imports import profile_snapshot

        check(
            len(files) == 1 and (folder / "input.json").is_file(),
            "请先准备批次并指定简历版本",
        )
        check(
            not (folder / "profile.yaml").exists(),
            "本批次已有画像，使用新批次保存新快照",
        )
        save(folder / "profile.yaml", profile_snapshot(DATA, files[0]))
    elif action == "build":
        build(folder)
    elif action == "publish":
        publish(folder)
    else:
        raise ValueError("prepare / profile / build / publish")


if __name__ == "__main__":
    main(*sys.argv[1:])
