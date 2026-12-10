import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from frame_index import get_frame, index_replay, search_frames

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


class IndexTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database = Path(temp.name) / "frames.sqlite"
        self.telemetry = EXAMPLES / "telemetry.csv"

    def index(self, name, fixture):
        return index_replay(self.database, name, EXAMPLES / fixture, self.telemetry)

    def cli(self, *args):
        output = subprocess.check_output([sys.executable, "-B", str(ROOT / "frame_index.py"),
                                          str(self.database), *args], text=True)
        return json.loads(output)

    def test_cli_filters_and_lookup(self):
        result = self.cli("index", "demo", EXAMPLES / "vehicles.csv", self.telemetry)
        self.assertEqual(result["frames_indexed"], 4)
        for filters in [("--start", "3", "--end", "6"), ("--object", " Vehicle "),
                        ("--object", "CAR", "--start", "3", "--end", "6")]:
            self.assertEqual([r["frame_id"] for r in self.cli("search", "demo", *filters)],
                             ["V1", "V2"])
        frame, = self.cli("search", "demo", "--object", "vehicle", "--start", "6", "--end", "6")
        self.assertEqual(frame, self.cli("get", "demo", "V2"))
        self.assertEqual(frame, dict(replay_id="demo", frame_id="V2", second=6,
                                     caption="person and van at gate", telemetry_second=4,
                                     drone_status="simulated hover", object_tags=["person", "vehicle"]))
        self.assertEqual(self.cli("search", "demo", "--object", "vehicle", "--end", "2"), [])
        self.assertIsNone(self.cli("get", "demo", "absent"))

    def test_replacement_and_isolation(self):
        self.assertEqual(self.index("a", "sustained.csv"), 4)
        self.assertEqual(self.index("a", "sustained.csv"), 4)
        self.assertEqual(len(search_frames(self.database, "a")), 4)
        self.index("b", "sustained.csv")
        self.index("a", "vehicles.csv")
        self.assertIsNone(get_frame(self.database, "a", "S1"))
        self.assertEqual(get_frame(self.database, "b", "S1")["second"], 3)
        self.assertEqual(len(search_frames(self.database, "a", object_type="person")), 1)

    def test_missing_context_and_conflicting_rerun(self):
        frames = self.database.parent / "input.csv"
        frames.write_text("second,frame_id,caption\n0,F,obscured\n")
        telemetry = self.database.parent / "telemetry.csv"
        telemetry.write_text("second,drone_status\n4,hover\n")
        index_replay(self.database, "a", frames, telemetry)
        frame = get_frame(self.database, "a", "F")
        self.assertEqual(frame["object_tags"], [])
        self.assertIsNone(frame["telemetry_second"])
        self.assertIsNone(frame["drone_status"])
        frames.write_text("second,frame_id,caption\n0,F,gate clear\n1,F,car at gate\n")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            index_replay(self.database, "a", frames, telemetry)
        self.assertEqual(get_frame(self.database, "a", "F"), frame)
