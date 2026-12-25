import argparse
import re
import threading
import webbrowser
from html import escape
from pathlib import Path

import browse
import career
import recruiting
import core as c
import mistune
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(browse.router)
app.include_router(career.router)
app.include_router(recruiting.router)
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
        "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; img-src 'self'"
    )
    return response


@app.get("/favicon.ico")
def favicon():
    return Response(
        (Path(__file__).parent / "static/favicon.svg").read_bytes(),
        media_type="image/svg+xml",
    )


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
    for a in apps:
        d = c.appdir(a["id"])
        a["jd"] = (d / "jd.md").read_text()
        a["current"] = c.read(d / "practice/current.yaml", {}).get("question")
        a["plan"] = [q["id"] for q in c.questions(a["id"])]
        a["stars"] = [
            p.stem
            for p in (d / "practice/drafts").glob("*.yaml")
            if c.read(p).get("star")
        ]
        a["match"] = c.read(d / "match.yaml", {}).get("match_score")
        a["risks"] = c.read(d / "risks.yaml", [])
        a["activity"] = max(
            [a["created"]]
            + [t["submitted"] for t in entries if t["application"] == a["id"]]
            + [r["ended"] for r in a["rounds"]]
        )
    apps.sort(key=lambda a: a["activity"], reverse=True)
    return {
        "notes": notes,
        "catalog": {k: [q["title"], q["category"]] for k, q in c.bank().items()},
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


def table_classes(html):
    return re.sub(
        r'<(td|th) style="text-align:(right|center|left)">',
        r'<\1 class="align-\2">',
        html,
    )


@app.get("/api/question/{qid}")
def question(qid: str):
    c.check(qid in c.bank(), "无效题号")
    return [
        [heading, table_classes(html)]
        for heading, html in c.practice.answers(c.bank()[qid]["path"])
    ]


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


class ReportRenderer(c.practice.Offline):
    def link(self, text, url, title=None):
        if re.fullmatch(r"[./\w-]+\.(?:yaml|md)(?:#Q[0-9]+)?", url):
            return f'<a href="{escape(url, quote=True)}">{text}</a>'
        return super().link(text, url, title)


class Document(BaseModel):
    source: str = Field(max_length=500000)


@app.post("/api/markdown")
def markdown(doc: Document):
    return table_classes(
        mistune.create_markdown(
            renderer=ReportRenderer(escape=True), plugins=["table", "strikethrough"]
        )(doc.source)
    )


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-reload", action="store_true")
    args = parser.parse_args()
    if not args.no_browser:
        threading.Timer(
            1, webbrowser.open, args=[f"http://127.0.0.1:{args.port}"]
        ).start()
    web_dir = str(Path(__file__).resolve().parent)
    uvicorn.run(
        "server:app",
        host="127.0.0.1",
        port=args.port,
        reload=not args.no_reload,
        reload_dirs=[web_dir],
        app_dir=web_dir,
        proxy_headers=False,
    )
