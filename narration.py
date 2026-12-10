"""Sentences, recommendations, and answers over one fictional replay.

Detection stays in the rule engine. This module only reads findings, indexed
frames, and sidecar samples, and it refuses claims the captions do not support.
"""
import re
from datetime import timedelta

from evaluation import instant, vehicle_log
from frame_index import caption_tags


REASONS = {
    "expected_visitor": "The visitor-gate frame matches an expected-visitor approval at the same gate and second.",
    "unverified_presence": "The frame shows a person. The available records do not establish access status.",
    "possible_unauthorized_entry": "The caption records a restricted-zone crossing. A denied-entry record matches this exact frame, gate and second.",
    "fence_presence": "A person stayed at the perimeter fence for six seconds. Each gap is three seconds or less. The caption does not say they climbed.",
    "fence_climb": "The caption records a person climbing the perimeter fence.",
    "after_hours_alert": "Person observations span six seconds during the 22:00 to 06:00 shift. Each gap is three seconds or less.",
    "alert": "Person observations span six seconds with no gap longer than three seconds.",
    "daytime_presence": "The observed dwell reached six seconds during daytime. No after-hours alert was triggered.",
    "insufficient_evidence": "More than three seconds passed without a usable gate observation. The evidence window restarted.",
    "brief_presence": "The observed episode ended before reaching the six-second alert threshold.",
}

RECOMMENDATIONS = {
    "fence_presence": "Treat the fence line as suspicious and keep watching the cited frames.",
    "fence_climb": "Review the cited frames and send someone to the perimeter fence.",
    "after_hours_alert": "Review the cited frames and notify the after-hours contact.",
    "alert": "Review the cited frames and confirm the gate is attended.",
    "possible_unauthorized_entry": "Hold the service gate and match the denial record on this frame.",
    "insufficient_evidence": "Do not treat this gap as an all-clear.",
    "daytime_presence": "No after-hours action. The dwell was during daytime.",
    "brief_presence": "No alert. The episode ended before six seconds.",
    "expected_visitor": "Allow the approved visitor through.",
    "unverified_presence": "Do not grant entry. Access status is not on file for this frame.",
}

BATTERY_RECOMMENDATION = "Return to the dock before the next pass."

SUBJECTS = ("person", "vehicle", "car", "truck", "van", "cart")
VEHICLES = ("car", "truck", "van", "vehicle")
ALERTS = ("after_hours_alert", "alert", "possible_unauthorized_entry", "fence_climb")
COUNT_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
REPEAT_WORDS = {2: "twice", 3: "three times"}


def recommendation(finding):
    return RECOMMENDATIONS[finding["result"]]


def clock_text(start, second):
    if start is None:
        return f"{int(second)} s"
    return instant(start, int(second)).strftime("%H:%M:%S")


def position_at(samples, second):
    prior = [sample for sample in samples or [] if int(sample["second"]) <= int(second)]
    return prior[-1] if prior else None


def with_position(sentence, sample):
    if not sample:
        return sentence
    if sentence.endswith("."):
        sentence = sentence[:-1]
    return f"{sentence}, drone at {sample['location']}, altitude {sample['altitude_m']} m."


def place_for_caption(caption, zone):
    text = " ".join(str(caption).casefold().split())
    location = text.partition(" at ")[2]
    if location and location != "gate":
        return location
    return zone or "the gate"


def vehicle_phrase(caption):
    subjects = " ".join(str(caption).casefold().split()).partition(" at ")[0]
    names = []
    for part in subjects.split(" and "):
        for token in part.split():
            if token in VEHICLES and token not in names:
                names.append(token)
    return " and ".join(names) if names else None


def mentioned_subjects(caption):
    text = " ".join(str(caption).casefold().split())
    if text in ("gate clear", "obscured"):
        return []
    subjects = text.partition(" at ")[0]
    found = []
    for part in subjects.split(" and "):
        for token in part.split():
            if token in SUBJECTS and token not in found:
                found.append(token)
    return found


def frames_for(run):
    if "frames" in run:
        return run["frames"]
    rows = []
    for event in run["events"]:
        if "frame_id" not in event:
            continue
        rows.append(dict(event, object_tags=caption_tags(event.get("caption", ""))))
    return rows


