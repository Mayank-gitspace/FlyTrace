from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from console_app import packet, review_checks
from dashboard import prepare


class ConsoleTests(unittest.TestCase):
    def test_midnight_packet(self):
        with TemporaryDirectory() as folder:
            db, runs = prepare(Path(folder))
            key, run = next((k, r) for k,r in runs.items() if r.get("period") == "midnight")
            data = packet(db, key, run)
            self.assertEqual(data["stats"][0], (1, 1, 0, 0))
            self.assertEqual(data["stats"][6], (3, 1, 1, 2))
            self.assertIn("1 gate alert", data["summaries"][6])
            loiter = next(f for f in data["findings"] if f["alert"] and f["title"].startswith("Person loitering"))
            climb = next(f for f in data["findings"] if f["alert"] and f["title"].startswith("Person climbing"))
            self.assertEqual([f["frame_id"] for f in loiter["evidence"]], ["N0","N1","N2"])
            self.assertEqual([f["frame_id"] for f in climb["evidence"]], ["F14"])
            self.assertIn("after-hours", data["story"][6].casefold())
            self.assertIn("Van observed twice", data["story"][data["duration"]])
            self.assertTrue(any("climbing" in row["caption"] for row in data["frames"]))
            self.assertFalse(data["custom"])
            patrol = next(item for item in runs.values() if item["label"] == "Fence and yard patrol")
            shown = packet(db, next(k for k, r in runs.items() if r is patrol), patrol)
            presence = next(item for item in shown["findings"] if item["result"] == "fence_presence")
            self.assertFalse(presence["alert"])
            self.assertEqual([row["frame_id"] for row in presence["evidence"]], ["Y0", "Y1", "Y2"])
            self.assertTrue(presence["title"].startswith("Person at perimeter fence for six seconds"))
            climbs = [item for item in shown["findings"] if item["alert"]]
            self.assertEqual([row["frame_id"] for item in climbs for row in item["evidence"]], ["Y3", "Y4"])
            self.assertEqual(shown["duration"], 23)
            self.assertIn("suspicious fence presence", shown["story"][6].casefold())
            self.assertNotIn("fence-climb", shown["story"][6].casefold())
            self.assertIn("fence-climb", shown["story"][9].casefold())
            self.assertEqual(shown["stats"][6][2], 0)
            self.assertEqual(shown["stats"][9][2], 1)
            self.assertTrue({"perimeter fence", "garage", "loading bay", "drone dock"} <= {row["zone"] for row in shown["frames"]})

    def test_review_checks_follow_dropout(self):
        for dropout in (False, True):
            with TemporaryDirectory() as folder:
                db, runs = prepare(Path(folder), dropout=dropout)
                packets = {key: packet(db, key, run) for key, run in runs.items()}
                failed = [item["name"] for item in review_checks(packets, dropout) if not item["pass"]]
                self.assertEqual(failed, [])
