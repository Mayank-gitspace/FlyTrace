"""Read the two offline replay streams."""
import csv
from pathlib import Path


def read_rows(path, columns):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns:
            raise ValueError(f"{path}: expected columns {columns}")
        for row in reader:
            try:
                if None in row or not all(row.values()):
                    raise ValueError("missing or extra field")
                row["second"] = int(row["second"])
                if row["second"] < 0:
                    raise ValueError("negative timestamp")
            except ValueError as error:
                raise ValueError(f"{path}:{reader.line_num}: {error}") from error
            yield row


def timeline(frames, telemetry):
    events = []
    seen = {}
    for row in read_rows(frames, ["second", "frame_id", "caption"]):
        key = row["frame_id"]
        if key in seen:
            if seen[key] != row:
                raise ValueError(f"conflicting rows for frame {key}")
            continue
        seen[key] = row
        events.append(row)
    events.extend(read_rows(telemetry, ["second", "drone_status"]))
    return sorted(events, key=lambda row: row["second"])
