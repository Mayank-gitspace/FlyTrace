from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from access_rules import access_findings
from dashboard import prepare


class AccessTests(unittest.TestCase):
    def test_fixture_and_overlap(self):
        with TemporaryDirectory() as folder:
            _, runs = prepare(Path(folder))
            key, run = next((k, v) for k, v in runs.items() if v["label"] == "Visitor and gate decisions")
            self.assertEqual([(f["second"], f["result"], f["evidence"][0]["frame_id"],
                               [r["record_id"] for r in f["records"]]) for f in run["findings"]],
                             [(2, "expected_visitor", "A1", ["AP-01"]),
                              (4, "unverified_presence", "A2", []),
                              (4, "possible_unauthorized_entry", "A3", ["DN-02"]),
                              (6, "unverified_presence", "A4", [])])
            self.assertTrue(all(f["evidence"][0]["replay_id"] == key for f in run["findings"]))
            self.assertEqual(run["warnings"][0]["second"], 4)

    def test_decision_must_match_all_fields(self):
        frame = dict(second=3, frame_id="X", caption="person crossing restricted zone at service gate")
        record = dict(second=3, frame_id="X", gate="service gate", decision="entry denied")
        for change in [dict(second=4), dict(frame_id="Y"), dict(gate="visitor gate"), dict(decision="approved")]:
            self.assertEqual(access_findings([frame], [dict(record, **change)])[0]["result"], "unverified_presence")
        self.assertEqual(access_findings([frame], [record, record])[0]["result"], "unverified_presence")
        self.assertEqual(access_findings([dict(frame, caption="obscured")], [record]), [])
