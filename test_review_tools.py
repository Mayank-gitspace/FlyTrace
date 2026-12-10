from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from dashboard import prepare
from review_tools import battery_warnings, comparison, truck_frames


class ReviewerTests(unittest.TestCase):
    def test_battery_episodes(self):
        samples = [dict(second=i, battery_percent=v) for i,v in enumerate([21,20,10,21,19])]
        self.assertEqual(battery_warnings(samples), [dict(second=1, percent=20), dict(second=4, percent=19)])
        self.assertEqual(battery_warnings([]), [])

    def test_comparison(self):
        for drop in (False, True):
            for name in ("Basic timer", "Gap-aware"):
                rows = [r for r in comparison(drop) if r["rule"] == name]
                self.assertEqual(sum(r["false_alert"] for r in rows), int(drop and name == "Basic timer"))
                self.assertEqual(sum(r["miss"] for r in rows), int(drop and name == "Gap-aware"))
                self.assertEqual([r["delay"] for r in rows if r["delay"] is not None],
                                 [] if drop and name == "Gap-aware" else [0])

    def test_filtered_snapshot(self):
        with TemporaryDirectory() as tmp:
            db, runs = prepare(Path(tmp), dropout=True)
            key, run = next((k,r) for k,r in runs.items() if r.get("period") == "midnight")
            self.assertNotIn("N1", [r["frame_id"] for r in run["frames"]])
            self.assertFalse(any(f["result"] == "after_hours_alert" for f in run["findings"]))
            self.assertEqual([r["frame_id"] for r in truck_frames(db,key,0,17)], ["V5"])
            self.assertEqual(truck_frames(db,key,0,16), [])
