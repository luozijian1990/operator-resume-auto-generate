"""Build the catalog, resolve a short JD selection, or render a saved plan."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re

import mistune
import yaml

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[1]
BANK = ROOT / "interview-markdown"
NAMES = {2:"Kubernetes", 3:"AWS", 4:"CI/CD", 6:"Cloud Native", 8:"ELK",
         11:"MySQL", 12:"网络", 13:"Nginx", 14:"综合", 20:"Vibe Coding"}
PRIORITIES = ("P0", "P1", "P2")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def catalog():
    rows = {}
    for file in sorted(BANK.glob("*/*/*.md")):
        rel = file.relative_to(BANK)
        require(file.resolve() == file, f"非法链接 {file}")
        a, b, c = rel.parts
        key = "-".join(x.split("-", 1)[0] for x in rel.parts)
        require(key not in rows and re.fullmatch(r"\d+-\d+-\d+", key), key)
        text = file.read_text(encoding="utf8")
        title = text.splitlines()[0].lstrip("# ").strip()
        name = NAMES.get(int(a[:3]), a[4:])
        level = re.search(r"^- 难度：[ \t]*(\S+)", text, re.M)
        difficulty = level[1] if level else (
            "高级" if re.search("架构设计|高可用|故障恢复|容量规划|一致性", title)
            else "进阶" if re.search("如何|原理|排查|机制|生产|场景|优化|为什么", title) else "基础")
        tags = re.findall(r"[A-Za-z][A-Za-z0-9.+_-]*|排查|监控|告警|性能|网络|存储|调度|发布|安全|备份|恢复|高可用|架构|日志|容量|故障|缓存|延迟|自动化|回滚|扩容", title)
        rows[key] = dict(id=key, path=rel.as_posix(), title=title, category=name,
                         topic=b[4:].replace("_"," "), level=difficulty,
                         tags=list(dict.fromkeys([name]+tags))[:6])
    require(rows, f"找不到题库 {BANK}")
    return rows


def index(rows):
    lines = ["# 面试题库", "", f"共 {len(rows)} 题。按目录编号定位，路径相对本文件。难度和标签缺失时按题名估算。", ""]
    headings = {}
    for q in rows.values():
        headings.setdefault(q["category"], []).append(q)
    lines += [f"- {group[0]['id'][:3]} {name} · {len(group)}" for name, group in headings.items()]
    for name, group in headings.items():
        lines += ["", f"## {group[0]['id'][:3]} {name}"]
        prev = None
        for q in group:
            if q["topic"] != prev:
                prev = q["topic"]
                lines += ["", f"### {prev}", "", "| ID | 题目 | 难度 | 标签 | 路径 |", "|---|---|---|---|---|"]
            title = q["title"].replace("|", "&#124;")
            lines.append(f"| {q['id']} | {title} | {q['level']} | {', '.join(q['tags'])} | [原题](./{q['path']}) |")
    (BANK/"index.md").write_text("\n".join(lines)+"\n", encoding="utf8")


class Offline(mistune.HTMLRenderer):
    def image(self, text, url, title=None):
        return "〔外部图片：" + (text or "未打包") + "〕"

    def link(self, text, url, title=None):
        if not url.startswith(("https://", "http://")):
            return text
        return super().link(text, url, title)


markdown = mistune.create_markdown(renderer=Offline(escape=True), plugins=["table", "strikethrough"])


def answers(path):
    parts = {}
    fence = None
    current = None
    for line in (BANK/path).read_text(encoding="utf8").splitlines():
        mark = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if mark:
            if not fence:
                fence = mark[1]
            elif mark[1].startswith(fence) and not line[mark.end():].strip():
                fence = None
        if not fence and line.startswith("## "):
            current = line[3:].strip()
            parts.setdefault(current, [])
        elif current:
            parts[current].append(line)
    require("标准答案" in parts, f"缺少答案 {path}")
    return [[k, markdown("\n".join(v))] for k,v in parts.items()
            if k not in ("Desktop 复用说明", "动画讲解预留") and any(v)]


def nonempty(x):
    return isinstance(x,str) and bool(x.strip())


def resolve(plan, rows, draft):
    require(plan["version"] == 1 and re.fullmatch(r"[A-Za-z0-9_-]+",plan["id"]), "计划版本或 ID 无效")
    for field in ("company","position","jd","analysis"):
        require(nonempty(plan[field]), f"缺少 {field}")
    seen, items, groups = set(), [], set()
    for group in plan["categories"]:
        name = group["name"]
        require(name not in groups and nonempty(group["reason"]) and group["questions"], f"分类重复或为空 {name}")
        groups.add(name)
        for ref in group["questions"]:
            key = ref["id"]
            require(key in rows and key not in seen, f"未知或重复题号 {key}")
            seen.add(key)
            q = rows[key]
            require(q["category"] == name and ref["priority"] in PRIORITIES, f"分类或优先级错误 {key}")
            if draft:
                ref.setdefault("path", q["path"])
            require(ref["path"] == q["path"], f"路径不匹配 {key}")
            reason = ref.get("reason", group["reason"])
            require(nonempty(reason), f"题目选题依据为空 {key}")
            items.append(dict(q, priority=ref["priority"], reason=reason, sections=answers(q["path"])))
    require(items, "计划为空")
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["index","build","render","check"])
    parser.add_argument("file", type=Path, nargs="?")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    rows = catalog()
    if args.action == "index":
        index(rows)
        print(len(rows), BANK/"index.md")
        return
    if not args.file:
        parser.error("需要 YAML 路径")
    plan = yaml.safe_load(args.file.read_text(encoding="utf8"))
    draft = args.action == "build"
    if draft:
        plan.setdefault("created", datetime.now().astimezone().isoformat())
    items = resolve(plan, rows, draft)
    if args.action == "check":
        print("OK", len(items))
        return
    folder = args.out or (ROOT/"interview-practice"/plan["id"] if draft else args.file.parent)
    target = folder/"index.html"
    if draft:
        require(not target.exists() and not (folder/"plan.yaml").exists(), "计划已存在，请换目录或用 render")
    template = (SKILL/"assets/practice.html").read_text(encoding="utf8")
    data = json.dumps(dict(plan, questions=items), ensure_ascii=False).replace("<", "\\u003c")
    page = template.replace("/*PLAN*/",data)
    folder.mkdir(parents=True, exist_ok=True)
    if draft:
        (folder/"plan.yaml").write_text(yaml.safe_dump(plan,allow_unicode=True,sort_keys=False,width=120),encoding="utf8")
    target.write_text(page,encoding="utf8")
    print(len(items),target.resolve())


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError, yaml.YAMLError) as exc:
        raise SystemExit(f"生成失败：{exc}")