def frame_sentence(row, zone=None, start=None, samples=None):
    caption = " ".join(str(row["caption"]).split())
    folded = caption.casefold()
    when = clock_text(start, row["second"])
    place = place_for_caption(caption, zone)
    phrase = vehicle_phrase(caption)
    if folded == "gate clear":
        sentence = f"Gate clear at {place}, {when}."
    elif folded == "obscured":
        sentence = f"Obscured view at {place}, {when}."
    elif folded.startswith("person climbing at "):
        sentence = f"Person climbing at {place}, {when}."
    elif phrase:
        sentence = f"{phrase.capitalize()} spotted at {place}, {when}."
    else:
        subject = folded.partition(" at ")[0].strip() or folded
        sentence = f"{subject.capitalize()} spotted at {place}, {when}."
    return with_position(sentence, position_at(samples, row["second"]))


def finding_sentence(finding, zone=None, start=None, samples=None):
    when = clock_text(start, finding["second"])
    records = finding.get("records") or []
    if records:
        place = records[0]["gate"]
    elif finding.get("evidence"):
        place = place_for_caption(finding["evidence"][-1].get("caption", ""), zone)
    else:
        place = zone or "the gate"
    result = finding["result"]
    if result == "fence_presence":
        sentence = f"Person at {place} for six seconds, {when}."
    elif result == "fence_climb":
        sentence = f"Person climbing at {place}, {when}."
    elif result in ("after_hours_alert", "alert"):
        sentence = f"Person loitering at {place}, {when}."
    elif result == "daytime_presence":
        sentence = f"Person at {place} for six seconds, {when}."
    elif result == "brief_presence":
        sentence = f"Brief person presence at {place}, {when}."
    elif result == "insufficient_evidence":
        sentence = f"Missing gate observations at {place}, {when}."
    elif result == "expected_visitor":
        sentence = f"Expected visitor approved at {place}, {when}."
    elif result == "unverified_presence":
        sentence = f"Unverified person at {place}, {when}."
    elif result == "possible_unauthorized_entry":
        sentence = f"Possible unauthorized entry at {place}, {when}."
    else:
        sentence = f"{result} at {place}, {when}."
    return with_position(sentence, position_at(samples, finding["second"]))


def repeat_lines(logs, zone=None):
    """Count a phrase only across visits that the log already marked confirmed."""
    counts = {}
    order = []
    for entry in logs:
        if not str(entry["label"]).startswith("Visit "):
            continue
        phrases = []
        for frame in entry["frames"]:
            phrase = vehicle_phrase(frame["caption"])
            if phrase and phrase not in phrases:
                phrases.append(phrase)
        if len(phrases) != 1:
            continue
        phrase = phrases[0]
        if phrase not in counts:
            order.append(phrase)
            counts[phrase] = 0
        counts[phrase] += 1
    place = zone or "the gate"
    lines = []
    for phrase in order:
        count = counts[phrase]
        if count < 2:
            continue
        times = REPEAT_WORDS.get(count, f"{count} times")
        lines.append(f"{phrase.capitalize()} observed {times} at {place}.")
    return lines


def _count_phrase(count, singular):
    word = COUNT_WORDS.get(count, str(count))
    noun = singular if count == 1 else singular + "s"
    return f"{word} {noun}"


def _join_clauses(parts):
    parts = [part for part in parts if part]
    if not parts:
        return ""
    if len(parts) == 1:
        text = parts[0]
    elif len(parts) == 2:
        text = f"{parts[0]} and {parts[1]}"
    else:
        text = ", ".join(parts[:-1]) + ", and " + parts[-1]
    return text[0].upper() + text[1:] + "."


def _battery_sentence(count):
    if count == 1:
        return "Battery warned once."
    if count == 2:
        return "Battery warned twice."
    return f"Battery warned {count} times."


