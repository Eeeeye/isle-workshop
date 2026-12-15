"""Recompute an anonymous rehearsal without writing to the workshop."""

import argparse
import csv
import json
from pathlib import Path

from atelier.jury import SAMPLE, rank, read_sheet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path, nargs="?", default=SAMPLE)
    args = ap.parse_args()
    try:
        print(json.dumps(rank(read_sheet(args.source)), ensure_ascii=False, indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
