"""Session-only fixture processing and opt-in aggregate narration for the local preview."""
import csv
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from frame_index import get_frame, index_replay, normalize, search_frames
from ingestion import timeline
from narration import ALERTS, mentioned_subjects
from rules import fence_findings, fence_presence_findings, replay

ZONES = ("Juniper Gate", "Orchard Gate")
STATUSES = ("", "simulated hover", "simulated idle")


def metrics(frames, findings, now):
    visible = [f for f in frames if f["second"] <= now]
    types = {normalize(name) for f in visible for name in mentioned_subjects(f["caption"])}
    captions = [" ".join(f["caption"].lower().split()) for f in visible if mentioned_subjects(f["caption"])]
    return (len(visible), len(types), sum(f["result"] in ALERTS and f["second"] <= now for f in findings),
            len(captions) - len(set(captions)))


def summary(counts, model=False, custom=False):
    n, kinds, alerts, repeats = counts
    def quantity(count, noun):
        return f"{count} {noun}" + ("" if count == 1 else "s")
    fallback = (f"The replay shows {quantity(n, 'indexed frame')}, {quantity(kinds, 'object type')}, "
                f"{quantity(alerts, 'gate alert')} and {quantity(repeats, 'repeated object caption')}.")
    token = os.getenv("OPENAI_API_KEY") if model and not custom else None
    if not token:
        return "Deterministic summary", fallback
    body = {"model": "gpt-4o-mini", "messages": [
        {"role": "system", "content": "Summarize the four synthetic replay counts in exactly one short factual sentence. Repeated captions never establish identity."},
        {"role": "user", "content": fallback}]}
    request = Request("https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode(),
                      headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
    try:
        with urlopen(request, timeout=8) as response:
            answer = json.load(response)["choices"][0]["message"]["content"].strip()
        if not answer or len(answer) > 500:
            raise ValueError("Invalid summary")
        return "Model-generated summary", answer
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return "Deterministic summary (model unavailable)", fallback


def custom_run(folder, zone, rows):
    if zone not in ZONES or not 1 <= len(rows) <= 100:
        raise ValueError("Choose a fictional gate and enter up to 100 frames per gate.")
    frames, telemetry = [], []
    for idx, (second, caption, status) in enumerate(rows, 1):
        if type(second) is not int or not 0 <= second <= 3600 or status not in STATUSES:
            raise ValueError("Choose a time from 0 to 3600 seconds and a listed telemetry status.")
        if not caption.strip() or len(caption) > 140 or not caption.isprintable():
            raise ValueError("Enter a printable fictional caption of 1 to 140 characters.")
        frames.append((second, f"C{idx}", caption.strip()))
        if status:
            telemetry.append((second, status))
    for filename, headers, data in [("input.csv", ("second","frame_id","caption"), frames),
                                    ("samples.csv", ("second","drone_status"), telemetry)]:
        with (folder / filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            writer.writerows(data)
    db = folder / "custom.sqlite"
    inputs = (folder / "input.csv", folder / "samples.csv")
    index_replay(db, zone, *inputs)
    events = timeline(*inputs)
    findings = replay(events) + fence_presence_findings(events) + fence_findings(events)
    for item in findings:
        item["evidence"] = [get_frame(db, zone, f["frame_id"]) for f in item["evidence"]]
    return db, dict(label="Session / " + zone, zone=zone, events=events, findings=findings,
                    frames=search_frames(db, zone))


def verify_fixture():
    from tempfile import TemporaryDirectory
    from dashboard import prepare
    with TemporaryDirectory() as folder:
        _, runs = prepare(Path(folder))
        selected = next(r for r in runs.values() if r.get("period") == "midnight")
        alerts = [f for f in selected["findings"] if f["result"] == "after_hours_alert"]
        return len(alerts) == 1 and alerts[0]["second"] == 6 and [
            f["frame_id"] for f in alerts[0]["evidence"]] == ["N0", "N1", "N2"]
