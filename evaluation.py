"""Evaluation rules for the fictional gate fixtures."""
from datetime import datetime, timedelta
from itertools import groupby

from rules import MAX_GAP, replay


def instant(start, second):
    return datetime.fromisoformat(start) + timedelta(seconds=second)


def shift(start, second):
    stamp = instant(start, second)
    if stamp.hour >= 22:
        return stamp.date()
    if stamp.hour < 6:
        return (stamp - timedelta(days=1)).date()
    return None


def gate_findings(events, start):
    results = []
    for night, group in groupby(events, key=lambda row: shift(start, row["second"])):
        for finding in replay(group):
            if finding["result"] == "alert":
                finding["result"] = "daytime_presence" if night is None else "after_hours_alert"
            results.append(finding)
    return results


def vehicle_log(rows, now):
    """Summarize indexed frames through now. An empty gate separates confirmed visits."""
    logs = []
    visit = 0
    active = None
    departure = None
    for row in rows:
        if row["second"] > now:
            break
        if row["caption"] == "gate clear":
            if active is not None:
                departure = row
                active = None
            continue
        if "vehicle" not in row["object_tags"]:
            continue
        if active is None:
            visit += 1
            active = dict(label=f"Visit {visit}", frames=[], departure=departure)
            logs.append(active)
            departure = None
        elif row["second"] - active["frames"][-1]["second"] > MAX_GAP:
            active = dict(label="Ambiguous continuation", frames=[], departure=None)
            logs.append(active)
        active["frames"].append(row)
    if active and now - active["frames"][-1]["second"] > MAX_GAP:
        logs.append(dict(label="Observation gap", frames=[active["frames"][-1]], departure=None))
    return logs

