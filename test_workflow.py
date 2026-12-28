import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import spanresidue_analysis as feature

ROOT = Path(__file__).resolve().parent


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def save(self, data, filename="input.json"):
        path = self.folder / filename
        path.write_text(json.dumps(data), encoding="utf8")
        return path

    def invoke(self, *extra):
        return subprocess.run(
            [sys.executable, *["spanresidue.py", "spans.json", "--frontier"], *extra],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )

    def test_saved_report_replays_without_drift(self):
        baseline = self.invoke()
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        path = self.folder / "baseline.json"
        path.write_text(baseline.stdout, encoding="utf-8-sig")
        run = self.invoke("--baseline", str(path), "--max-delta", "parallel=0")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertTrue(result["delta_checks"][0]["passed"])
        self.assertEqual(result["changes"]["parallel"]["delta"], 0)

    def test_regression_preserves_absolute_checks_and_baseline(self):
        data = json.loads(self.invoke().stdout)
        data["frontier"]["parallel"] -= 1
        path = self.save(data)
        before = path.read_bytes()
        run = self.invoke(
            "--baseline",
            str(path),
            "--max-delta",
            "parallel=0",
            "--limit",
            "parallel=1000000",
        )
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["changes"]["parallel"]["delta"], 1)
        self.assertTrue(result["checks"][0]["passed"])
        self.assertFalse(result["delta_checks"][0]["passed"])
        self.assertEqual(path.read_bytes(), before)

    def test_rejects_invalid_baselines(self):
        data = json.loads(self.invoke().stdout)
        data["frontier"]["parallel"] = True
        for invalid in ([], {}, data):
            run = self.invoke("--baseline", str(self.save(invalid)))
            self.assertEqual(run.returncode, 2)
            self.assertIn("baseline", run.stderr)
        self.assertEqual(self.invoke("--max-delta", "parallel=0").returncode, 2)
        self.assertEqual(
            self.invoke("--baseline", str(self.folder / "absent")).returncode, 2
        )

    def test_exact_ceiling(self):
        run = self.invoke("--limit", "parallel=20")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["frontier"]["parallel"], 20)

    def test_multiple_checks(self):
        run = self.invoke("--limit", "parallel=20", "--limit", "parallel=19")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(
            [r["passed"] for r in json.loads(run.stdout)["checks"]], [True, False]
        )

    def test_invalid_ceiling(self):
        for arg in ("missing=2", "parallel=nan", "parallel=inf", "parallel"):
            run = self.invoke("--limit", arg)
            self.assertEqual(run.returncode, 2)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(run.stdout)

    def test_conservation(self):
        r = feature.frontier(ROOT / "spans.json")
        self.assertEqual(sum(x["attributed"] for x in r["ranking"]), 100)
        self.assertEqual(
            next(x["attributed"] for x in r["ranking"] if x["id"] == "read"), 30
        )

    def test_nested_and_ties(self):
        rows = [
            {"id": "a", "start": 0, "end": 2},
            {"id": "b", "start": 0, "end": 2, "parent": "a"},
            {"id": "c", "start": 0, "end": 2, "parent": "b"},
        ]
        r = feature.frontier(self.save(rows))
        self.assertEqual(r["ranking"][0]["path"], ["a", "b", "c"])
        self.assertEqual(r["peak"], 1)

    def test_empty(self):
        self.assertEqual(feature.frontier(self.save([]))["busy"], 0)
