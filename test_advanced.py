import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import spanresidue as app

ROOT = Path(__file__).resolve().parent


class AdvancedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "input"

    def save(self, obj):
        self.path.write_text(json.dumps(obj), encoding="utf8")
        return self.path

    def test_command(self):
        proc = subprocess.run(
            [sys.executable, *["spanresidue.py", "spans.json", "--concurrency"]],
            cwd=ROOT,
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)["concurrency"]
        self.assertEqual(result["root"]["solo"], {"read": 20, "parse": 30})
        self.assertEqual(result["root"]["double_counted_time"], 20)

    def test_nested(self):
        rows = [
            {"id": "r", "start": 0, "end": 4},
            {"id": "c", "parent": "r", "start": 1, "end": 3},
            {"id": "g", "parent": "c", "start": 1, "end": 3},
        ]
        self.assertEqual(
            app.concurrency(self.save(rows))["r"]["histogram"], {0: 2, 1: 2}
        )

    def test_zero_span(self):
        rows = [
            {"id": "r", "start": 0, "end": 4},
            {"id": "c", "parent": "r", "start": 1, "end": 1},
        ]
        self.assertEqual(app.concurrency(self.save(rows))["r"]["peak"], 0)
