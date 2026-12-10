from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from dashboard import prepare
from evaluation import gate_findings, shift, vehicle_log
from ingestion import timeline


class EvaluationTests(unittest.TestCase):
    def test_clock_boundaries_and_same_input_gap(self):
        for clock, active in [("21:59:59", False), ("22:00:00", True), ("00:00:00", True),
                              ("05:59:59", True), ("06:00:00", False)]:
            self.assertEqual(shift("2035-04-10T" + clock, 0) is not None, active)
        examples = Path(__file__).parent / "examples"
        events = timeline(examples / "gap.csv", examples / "telemetry.csv")
        seconds = [e["second"] for e in events if e.get("caption") == "person at gate"]
        self.assertGreaterEqual(seconds[-1] - seconds[0], 6)
        findings = gate_findings(events, "2035-04-10T23:59:54")
        self.assertIn("insufficient_evidence", [f["result"] for f in findings])
        self.assertNotIn("after_hours_alert", [f["result"] for f in findings])

    def test_demonstrations(self):
        with TemporaryDirectory() as directory:
            _, runs = prepare(Path(directory))
            day, night = [next(r for r in runs.values() if r.get("period") == p)
                          for p in ("daytime", "midnight")]
            self.assertEqual(day["findings"][0]["result"], "daytime_presence")
            alerts = [f for f in night["findings"] if f["result"] == "after_hours_alert"]
            self.assertEqual([(f["second"], [(r["frame_id"], r["second"]) for r in f["evidence"]])
                              for f in alerts], [(6, [("N0", 0), ("N1", 3), ("N2", 6)])])
            logs = vehicle_log(night["frames"], 17)
            self.assertEqual([e["label"] for e in logs], ["Visit 1", "Visit 2", "Ambiguous continuation"])
            self.assertEqual([r["frame_id"] for r in logs[0]["frames"]], ["V0", "V1"])
            self.assertEqual(logs[1]["departure"]["frame_id"], "V2")
            self.assertEqual(vehicle_log(night["frames"], 16)[-1]["label"], "Observation gap")

