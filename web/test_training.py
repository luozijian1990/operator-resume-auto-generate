import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import core as c
from fastapi.testclient import TestClient
from server import app


def fixture():
    q = c.bank()["002-002-046"]
    return {
        "version": 1,
        "id": "test",
        "company": "示例",
        "position": "SRE",
        "jd": "负责发布",
        "analysis": "恢复",
        "categories": [
            {
                "name": q["category"],
                "reason": "发布",
                "questions": [{"id": q["id"], "path": q["path"], "priority": "P0"}],
            }
        ],
    }


def result(d):
    return {
        "decision": d,
        "strengths": "准确",
        "concerns": "验证",
        "focus": "复盘",
        "qa": [
            {
                "dimension": "发布",
                "question": "如何恢复",
                "answer": "回滚",
                "reason": "回答简短",
                "score": 3,
            }
        ],
    }


class Training(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        patches = patch.multiple(
            c,
            DATA=self.root,
            APPS=self.root / "applications",
            LEGACY=self.root / "legacy",
        )
        patches.start()
        self.addCleanup(patches.stop)
        self.client = TestClient(
            app, base_url="http://127.0.0.1", headers={"X-Local-Training": "1"}
        )
        self.plan = self.root / "plan.yaml"
        c.write(self.plan, fixture())
        c.attach(self.plan)
        self.q = "002-002-046"

    def test_save(self):
        path = f"/api/save/test/{self.q}"
        d = {
            "answer": "检查发布",
            "note": "笔记",
            "revision": 0,
            "star": True,
            "grade": 2,
            "assisted": True,
        }
        self.assertEqual(
            self.client.post(
                path, json=d, headers={"origin": "http://example.org"}
            ).status_code,
            403,
        )
        updated = self.client.post(path, json=d).json()
        self.assertEqual(self.client.post(path, json=d).status_code, 409)
        updated["assisted"] = False
        clean = self.client.post(path + "?submit=true", json=updated).json()
        self.assertEqual(clean["answer"], "")
        self.assertTrue(next(iter(c.history(self.q)))["assisted"])
        self.assertEqual(
            self.client.post(path + "?submit=true", json=clean).status_code, 409
        )
        clean["answer"] = "独立"
        c.save("test", self.q, clean, True)
        for t in c.history(self.q):
            r = {
                "question": self.q,
                "attempt": t["id"],
                "scores": {
                    "accuracy": 30,
                    "coverage": 15,
                    "application": 18,
                    "boundaries": 10,
                    "expression": 9,
                },
                "evidence": "示例",
                "strengths": "准确",
                "gaps": "验证",
                "next": "复测",
            }
            c.evaluate(r)
            with self.assertRaises(FileExistsError):
                c.evaluate(r)
        row = c.profile()["practice"]["Kubernetes"]
        self.assertEqual(
            (row["independent"], row["average"], row["submitted"]), (1, 82, 2)
        )
        self.assertEqual(
            self.client.get("/api/home").json()["notes"]["test"][self.q], "笔记"
        )
        self.assertEqual(c.recommend("Kubernetes", 1)[0]["last"], None)

    def test_prompted_followup_and_unscored_candidate_questions(self):
        record = result("hold")
        record["qa"][0].update(
            question="1. 怎么查？\n2. 提示：支付回调超时，你会检查什么？",
            answer="1. 不知道怎么查\n2. 核对重试和重复扣款风险",
            reason="方向由面试官提示，风险由本人识别",
        )
        c.finish("test", 1, record)
        folder = c.appdir("test")
        (folder / "round-1.md").write_text(
            "## 候选人反问（模拟）\n如何轮值？模拟回应：固定夜班。"
        )
        frozen = c.read(folder / "interviews/1.yaml")
        self.assertEqual(frozen["qa"], record["qa"])
        self.assertEqual(len(frozen["qa"]), 1)
        self.assertEqual(frozen["score"], 3)
        self.assertNotIn("固定夜班", str(c.brief("test")))

    def test_rounds(self):
        with self.assertRaises(ValueError):
            c.gate("test", 2)
        for i in (1, 2, 3):
            c.finish("test", i, result("pass"))
            with self.assertRaises(ValueError):
                c.finish("test", i, result("pass"))
        self.assertEqual(len(c.profile()["interviews"]["发布"]), 3)
        a = c.create("公司", "职位", "JD", "training")
        c.finish(a, 3, result("hold"))
        b = c.create("公司", "职位", "JD")
        c.finish(b, 1, result("reject"))
        with self.assertRaises(ValueError):
            c.gate(b, 2)
        old = c.LEGACY / "2026-05-01-example.md"
        c.write(old, "---\nstatus: completed\n---\n## Q1")
        c.write(c.appdir(a) / "summary.md", "岗位复盘")
        c.write(c.DATA / "reports/test.md", "跨岗位报告")
        home = self.client.get("/api/home").json()
        self.assertEqual(home["stats"][0]["pass"], 1)
        self.assertEqual(home["stats"][0]["reject"], 1)
        self.assertEqual(home["stats"][1]["absent"], 1)
        self.assertEqual(home["stats"][-1]["hold"], 1)
        self.assertEqual(home["legacy"][old.name], old.read_text())
        self.assertEqual(home["reports"]["test.md"], "跨岗位报告")
        self.assertTrue(any("summary.md" in x["reports"] for x in home["apps"]))

    def test_paths(self):
        for s in ("..", "a/b", ""):
            with self.assertRaises(ValueError):
                c.appdir(s)
        bad = copy.deepcopy(fixture())
        bad["categories"][0]["questions"][0]["path"] = "../unsafe"
        c.write(self.plan, bad)
        with self.assertRaises(ValueError):
            c.attach(self.plan)
        self.assertEqual(
            self.client.get("/api/home", headers={"host": "example.org"}).status_code,
            403,
        )

    def test_dimension_evidence(self):
        import insights

        items = []
        for day, score, assisted in [(1, 60, False), (10, 84, False), (13, 97, True)]:
            items.append(
                {
                    "question": self.q,
                    "submitted": f"2026-11-{day:02}T08:00:00+08:00",
                    "id": str(day),
                    "assisted": assisted,
                    "evaluation": {"score": score},
                }
            )
        row = insights.summarize(items, [], c.bank())["发布恢复"]
        self.assertEqual((row["average"], row["delayed"], row["assisted"]), (84, 1, 1))
        self.assertEqual(row["questions"], [self.q])
        self.assertTrue(
            {"风险控制", "监控容量", "容量规划"}.issubset(
                insights.dimensions("Prometheus 高基数导致 OOM？")
            )
        )

    def test_report_markdown(self):
        html = self.client.post(
            "/api/markdown",
            json={
                "source": "# 标题\n\n[原答](interviews/1.yaml#Q2)\n\n<script>alert(1)</script>\n\n[x](javascript:evil)"
            },
        ).json()
        self.assertIn("<h1>", html)
        self.assertIn('href="interviews/1.yaml#Q2"', html)
        self.assertNotIn("<script>", html)
        self.assertNotIn('href="javascript:', html)

    def test_application_handoff(self):
        second = fixture()
        second["id"] = "second"
        second["categories"][0]["questions"][0]["reason"] = "项目自查 · 技术第 2 题"
        c.write(self.plan, second)
        c.attach(self.plan)
        for a in ("test", "second"):
            c.save(
                a,
                self.q,
                {
                    "grade": 3,
                    "revision": 0,
                    "note": "",
                    "answer": "独立原答",
                    "star": False,
                    "assisted": False,
                },
                True,
            )
        self.assertEqual(len(c.pending()), 2)
        (item,) = c.pending("second")
        self.assertEqual(item["application"], "second")
        with self.assertRaises(ValueError):
            c.evaluate(item, "test")
        self.assertIn("项目自查", c.questions("second")[0]["reason"])
        self.assertEqual(c.questions("test")[0]["reason"], "发布")
        self.assertEqual(c.brief("test")["drills"][0]["pending"], 1)
        self.assertNotIn("独立原答", str(c.brief("test")))
        self.assertEqual(c.brief("second")["answered"], 1)
        self.assertIsNone(c.brief("second")["drills"][0]["score"])

    def test_recent_queries_and_projection(self):
        from datetime import date

        import browse

        with patch.object(browse, "example_date", date(2026, 12, 16)):
            for i, day in enumerate(["2026-11-16", "2026-11-17", "2026-12-16"]):
                c.write(
                    c.DATA / f"questions/{self.q}/attempts/{i}.yaml",
                    {
                        "application": "test",
                        "question": self.q,
                        "id": str(i),
                        "submitted": day + "T10:00:00+08:00",
                        "note": "private",
                        "answer": "body",
                        "grade": 2,
                        "assisted": False,
                    },
                )
            recent = self.client.get("/api/list/history?size=1&page=2").json()
            self.assertEqual(
                (recent["total"], recent["pages"], recent["items"][0]["id"]),
                (2, 2, "1"),
            )
            self.assertNotIn("answer", recent["items"][0])
            self.assertEqual(
                self.client.get("/api/list/history?days=0").json()["total"], 3
            )
            self.assertEqual(
                self.client.get(
                    "/api/list/history?start=2026-11-16&end=2026-11-16"
                ).json()["total"],
                1,
            )
            self.assertEqual(
                self.client.get(
                    "/api/list/history?start=2026-12-01&end=2026-11-01"
                ).status_code,
                409,
            )
            dash = self.client.get("/api/dashboard").json()
            self.assertNotIn("attempts/0", str(dash))
            self.assertEqual(dash["pending"], 3)
            self.assertEqual(
                len(
                    self.client.get("/api/view/compare?id=" + self.q).json()["attempts"]
                ),
                3,
            )

    def test_clock_and_documents(self):
        c.write(c.DATA / "profile/test.md", "# Snapshot")
        c.write(c.appdir("test") / "resume.md", "private")
        start = c.mark_start("test", 1)
        self.assertEqual(start, c.mark_start("test", 1))
        c.stamp("profile/test.md", "2020-01-01T12:00:00+08:00")
        c.finish("test", 1, result("pass"))
        view = self.client.get("/api/view/report?id=test").json()
        self.assertEqual(view["apps"][0]["stage"], "待经理二面")
        self.assertEqual(view["apps"][0]["rounds"][0]["qa"], [])
        self.assertIn("profile/test.md", view["docs"])
        self.assertEqual(
            self.client.get(
                "/api/document?key=applications/test/resume.md"
            ).status_code,
            409,
        )
        doc = self.client.get("/api/document?key=profile/test.md").json()
        self.assertEqual(doc["changes"]["rounds"], 1)
        self.assertEqual(doc["body"], "# Snapshot")
        c.write(c.DATA / "profile/test.md", "# Updated")
        self.assertEqual(
            self.client.get("/api/view/profile").json()["docs"]["profile/test.md"][
                "title"
            ],
            "Updated",
        )
        c.write(c.DATA / "recruiting/sample/roadmap.md", "# 学习路线")
        c.write(c.DATA / "recruiting/sample/market.source.md", "# 内部源稿")
        self.assertEqual(
            self.client.get(
                "/api/document?key=recruiting/sample/roadmap.md"
            ).json()["body"],
            "# 学习路线",
        )
        self.assertEqual(
            self.client.get(
                "/api/document?key=recruiting/sample/market.source.md"
            ).status_code,
            409,
        )
