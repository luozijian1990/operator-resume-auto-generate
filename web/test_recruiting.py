"""Synthetic fixtures only. No real applications or downloaded jobs required."""

import json
import tempfile
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

import core
from fastapi.testclient import TestClient
from server import app

spec = spec_from_file_location(
    "hiring", Path(__file__).resolve().parents[1] / "shared/recruiting/run.py"
)
flow = module_from_spec(spec)
spec.loader.exec_module(flow)


class HiringTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.folder = root / "recruiting/sample"
        self.file = root / "part.json"
        self.client = TestClient(app, base_url="http://127.0.0.1")
        for module in (core, flow):
            p = patch.object(module, "DATA", root)
            p.start()
            self.addCleanup(p.stop)
        row = {
            "job_name": "平台运维",
            "job_hash": "a",
            "description": "Kubernetes / K8s 发布监控",
            "skills": ["K8s"],
            "company_name": "测试",
            "city": "上海",
            "salary": "1000-2000元/天",
            "experience": "",
            "degree": "",
            "industry": "",
            "captured_at": "2026-12-19",
            "batch_id": "a",
        }
        self.source = {
            "source": "boss",
            "batch_id": "a",
            "schema_version": 1,
            "exported_at": "2026-12-19",
            "count": 2,
            "part": 1,
            "parts": 1,
            "jobs": [row, dict(row, job_hash="b")],
        }
        flow.save(self.file, self.source)

    def test_split_and_duplicate(self):
        self.source["parts"] = 2
        flow.save(self.file, self.source)
        with self.assertRaises(ValueError):
            flow.prepare(self.folder, [self.file])
        self.assertFalse(self.folder.exists())

    def test_counts_and_tracking(self):
        d = self.folder
        flow.prepare(d, [self.file])
        flow.save(d / "scope.yaml", {"target": "平台", "groups": {"平台": [1]}})
        with self.assertRaises(ValueError):
            flow.build(d)
        flow.save(
            d / "scope.yaml",
            {"target": "平台", "groups": {"平台": [1]}, "excluded": {"重复": [2]}},
        )
        flow.build(d)
        facts = json.loads((d / "facts.json").read_text())
        self.assertEqual(facts["near"], [[1, 2, 1]])
        self.assertIsNone(facts["rows"][0]["monthly_k"])
        self.assertEqual(
            next(
                v["count"] for v in facts["demand"]["skills"] if v["id"] == "kubernetes"
            ),
            1,
        )
        flow.save(d / "review.yaml", {"revision": "stale", "market": ["样本"]})
        with self.assertRaises(ValueError):
            flow.publish(d)
        flow.save(
            d / "review.yaml", {"revision": facts["revision"], "market": ["样本"]}
        )
        source = d / "market.source.md"
        source.write_text("# 报告\n\n#999 ")
        with self.assertRaises(ValueError):
            flow.publish(d)
        source.write_text(
            "# 报告\n\n## 01 需求\n\n{{skills}}\n\n{{ledger}}\n\n<script>bad()</script>"
        )
        flow.publish(d)
        self.assertIn("1/1（100.0%）", (d / "market.md").read_text())
        html = (d / "market.html").read_text()
        self.assertEqual(html.count("<table>"), 2)
        self.assertNotIn("<script>bad()", html)
        self.assertNotIn("Kubernetes / K8s 发布监控", html)
        url = "/api/recruiting/sample"
        self.assertEqual(self.client.get("/api/recruiting").json(), ["sample"])
        initial = self.client.get(url).json()
        headers = {"X-Local-Training": "1"}
        body = {"key": "job-1", "value": "准备投递", "revision": initial["revision"]}
        self.assertEqual(self.client.post(url, json=body).status_code, 403)
        self.assertEqual(
            self.client.post(url, json=body, headers=headers).status_code, 200
        )
        self.assertEqual(self.client.get(url).json()["status"]["job-1"], "准备投递")
        for invalid in [{"key": "job-2"}, {"value": "bad"}, {"revision": "stale"}]:
            self.assertEqual(
                self.client.post(
                    url, json={**body, **invalid}, headers=headers
                ).status_code,
                409,
            )
        self.assertNotIn("status", flow.load(d / "result.yaml"))

    def test_chinese_word_boundary(self):
        self.assertIn("云原生", flow.axes("有k8s配置使用经验者优先"))
        self.assertNotIn("云原生", flow.axes("myk8shelper"))

    def test_scoring(self):
        scores = [25, 25, 20, None, None, 5]
        self.assertEqual(flow.decision({"scores": scores})["base"], 75)
        self.assertEqual(
            flow.decision({"scores": scores, "stop": "年限"})["label"], "不建议投递"
        )
        with self.assertRaises(ValueError):
            flow.decision({"scores": [26] + scores[1:]})

    def personal_fixture(self):
        d = self.folder
        flow.prepare(d, [self.file])
        flow.save(d / "scope.yaml", {"target": "平台", "groups": {"平台": [1, 2]}})
        (core.DATA / "cv.md").write_text("负责 Kubernetes 发布检查")
        flow.save(d / "profile.yaml", {"resume": "cv.md", "goal": "平台运维"})
        flow.build(d)
        revision = json.loads((d / "facts.json").read_text())["revision"]
        entry = {
            "n": 1,
            "reason": "发布经验",
            "risk": "待核实",
            "confidence": "中",
            "ask": "轮值？",
            "scores": [22, 14, 13, None, None, 4],
        }
        return {
            "revision": revision,
            "ranking": [entry, dict(entry, n=2, stop="明确拒绝夜班")],
            "selection": {
                "scope": "同方向",
                "comparison": "先问轮值",
                "gaps": "先补发布案例",
            },
            "assessments": {
                "kubernetes": {
                    "level": "L2",
                    "status": "部分验证",
                    "basis": "有发布记录",
                    "limit": "未验证升级",
                    "refs": [],
                    "quote": "Kubernetes 发布检查",
                }
            },
        }

    def test_shift_feedback_updates_existing_dive(self):
        review = self.personal_fixture()
        job = review["ranking"][1]
        stop = job.pop("stop")
        dive = {
            "verdict": "先问轮值", "role": "发布", "fit": "有经验",
            "gate": "待确认", "risk": "夜班", "progress": "待验证",
            "resume_change": "保留发布检查", "confidence": "中",
            "mapping": [["发布", "执行回滚", "需核实范围"]],
            "plan": ["问轮值", "练回滚", "复测"],
            "probes": [["如何回滚", "核对版本"]], "relations": {}, "refs": [],
        }
        review["dives"] = {2: dive}

        def publish():
            flow.save(self.folder / "review.yaml", review)
            flow.publish(self.folder)
            return self.client.get("/api/recruiting/sample").json()

        self.assertFalse(publish()["blocked"])
        scores = job.pop("scores")
        job["stop"] = stop
        with self.assertRaisesRegex(ValueError, "未对齐硬性冲突"):
            publish()
        dive.update(stop=stop, gate=stop, verdict="不投")
        blocked = publish()
        self.assertEqual(blocked["blocked"][0]["n"], 2)
        self.assertIn(stop, blocked["reports"]["dive-2"])
        del job["stop"]
        job["scores"] = scores
        with self.assertRaisesRegex(ValueError, "未对齐硬性冲突"):
            publish()
        del dive["stop"]
        dive.update(gate="无固定夜班", verdict="可投")
        restored = publish()
        self.assertFalse(restored["blocked"])
        self.assertEqual(len(restored["ranking"]), 2)
        self.assertNotIn(stop, restored["reports"]["dive-2"])

    def test_gate_and_evidence_refresh(self):
        review = self.personal_fixture()
        flow.save(self.folder / "review.yaml", review)
        flow.publish(self.folder)
        url = "/api/recruiting/sample"
        result = self.client.get(url).json()
        self.assertEqual(result["changes"], [])
        self.assertEqual([v["n"] for v in result["ranking"]], [1])
        self.assertEqual(result["ranking"][0]["missing"], ["薪资", "工作偏好"])
        self.assertIsNone(result["blocked"][0]["score"])
        self.assertEqual(result["levels"][0]["candidate_level"], "L2")
        self.assertEqual(
            result["reports"]["ranking"], (self.folder / "ranking.md").read_text()
        )
        (core.DATA / "cv.md").write_text("新简历")
        self.assertIn("适用简历", self.client.get(url).json()["changes"])
        with self.assertRaisesRegex(ValueError, "证据已变更"):
            flow.publish(self.folder)

    def test_reject_incomparable_or_untraceable_review(self):
        review = self.personal_fixture()
        review["ranking"][1].pop("stop")
        review["ranking"][1]["scores"] = [22, 14, 13, 12, None, 4]
        flow.save(self.folder / "review.yaml", review)
        with self.assertRaisesRegex(ValueError, "评分口径"):
            flow.publish(self.folder)
        review["assessments"]["kubernetes"]["quote"] = "不存在的项目"
        flow.save(self.folder / "review.yaml", review)
        with self.assertRaisesRegex(ValueError, "简历引文"):
            flow.publish(self.folder)
        self.assertFalse((self.folder / "result.yaml").exists())
