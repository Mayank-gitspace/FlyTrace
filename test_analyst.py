import unittest

from analyst import build_packet, speak


def frame(second, caption="person at gate"):
    return dict(second=second, frame_id=f"F{second}", caption=caption, object_tags=["person"])


class AnalystTests(unittest.TestCase):
    def test_packet_sends_recent_frames_and_keeps_the_object_index(self):
        frames = [frame(second) for second in range(30)]
        run = dict(events=frames, findings=[], frames=frames, zone="Juniper Gate",
                   start=None, position=[], warnings=[])
        packet = build_packet(run, 29, "what objects were seen")
        self.assertEqual(len(packet["recent_frames"]), 24)
        self.assertEqual(packet["recent_frames"][0]["frame_id"], "F6")
        self.assertEqual(packet["recent_frames"][-1]["frame_id"], "F29")
        listed = packet["objects"][0]
        self.assertEqual(listed["count"], 30)
        self.assertEqual(listed["frame_ids"][0], "F0")
        self.assertEqual(listed["frame_ids"][-1], "F29")
        self.assertNotIn("F10", listed["frame_ids"])

    def test_analyst_answers_without_a_model_and_hides_later_frames(self):
        early = frame(0)
        later = frame(10, "truck at gate")
        later["object_tags"] = ["vehicle"]
        evidence = [dict(frame_id="F0", second=0, caption="person at gate")]
        run = dict(
            events=[early, later],
            findings=[dict(result="alert", second=6, evidence=evidence)],
            frames=[early, later],
            zone=None, start=None, position=[], warnings=[])
        reply = speak(run, 0, "what objects were in the video")
        self.assertEqual(reply["source"], "analyst")
        self.assertIn("person", reply["text"])
        self.assertNotIn("truck", reply["text"].casefold())
        self.assertNotIn("F10", reply["text"])
        alerts = speak(run, 6, "which alerts fired")
        self.assertIn("Person loitering", alerts["text"])
        self.assertIn("F0", alerts["text"])
