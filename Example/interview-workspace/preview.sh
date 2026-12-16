#!/bin/sh
# Run a disposable copy, separate from private applications and v1 interviews.
set -eu
cd "$(dirname "$0")/../.."
./run.sh --setup
export PYTHONPATH="$PWD/web"
exec .venv/bin/python - "$@" <<'PY'
import argparse
from pathlib import Path
import shutil
import tempfile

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
    print(f"示例预览 http://127.0.0.1:{args.port}  ·  Ctrl+C 退出", flush=True)
    uvicorn.run(server.app, host="127.0.0.1", port=args.port, proxy_headers=False)
PY
