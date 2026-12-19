"""Read published hiring runs only. Mutable tracking never rewrites evidence."""

import re
import sys
from functools import lru_cache
from pathlib import Path
from threading import Lock

import core as c
from fastapi import APIRouter
from pydantic import BaseModel

sys.path.append(str(Path(__file__).resolve().parents[1] / "shared/recruiting"))
from recruit_sources import fingerprints

router = APIRouter(prefix="/api/recruiting")
lock = Lock()
STATES = [
    "待评估",
    "准备投递",
    "已投递",
    "沟通中",
    "面试中",
    "Offer",
    "被拒",
    "主动放弃",
    "无回应",
]
LEARNING = ["待学习", "进行中", "待复测", "已验证"]


@lru_cache(maxsize=4)
def read_result(path, mtime, size):
    result = c.read(path)
    c.check(result.get("schema_version") == 1, "请重新发布分析结果")
    return result


def result(run):
    root = c.DATA / "recruiting"
    path = root / c.ident(run) / "result.yaml"
    c.check(
        path.is_file() and path.resolve().is_relative_to(root.resolve()),
        "未找到已发布的招聘分析",
    )
    stat = path.stat()
    return read_result(path, stat.st_mtime_ns, stat.st_size)


@router.get("")
def catalog():
    runs = [
        p.parent.name
        for p in (c.DATA / "recruiting").glob("*/result.yaml")
        if re.fullmatch("[A-Za-z0-9_-]{1,96}", p.parent.name)
    ]
    return sorted(runs, key=lambda name: result(name)["exported_at"], reverse=True)


@router.get("/{run}")
def view(run: str):
    data = result(run)
    changes = []
    if data.get("sources"):
        current = fingerprints(c.DATA, data["profile"]["resume"])
        changes = [key for key, v in data["sources"].items() if current.get(key) != v]
    return dict(
        data,
        changes=changes,
        status=c.read(c.DATA / "recruiting" / run / "status.yaml", {}),
        states=STATES,
        learning=LEARNING,
    )


class Update(BaseModel):
    revision: str
    key: str
    value: str


@router.post("/{run}")
def update(run: str, body: Update):
    with lock:
        data = result(run)
        c.check(body.revision == data["revision"], "分析已更新，请刷新")
        choices = {f"job-{j['n']}": STATES for j in data["rows"] if j.get("group")}
        choices.update(
            {
                "step-" + str(stage.get("id", i)): LEARNING
                for i, stage in enumerate(data["roadmap"])
            }
        )
        c.check(body.value in choices.get(body.key, []), "无效进度")
        path = c.DATA / "recruiting" / run / "status.yaml"
        status = c.read(path, {})
        status[body.key] = body.value
        c.write(path, status)
        return status
