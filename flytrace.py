"""Offline synthetic replay CLI."""
import argparse
import csv
import json

from ingestion import timeline
from rules import replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames")
    parser.add_argument("telemetry")
    args = parser.parse_args()
    try:
        events = timeline(args.frames, args.telemetry)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(dict(timeline=events, findings=replay(events)), indent=2))


if __name__ == "__main__":
    main()
