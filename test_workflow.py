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
