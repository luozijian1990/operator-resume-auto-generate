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
