import json
from pathlib import Path
import subprocess
import sys
import unittest

from rules import replay

ROOT = Path(__file__).resolve().parent


class ReplayTests(unittest.TestCase):
    def run_example(self, name):
        run = subprocess.run([sys.executable, "-B", "flytrace.py", f"examples/{name}.csv",
                              "examples/telemetry.csv"], cwd=ROOT, check=True,
                             capture_output=True, text=True)
        return json.loads(run.stdout)

    def test_brief(self):
        findings = self.run_example("brief")["findings"]
        self.assertEqual(findings, [dict(result="brief_presence", second=5,
                                         evidence=[dict(frame_id="B1", second=3)])])

    def test_sustained(self):
        data = self.run_example("sustained")
        self.assertEqual(len(data["timeline"]), 7)
        self.assertEqual(data["findings"], [dict(result="alert", second=6, evidence=[
            dict(frame_id="S0", second=0), dict(frame_id="S1", second=3),
            dict(frame_id="S2", second=6)])])

    def test_gap(self):
        findings = self.run_example("gap")["findings"]
        self.assertEqual(findings, [
            dict(result="insufficient_evidence", second=4, interval_start=0,
                 evidence=[dict(frame_id="G0", second=0)]),
            dict(result="brief_presence", second=8, evidence=[dict(frame_id="G1", second=6)])])

    def test_person_at_gate_threshold(self):
        events = [dict(second=t, frame_id=f"P{t}", caption="person at gate")
                  for t in (0, 3, 6)]
        self.assertEqual(replay(events), [dict(result="alert", second=6, evidence=[
            dict(frame_id="P0", second=0), dict(frame_id="P3", second=3),
            dict(frame_id="P6", second=6)])])

    def test_unknown_caption_cannot_bridge_person_observations(self):
        for caption in ("cart at gate", "obscured"):
            with self.subTest(caption=caption):
                events = [dict(second=0, frame_id="P0", caption="person at gate"),
                          dict(second=3, frame_id="X3", caption=caption),
                          dict(second=6, frame_id="P6", caption="person at gate")]
                self.assertEqual(replay(events), [
                    dict(result="insufficient_evidence", second=6, interval_start=0,
                         evidence=[dict(frame_id="P0", second=0)]),
                    dict(result="brief_presence", second=6,
                         evidence=[dict(frame_id="P6", second=6)])])
