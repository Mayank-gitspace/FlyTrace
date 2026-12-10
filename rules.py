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


CLIMB = "person climbing at perimeter fence"
PRESENCE = "person at perimeter fence"


def _caption(event):
    return " ".join(str(event.get("caption") or "").casefold().split())


def fence_presence_findings(events):
    """A person beside the fence for six seconds is suspicious, not critical.

    The caption must be exactly "person at perimeter fence". Gaps of more than
    three seconds start a new episode. A climb, a vehicle, or a shorter stay
    does not raise this finding.
    """
    findings = []
    evidence = []
    last = None
    flagged = False
    for event in events:
        if _caption(event) != PRESENCE or "frame_id" not in event:
            continue
        now = event["second"]
        if last is not None and now - last > MAX_GAP:
            evidence = []
            flagged = False
        last = now
        if flagged:
            continue
        evidence.append(dict(frame_id=event["frame_id"], second=now))
        if now - evidence[0]["second"] >= DWELL:
            findings.append(dict(result="fence_presence", second=now, evidence=evidence.copy()))
            flagged = True
    return findings


def fence_findings(events):
    """One critical alert when a caption says the person is climbing the fence.

    Frames more than three seconds apart are separate climbs. Standing at the
    fence, or a vehicle at the fence, is not this alert.
    """
    findings = []
    episode = None
    last = None
    for event in events:
        if _caption(event) != CLIMB or "frame_id" not in event:
            continue
        now = event["second"]
        frame = dict(frame_id=event["frame_id"], second=now)
        if episode is None or now - last > MAX_GAP:
            episode = dict(result="fence_climb", second=now, evidence=[frame])
            findings.append(episode)
        else:
            episode["evidence"].append(frame)
        last = now
    return findings
