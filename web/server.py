import argparse
import threading
import webbrowser
from pathlib import Path

import core as c
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()


@app.middleware("http")
async def local(request: Request, call_next):
    host = request.headers.get("host", "")
    if host.split(":")[0] not in ("localhost", "127.0.0.1"):
        return JSONResponse({"detail": "只支持本机"}, 403)
    if request.method != "GET" and (
        request.headers.get("origin", "http://" + host) != "http://" + host
        or request.headers.get("X-Local-Training") != "1"
    ):
        return JSONResponse({"detail": "请求来源无效"}, 403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; img-src 'none'"
    )
    return response


@app.exception_handler(ValueError)
@app.exception_handler(FileNotFoundError)
@app.exception_handler(FileExistsError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)}, 409)


class Application(BaseModel):
    company: str
    position: str
    jd: str
    mode: str


class Draft(BaseModel):
    answer: str
    note: str
    grade: int = Field(ge=0, le=3)
    star: bool
    assisted: bool
    revision: int = Field(ge=0)


@app.get("/api/home")
def home():
    legacy = {
        p.name: p.read_text() for p in c.LEGACY.glob("*.md") if p.name != "SCHEMA.md"
    }
    reports = {
        p.name: p.read_text()
        for d in ["reports", "profile"]
        for p in (c.DATA / d).glob("*.md")
    }
    available = [
        p.parent.name
        for p in (c.ROOT / "interview-practice").glob("*/plan.yaml")
        if not (c.APPS / p.parent.name).exists()
    ]
    notes = {
        p.name: {
            f.stem: c.read(f).get("note", "")
            for f in (p / "practice/drafts").glob("*.yaml")
        }
        for p in c.APPS.glob("*")
        if p.is_dir()
    }
    apps = sorted(c.records(), key=lambda a: a["created"], reverse=True)
    entries = list(c.attempts())
    return {
        "notes": notes,
        "apps": apps,
        "legacy": legacy,
        "stats": c.round_stats(apps),
        "reports": reports,
        "profile": c.profile(entries, apps),
        "available": available,
        "attempts": [dict(t, title=c.bank()[t["question"]]["title"]) for t in entries],
    }


@app.post("/api/new")
def create(body: Application):
    return c.create(**body.model_dump())


@app.post("/api/import/{name}")
def attach(name: str):
    with lock:
        return c.attach(c.ROOT / "interview-practice" / c.ident(name) / "plan.yaml")


@app.get("/api/app/{a}")
def detail(a: str):
    folder = c.appdir(a)
    f = folder / "practice"
    return {
        "jd": (folder / "jd.md").read_text(),
        "questions": c.questions(a),
        "analysis": c.read(f / "plan.yaml", {}).get("analysis", ""),
        "current": c.read(f / "current.yaml", {}).get("question"),
        "drafts": {p.stem: c.read(p) for p in (f / "drafts").glob("*.yaml")},
    }


@app.get("/api/question/{qid}")
def question(qid: str):
    c.check(qid in c.bank(), "无效题号")
    return c.practice.answers(c.bank()[qid]["path"])


@app.post("/api/current/{a}/{qid}")
def current(a: str, qid: str):
    c.check(qid in c.refs(a), "无效题号")
    with lock:
        c.write(c.appdir(a) / "practice/current.yaml", {"question": qid})
    return True


@app.post("/api/save/{a}/{qid}")
def save(a: str, qid: str, body: Draft, submit: bool = False):
    with lock:
        return c.save(a, qid, body.model_dump(), submit)


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not args.no_browser:
        threading.Timer(
            1, webbrowser.open, args=[f"http://127.0.0.1:{args.port}"]
        ).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, proxy_headers=False)
