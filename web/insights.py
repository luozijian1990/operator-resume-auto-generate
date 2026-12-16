"""Evidence references are derived, never written back to original records."""

import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean

import yaml

RULES = yaml.safe_load(
    (Path(__file__).resolve().parents[1] / "shared/competencies.yaml").read_text()
)


def dimensions(label):
    return [
        name
        for group in RULES.values()
        for name, pattern in group.items()
        if re.search(pattern, label, re.IGNORECASE)
    ]


def summarize(entries, apps, bank):
    groups = {
        n: {"group": g, "attempts": [], "rounds": []}
        for g, items in RULES.items()
        for n in items
    }
    for t in sorted(entries, key=lambda x: x["submitted"]):
        q = bank[t["question"]]
        names = dimensions(q["title"]) or dimensions(q["topic"] + " " + q["category"])
        for n in names:
            groups[n]["attempts"].append(t)
    for a in apps:
        for r in a["rounds"]:
            if r["decision"] == "aborted":
                continue
            for i, item in enumerate(r["qa"], 1):
                for n in dimensions(item["dimension"]):
                    groups[n]["rounds"].append(
                        {
                            "app": a["id"],
                            "n": r["round"],
                            "index": i,
                            "score": item["score"],
                            "dimension": item["dimension"],
                        }
                    )
    for row in groups.values():
        items = row.pop("attempts")
        independent = [
            x for x in items if not x["assisted"] and "score" in x["evaluation"]
        ]
        latest = {x["question"]: x for x in independent}
        scores = [x["evaluation"]["score"] for x in latest.values()]
        days = defaultdict(list)
        for x in independent:
            days[x["question"]].append(datetime.fromisoformat(x["submitted"]).date())
        delayed = sum((max(d) - min(d)).days >= 7 for d in days.values())
        coverage = "未评估"
        if items or row["rounds"]:
            coverage = "样本有限"
        if len(scores) >= 2 and (row["rounds"] or delayed):
            coverage = "有交叉证据"
        row.update(
            ids=[x["id"] for x in items],
            questions=list(latest),
            delayed=delayed,
            average=round(mean(scores), 1) if scores else None,
            coverage=coverage,
            assisted=sum(bool(x["assisted"]) for x in items),
        )
    return groups
