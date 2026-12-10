"""Classify gate observations using integer simulated seconds."""
DWELL = 6
MAX_GAP = 3


def replay(events):
    findings = []
    evidence = []
    last_observed = None
    gap_reported = False
    alerted = False
    for event in events:
        now = event["second"]
        if last_observed is None:
            last_observed = now
        if now - last_observed > MAX_GAP and not gap_reported:
            findings.append(dict(result="insufficient_evidence", second=now,
                                 interval_start=last_observed, evidence=evidence.copy()))
            evidence.clear()
            alerted = False
            gap_reported = True
        caption = event.get("caption")
        if caption not in ("person at gate", "gate clear"):
            continue
        last_observed = now
        gap_reported = False
        if caption == "gate clear":
            if evidence and not alerted:
                findings.append(dict(result="brief_presence", second=now, evidence=evidence.copy()))
            evidence.clear()
            alerted = False
            continue
        if not alerted:
            evidence.append(dict(frame_id=event["frame_id"], second=now))
            if now - evidence[0]["second"] >= DWELL:
                findings.append(dict(result="alert", second=now, evidence=evidence.copy()))
                alerted = True
    if evidence and not alerted:
        findings.append(dict(result="brief_presence", second=evidence[-1]["second"], evidence=evidence))
    return findings
