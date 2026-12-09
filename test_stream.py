import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class LiveTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.inbox=Path(temp.name)/"inbox"
        self.inbox.mkdir()

    def start(self):
        return subprocess.Popen([sys.executable, str(ROOT/"stream.py"), "--inbox", str(self.inbox)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def request(self, process, data):
        process.stdin.write(json.dumps(data)+"\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    def finish(self, process):
        process.stdin.close()
        self.assertEqual(process.wait(timeout=5),0)

    def test_accepts_sequential_updates_before_eof(self):
        data=json.loads((ROOT/"sample.json").read_text())
        (self.inbox/"policy.json").write_text(json.dumps(data["policy"]))
        dest=self.inbox/"days.json"
        history=data["charges"][:-2]
        dest.write_text(json.dumps(history))
        req={"batch":"days.json"}
        with self.start() as process:
            initial=self.request(process,req)
            self.assertEqual(initial["total_charges"],len(history))
            self.assertFalse(self.request(process,req)["accepted"])
            dest.write_text(json.dumps(data["charges"][-2:]))
            final=self.request(process,req)
            self.assertEqual(final["total_charges"],len(data["charges"]))
            self.assertGreater(final["report"]["incident_count"],0)
            self.finish(process)
