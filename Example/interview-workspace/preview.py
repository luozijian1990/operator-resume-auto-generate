import argparse
import os
from pathlib import Path
import shutil
import tempfile

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web"))

import core
import server
from datetime import date
server.browse.example_date = date(2026, 12, 16)
import uvicorn

parser = argparse.ArgumentParser(description="预览虚构训练数据，退出后不保存修改")
parser.add_argument("--port", type=int, default=8766)
args = parser.parse_args()
with tempfile.TemporaryDirectory(prefix="interview-example-") as temp:
    root = Path(temp)
    core.DATA = root / "data"
    core.APPS = core.DATA / "applications"
    core.LEGACY = root / "interviews"
    # Only list demo plans, even when private offline plans exist in the checkout.
    core.ROOT = root
    shutil.copytree("Example/interview-workspace/data", core.DATA)
    # Real JD samples are private and opt-in, even for a local preview.
    if os.getenv("RECRUIT_EXAMPLE") == "1":
        for report in Path("Example/interview-workspace/local-market").glob("*/result.yaml"):
            dest = core.DATA / "recruiting" / report.parent.name
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(report, dest / report.name)
    import career_demo
    career_demo.seed()
    print(f"示例预览 http://127.0.0.1:{args.port}  ·  Ctrl+C 退出", flush=True)
    uvicorn.run(server.app, host="127.0.0.1", port=args.port, proxy_headers=False)
