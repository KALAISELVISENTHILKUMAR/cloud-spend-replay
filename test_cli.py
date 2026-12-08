import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class CliTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "main.py", *map(str, args)], cwd=ROOT,
                              capture_output=True, text=True, timeout=10)

    def file(self, raw):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        target = Path(temp.name) / "input.json"
        target.write_text(json.dumps(raw), encoding="utf-8")
        return target

    def fixture(self, name):
        return json.loads((ROOT / name).read_text(encoding="utf-8"))

    def result(self, code, *args):
        out = self.invoke(*args)
        self.assertEqual(out.returncode, code, out.stderr)
        return json.loads(out.stdout)

    def test_reordered_split_charges_group_same_incident(self):
        result = self.result(1, "sample.json")
        self.assertEqual(result["incident_count"], 1)
        self.assertEqual(result["unevaluable_service_days"], 3)
        incident = result["incidents"][0]
        self.assertEqual((incident["first_day"], incident["last_day"]),
                         ("2026-06-04", "2026-06-05"))
        self.assertEqual(incident["anomaly_days"], 2)
        data = self.fixture("sample.json")
        data["charges"].reverse()
        self.assertEqual(self.result(1, self.file(data)), result)

    def test_unchanged_spend_passes(self):
        data = self.fixture("sample.json")
        for row in data["charges"]:
            row["cents"] = 50
        self.assertEqual(self.result(0, self.file(data))["incident_count"], 0)

    def test_incomplete_baseline_does_not_assume_zero(self):
        data = self.fixture("sample.json")
        data["charges"] = [row for row in data["charges"] if row["day"] != "2026-06-02"]
        result = self.result(0, self.file(data))
        self.assertEqual(result["unevaluable_service_days"], 4)

    def test_duplicate_transaction_fails_closed(self):
        data = self.fixture("sample.json")
        data["charges"].append(data["charges"][0])
        out = self.invoke(self.file(data))
        self.assertEqual(out.returncode, 2)
        self.assertIn("duplicate charge id", out.stderr)

    def test_currencies_are_not_mixed(self):
        data = self.fixture("sample.json")
        data["policy"]["currency"] = "EUR"
        out = self.invoke(self.file(data))
        self.assertEqual(out.returncode, 2)
        self.assertIn("USD", out.stderr)
