# FlyTrace offline replay

From this directory run `python flytrace.py examples/sustained.csv examples/telemetry.csv`. Substitute `brief.csv` or `gap.csv` for other runs. Run `python -m unittest -v` for the executable expectations in test_replay.py. Python 3 standard library only.

CSV seconds are nonnegative integers on a fictional clock. Replay sorts both inputs, preserving file order within ties and processing frames before telemetry at the same second. Each row advances simulated time immediately. The JSON timeline includes fictional drone status. Only the exact captions `person at gate` and `gate clear` provide gate observations. Other text and telemetry advance time without providing gate evidence.

Presence spanning at least six seconds alerts once per episode. Up to three seconds between observed frames is allowed, including exactly three. At the first event more than three seconds after the last observation (or replay start before any observation), the engine emits insufficient_evidence and resets the episode before evaluating that event. A clear frame ends the episode. A shorter run ending at clear or replay end produces brief_presence with its observed frames. Replay ends at the final input timestamp without extrapolation. Exact duplicate frames are ignored. Inconsistent reuse of an ID rejects the input.

## Offline SQLite frame search

Run from the FlyTrace directory using Python 3. On MAYANK the bundled interpreter is available at the path below.

```powershell
$py = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $py -B frame_index.py demo.sqlite index vehicles examples/vehicles.csv examples/telemetry.csv
& $py -B frame_index.py demo.sqlite search vehicles --start 3 --end 6 --object vehicle
& $py -B frame_index.py demo.sqlite index sustained examples/sustained.csv examples/telemetry.csv
& $py -B frame_index.py demo.sqlite get sustained S1
& $py -B -m unittest -v
```

Indexing replaces the named replay in a transaction. Use a distinct replay ID to preserve each historical version and keep its alert evidence resolvable. Exact duplicate input frames collapse. Conflicting copies of one ID within a replay reject the import and preserve the previous data. Different replays may reuse IDs. A header-only frame stream replaces the replay with zero frames. Missing required CSV fields are errors.

Each frame retains its original caption. The index accepts fictional captions of the form `person at gate`, `car at gate`, or `person and van at gate`. Subjects are person, vehicle, car, truck, van and cart. Case and whitespace are normalized, and car, truck and van map to vehicle. Other captions have an empty tag list. Tags describe text only. Telemetry context uses the most recent status at or before the frame timestamp, including the last telemetry row at a tied timestamp. Both context fields are null before the first sample or with header-only telemetry. The recorded sample time exposes its age.

## Streamlit replay dashboard

Run these PowerShell commands from FlyTrace. The first two set up the project-local environment on a fresh checkout.

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\python.exe -B -m streamlit run streamlit_app.py
```

Open http://127.0.0.1:8766/ on MAYANK and choose **Run demo**. The project configuration selects loopback, disables usage reporting and sets the dark theme. Ctrl+C stops the process. The replay and index CLIs above remain available separately.

The map depicts a fictional gate. Its symbol follows the last usable caption and expires after three seconds. Select a finding, its evidence frame, or a search result to pause at its timestamp. Frame Search covers the full selected replay. Truck only narrows indexed vehicle captions to those explicitly naming a truck and retains both inclusive time limits.

In the evaluation replays, a synthetic battery sample at or below 20% starts a warning episode. A sample above 20% rearms it. Missing frames supply no power evidence. The dropout switch omits frames at seconds 2 through 4 inclusive before indexing and running the rules. Each input variant has a distinct snapshot and replay ID. Each browser session controls its own clock and selection.

Rule comparison scores the same three locked labels with complete or reduced input. See REPORT.md for measurements and limitations. Run the tests with `.\.venv\Scripts\python.exe -B -m unittest -v`. To create a local source-only archive, run `.\.venv\Scripts\python.exe -B package_source.py FlyTrace-source.zip` with a new destination filename. The archive includes source, fixtures, tests, docs and the app config. Runtime databases, virtual environments and caches are excluded by construction.

### Visitor and gate decisions

Choose **Visitor and gate decisions** and press Play. A1 at 2 s matches approval AP-01. At 4 s A2 has unverified status while A3 shows a restricted crossing paired with denial DN-02. A4 at 6 s has no matching record and stays unverified. Battery warnings use telemetry independently. Frame Search resolves each caption in the selected replay. These authored captions and records provide no identity or intent recognition.
