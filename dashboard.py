"""Local FlyTrace replay console."""
import csv
import json
from pathlib import Path
from shutil import copyfile
from uuid import uuid4

from access_rules import access_findings
from evaluation import gate_findings
from ingestion import timeline, read_rows
from review_tools import retained, battery_warnings
from rules import fence_findings, fence_presence_findings, replay
from frame_index import get_frame, index_replay, search_frames

ROOT = Path(__file__).resolve().parent
SCENARIOS = {"brief": "Brief person presence", "sustained": "Sustained person presence",
             "gap": "Missing observations", "vehicles": "Vehicle captions",
             "access": "Visitor and gate decisions", "patrol": "Fence and yard patrol"}


def prepare(folder, dropout=False):
    database = folder / "frames.sqlite"
    telemetry = folder / "telemetry.csv"
    copyfile(ROOT / "examples/telemetry.csv", telemetry)
    runs = {}
    metadata = json.loads((ROOT / 'examples/evaluation.json').read_text())
    touring = list(read_rows(ROOT / "examples/position.csv", ["second", "location", "altitude_m"]))
    patrol_position = list(read_rows(ROOT / "examples/patrol_position.csv", ["second", "location", "altitude_m"]))
    gate_position = [dict(second=0, location="Juniper Gate", altitude_m="12")]
    scenarios = dict(SCENARIOS, daytime='Daytime gate evaluation', midnight='Midnight gate evaluation')
    for name, label in scenarios.items():
        period = name if name in ("daytime", "midnight") else None
        if name == "patrol":
            position = patrol_position
        elif period:
            position = touring
        else:
            position = gate_position
        frames = folder / ("evaluation.csv" if period else name + ".csv")
        copyfile(ROOT / "examples" / frames.name, frames)
        if dropout and period:
            columns = ["second", "frame_id", "caption"]
            kept = [row for row in read_rows(frames, columns) if retained(row, True)]
            with frames.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=columns)
                writer.writeheader()
                writer.writerows(kept)
        key = uuid4().hex
        index_replay(database, key, frames, telemetry)
        events = timeline(frames, telemetry)
        findings = gate_findings(events, metadata[period]) if period else replay(events)
        if name == "access":
            records = read_rows(ROOT / "examples/access_records.csv",
                                ["second", "frame_id", "gate", "record_id", "decision"])
            findings = access_findings(events, records)
        findings = list(findings) + fence_presence_findings(events) + fence_findings(events)
        for finding in findings:
            finding["evidence"] = [get_frame(database, key, item["frame_id"])
                                   for item in finding["evidence"]]
        runs[key] = dict(label=label, events=events, findings=findings, position=position)
        if period or name == "access":
            samples = list(read_rows(ROOT / "examples/battery.csv", ["second", "battery_percent"]))
            runs[key].update(battery=samples, warnings=battery_warnings(samples))
        if name == "patrol":
            runs[key].update(zone="perimeter fence")
        if period:
            runs[key].update(period=period, start=metadata[period], zone=metadata['zone'],
                             frames=search_frames(database, key))
    return database, runs