def replay_summary(run, now):
    """One sentence from the findings, visits, and battery samples visible at now."""
    findings = [item for item in run["findings"] if item["second"] <= now]
    warnings = [item for item in run.get("warnings") or [] if item["second"] <= now]
    frames = frames_for(run)
    logs = vehicle_log(frames, now) if frames else []
    zone = run.get("zone")
    start = run.get("start")
    labels = {
        "after_hours_alert": "after-hours person alert",
        "fence_presence": "suspicious fence presence",
        "fence_climb": "fence-climb alert",
        "alert": "sustained person alert",
        "possible_unauthorized_entry": "possible unauthorized entry",
        "daytime_presence": "daytime presence",
        "insufficient_evidence": "evidence gap",
        "brief_presence": "brief presence",
        "expected_visitor": "approved visitor",
        "unverified_presence": "unverified person",
    }
    clauses = []
    for item in findings:
        label = labels.get(item["result"])
        if label:
            clauses.append(f"one {label} at {clock_text(start, item['second'])}")
    visits = [entry for entry in logs if str(entry["label"]).startswith("Visit ")]
    if visits:
        clauses.append(_count_phrase(len(visits), "vehicle visit"))
    if logs and logs[-1]["label"] in ("Ambiguous continuation", "Observation gap"):
        clauses.append("the latest vehicle observation leaves the visit count uncertain")
    sentences = [piece for piece in (_join_clauses(clauses),) if piece]
    if warnings:
        sentences.append(_battery_sentence(len(warnings)))
    sentences.extend(repeat_lines(logs, zone))
    return " ".join(sentences) if sentences else None


def snapshot_line(run, replay_count):
    count = len(frames_for(run))
    frames = "frame" if count == 1 else "frames"
    replays = "replay" if replay_count == 1 else "replays"
    return f"{count} {frames} in this replay  /  {replay_count} {replays} stored separately in this snapshot."


def _evidence_ids(finding):
    return [row["frame_id"] for row in finding.get("evidence") or [] if row and row.get("frame_id")]


def _cited(run, item):
    sentence = finding_sentence(item, run.get("zone"), run.get("start"), run.get("position"))
    ids = ", ".join(_evidence_ids(item)) or "none"
    return f"{sentence} Evidence: {ids}. {recommendation(item)}"


def _alert_answer(run):
    alerts = [item for item in run["findings"] if item["result"] in ALERTS]
    watched = [item for item in run["findings"] if item["result"] == "fence_presence"]
    parts = [_cited(run, item) for item in alerts]
    parts.extend(f"Suspicious: {_cited(run, item)}" for item in watched)
    if not alerts:
        prefix = "No security alert in this replay."
        return prefix if not parts else prefix + " " + " ".join(parts)
    return " ".join(parts)


def _visit_answer(run):
    frames = frames_for(run)
    if not frames:
        return "No vehicle visit in this replay."
    logs = vehicle_log(frames, max(row["second"] for row in frames))
    if not logs:
        return "No vehicle visit in this replay."
    zone = run.get("zone")
    start = run.get("start")
    samples = run.get("position")
    parts = []
    for entry in logs:
        first = entry["frames"][0]
        ids = ", ".join(row["frame_id"] for row in entry["frames"])
        spotted = frame_sentence(first, zone, start, samples)
        if entry["label"] == "Ambiguous continuation":
            parts.append(f"Ambiguous continuation: {spotted} Frames {ids}. This is not counted as a return.")
        elif entry["label"] == "Observation gap":
            parts.append(f"Observation gap after frame {first['frame_id']}. The visit count is uncertain.")
        else:
            parts.append(f"{entry['label']}: {spotted} Frames {ids}.")
    parts.extend(repeat_lines(logs, zone))
    return " ".join(parts)


def _object_answer(run):
    found = {}
    for row in frames_for(run):
        for name in mentioned_subjects(row.get("caption", "")):
            found.setdefault(name, []).append(row["frame_id"])
    if not found:
        return "No listed object is captioned in this replay."
    parts = [f"{name} ({', '.join(ids)})" for name, ids in found.items()]
    return "Objects in this replay: " + "; ".join(parts) + "."


def _truck_answer(run):
    rows = [row for row in frames_for(run) if "truck" in str(row.get("caption", "")).casefold().split()]
    if not rows:
        return "No frame in this replay captions a truck."
    parts = []
    for row in rows:
        sentence = frame_sentence(row, run.get("zone"), run.get("start"), run.get("position"))
        parts.append(f"{sentence} Frame {row['frame_id']}.")
    return " ".join(parts)


