from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from analyst import speak
from dashboard import prepare
from evaluation import vehicle_log
from narration import (
    BATTERY_RECOMMENDATION, answer_question, finding_sentence, frame_sentence,
    recommendation, repeat_lines, replay_summary, snapshot_line,
)


def vehicle(second, frame_id, caption):
    tags = [] if caption == "gate clear" else ["vehicle"]
    return dict(second=second, frame_id=frame_id, caption=caption, object_tags=tags)


class NarrationTests(unittest.TestCase):
    def test_sentences_use_the_fixture_clock_and_position(self):
        finding = dict(result="after_hours_alert", second=6, evidence=[
            dict(frame_id="N0", second=0, caption="person at gate"),
            dict(frame_id="N2", second=6, caption="person at gate")])
        samples = [dict(second=0, location="Juniper Gate", altitude_m="12"),
                   dict(second=4, location="Juniper Gate", altitude_m="11")]
        self.assertEqual(
            finding_sentence(finding, "Juniper Gate", "2035-04-10T23:59:54", samples),
            "Person loitering at Juniper Gate, 00:00:00, drone at Juniper Gate, altitude 11 m.")
        self.assertEqual(recommendation(finding),
                         "Review the cited frames and notify the after-hours contact.")
        self.assertEqual(recommendation(dict(result="insufficient_evidence")),
                         "Do not treat this gap as an all-clear.")
        spotted = dict(second=8, frame_id="V0", caption="van at gate")
        self.assertEqual(
            frame_sentence(spotted, "Juniper Gate", "2035-04-10T23:59:54",
                           samples + [dict(second=8, location="Juniper Gate", altitude_m="9")]),
            "Van spotted at Juniper Gate, 00:00:02, drone at Juniper Gate, altitude 9 m.")

    def test_repeat_counts_only_identical_phrases_separated_by_a_clear(self):
        twice = vehicle_log([
            vehicle(0, "A", "van at gate"), vehicle(2, "B", "gate clear"),
            vehicle(4, "C", "van at gate")], 4)
        self.assertEqual(repeat_lines(twice, "Juniper Gate"),
                         ["Van observed twice at Juniper Gate."])
        gap = vehicle_log([vehicle(0, "A", "van at gate"), vehicle(5, "B", "van at gate")], 5)
        self.assertEqual(repeat_lines(gap, "Juniper Gate"), [])
        changed = vehicle_log([
            vehicle(0, "A", "van at gate"), vehicle(2, "B", "gate clear"),
            vehicle(4, "C", "truck at gate")], 4)
        self.assertEqual(repeat_lines(changed, "Juniper Gate"), [])

    def test_midnight_summary_answers_and_position_sidecar(self):
        with TemporaryDirectory() as directory:
            _, runs = prepare(Path(directory))
            night = next(run for run in runs.values() if run.get("period") == "midnight")
            self.assertIsNone(replay_summary(night, 0))
            self.assertEqual(replay_summary(night, 4), "Battery warned once.")
            self.assertEqual(
                replay_summary(night, 17),
                "One after-hours person alert at 00:00:00, one evidence gap at 00:00:05, "
                "one evidence gap at 00:00:10, one fence-climb alert at 00:00:08, "
                "two vehicle visits, and the latest vehicle observation leaves the "
                "visit count uncertain. Battery warned twice.")
            self.assertEqual(
                replay_summary(night, 20),
                "One after-hours person alert at 00:00:00, one evidence gap at 00:00:05, "
                "one evidence gap at 00:00:10, one fence-climb alert at 00:00:08, "
                "and three vehicle visits. Battery warned twice. "
                "Van observed twice at Juniper Gate.")
            self.assertNotIn("altitude_m", night["frames"][0])
            self.assertEqual(night["position"][3]["location"], "dock approach")
            objects = answer_question("What objects were in the video?", night)
            self.assertIn("truck (V5)", objects)
            self.assertIn("van (V0, V1, V7)", objects)
            alerts = answer_question("Which alerts fired?", night)
            self.assertIn("Person loitering at Juniper Gate, 00:00:00", alerts)
            self.assertIn("Evidence: N0, N1, N2.", alerts)
            self.assertIn("Person climbing at perimeter fence, 00:00:08", alerts)
            self.assertIn("Evidence: F14.", alerts)
            self.assertNotIn("Suspicious", alerts)
            visits = answer_question("How many vehicle visits?", night)
            self.assertIn("Van observed twice at Juniper Gate.", visits)
            self.assertIn("not counted as a return", visits)
            battery = answer_question("What did the battery do?", night)
            self.assertIn("20% at 4 s", battery)
            self.assertIn("19% at 14 s", battery)
            self.assertIn(BATTERY_RECOMMENDATION, battery)
            visible = answer_question("What was visible at 00:00:00?", night)
            self.assertIn("Frame N2.", visible)
            self.assertIn("altitude 11 m", visible)
            self.assertIn("Frame V5.", answer_question("show all truck events", night))
            self.assertEqual(answer_question("Who is at the gate?", night),
                             "These captions do not establish identity or intent.")
            self.assertIn("frame", snapshot_line(night, len(runs)))
            self.assertIn(f"{len(runs)} replays", snapshot_line(night, len(runs)))
            access = next(run for run in runs.values() if run["label"] == "Visitor and gate decisions")
            access_battery = answer_question("What did the battery do?", access)
            self.assertIn("20% at 4 s", access_battery)
            self.assertNotIn("14 s", access_battery)
            patrol = next(run for run in runs.values() if run["label"] == "Fence and yard patrol")
            day = next(run for run in runs.values() if run.get("period") == "daytime")
            self.assertFalse(any(item["result"] == "fence_presence" for item in day["findings"]))
            stayed = speak(patrol, 6, "Which alerts fired?")["text"]
            self.assertIn("No security alert in this replay.", stayed)
            self.assertIn("Suspicious:", stayed)
            self.assertIn("Y0, Y1, Y2", stayed)
            self.assertNotIn("Y3", stayed)
            climbed = speak(patrol, 9, "did anyone climb")["text"]
            self.assertIn("Person climbing at perimeter fence, 9 s", climbed)
            self.assertIn("Evidence: Y3.", climbed)
            self.assertNotIn("Y4", climbed)
            self.assertIn("Suspicious:", climbed)
            both = speak(patrol, 12, "Which alerts fired?")["text"]
            self.assertIn("Evidence: Y3, Y4.", both)
