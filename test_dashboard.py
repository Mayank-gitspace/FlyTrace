from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from dashboard import prepare
from frame_index import search_frames


class DashboardTests(unittest.TestCase):
    def test_snapshot_evidence_and_search(self):
        with TemporaryDirectory() as folder:
            db, runs = prepare(Path(folder))
            scenarios = {run["label"]: key for key, run in runs.items()}
            key = scenarios["Sustained person presence"]
            finding, = runs[key]["findings"]
            self.assertEqual((finding["result"], finding["second"]), ("alert", 6))
            self.assertEqual([(r["replay_id"], r["frame_id"], r["second"], r["caption"])
                              for r in finding["evidence"]],
                             [(key, f"S{i}", i * 3, "person at gate") for i in range(3)])
            rows = search_frames(db, scenarios["Vehicle captions"], 6, 6, "vehicle")
            self.assertEqual([row["frame_id"] for row in rows], ["V2"])
