"""Map non-BOSS JSON to the canonical batch shape without fetching remote data."""

import hashlib
import json
import re


def normalize(doc):
    if not isinstance(doc, dict):
        raise TypeError("请提供含 source、batch_id、exported_at 和 jobs 的 JSON 对象")
    source = doc.get("source")
    if source == "boss":
        return doc
    if (
        not isinstance(source, str)
        or not re.fullmatch(r"[\w.-]{1,50}", source)
        or not doc.get("batch_id")
        or not doc.get("exported_at")
    ):
        raise ValueError("请标明数据来源、批次及导出日期")
    rows = []
    for raw in doc["jobs"]:

        def field(*names, raw=raw):
            return next((str(raw[k]).strip() for k in names if raw.get(k)), "")

        name = field("job_name", "title", "岗位", "职位名称")
        company = field("company_name", "company", "公司")
        description = field("description", "jd", "岗位描述", "职位描述")
        if not name or not description:
            raise ValueError("缺少职位名称或正文")
        identity = field("job_id", "job_hash", "id", "url") or json.dumps(
            [company, name, description]
        )
        skills = raw.get("skills", [])
        if isinstance(skills, str):
            skills = re.split("[,，、]", skills)
        if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
            raise ValueError("技能应为字符串或文本数组")
        rows.append(
            {
                "batch_id": doc["batch_id"],
                "job_hash": hashlib.sha256(
                    (source + ":" + identity).encode()
                ).hexdigest()[:20],
                "job_name": name,
                "company_name": company,
                "description": description,
                "skills": skills,
                "city": field("city", "城市"),
                "salary": field("salary", "薪资"),
                "experience": field("experience", "年限"),
                "degree": field("degree", "学历"),
                "industry": field("industry", "行业"),
                "district": field("district", "区县"),
                "company_scale": field("company_scale"),
                "company_stage": field("company_stage"),
                "captured_at": field("captured_at") or doc["exported_at"],
            }
        )
    return {
        "schema_version": 1,
        "part": 1,
        "parts": 1,
        "count": len(rows),
        **doc,
        "jobs": rows,
    }


def profile_snapshot(data, resume_id):
    """Resolve an explicitly selected, confirmed resume and current career goals."""
    from datetime import date

    import yaml

    folder = data / "career"
    profiles = sorted((folder / "profiles").glob("*.yaml"))
    if not profiles or not re.fullmatch("[A-Za-z0-9_-]{1,96}", resume_id):
        raise ValueError("缺少画像或简历版本")
    p = yaml.safe_load(profiles[-1].read_text(encoding="utf8"))
    if date.fromisoformat(p["expires"]) <= date.today():
        raise ValueError("请先复核或续期求职画像")
    resume = folder / "resumes" / (resume_id + ".yaml")
    version = yaml.safe_load(resume.read_text(encoding="utf8"))
    if not version["confirmed"]:
        raise ValueError("请先选择已核实简历")
    snapshot = {
        "career_version": p["version"],
        "name": p["name"],
        "goal": p["goal"] or p["target"],
        "current_role": p["role"],
        "years_experience": p["years"],
        "education": p["degree"],
        "target_roles": p["target"],
        "adjacent_roles": p["adjacent"],
        "target_cities": p["cities"],
        "preferences": p["preferences"],
        "reject": p["reject"],
        "directions": p["directions"],
        "resume": resume.with_suffix(".md").relative_to(data).as_posix(),
        "core_skills": "、".join(version["skills"]),
        "expires": p["expires"],
    }
    if p["minimum"] is not None:
        snapshot["minimum_salary"] = str(p["minimum"]) + "K"
    if re.fullmatch(r"\d+(?:-\d+)?[Kk]", p["expected"]):
        snapshot["expected_salary"] = p["expected"]
    snapshot["income_note"] = p["expected"]
    for label, key in [
        ("外包", "accept_outsource"),
        ("长期驻场", "accept_onsite"),
        ("异地", "accept_relocation"),
    ]:
        if label in p["reject"]:
            snapshot[key] = "不接受"
    return snapshot
