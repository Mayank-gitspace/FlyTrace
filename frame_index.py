"""SQLite index of captioned frames in fictional offline replays."""
import argparse
from contextlib import closing
import csv
from itertools import groupby
import json
from pathlib import Path
import sqlite3

from ingestion import timeline


SCHEMA = """
CREATE TABLE IF NOT EXISTS frames (
    replay_id TEXT NOT NULL, frame_id TEXT NOT NULL, second INTEGER NOT NULL,
    caption TEXT NOT NULL, telemetry_second INTEGER, drone_status TEXT,
    PRIMARY KEY (replay_id, frame_id)
);
CREATE INDEX IF NOT EXISTS frames_time ON frames(replay_id, second, frame_id);
CREATE TABLE IF NOT EXISTS frame_tags (
    replay_id TEXT NOT NULL, frame_id TEXT NOT NULL, tag TEXT NOT NULL,
    PRIMARY KEY (replay_id, frame_id, tag),
    FOREIGN KEY (replay_id, frame_id) REFERENCES frames ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS tags_type ON frame_tags(replay_id, tag, frame_id);
"""
ALIASES = {"person": "person", "vehicle": "vehicle", "car": "vehicle",
           "truck": "vehicle", "van": "vehicle", "cart": "cart"}


def normalize(name):
    key = name.strip().casefold()
    return ALIASES.get(key, key)


PLACES = {"gate", "main gate", "perimeter fence", "loading bay", "garage", "drone dock", "dock approach"}


def caption_tags(caption):
    subjects, separator, location = " ".join(caption.casefold().split()).partition(" at ")
    if not separator or location not in PLACES:
        return []
    heads = []
    for name in subjects.split(" and "):
        head = name.split(" ", 1)[0]
        if head not in ALIASES:
            return []
        heads.append(head)
    return sorted({normalize(name) for name in heads}) if heads else []


def index_replay(database, replay_id, frames, telemetry):
    events = timeline(frames, telemetry)
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        db.execute("DELETE FROM frames WHERE replay_id = ?", (replay_id,))
        status = status_second = None
        count = 0
        for second, group in groupby(events, key=lambda row: row["second"]):
            rows = list(group)
            for row in rows:
                if "drone_status" in row:
                    status, status_second = row["drone_status"], second
            for row in rows:
                if "frame_id" not in row:
                    continue
                key = (replay_id, row["frame_id"])
                db.execute("INSERT INTO frames VALUES (?, ?, ?, ?, ?, ?)",
                           (*key, second, row["caption"], status_second, status))
                db.executemany("INSERT INTO frame_tags VALUES (?, ?, ?)",
                               [(*key, tag) for tag in caption_tags(row["caption"])])
                count += 1
    return count


def _select(database, conditions, params):
    query = """
        SELECT f.*, (SELECT group_concat(tag, ',') FROM frame_tags t
                     WHERE t.replay_id=f.replay_id AND t.frame_id=f.frame_id) AS tags
        FROM frames f WHERE """ + " AND ".join(conditions) + " ORDER BY second, frame_id"
    uri = Path(database).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        result = []
        for row in db.execute(query, params):
            item = dict(row)
            tags = item.pop("tags")
            item["object_tags"] = sorted(tags.split(",")) if tags else []
            result.append(item)
        return result


def search_frames(database, replay_id, start=None, end=None, object_type=None):
    if any(value is not None and value < 0 for value in (start, end)):
        raise ValueError("time bounds must be nonnegative")
    if start is not None and end is not None and start > end:
        raise ValueError("start must be at or before end")
    conditions = ["f.replay_id = ?"]
    params = [replay_id]
    if start is not None:
        conditions.append("f.second >= ?")
        params.append(start)
    if end is not None:
        conditions.append("f.second <= ?")
        params.append(end)
    if object_type is not None:
        conditions.append("f.frame_id IN (SELECT frame_id FROM frame_tags WHERE replay_id=? AND tag=?)")
        params.extend((replay_id, normalize(object_type)))
    return _select(database, conditions, params)


def get_frame(database, replay_id, frame_id):
    rows = _select(database, ["f.replay_id = ?", "f.frame_id = ?"], [replay_id, frame_id])
    return rows[0] if rows else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index")
    search = commands.add_parser("search")
    get = commands.add_parser("get")
    for command in (index, search, get):
        command.add_argument("replay_id")
    index.add_argument("frames")
    index.add_argument("telemetry")
    search.add_argument("--start", type=int)
    search.add_argument("--end", type=int)
    search.add_argument("--object", dest="object_type")
    get.add_argument("frame_id")
    args = parser.parse_args()
    try:
        if args.command == "index":
            count = index_replay(args.database, args.replay_id, args.frames, args.telemetry)
            result = dict(replay_id=args.replay_id, frames_indexed=count)
        elif args.command == "search":
            result = search_frames(args.database, args.replay_id, args.start, args.end, args.object_type)
        else:
            result = get_frame(args.database, args.replay_id, args.frame_id)
    except (ValueError, OverflowError, sqlite3.Error, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
