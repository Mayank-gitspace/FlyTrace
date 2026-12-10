"""Local reviewer console for the fictional FlyTrace replays."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import streamlit as st

from analyst import speak
from dashboard import prepare
from evaluation import instant, vehicle_log
from frame_index import search_frames
from narration import (
    BATTERY_RECOMMENDATION, REASONS, finding_sentence, frame_sentence,
    recommendation, repeat_lines, replay_summary, snapshot_line,
)
from review_tools import truck_frames, comparison
from PIL import Image, ImageDraw


@st.cache_resource
def snapshots(dropout):
    directory = TemporaryDirectory(prefix="flytrace-review-")
    database, runs = prepare(Path(directory.name), dropout)
    return directory, database, runs


def reset():
    st.session_state.base = 0
    st.session_state.origin = None
    st.session_state.focus = None
    st.session_state.analyst_reply = None


def play():
    st.session_state.origin = monotonic()


def elapsed():
    base = st.session_state.base
    if st.session_state.origin is not None:
        base += monotonic() - st.session_state.origin
    return min(base, duration)


def pause():
    st.session_state.base = elapsed()
    st.session_state.origin = None


def run_demo():
    st.session_state.scenario = demo
    reset()
    play()


def jump(second, frame_id=None):
    st.session_state.base = second
    st.session_state.origin = None
    st.session_state.focus = frame_id
    st.session_state.page = "Replay review"


def pixel_map(second, frame):
    image = Image.new("RGB", (144, 66), "#caecae")
    draw = ImageDraw.Draw(image)
    for x in range(2, 144, 8):
        for y in range(2, 66, 8):
            draw.point((x,y), fill="#92c68c")
    draw.rectangle((0,30,143,43), fill="#8fa6af")
    for x in range(0,144,12):
        draw.rectangle((x,36,x+5,37),fill="#fff3b9")
    for x,y in [(9,8),(24,10),(105,6),(120,12),(16,50),(36,47),(113,50)]:
        draw.rectangle((x,y,x+8,y+7), fill="#317451")
        draw.rectangle((x+2,y-2,x+6,y+1), fill="#65ac59")
    draw.rectangle((54,18,59,44),fill="#f3bd47")
    draw.rectangle((83,18,88,44),fill="#f3bd47")
    draw.rectangle((54,17,88,21),fill="#27694f")
    if frame and second-frame["second"] <= 3 and frame["caption"] != "gate clear":
        color = "#ffba76" if frame["caption"] == "person at gate" else "#89b7db"
        if frame["caption"] != "obscured":
            draw.rectangle((66,29,76,34),fill=color)
    draw.rectangle((4+second%12,59,8+second%12,61),fill="#18869a")
    for x, dx in ((2, 1), (141, -1)):
        for y, dy in ((2, 1), (63, -1)):
            draw.line([(x + 6*dx, y), (x, y), (x, y + 5*dy)], fill="#20392d", width=2)
    return image.resize((576,264), Image.Resampling.NEAREST)


def citation(row):
    st.markdown(f"{row['frame_id']}  /  {row['second']} s  /  {row['caption']}")


def show_finding(item, token):
    heading = finding_sentence(item, run.get("zone"), run.get("start"), run.get("position"))
    if item["result"] in ("alert", "after_hours_alert", "possible_unauthorized_entry"):
        st.warning(heading)
    else:
        st.markdown(f"**{heading}**")
    st.caption(recommendation(item))
    anchor = next((r["frame_id"] for r in item["evidence"] if r and r["second"] == item["second"]), None)
    st.button(f"Jump to finding / {anchor or item['second']}", key=f"event-{token}",
              on_click=jump, args=(item["second"], anchor))
    with st.expander(f"View evidence  /  {item['second']} s"):
        st.write(REASONS[item["result"]])
        for record in item.get("records", []):
            st.write(f"Record {record['record_id']} at {record['second']} s / {record['gate']} / {record['decision']}")
        for row in item["evidence"]:
            if not row:
                continue
            citation(row)
            st.button(f"Jump to {row['frame_id']}", key=f"finding-{token}-{row['frame_id']}",
                      on_click=jump, args=(row["second"], row["frame_id"]))
        if not item["evidence"]:
            st.caption("No supporting person frame in this interval.")


st.set_page_config(page_title="FlyTrace | Replay review", layout="wide")
st.html("""<style>
.stButton button, [data-testid=stExpander], [data-testid=stAlert], [data-testid=stImage] img {
  border-radius: 0 !important;
  box-shadow: 4px 4px 0 #111111 !important;
}
.stButton button[kind=primary] { background:#ffd000; color:#111111; }
</style>""")
title_col, nav_col = st.columns([1, 2], vertical_alignment="center")
title_col.title("FlyTrace")
page = nav_col.segmented_control(
    "View",
    ["Replay review", "Frame Search", "Rule comparison"],
    default="Replay review",
    key="page",
)
if page is None:
    page = "Replay review"
scenario_col, dropout_col, demo_col = st.columns([2.2, 1.2, 1])
dropout = dropout_col.toggle(
    "Frame dropout",
    key="dropout",
    on_change=reset,
    help="In the two evaluation replays, omit caption frames from seconds 2 through 4. Telemetry continues.",
)
directory, database, runs = snapshots(dropout)
demo = next(k for k, r in runs.items() if r.get("period") == "midnight")
if "base" not in st.session_state:
    reset()
key = scenario_col.selectbox(
    "Scenario",
    list(runs),
    index=list(runs).index(demo),
    key="scenario",
    format_func=lambda k: runs[k]["label"],
    on_change=reset,
)
if page == "Replay review":
    demo_col.button("Run demo", type="primary", on_click=run_demo, help="Start the midnight gate replay from the beginning.")
run = runs[key]
duration = run["events"][-1]["second"]
st.caption(snapshot_line(run, len(runs)))


@st.fragment(run_every=0.5)
def playback():
    now = int(elapsed())
    if now == duration and st.session_state.origin is not None:
        pause()
    playing = st.session_state.origin is not None
    toggle, rewind, clock = st.columns([1, 1, 3])
    toggle.button("Pause" if playing else "Play", on_click=pause if playing else play,
                  disabled=now == duration)
    rewind.button("Reset", on_click=reset)
    stamp = instant(run["start"], now).strftime("%H:%M:%S") if "start" in run else "Replay"
    clock.progress(now / duration, text=f"{stamp}  /  {now} / {duration} s")
    timeline_panel, scene = st.columns([1.15, 1])
    seen = [event for event in run["events"] if event["second"] <= now]
    with scene:
        st.subheader("Current scene")
        if "zone" in run:
            st.caption(run["zone"] + "  /  " + str(instant(run["start"], now).date()))
        frame = next((e for e in reversed(seen) if "caption" in e), None)
        selected = st.session_state.get("focus")
        if selected:
            frame = next((e for e in seen if e.get("frame_id") == selected and e["second"] == now), frame)
        alerts = [f for f in run["findings"] if f["result"] in
                  ("alert", "after_hours_alert", "possible_unauthorized_entry") and f["second"] <= now]
        picture = pixel_map(now, frame)
        if alerts:
            last = alerts[-1]
            badge_text = finding_sentence(last, run.get("zone"), run.get("start"))
            badge = ImageDraw.Draw(picture)
            badge.rectangle((12, 8, 564, 40), fill="#ffdf93", outline="#233529", width=3)
            badge.text((20, 14), badge_text, fill="#17291f", font_size=16)
        gate_alt = "Schematic of the fictional gate with an alert badge." if alerts else "Schematic of the fictional gate."
        st.image(picture, width="stretch", alt=gate_alt)
        if alerts:
            with st.expander("Inspect map alert"):
                st.markdown(f"**{finding_sentence(last, run.get('zone'), run.get('start'), run.get('position'))}**")
                st.caption(recommendation(last))
                st.write(REASONS[last["result"]])
                for row in last["evidence"]:
                    if not row:
                        continue
                    citation(row)
                for record in last.get("records", []):
                    st.write(record["record_id"], record["gate"], record["decision"])
        if frame:
            st.write(frame_sentence(frame, run.get("zone"), run.get("start"), run.get("position")))
            st.caption(f"Frame {frame['frame_id']}  /  observed at {frame['second']} s")
        else:
            st.caption("Waiting for the first frame.")
        sample = next((e for e in reversed(seen) if "drone_status" in e), None)
        fix = next((p for p in reversed(run.get("position") or []) if p["second"] <= now), None)
        power = [b for b in run.get("battery", []) if b["second"] <= now]
        status = sample["drone_status"] if sample else "awaiting status"
        place = f"{fix['location']}, {fix['altitude_m']} m" if fix else "awaiting position"
        charge = f"{power[-1]['battery_percent']}%" if power else "no battery sample"
        st.caption(f"{status}  /  {place}  /  battery {charge}")
        for warning in run.get("warnings", []):
            if warning["second"] <= now:
                t = warning["second"]
                st.button(
                    f"Battery at {warning['percent']}% at {t} s. {BATTERY_RECOMMENDATION}",
                    key=f"power-{t}", on_click=jump, args=(t,))
    with timeline_panel:
        st.subheader("Replay summary")
        summary = replay_summary(run, now)
        st.write(summary or "The summary appears when a finding, vehicle visit, or battery warning is on the clock.")
        st.subheader("Gate timeline")
        findings = [f for f in run["findings"] if f["second"] <= now]
        if not findings:
            st.caption("Waiting for a gate finding. Play the replay to advance the clock.")
        else:
            show_finding(findings[-1], "latest")
            earlier = findings[:-1]
            if earlier:
                with st.expander(f"Earlier findings ({len(earlier)})"):
                    for item in reversed(earlier):
                        show_finding(item, f"earlier-{item['second']}-{item['result']}")
        if "frames" in run:
            st.subheader("Vehicle log")
            logs = vehicle_log(run["frames"], now)
            if not logs:
                st.caption("Vehicle observations will appear here when the replay reaches them.")
            for line in repeat_lines(logs, run.get("zone")):
                st.markdown(f"**{line}**")
            for entry in logs:
                first = entry["frames"][0]
                title = frame_sentence(first, run.get("zone"), run.get("start"), run.get("position"))
                with st.expander(f"{entry['label']}: {title}"):
                    if entry["departure"]:
                        st.caption("The gate was observed clear before this visit.")
                        citation(entry["departure"])
                    if entry["label"] in ("Ambiguous continuation", "Observation gap"):
                        st.caption("Missing observations leave the visit count uncertain. This is not counted as a return.")
                    for row in entry["frames"]:
                        citation(row)


if page == "Replay review":
    playback()
    st.subheader("Analyst")
    st.caption("The rules raise every alert as frames arrive. The analyst reads those findings and the frames through the current second. It uses the simulated records only.")
    question = st.text_input(
        "Question",
        placeholder="What objects were in the video?",
        key="question",
    )
    st.caption("Leave the question empty for a summary.  /  Which alerts fired?  /  How many vehicle visits?  /  What did the battery do?")
    if st.button("Ask the analyst", key="ask"):
        st.session_state.analyst_reply = speak(run, int(elapsed()), question)
    reply = st.session_state.get("analyst_reply")
    if reply:
        st.write(reply["text"])
        st.caption(reply["note"])
elif page == "Frame Search":
    st.subheader("Frame Search")
    st.caption(f"{run['label']}  /  Entire replay, including frames beyond the playback clock.")
    left, right = st.columns(2)
    start = left.number_input("From second", 0, duration, 0)
    end = right.number_input("Through second", 0, duration, duration)
    tag = st.selectbox("Object type", ["All objects", "person", "vehicle", "Truck only", "cart"])
    if start > end:
        st.warning("Choose an end time at or after the start.")
    else:
        rows = (truck_frames(database, key, start, end) if tag == "Truck only" else
                search_frames(database, key, start, end, None if tag == "All objects" else tag))
        st.caption(f"{len(rows)} matching frames" if rows else "No matching frames. Widen the time range or change the object.")
        for row in rows:
            citation(row)

            st.button(f"Open {row['frame_id']} in replay", key=f"search-{row['frame_id']}",
                      on_click=jump, args=(row["second"],row["frame_id"]))
else:
    st.subheader("Locked-case rule comparison")
    st.caption("Three labeled scenarios. Delay is measured in seconds for true detections only.")
    scored = comparison(dropout)
    for name in ("Basic timer", "Gap-aware"):
        scores = [r for r in scored if r["rule"] == name]
        delays = [r["delay"] for r in scores if r["delay"] is not None]
        st.markdown(f"**{name}**")
        delay = f"{sum(delays)/len(delays):g} s" if delays else "no true detections"
        st.write(f"False alerts: {sum(r['false_alert'] for r in scores)}  /  Misses: {sum(r['miss'] for r in scores)}  /  Mean delay: {delay}")
    st.table({
        "Case": [row["case"] for row in scored],
        "Rule": [row["rule"] for row in scored],
        "False alerts": [row["false_alert"] for row in scored],
        "Misses": [row["miss"] for row in scored],
        "Delay (s)": ["none" if row["delay"] is None else f"{row['delay']} s" for row in scored],
    }, alt="Basic timer and gap-aware scores for continuous presence, observed departure, and brief presence.")
