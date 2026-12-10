"""Analyst over the rule findings.

The rule engine decides every alert as frames arrive. This module answers a
question from the findings and frames visible at the current second. It stays
on the simulated records, so a live dock can call it the same way without a
model API or a trained detector.
"""
from evaluation import vehicle_log
from narration import (
    answer_question, clock_text, finding_sentence, frame_sentence, frames_for,
    mentioned_subjects, position_at, recommendation, repeat_lines, replay_summary,
)


RECENT_FRAMES = 24


def build_packet(run, now, question=""):
    """Evidence a live call is allowed to see: findings through now, plus the latest frames."""
    zone = run.get("zone")
    start = run.get("start")
    frames = [row for row in frames_for(run) if row["second"] <= now]
    findings = [item for item in run["findings"] if item["second"] <= now]
    logs = vehicle_log(frames, now) if frames else []
    warnings = [item for item in run.get("warnings") or [] if item["second"] <= now]
    sample = position_at(run.get("position"), now)
    return {
        "through_second": int(now),
        "clock": clock_text(start, now),
        "zone": zone or "the gate",
        "question": " ".join(str(question).split()),
        "recent_frames": [_frame(row, zone, start, run.get("position")) for row in frames[-RECENT_FRAMES:]],
        "objects": _objects(frames),
        "findings": [_finding(item, zone, start, run.get("position")) for item in findings],
        "visits": [_visit(entry) for entry in logs],
        "rule_notes": repeat_lines(logs, zone),
        "battery_warnings": [
            {"second": item["second"], "percent": item["percent"]} for item in warnings
        ],
        "position": None if sample is None else {
            "second": sample["second"],
            "location": sample["location"],
            "altitude_m": sample["altitude_m"],
        },
    }


def speak(run, now, question=""):
    """Answer from the records visible at now. Later frames stay out of the answer."""
    build_packet(run, now, question)
    scoped = _seen_through(run, now)
    if str(question).strip():
        text = answer_question(question, scoped)
    else:
        text = replay_summary(scoped, now) or "Nothing to report on the clock yet."
    return {
        "text": text,
        "source": "analyst",
        "note": "The analyst answered from the rule findings and the frames through this second.",
    }


def _seen_through(run, now):
    scoped = dict(run)
    scoped["events"] = [event for event in run["events"] if event["second"] <= now]
    visible = []
    for item in run["findings"]:
        if item["second"] > now:
            continue
        evidence = [row for row in item.get("evidence") or []
                    if not row or row.get("second", now) <= now]
        visible.append(dict(item, evidence=evidence))
    scoped["findings"] = visible
    if "frames" in run:
        scoped["frames"] = [row for row in run["frames"] if row["second"] <= now]
    if run.get("warnings") is not None:
        scoped["warnings"] = [item for item in run["warnings"] if item["second"] <= now]
    if run.get("battery") is not None:
        scoped["battery"] = [item for item in run["battery"] if int(item["second"]) <= now]
    return scoped


def _frame(row, zone, start, samples):
    return {
        "frame_id": row["frame_id"],
        "second": row["second"],
        "caption": row["caption"],
        "sentence": frame_sentence(row, zone, start, samples),
    }


def _finding(item, zone, start, samples):
    return {
        "result": item["result"],
        "second": item["second"],
        "sentence": finding_sentence(item, zone, start, samples),
        "recommendation": recommendation(item),
        "evidence": [row["frame_id"] for row in item.get("evidence") or [] if row and row.get("frame_id")],
    }


def _visit(entry):
    return {
        "label": entry["label"],
        "frame_ids": [row["frame_id"] for row in entry["frames"]],
        "caption": entry["frames"][0]["caption"],
    }


def _objects(frames):
    found = {}
    for row in frames:
        names = _subjects(row.get("caption", ""))
        for name in names:
            found.setdefault(name, []).append(row["frame_id"])
    objects = []
    for name, ids in found.items():
        objects.append({"name": name, "count": len(ids), "frame_ids": _ends(ids)})
    return objects


def _subjects(caption):
    return mentioned_subjects(caption)


def _ends(ids, limit=8):
    if len(ids) <= limit:
        return ids
    head = limit // 2
    return ids[:head] + ids[-(limit - head):]
