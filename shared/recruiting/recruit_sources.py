"""Compare source content across copies of a workspace, ignoring mtimes."""

import hashlib


def fingerprints(data, resume):
    paths = {
        "适用简历": [data / resume],
        "申请简历": data.glob("applications/*/resume.md"),
        "历史岗位": data.glob("applications/*/jd.md"),
        "模拟面试": data.glob("applications/*/interviews/[123].yaml"),
        "专项作答": data.glob("questions/*/attempts/*.yaml"),
        "专项批改": data.glob("questions/*/evaluations/*.yaml"),
        "能力档案": data.glob("profile/*.yaml"),
    }
    if str(resume).startswith("career/"):
        paths.update(
            {
                "求职画像": data.glob("career/profiles/*.yaml"),
                "项目素材": data.glob("career/projects/*.yaml"),
                "简历版本": data.glob("career/resumes/*.md"),
            }
        )
    result = {}
    for label, files in paths.items():
        digest = hashlib.sha256()
        for path in sorted(files):
            if path.is_file() and path.resolve().is_relative_to(data.resolve()):
                digest.update(path.relative_to(data).as_posix().encode())
                digest.update(hashlib.sha256(path.read_bytes()).digest())
        result[label] = digest.hexdigest()
    return result
