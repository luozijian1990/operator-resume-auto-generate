"""Replay the fictional application's saved inputs, without model calls or personal data."""

import re
import sys
import tempfile
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web"))
sys.path.insert(0, str(ROOT / "skills/sre-resume-project-questions/scripts"))
import core
from check_questionnaire import check

SOURCE = HERE / "data"
JOB = "tide-sre"
APP = SOURCE / "applications" / JOB
PREP = APP / "preparation"


def validate_materials():
    blank = (PREP / "06-questions.md").read_text()
    filled = (PREP / "07-answers.md").read_text()
    for doc in (blank, filled):
        errors, groups = check(doc, expected=15)
        assert not errors, errors
        assert len(groups) == 4
    assert re.sub(r"^回答：.*$", "回答：", filled, flags=re.MULTILINE) == blank
    resume = (PREP / "05-optimized.md").read_text()
    for project in re.findall(r"^## (.+)", filled, re.MULTILINE):
        assert "## " + project in resume
    review = (PREP / "08-assessment.md").read_text()
    answers = re.findall(r"^回答：(.+)", filled, re.MULTILINE)
    scores = re.findall(
        r"^\| \d+\. (.+?) \| (.+?) \| ([1-5])/5 \|", review, re.MULTILINE
    )
    assert len(answers) == len(scores) == 60
    assert [(q, a) for q, a, _ in scores] == list(
        zip(re.findall(r"^#### (.+)", filled, re.MULTILINE), answers)
    )
    assert f"均分 {mean(int(s) for _, _, s in scores):.1f}/5" in review
    for file in [HERE.parent / "README.md", HERE / "README.md", *SOURCE.rglob("*.md")]:
        for dest in re.findall(r"\]\(([^)]+)\)", file.read_text()):
            if not dest.startswith(("https:", "http:", "#")):
                assert (file.parent / dest.split("#")[0]).is_file(), (file, dest)
    wf = (APP / "workflow.md").read_text()
    assert "5/15" in wf and "3.50/5" in wf and "3.60/5" in wf
    assert "作答 5/15" in (APP / "practice/report.md").read_text()
    print("OK · 2 个项目、60 题、60 份原答与逐题评分、文档链接与跨文档口径")


def replay():
    plan_file = APP / "practice/plan.yaml"
    plan = core.read(plan_file)
    assert plan["jd"].strip() == (APP / "jd.md").read_text().strip()
    assert core.attach(plan_file) == JOB
    scores = []
    for key in core.refs(JOB):
        folder = SOURCE / "questions" / key
        matches = [
            t
            for t in map(core.read, (folder / "attempts").glob("*.yaml"))
            if t["application"] == JOB
        ]
        if not matches:
            continue
        (saved,) = matches
        draft = {k: saved[k] for k in ("answer", "note", "grade", "assisted", "star")}
        core.save(JOB, key, dict(draft, revision=0), True)
        (fresh,) = core.history(key)
        review = core.read(folder / "evaluations" / (saved["id"] + ".yaml"))
        assert review["attempt"] == saved["id"] and review["question"] == key
        core.evaluate(dict(review, attempt=fresh["id"]))
        actual = next(core.history(key))
        assert actual["answer"] == saved["answer"]
        assert actual["evaluation"]["score"] == review["score"]
        if not actual["assisted"]:
            scores.append(review["score"])
    assert len(core.refs(JOB)) == 15
    assert len(scores) == 4 and mean(scores) == 77.25
    print("OK · 15 题专项计划，已答 5 道（独立 4 题均分 77.25，参考后 1 题）")
    for n in (1, 2, 3):
        result = core.read(APP / f"interviews/{n}.yaml")
        assert len(core.gate(JOB, n)) == n - 1
        core.finish(JOB, n, dict(result))
        actual = core.read(core.appdir(JOB) / f"interviews/{n}.yaml")
        assert (actual["score"], actual["decision"]) == (result["score"], "pass")
        print("OK ·", actual["role"], actual["score"], actual["decision"])
    for risk in core.read(APP / "risks.yaml"):
        for ref in (risk["first"], risk["next"]):
            if ref:
                n, i = ref
                assert core.read(core.appdir(JOB) / f"interviews/{n}.yaml")["qa"][
                    i - 1
                ]["answer"]


if __name__ == "__main__":
    validate_materials()
    with tempfile.TemporaryDirectory() as tmp:
        core.DATA = Path(tmp)
        core.APPS = core.DATA / "applications"
        replay()
    core.DATA = SOURCE
    core.APPS = SOURCE / "applications"
    assert core.profile() == core.read(SOURCE / "profile/competencies.yaml")
    stats = core.round_stats(list(core.records()))
    assert [(r["pass"], r["reject"], r["hold"], r["absent"]) for r in stats] == [
        (3, 1, 1, 0),
        (1, 1, 0, 3),
        (1, 0, 0, 4),
    ]
    print("OK · 5 份申请、跨岗位统计与能力档案一致")
