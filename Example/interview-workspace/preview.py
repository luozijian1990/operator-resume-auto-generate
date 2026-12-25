import argparse
import os
from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))


def main():
    import core
    import server
    import uvicorn

    server.browse.example_date = date(2026, 12, 16)

    parser = argparse.ArgumentParser(description="预览虚构训练数据，退出后不保存修改")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--no-reload", action="store_true")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="interview-example-") as temp:
        root = Path(temp)
        core.DATA = root / "data"
        core.APPS = core.DATA / "applications"
        core.LEGACY = root / "interviews"
        # Only list demo plans, even when private offline plans exist in the checkout.
        core.ROOT = root
        shutil.copytree("Example/interview-workspace/data", core.DATA)
        # Optional private local-market override when explicitly enabled.
        if os.getenv("RECRUIT_EXAMPLE") == "1":
            for report in Path("Example/interview-workspace/local-market").glob(
                "*/result.yaml"
            ):
                dest = core.DATA / "recruiting" / report.parent.name
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(report, dest / report.name)
        import career_demo

        career_demo.seed()
        os.environ["TRAINING_ROOT"] = str(root)
        os.environ["TRAINING_DATA"] = str(core.DATA)
        os.environ["TRAINING_EXAMPLE_DATE"] = "2026-12-16"
        print(f"示例预览 http://127.0.0.1:{args.port}  ·  Ctrl+C 退出", flush=True)
        uvicorn.run(
            "server:app",
            host="127.0.0.1",
            port=args.port,
            reload=not args.no_reload,
            reload_dirs=[str(WEB_DIR)],
            app_dir=str(WEB_DIR),
            proxy_headers=False,
        )


if __name__ == "__main__":
    main()
