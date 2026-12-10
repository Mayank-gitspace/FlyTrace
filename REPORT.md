# FlyTrace evaluation prototype

An evaluator can replay the same fictional observations, inspect why a finding appeared, and trace every supporting caption to an indexed frame.

## Three requirements

1. Show the fixture's local clock. The after-hours interval starts at 22:00 inclusive and ends at 06:00 exclusive the next morning. Midnight belongs to the same shift. Six observed seconds trigger one gate alert when successive person observations are at most three seconds apart. Starting a new shift resets the evidence window.
2. Log captioned vehicle occupancy at fictional Juniper Gate. Consecutive vehicle frames coalesce. A clear gate followed by a vehicle opens a second visit. A gap longer than three seconds makes continuity ambiguous. A visit counts zone occupancy; a caption cannot establish vehicle identity.
3. Resolve findings and log entries to the selected snapshot's SQLite frame records. Playback reveals evidence through the current second. Full-replay search explicitly includes future frames.

## Data flow

Fixture clock metadata + caption CSV + fictional telemetry CSV → timestamp ordering and frame-ID deduplication → private per-launch snapshot. The Python rule engine derives gate findings. SQLite indexes original frames and tags by replay ID. Streamlit uses the playback clock to reveal findings, fetch their evidence, and summarize vehicle observations separately.

## Evaluation

Daytime and midnight use identical frames. At noon the six-second dwell is logged as daytime presence. With the 23:59:54 start, N0, N1 and N2 support one midnight alert. The captions name a van at seconds 8 and 10, a clear gate at 11, a car at 12 and a truck at 17. The final observation leaves the visit count ambiguous. Only attributes explicitly present in the original caption are displayed.

The gap fixture has person frames at seconds 0 and 6. The naive first-to-last elapsed-time check reaches six seconds. The gap-aware evaluation records insufficient evidence at second 4 and emits zero alerts. This synthetic counterexample demonstrates a specific failure mode; it provides no estimate of error rates on other data.

## Review and limits

Independent review replayed person captions at seconds 0, 3 and 6 and found that the original cart-only rule missed the alert. The coding session corrected the grammar and fixtures and added a regression asserting all three supporting IDs and timestamps. The evaluation tests additionally cover shift boundaries, a daytime non-alert, midnight evidence, confirmed vehicle re-entry and an ambiguous gap. Run the suite from the checkout with `.\.venv\Scripts\python.exe -B -m unittest -v`.

The clock uses fictional local dates without time zones or daylight-saving transitions. Inputs use a controlled caption vocabulary and a single named zone. Vehicle logs describe observations and cannot identify a returning vehicle. Use the README's loopback launch command for local review. Any later hosted version requires a separate hosting decision, access controls and a review of dataset scope before changing the binding.



## Final local evaluation

The supported UI is Streamlit. The pixel gate diagram visualizes synthetic captions and replay time. Evidence buttons pause at the cited frame or telemetry sample. Truck-only search retains inclusive time bounds. The evaluation replay's battery crosses the inclusive 20% limit at 4 s and again at 14 s after recovery. Its warnings depend only on synthetic power samples.

Three fixed cases represent continuous presence, observed departure and brief presence. Labels describe the complete fictional scene. Dropout removes the middle frame before either rule sees it. Each case has at most one reference alert. Delay is measured from its labeled timestamp for true detections only.

| Input | Rule | False alerts | Misses | Mean delay |
|---|---|---:|---:|---|
| Complete | Basic timer | 0 | 0 | 0 s |
| Complete | Gap-aware | 0 | 0 | 0 s |
| Dropout | Basic timer | 1 | 0 | 0 s |
| Dropout | Gap-aware | 0 | 1 | No true detections |

The suite passed 14 tests. In a desktop browser the alert evidence jumped to N1 at 3 s. Truck-only search returned V5 and opened its original caption at 17 s. A second session began at zero with dropout off while the first showed dropout comparison results. At a 390-pixel viewport the document fit the width and alert evidence remained accessible. These three synthetic cases demonstrate the cost of unavailable evidence; they cannot establish field accuracy. External deployment and optional AI summaries remain outside the implemented prototype.

The fictional access replay pairs decisions by gate, frame ID and simulated second. It logs expected visits and unverified presence, and flags a possible unauthorized crossing only with an explicit matched denial. The separate midnight replay evaluates observed dwell. Vehicle coverage includes captioned cars, vans and trucks.
