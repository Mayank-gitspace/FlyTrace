"""Streamlit bridge for the local HTML reviewer console."""
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
import streamlit.components.v1 as components

from analyst import speak
from dashboard import prepare
from evaluation import vehicle_log
from frame_index import search_frames
from narration import (
    ALERTS, BATTERY_RECOMMENDATION, REASONS, clock_text, finding_sentence,
    frame_sentence, mentioned_subjects, place_for_caption, recommendation,
    replay_summary,
)
from preview_support import ZONES, STATUSES, custom_run, metrics, summary, verify_fixture
from review_tools import comparison
from rules import MAX_GAP

view = components.declare_component("flytrace_console", path=str(Path(__file__).with_name("console_ui")))


def packet(db, key, run):
    rows = search_frames(db, key)
    zone, start, position = run.get("zone"), run.get("start"), run.get("position")
    for row in rows:
        row.update(zone=place_for_caption(row["caption"], zone), tags=mentioned_subjects(row["caption"]),
                   sentence=frame_sentence(row, zone, start, position))
    end = run["events"][-1]["second"]
    findings = [dict(f, title=finding_sentence(f, zone, start, position), why=REASONS[f["result"]],
                     action=recommendation(f), alert=f["result"] in ALERTS) for f in run["findings"]]
    moments = {0, end}
    moments.update(row["second"] for row in rows)
    moments.update(item["second"] for item in findings)
    moments.update(item["second"] for item in run.get("warnings") or [])
    stats = {t: metrics(rows, findings, t) for t in moments}
    holding = "The summary appears when a finding, vehicle visit, or battery warning is on the clock."
    warnings = [dict(item, text=f"Battery at {item['percent']}% at {item['second']} s. {BATTERY_RECOMMENDATION}")
                for item in run.get("warnings") or []]
    visits = []
    for entry in vehicle_log(rows, end):
        first = int(entry["frames"][0]["second"])
        ready = first + MAX_GAP + 1 if entry["label"] == "Observation gap" else first
        visits.append(dict(entry, ready=ready))
    return dict(label=run["label"], frames=rows, findings=findings, duration=end, stats=stats,
                summaries={t: summary(values)[1] for t, values in stats.items()},
                story={t: replay_summary(run, t) or holding for t in moments},
                clock0=clock_text(start, 0), telemetry=[r for r in run["events"] if "drone_status" in r],
                position=position or [], battery=run.get("battery", []), warnings=warnings,
                visits=visits, custom=key in ZONES)


def scored(dropout):
    rows = []
    for row in comparison(dropout):
        rows.append(dict(row, delay="none" if row["delay"] is None else f"{row['delay']} s"))
    return rows


def review_checks(packets, dropout):
    night = next(item for item in packets.values() if item["label"].startswith("Midnight"))
    end = max(night["story"])
    gate = next((f for f in night["findings"] if f.get("result") == "after_hours_alert"), None)
    ids = [row["frame_id"] for row in (gate["evidence"] if gate else []) if row]
    return [
        {"name": "Bundled midnight evidence check", "pass": verify_fixture()},
        {"name": "Truck frame stays in the midnight index",
         "pass": any("truck" in row["caption"].casefold() for row in night["frames"])},
        {"name": "Van is counted twice only after a clear frame", "pass": "Van observed twice" in night["story"][end]},
        {"name": "Dropout withholds the span that lost its middle frame" if dropout else "Midnight alert cites N0, N1, and N2",
         "pass": ids == [] if dropout else ids == ["N0", "N1", "N2"]},
    ]


def main():
    st.set_page_config(page_title="FlyTrace | Drone Security Analyst", layout="wide", initial_sidebar_state="collapsed")
    st.html("<style>header[data-testid=stHeader]{display:none}.stMainBlockContainer{max-width:none;padding:0!important}iframe{border:0}</style>")
    state = st.session_state
    if "console_directory" not in state:
        state.console_directory = TemporaryDirectory(prefix="flytrace-console-")
        state.dropout = False
        state.console_entries = {}
        state.console_reply = {}
        state.console_runs = {}
        state.console_packets = {}
        reload_fixtures(state)
    reply = state.console_reply
    midnight = next(key for key, (_, run) in state.console_runs.items() if run.get("period") == "midnight")
    event = view(runs=state.console_packets, reply=reply, zones=ZONES, statuses=STATUSES,
                 default_key=midnight, dropout=state.dropout, comparison=scored(state.dropout),
                 key="console", default=None)
    if not event or event.get("id") == reply.get("id"):
        return
    key = event.get("key") or ""
    if event["action"] == "dropout":
        previous = key if key in state.console_runs else ""
        label = state.console_runs[previous][1].get("label", "") if previous else ""
        state.dropout = bool(event.get("on"))
        reload_fixtures(state)
        if previous and previous in state.console_runs:
            selected = previous
            end = state.console_runs[selected][1]["events"][-1]["second"]
            second = max(0, min(int(event.get("second") or 0), end))
        else:
            selected = next((name for name, (_, run) in state.console_runs.items() if run.get("label") == label), None)
            if not selected:
                selected = next(name for name, (_, run) in state.console_runs.items() if run.get("period") == "midnight")
            second = 0
        state.console_reply = dict(id=event["id"], action="dropout", key=selected, second=second, selected=selected)
        st.rerun()
        return
    if key not in state.console_runs:
        state.console_reply = dict(id=event["id"], action=event["action"], key=key, second=0,
                                   text="That replay is no longer loaded.")
        st.rerun()
        return
    db, run = state.console_runs[key]
    now = max(0, min(int(event["second"]), run["events"][-1]["second"]))
    result = dict(id=event["id"], action=event["action"], key=key, second=now)
    if event["action"] == "tests":
        result["checks"] = review_checks(state.console_packets, state.dropout)
    elif event["action"] == "ask":
        spoken = speak(run, now, str(event.get("question", ""))[:240])
        result.update(text=spoken["text"], note=spoken["note"])
    elif event["action"] == "model":
        counts = metrics(state.console_packets[key]["frames"], run["findings"], now)
        result["source"], result["text"] = summary(counts, True, key in ZONES)
    elif event["action"] == "inject":
        zone = event["zone"]
        rows = state.console_entries.get(zone, []) + [(event["time"], event["caption"], event["status"])]
        try:
            db, custom = custom_run(Path(state.console_directory.name), zone, rows)
        except ValueError as exc:
            result["text"] = str(exc)
        else:
            state.console_runs[zone] = (db, custom)
            state.console_entries[zone] = rows
            state.console_packets[zone] = packet(db, zone, custom)
            result.update(selected=zone, second=event["time"], text="Indexed session frame C" + str(len(rows)) + ".")
    state.console_reply = result
    st.rerun()


def reload_fixtures(state):
    folder = Path(state.console_directory.name)
    db, runs = prepare(folder, state.dropout)
    fresh = {key: (db, run) for key, run in runs.items()}
    for zone in state.console_entries:
        if zone in state.console_runs:
            fresh[zone] = state.console_runs[zone]
    state.console_runs = fresh
    state.console_packets = {key: packet(database, key, run) for key, (database, run) in fresh.items()}
