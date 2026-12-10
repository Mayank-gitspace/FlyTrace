"""Offline telemetry, frame filtering and fixed-case evaluation."""
import json
from pathlib import Path

from frame_index import search_frames
from rules import DWELL, replay


def battery_warnings(samples):
    low = False
    warnings = []
    for sample in samples:
        percent = int(sample["battery_percent"])
        if not 0 <= percent <= 100:
            raise ValueError("Battery percentage must be between 0 and 100")
        if percent <= 20 and not low:
            warnings.append(dict(second=sample["second"], percent=percent))
        low = percent <= 20
    return warnings


def retained(row, dropout):
    return not dropout or not (2 <= int(row["second"]) <= 4)


def truck_frames(database, key, start, end):
    rows = search_frames(database, key, start, end, "vehicle")
    return [r for r in rows if "truck" in r["caption"].casefold().split()]


def basic_timer(events):
    start = None
    for event in events:
        if event.get("caption") == "gate clear":
            start = None
        if event.get("caption") == "person at gate":
            if start is None:
                start = event["second"]
            if event["second"] - start >= DWELL:
                return event["second"]
    return None


def comparison(dropout):
    cases = json.loads((Path(__file__).parent / "examples/comparison.json").read_text())
    output = []
    for case in cases:
        frames = [dict(second=3*i, frame_id=f"C{i}", caption=c)
                  for i, c in enumerate(case["captions"])]
        observed = [row for row in frames if retained(row, dropout)]
        alerts = [f["second"] for f in replay(observed) if f["result"] == "alert"]
        expected = case["expected_alert"]
        for rule, actual in [("Basic timer", basic_timer(observed)), ("Gap-aware", next(iter(alerts), None))]:
            output.append(dict(case=case["case"], rule=rule,
                               false_alert=int(actual is not None and expected is None),
                               miss=int(actual is None and expected is not None),
                               delay=actual-expected if actual is not None and expected is not None else None))
    return output
