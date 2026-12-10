# FlyTrace

FlyTrace replays a fictional drone patrol so reviewers can see which findings were raised, why they fired, and which original frames or telemetry support them. It uses authored captions and synthetic data, not live footage or pixel-level detection.

## Run locally

Use Python 3.12. In PowerShell from a fresh checkout:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m unittest discover -v
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.port 8768
```

Open the Local URL printed by Streamlit. On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` in the remaining commands.

## Reviewer walkthrough

1. **Run demo** starts the midnight replay in the light dashboard. Open **Inspect map alert** or **View evidence** to see the source captions, reason and suggested next step.
2. Choose **Visitor and gate decisions** for approved, unverified and possible unauthorized access. These are fictional records; the app does not infer identity or intent.
3. Toggle **Frame dropout** and open **Rule comparison** to compare the basic timer and gap-aware rule. Synthetic low-battery warnings use telemetry independently of frames.
4. In **Frame Search**, choose **Truck only** or apply inclusive time bounds. Search covers the whole replay; results jump to their source frames.
5. In **Analyst**, leave the question blank for a recap or ask which objects were seen or which alerts fired. The answers are rule-based, use records through the playhead and need no model API key.

## CLI and hosting

- Replay: `python flytrace.py examples/sustained.csv examples/telemetry.csv`.
- Index: `python frame_index.py demo.sqlite index vehicles examples/vehicles.csv examples/telemetry.csv`.
- Search: `python frame_index.py demo.sqlite search vehicles --start 3 --end 6 --object vehicle`.

Identical frame duplicates are ignored. Conflicting reuse of a frame ID within a replay is rejected. Keep distinct replay IDs to preserve historical citations. Telemetry is joined at or before each frame.

`streamlit_app.py` is the hosted entry point. `requirements.txt` pins dependencies and `render.yaml` provides an optional Render configuration. Deploy only the code and synthetic fixtures, not secrets, local databases or private assignment materials. See [REPORT.md](REPORT.md) for design, test evidence and limitations.
