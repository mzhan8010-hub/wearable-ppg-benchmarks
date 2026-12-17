# Check a weekly wearable CSV for missing days before calculating averages

Updated: 2026-12-17

**In short, seven rows can describe five observed days.** The example includes an extra Sunday from the preceding week, skips Wednesday and leaves Thursday’s step count blank. Dividing a weekly total by seven would quietly turn missing observations into low-activity days.

This small command-line tool checks one local CSV. It uses the Python standard library, accepts one source and one person per file, and prints a JSON report. It sends no data anywhere.

## How do I run the example?

Put [weekly_coverage.py](weekly_coverage.py) and [synthetic_week.csv](synthetic_week.csv) in the same folder. Open a terminal there. Use Python 3.10 or later and give the script the Monday of the week you want to inspect. The sample represents December 7 through December 13, 2026.

```sh
python3 weekly_coverage.py synthetic_week.csv 2026-12-07
```

Expected output for the supplied example follows.

```json
{
  "week_start": "2026-12-07",
  "observed_days": 5,
  "missing_dates": ["2026-12-09"],
  "blank_steps": ["2026-12-10"],
  "zero_steps": ["2026-12-08"],
  "outside_week_rows": 1,
  "complete": false
}
```

The example includes a zero on December 8, a missing day on December 9 and a blank value on December 10. The supplied fixture intentionally exits with status 1. That gives a scheduled job a way to hold an incomplete report without interpreting the words in a log message.

| Exit code | Meaning | Suggested action |
| --- | --- | --- |
| 0 | Seven dated observations | Continue to the next check |
| 1 | At least one blank count or absent date | Recheck the export |
| 2 | Invalid input, unreadable file or invalid arguments | Correct the input before retrying |

## What counts as an observed day?

A row with a valid local date and a nonnegative integer is present, including a zero. A zero by itself says very little about wear time. A blank cell means the date exists but the value is unavailable. An absent date has no row at all.

A file that includes two records for December 7 inside the target week triggers an error, even when both counts match. Decide which source is authoritative before combining data. Rows outside the seven-day window count toward the outside-week total after their date and column count are checked. Their step values are ignored.

## How should I prepare a real export?

Create a separate working copy with exactly two columns named `date,steps`. Use UTF-8, calendar dates in `YYYY-MM-DD` form and whole step counts without grouping separators. Select one reporting timezone before converting timestamps into day labels. The script expects daily totals and never rolls up raw events.

[Python’s CSV reader](https://docs.python.org/3/library/csv.html) handles quoted fields. [Calendar date arithmetic](https://docs.python.org/3/library/datetime.html) builds seven consecutive dates, including weeks that cross a month or year boundary. Use a finished week so the tool won’t flag tomorrow’s missing row.

Keep real exports out of a public repository. To report a bug, reproduce it with invented counts and dates. A week with 7 numeric values can pass this check without a single day of confirmed wear. It says nothing about the sensor’s accuracy or whether the device stayed on all day.

## FAQ

### Should a recorded zero count toward coverage?

Yes. December 8 has a numeric count. Keep it in the coverage calculation and check wear time separately.

### Can I label the five-day mean a weekly average?

Report it as the mean of five observed days. Check the absent date and the blank field before comparing it with a full week.

If the source shows a day that the export lacks, check the [app sync settings](https://alloop.ai/support/app) and follow the [health sync troubleshooting steps](sleep-score-and-health-sync-troubleshooting.md) to locate the missing record.
