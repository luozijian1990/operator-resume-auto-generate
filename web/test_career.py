import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import browse
import career
import core
from fastapi.testclient import TestClient
from server import app


class CareerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for module, key, value in [
            (core, "DATA", Path(tmp.name).resolve()),
            (browse, "example_date", date(2026, 12, 16)),
        ]:
            m = patch.object(module, key, value)
            m.start()
            self.addCleanup(m.stop)
        self.client = TestClient(
            app, base_url="http://127.0.0.1", headers={"X-Local-Training": "1"}
        )

    def test_expiry_and_renewal(self):
        p = career.Profile(target="SRE", minimum=20, reject=["长期驻场"])
        record = career.profile(p)
        self.assertEqual(career.remaining(record), 30)
        j = {
            "group": "运维",
            "city": "",
            "job_name": "运维",
            "description": "无需长期驻场",
        }
        self.assertFalse(career.target_reason(j, record))
        j["description"] = "要求长期驻场"
        self.assertTrue(career.target_reason(j, record))
        browse.example_date = date(2027, 1, 15)
        self.assertFalse(career.target_reason(j, record))
        with self.assertRaises(ValueError):
            career.profile(p)
        p.previous = record["version"]
        self.assertEqual(career.remaining(career.profile(p)), 30)
        self.assertEqual(len(career.records("profiles")), 2)

    def test_evidence(self):
        p = career.profile(career.Profile(target="平台工程"))
        x = career.Project(
            title="发布",
            area="gitops",
            problem="失败",
            role="执行",
            action="回滚",
            result="恢复",
            source="工单",
            skills=["发布检查"],
            confirmed=True,
        )
        v = career.project(x)
        with self.assertRaises(ValueError):
            career.project(x)
        body = career.Draft(
            title="平台工程",
            mode="基础",
            style="结合",
            projects=[v["id"]],
            versions={v["id"]: v["version"]},
            profile=p["version"],
            skills=["虚构技能"],
        )
        with self.assertRaises(ValueError):
            career.resume(body)
        body.skills = x.skills
        r = career.resume(body)
        self.assertNotIn("工单", r["body"])
        self.assertIn("**背景与痛点（S）**：失败", r["body"])
        self.assertIn("**目标与职责（T）**：执行", r["body"])
        self.assertIn("**核心动作与方案（A）**：回滚", r["body"])
        self.assertIn("**量化结果与沉淀（R）**：恢复", r["body"])
        self.assertEqual(r["evidence"]["发布检查"], [v["id"]])
        x.previous = v["version"]
        x.id = v["id"]
        x.confirmed = False
        career.project(x)
        with self.assertRaises(ValueError):
            career.resume(body)

    def test_import(self):
        doc = {
            "source": "other",
            "batch_id": "b1",
            "exported_at": "2026-12-16",
            "jobs": [
                {"职位名称": "SRE", "公司": "样例", "岗位描述": "维护 Kubernetes"}
            ],
        }
        res = self.client.post("/api/career/import", json=[doc])
        self.assertEqual(res.status_code, 200, res.text)
        run = res.json()["run"]
        self.assertIn(run, career.view()["imports"])
        self.assertFalse(career.recruiting.catalog())
        invalid = self.client.post("/api/career/import", json=[{}])
        self.assertEqual(invalid.status_code, 409)

    def test_catalog(self):
        skills = {s["id"] for s in career.registry}
        dimensions = {
            key
            for section in core.read(
                Path(__file__).resolve().parents[1] / "shared/competencies.yaml"
            ).values()
            for key in section
        }
        for card in career.catalog.values():
            self.assertTrue(set(card["skills"]) <= skills)
            self.assertIn(card["dimension"], dimensions)
