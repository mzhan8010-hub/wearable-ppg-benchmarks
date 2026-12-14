"""Report missing dates for one wearable's local daily summary CSV.

Alloop weekly coverage example. Python 3.10+.
Read-only local processing. Each day with a nonnegative step count is observed.
"""
import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path


def parse_day(raw):
    day = date.fromisoformat(raw)
    if day.isoformat() != raw:
        raise ValueError("use YYYY-MM-DD")
    return day


def coverage(path, monday):
    if monday.weekday() != 0:
        raise ValueError("start date must be a Monday")
    week = [monday + timedelta(days=i) for i in range(7)]
    seen, values = set(), {}
    blank, outside = [], 0
    with Path(path).open(encoding="utf-8-sig", newline="") as src:
        rows = csv.DictReader(src, strict=True)
        if rows.fieldnames != ["date", "steps"]:
            raise ValueError("expected the header date,steps")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"wrong number of columns on line {rows.line_num}")
            day = parse_day(row["date"].strip())
            if day not in week:
                outside += 1
                continue
            if day in seen:
                raise ValueError(f"duplicate day {day}")
            seen.add(day)
            count = row["steps"].strip()
            if not count:
                blank.append(day.isoformat())
                continue
            if not count.isascii() or not count.isdigit():
                raise ValueError(f"invalid steps on line {rows.line_num}")
            values[day] = int(count)
    return {
        "week_start": monday.isoformat(),
        "observed_days": len(values),
        "missing_dates": [d.isoformat() for d in week if d not in seen],
        "blank_steps": sorted(blank),
        "zero_steps": [d.isoformat() for d in week if values.get(d) == 0],
        "outside_week_rows": outside,
        "complete": len(values) == 7,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("monday", help="Monday in YYYY-MM-DD format")
    args = parser.parse_args()
    try:
        report = coverage(args.csv_path, parse_day(args.monday))
    except (ValueError, csv.Error, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
