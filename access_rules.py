"""Join explicit observations and gate records inside one fictional replay."""

def access_findings(events, records):
    by_event = {}
    for record in records:
        key = record["second"], record["frame_id"], record["gate"]
        by_event.setdefault(key, []).append(record)
    captions = {"person at visitor gate": "visitor gate",
                "person crossing restricted zone at service gate": "service gate"}
    findings = []
    for frame in events:
        gate = captions.get(frame.get("caption"))
        if gate is None:
            continue
        matches = by_event.get((frame["second"], frame["frame_id"], gate), [])
        result = "unverified_presence"
        if len(matches) == 1:
            decision = matches[0]["decision"]
            if gate == "visitor gate" and decision == "expected visitor approved":
                result = "expected_visitor"
            elif gate == "service gate" and decision == "entry denied":
                result = "possible_unauthorized_entry"
        findings.append(dict(result=result, second=frame["second"], evidence=[frame],
                             records=matches))
    return findings