def _battery_answer(run):
    last = run["events"][-1]["second"] if run["events"] else 0
    samples = [sample for sample in run.get("battery") or [] if int(sample["second"]) <= last]
    warnings = [item for item in run.get("warnings") or [] if int(item["second"]) <= last]
    if not samples and not warnings:
        return "This replay has no battery samples."
    sample_text = ", ".join(f"{sample['battery_percent']}% at {sample['second']} s" for sample in samples)
    if not warnings:
        return f"Battery samples: {sample_text}. No warning. A warning starts at 20% and rearms after a sample above 20%."
    warned = ", ".join(f"{item['percent']}% at {item['second']} s" for item in warnings)
    return f"Battery samples: {sample_text}. Warning at {warned}. {BATTERY_RECOMMENDATION}"


def _clock_to_second(start, hour, minute, second):
    origin = instant(start, 0)
    candidate = origin.replace(hour=hour, minute=minute, second=second, microsecond=0)
    if candidate < origin:
        candidate += timedelta(days=1)
    return int((candidate - origin).total_seconds())


def parse_second(text, start):
    """Return a replay second, None, or 'no-clock' when a clock is used without a fixture start."""
    clock = re.search(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b", text)
    if clock:
        if start is None:
            return "no-clock"
        hour, minute = int(clock.group(1)), int(clock.group(2))
        second = int(clock.group(3) or 0)
        if hour > 23 or minute > 59 or second > 59:
            return None
        return _clock_to_second(start, hour, minute, second)
    match = re.search(r"\b(?:seconds?|secs?)\s+(\d+)\b", text)
    if match:
        return int(match.group(1))
    match = re.search(r"\bat\s+(\d+)\b", text)
    if match:
        return int(match.group(1))
    return None


def _time_answer(run, second):
    if second == "no-clock":
        return "This replay has no fixture clock. Ask for a second, for example 'at second 4'."
    last = run["events"][-1]["second"] if run["events"] else 0
    if second < 0 or second > last:
        return f"This replay ends at {last} s and has nothing at {second} s."
    zone = run.get("zone")
    start = run.get("start")
    samples = run.get("position")
    parts = []
    frames = [event for event in run["events"] if event.get("caption") and event["second"] == second]
    for row in frames:
        sentence = frame_sentence(row, zone, start, samples)
        parts.append(f"{sentence} Frame {row['frame_id']}.")
    if not frames:
        prior = [event for event in run["events"] if event.get("caption") and event["second"] <= second]
        if prior:
            row = prior[-1]
            sentence = frame_sentence(row, zone, start, samples)
            parts.append(f"No new frame at {clock_text(start, second)}. The latest caption is still {sentence} Frame {row['frame_id']}.")
        else:
            parts.append(f"No frame has arrived by {clock_text(start, second)}.")
    status = [event for event in run["events"] if "drone_status" in event and event["second"] == second]
    for event in status:
        parts.append(f"Drone status {event['drone_status']} at {event['second']} s.")
    sample = position_at(samples, second)
    if sample and not frames:
        parts.append(f"Latest position at or before {second} s is {sample['location']}, altitude {sample['altitude_m']} m, sampled at {sample['second']} s.")
    for item in run["findings"]:
        if item["second"] == second:
            sentence = finding_sentence(item, zone, start, samples)
            ids = ", ".join(_evidence_ids(item))
            extra = f" Evidence: {ids}." if ids else ""
            parts.append(f"{sentence}{extra} {recommendation(item)}")
    return " ".join(parts) if parts else f"Nothing is indexed at {second} s."


_REFUSAL = "These captions do not establish identity or intent."
_HELP = "Ask about objects, alerts, vehicle visits, battery, or a replay second. This replay has no identity or intent labels."


def answer_question(question, run):
    text = " ".join(str(question).casefold().split())
    if not text:
        return _HELP
    if re.search(r"\b(identity|intent|who|name|driver|licen[cs]e)\b", text):
        return _REFUSAL
    if "batter" in text:
        return _battery_answer(run)
    if any(word in text for word in ("alert", "loiter", "unauthorized", "suspicious", "climb")):
        return _alert_answer(run)
    if any(word in text for word in ("visit", "twice", "entered", "vehicle")):
        return _visit_answer(run)
    second = parse_second(text, run.get("start"))
    if second is not None and any(cue in text for cue in ("second", "time", "visible", "happen", "during", "clock", ":")):
        return _time_answer(run, second)
    if "truck" in text:
        return _truck_answer(run)
    if any(word in text for word in ("object", "seen", "spotted", "video")):
        return _object_answer(run)
    if second is not None:
        return _time_answer(run, second)
    return _HELP
