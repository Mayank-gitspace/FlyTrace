# FlyTrace evaluation prototype

## Feature specification

FlyTrace helps a property owner review a fictional drone patrol, distinguish observations from alerts, and inspect the evidence behind each finding.

1. Replay authored frame captions and synthetic telemetry in timestamp order, showing the site clock and vehicle visits.
2. Raise security and safety findings only when their rules have enough evidence, and show a human-facing next step.
3. Store frames in a searchable SQLite index and resolve findings to the exact records in the selected replay.

## Architecture and assumptions

	authored captions + synthetic telemetry + fictional gate records
	  -> ordered replay and frame-ID deduplication
	  -> deterministic rules + per-replay SQLite index
	  -> Streamlit timeline, evidence, search and Analyst

Python keeps decisions testable; SQLite stores and filters timestamped observations; Streamlit displays the replay. Telemetry is matched at or before the current observation. Fictional local times do not model daylight-saving transitions. Text captions are controlled inputs, not the output of a camera detector. Vehicle visits measure occupancy; repeated captions cannot establish identity.

## Verified synthetic behavior

- **Gate dwell:** Six observed seconds with no interval greater than three seconds trigger one after-hours alert (22:00 inclusive to 06:00 exclusive). N0, N1 and N2 support the midnight alert; the same observations at noon do not raise it.
- **Vehicle observations:** The van frames at 8 and 10 s are one visit. A clear gate precedes a car at 12 s; a truck at 17 s follows an ambiguous gap. Truck-only search returns the original frame at 17 s.
- **Access:** Gate, frame ID and second must match the decision record. A matched approval records an expected visitor. Missing records remain unverified. A restricted crossing plus a matching denial supports possible unauthorized entry. Review the crossing frame and gate record before drawing a conclusion.
- **Safety:** A telemetry reading at or below 20% starts a low-battery episode; recovery above 20% rearms it. Warnings at 4 and 14 s do not depend on new captions.
- **Analyst:** The deterministic Analyst produces a recap and answers supported follow-up questions from records up to the playhead. It does not use an LLM or control a drone.

## Dropout comparison

Three fixed cases cover continuous presence, observed departure and brief presence. Both rules see identical inputs within each condition. Dropout removes the middle observation before scoring; the complete fictional scene determines the reference labels. Delay is measured only on true detections.

| Input | Rule | False alerts | Misses | Mean delay |
|---|---|---:|---:|---|
| Complete | Basic timer | 0 | 0 | 0 s |
| Complete | Gap-aware | 0 | 0 | 0 s |
| Dropout | Basic timer | 1 | 0 | 0 s |
| Dropout | Gap-aware | 0 | 1 | No true detections |

The gap-aware rule avoided one false alert but missed one genuine synthetic episode. These three cases show a trade-off; they do not estimate field accuracy.

## Testing and AI-assisted process

Codex helped build the replay, rules and dashboard. ChatGPT Work independently tested person captions at 0, 3 and 6 s and reproduced a missed alert in the original cart-only rule. The builder corrected the rule and added a regression for all three evidence IDs. Grok helped with the later reviewer-facing iteration. Run the suite with python -B -m unittest discover -v against the submitted revision; retain the result alongside the final walkthrough.

## Limitations and next steps

The app uses synthetic inputs only. It does not infer identity or intent from appearance, analyze images, or actuate real equipment. For more sites, process alerts separately from archival indexing and partition replay data by site. A future vision adapter could turn permitted footage into timestamped observations and be evaluated separately. Live vision and fleet-scale performance have not been tested.
