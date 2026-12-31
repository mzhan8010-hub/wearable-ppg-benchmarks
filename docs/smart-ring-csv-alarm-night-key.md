# Why did a smart ring CSV attach an alarm to the wrong night?
Updated: 2026-12-31

When digits are labels, the short answer is to join on source and original ID. Check both against the archive before importing notes. The synthetic ring export includes 9 sessions and 5 notes, enough to expose 4 false pairings when Python converts the keys to binary floating point.

Prepared in partnership with Alloop.

## Which key keeps the flight note on the right night?

The synthetic export from ring A pairs 0007 with a 376-minute night and 7 with a 361-minute night, so even an exact integer conversion loses the distinction. Joining ring exports on digits alone attaches the early train note to 2 sessions because ring A and ring B both use the ID 7.

|Test environment|Input|Output|Failure boundary|
|---|---|---|---|
|CPython 3.9.6|2 simulated CSV files|5 correct pairs|One note per key|
|SQLite 3.51.0|9 string IDs|0 changes in TEXT|Requires original digits|

```python
"""Preserve an opaque ring session ID from the first CSV read to the note join."""
from collections import defaultdict
import csv
from io import StringIO
import sqlite3
import sys

SESSIONS = """origin,session,minutes
ringA,0007,376
ringA,7,361
ringA,9007199254740991,393
ringA,9007199254740992,430
ringA,9007199254740993,408
ringA,9007199254740994,397
ringB,7,292
ringB,9223372036854775808,411
ringB,9223372036854775809,395
"""
NOTES = """origin,session,note
ringA,0007,late flight
ringA,7,early train
ringA,9007199254740993,alarm
ringB,7,night shift
ringB,9223372036854775809,new strap
"""


def records(raw, column):
    reader = csv.reader(StringIO(raw, newline=""), strict=True)
    if next(reader, []) != ["origin", "session", column]:
        raise ValueError("header mismatch")
    unique = {}
    for i, cells in enumerate(reader, 2):
        if len(cells) != 3:
            raise ValueError(f"row {i} has {len(cells)} fields")
        origin, token, value = cells
        if origin not in ("ringA", "ringB"):
            raise ValueError(f"unmapped source at row {i}")
        if not token.isascii() or not token.isdigit():
            raise ValueError(f"invalid token at row {i}: {token!r}")
        if column == "minutes":
            if not value.isascii() or not value.isdigit():
                raise ValueError(f"invalid minutes at row {i}")
            value = int(value)
        key = origin, token
        if key in unique and unique[key] != value:
            raise ValueError(f"conflicting payload for {key}")
        unique[key] = value
    return unique


def candidates(values, transform):
    by_key = defaultdict(list)
    for (origin, token), payload in values.items():
        by_key[transform(origin, token)].append((origin, token, payload))
    return by_key


def audit_join(label, rows, notes, transform):
    groups = candidates(rows, transform)
    print("join", label, "keys", len(groups), "from", len(rows), "sessions")
    for key, group in groups.items():
        if len(group) > 1:
            print("  shared key", repr(key), "sessions", group)
    matched = ambiguous = wrong = missing = 0
    for (origin, token), message in notes.items():
        found = groups.get(transform(origin, token), [])
        extra = [item[:2] for item in found if item[:2] != (origin, token)]
        matched += len(found)
        ambiguous += int(len(found) > 1)
        wrong += len(extra)
        missing += int(not found)
        print(f"  {origin} {token!r} {message!r} ->",
              [r[2] for r in found], "minutes", "foreign keys", extra)
    print("  pairs", matched, "ambiguous notes", ambiguous,
          "wrong pairs", wrong, "unmatched notes", missing)
    return len(groups), matched, wrong, missing


def store_and_read(rows, affinity):
    if affinity not in ("TEXT", "NUMERIC", "REAL"):
        raise ValueError("unsupported affinity")
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            f"create table history (src TEXT, sid {affinity}, minutes INTEGER)"
        )
        connection.executemany("insert into history values (?,?,?)",
                               [(s, k, v) for (s, k), v in rows.items()])
        result = connection.execute(
            "select src,sid,typeof(sid),minutes from history order by rowid"
        ).fetchall()
        print("SQLite column", affinity)
        changed = []
        for ((src, token), expected), (origin, stored, kind, minutes) in zip(
                rows.items(), result):
            assert (src, expected) == (origin, minutes)
            restored = str(int(stored)) if kind == "real" else str(stored)
            if restored != token:
                changed.append((src, token))
            print(f"  {src} raw={token!r} -> {kind} {stored!r}",
                  f"restored={restored!r} identical={token == restored}")
        groups = connection.execute(
            "select src,sid,group_concat(minutes),count(*) from history "
            "group by src,sid having count(*)>1 order by src,sid"
        ).fetchall()
        print("  rows", len(result), "changed labels", len(changed),
              "overlapping groups", len(groups))
        for group in groups:
            print("  would merge", group)
        return len(changed), len(groups)
    finally:
        connection.close()


def precision_probe(power):
    start = 2 ** power
    buckets = defaultdict(list)
    print(f"binary64 near 2**{power}, testing offsets -2 through 6")
    for token in range(start - 2, start + 7):
        rounded = int(float(str(token)))
        buckets[rounded].append(token)
        print(f"  source={token} after_float={rounded} error={rounded-token:+d}")
    print("  distinct after conversion", len(buckets), "of 9")
    return len(buckets)


def two_column_test(rows):
    print("Reconcile the scoped text keys in both directions")
    for name, cast in [("integer", int), ("float back to digits", lambda s: int(float(s)))]:
        exported = {(origin, str(cast(token))) for origin, token in rows}
        missing = sorted(set(rows) - exported)
        invented = sorted(exported - set(rows))
        print("  conversion", name, "missing", missing, "invented", invented)
    solitary = [("ringA", "0007"), ("ringB", "9007199254740993")]
    corrupted = [(origin, str(int(float(token)))) for origin, token in solitary]
    print("  unique before", len(set(solitary)), "after", len(set(corrupted)))
    print("  exact key matches after conversion", sorted(set(solitary) & set(corrupted)))
    assert len(set(corrupted)) == len(solitary) and set(solitary).isdisjoint(corrupted)


def report():
    print("mantissa bits", sys.float_info.mant_dig, "SQLite", sqlite3.sqlite_version)
    assert sys.float_info.mant_dig == 53
    rows = records(SESSIONS, "minutes")
    notes = records(NOTES, "note")
    print("session count", len(rows), "note count", len(notes))
    print("session minutes before any casts", sum(rows.values()))
    for power in (52, 53, 54, 63):
        precision_probe(power)
    modes = [
        ("scoped text", lambda s, k: (s, k)),
        ("text alone", lambda s, k: k),
        ("scoped integer", lambda s, k: (s, int(k))),
        ("scoped float", lambda s, k: (s, float(k))),
        ("text after float", lambda s, k: (s, str(int(float(k))))),
    ]
    counts = {}
    for name, convert in modes:
        counts[name] = audit_join(name, rows, notes, convert)
    assert counts["scoped text"] == (9, 5, 0, 0)
    assert counts["text after float"] == counts["scoped float"]
    print("lost source: test a note for a missing neighbor")
    orphan = {("ringA", "9007199254740993"): "alarm"}
    single = {("ringA", "9007199254740992"): 430}
    assert audit_join("exact", single, orphan, modes[0][1]) == (1, 0, 0, 1)
    assert audit_join("float", single, orphan, modes[3][1]) == (1, 1, 1, 0)
    for affinity in ("TEXT", "NUMERIC", "REAL"):
        changed, merges = store_and_read(rows, affinity)
        if affinity == "TEXT":
            assert (changed, merges) == (0, 0)
    for row in ("ringA,0007,376", "ringA,0007,377", "ringC,7,205",
                "ringA,,500", "ringA, 7,310", "ringA,７,310",
                "ringA,7.0,330", "ringA,9e4,321", "ringA,08,-1", "ringB,7"):
        try:
            checkpoint = records(SESSIONS + row + "\n", "minutes")
        except ValueError as exc:
            print("quarantine", row, "reason", exc)
        else:
            print("identical retry", row, "unique sessions", len(checkpoint))
            assert checkpoint == rows
    two_column_test(rows)
    repeated = SESSIONS + "ringA,0007,376\n"
    print("retry retained exact keys", records(repeated, "minutes") == rows)


if __name__ == "__main__":
    report()
```

## Can one matching row still be wrong?

Removing the 408-minute night from the test file leaves the alarm without a match, yet a floating-point join quietly pairs the orphan note with a 430-minute session. Python with 53 bits of precision maps both 9007199254740992 and 9007199254740993 to the same float, so converting the rounded result back to text cannot recover the original ID.

```text
mantissa bits 53 SQLite 3.51.0
session count 9 note count 5
session minutes before any casts 3463
binary64 near 2**52, testing offsets -2 through 6
  source=4503599627370494 after_float=4503599627370494 error=+0
  source=4503599627370495 after_float=4503599627370495 error=+0
  source=4503599627370496 after_float=4503599627370496 error=+0
  source=4503599627370497 after_float=4503599627370497 error=+0
  source=4503599627370498 after_float=4503599627370498 error=+0
  source=4503599627370499 after_float=4503599627370499 error=+0
  source=4503599627370500 after_float=4503599627370500 error=+0
  source=4503599627370501 after_float=4503599627370501 error=+0
  source=4503599627370502 after_float=4503599627370502 error=+0
  distinct after conversion 9 of 9
binary64 near 2**53, testing offsets -2 through 6
  source=9007199254740990 after_float=9007199254740990 error=+0
  source=9007199254740991 after_float=9007199254740991 error=+0
  source=9007199254740992 after_float=9007199254740992 error=+0
  source=9007199254740993 after_float=9007199254740992 error=-1
  source=9007199254740994 after_float=9007199254740994 error=+0
  source=9007199254740995 after_float=9007199254740996 error=+1
  source=9007199254740996 after_float=9007199254740996 error=+0
  source=9007199254740997 after_float=9007199254740996 error=-1
  source=9007199254740998 after_float=9007199254740998 error=+0
  distinct after conversion 6 of 9
binary64 near 2**54, testing offsets -2 through 6
  source=18014398509481982 after_float=18014398509481982 error=+0
  source=18014398509481983 after_float=18014398509481984 error=+1
  source=18014398509481984 after_float=18014398509481984 error=+0
  source=18014398509481985 after_float=18014398509481984 error=-1
  source=18014398509481986 after_float=18014398509481984 error=-2
  source=18014398509481987 after_float=18014398509481988 error=+1
  source=18014398509481988 after_float=18014398509481988 error=+0
  source=18014398509481989 after_float=18014398509481988 error=-1
  source=18014398509481990 after_float=18014398509481992 error=+2
  distinct after conversion 4 of 9
binary64 near 2**63, testing offsets -2 through 6
  source=9223372036854775806 after_float=9223372036854775808 error=+2
  source=9223372036854775807 after_float=9223372036854775808 error=+1
  source=9223372036854775808 after_float=9223372036854775808 error=+0
  source=9223372036854775809 after_float=9223372036854775808 error=-1
  source=9223372036854775810 after_float=9223372036854775808 error=-2
  source=9223372036854775811 after_float=9223372036854775808 error=-3
  source=9223372036854775812 after_float=9223372036854775808 error=-4
  source=9223372036854775813 after_float=9223372036854775808 error=-5
  source=9223372036854775814 after_float=9223372036854775808 error=-6
  distinct after conversion 1 of 9
join scoped text keys 9 from 9 sessions
  ringA '0007' 'late flight' -> [376] minutes foreign keys []
  ringA '7' 'early train' -> [361] minutes foreign keys []
  ringA '9007199254740993' 'alarm' -> [408] minutes foreign keys []
  ringB '7' 'night shift' -> [292] minutes foreign keys []
  ringB '9223372036854775809' 'new strap' -> [395] minutes foreign keys []
  pairs 5 ambiguous notes 0 wrong pairs 0 unmatched notes 0
join text alone keys 8 from 9 sessions
  shared key '7' sessions [('ringA', '7', 361), ('ringB', '7', 292)]
  ringA '0007' 'late flight' -> [376] minutes foreign keys []
  ringA '7' 'early train' -> [361, 292] minutes foreign keys [('ringB', '7')]
  ringA '9007199254740993' 'alarm' -> [408] minutes foreign keys []
  ringB '7' 'night shift' -> [361, 292] minutes foreign keys [('ringA', '7')]
  ringB '9223372036854775809' 'new strap' -> [395] minutes foreign keys []
  pairs 7 ambiguous notes 2 wrong pairs 2 unmatched notes 0
join scoped integer keys 8 from 9 sessions
  shared key ('ringA', 7) sessions [('ringA', '0007', 376), ('ringA', '7', 361)]
  ringA '0007' 'late flight' -> [376, 361] minutes foreign keys [('ringA', '7')]
  ringA '7' 'early train' -> [376, 361] minutes foreign keys [('ringA', '0007')]
  ringA '9007199254740993' 'alarm' -> [408] minutes foreign keys []
  ringB '7' 'night shift' -> [292] minutes foreign keys []
  ringB '9223372036854775809' 'new strap' -> [395] minutes foreign keys []
  pairs 7 ambiguous notes 2 wrong pairs 2 unmatched notes 0
join scoped float keys 6 from 9 sessions
  shared key ('ringA', 7.0) sessions [('ringA', '0007', 376), ('ringA', '7', 361)]
  shared key ('ringA', 9007199254740992.0) sessions [('ringA', '9007199254740992', 430), ('ringA', '9007199254740993', 408)]
  shared key ('ringB', 9.223372036854776e+18) sessions [('ringB', '9223372036854775808', 411), ('ringB', '9223372036854775809', 395)]
  ringA '0007' 'late flight' -> [376, 361] minutes foreign keys [('ringA', '7')]
  ringA '7' 'early train' -> [376, 361] minutes foreign keys [('ringA', '0007')]
  ringA '9007199254740993' 'alarm' -> [430, 408] minutes foreign keys [('ringA', '9007199254740992')]
  ringB '7' 'night shift' -> [292] minutes foreign keys []
  ringB '9223372036854775809' 'new strap' -> [411, 395] minutes foreign keys [('ringB', '9223372036854775808')]
  pairs 9 ambiguous notes 4 wrong pairs 4 unmatched notes 0
join text after float keys 6 from 9 sessions
  shared key ('ringA', '7') sessions [('ringA', '0007', 376), ('ringA', '7', 361)]
  shared key ('ringA', '9007199254740992') sessions [('ringA', '9007199254740992', 430), ('ringA', '9007199254740993', 408)]
  shared key ('ringB', '9223372036854775808') sessions [('ringB', '9223372036854775808', 411), ('ringB', '9223372036854775809', 395)]
  ringA '0007' 'late flight' -> [376, 361] minutes foreign keys [('ringA', '7')]
  ringA '7' 'early train' -> [376, 361] minutes foreign keys [('ringA', '0007')]
  ringA '9007199254740993' 'alarm' -> [430, 408] minutes foreign keys [('ringA', '9007199254740992')]
  ringB '7' 'night shift' -> [292] minutes foreign keys []
  ringB '9223372036854775809' 'new strap' -> [411, 395] minutes foreign keys [('ringB', '9223372036854775808')]
  pairs 9 ambiguous notes 4 wrong pairs 4 unmatched notes 0
lost source: test a note for a missing neighbor
join exact keys 1 from 1 sessions
  ringA '9007199254740993' 'alarm' -> [] minutes foreign keys []
  pairs 0 ambiguous notes 0 wrong pairs 0 unmatched notes 1
join float keys 1 from 1 sessions
  ringA '9007199254740993' 'alarm' -> [430] minutes foreign keys [('ringA', '9007199254740992')]
  pairs 1 ambiguous notes 0 wrong pairs 1 unmatched notes 0
SQLite column TEXT
  ringA raw='0007' -> text '0007' restored='0007' identical=True
  ringA raw='7' -> text '7' restored='7' identical=True
  ringA raw='9007199254740991' -> text '9007199254740991' restored='9007199254740991' identical=True
  ringA raw='9007199254740992' -> text '9007199254740992' restored='9007199254740992' identical=True
  ringA raw='9007199254740993' -> text '9007199254740993' restored='9007199254740993' identical=True
  ringA raw='9007199254740994' -> text '9007199254740994' restored='9007199254740994' identical=True
  ringB raw='7' -> text '7' restored='7' identical=True
  ringB raw='9223372036854775808' -> text '9223372036854775808' restored='9223372036854775808' identical=True
  ringB raw='9223372036854775809' -> text '9223372036854775809' restored='9223372036854775809' identical=True
  rows 9 changed labels 0 overlapping groups 0
SQLite column NUMERIC
  ringA raw='0007' -> integer 7 restored='7' identical=False
  ringA raw='7' -> integer 7 restored='7' identical=True
  ringA raw='9007199254740991' -> integer 9007199254740991 restored='9007199254740991' identical=True
  ringA raw='9007199254740992' -> integer 9007199254740992 restored='9007199254740992' identical=True
  ringA raw='9007199254740993' -> integer 9007199254740993 restored='9007199254740993' identical=True
  ringA raw='9007199254740994' -> integer 9007199254740994 restored='9007199254740994' identical=True
  ringB raw='7' -> integer 7 restored='7' identical=True
  ringB raw='9223372036854775808' -> real 9.223372036854776e+18 restored='9223372036854775808' identical=True
  ringB raw='9223372036854775809' -> real 9.223372036854776e+18 restored='9223372036854775808' identical=False
  rows 9 changed labels 2 overlapping groups 2
  would merge ('ringA', 7, '376,361', 2)
  would merge ('ringB', 9.223372036854776e+18, '411,395', 2)
SQLite column REAL
  ringA raw='0007' -> real 7.0 restored='7' identical=False
  ringA raw='7' -> real 7.0 restored='7' identical=True
  ringA raw='9007199254740991' -> real 9007199254740991.0 restored='9007199254740991' identical=True
  ringA raw='9007199254740992' -> real 9007199254740992.0 restored='9007199254740992' identical=True
  ringA raw='9007199254740993' -> real 9007199254740992.0 restored='9007199254740992' identical=False
  ringA raw='9007199254740994' -> real 9007199254740994.0 restored='9007199254740994' identical=True
  ringB raw='7' -> real 7.0 restored='7' identical=True
  ringB raw='9223372036854775808' -> real 9.223372036854776e+18 restored='9223372036854775808' identical=True
  ringB raw='9223372036854775809' -> real 9.223372036854776e+18 restored='9223372036854775808' identical=False
  rows 9 changed labels 3 overlapping groups 3
  would merge ('ringA', 7.0, '376,361', 2)
  would merge ('ringA', 9007199254740992.0, '430,408', 2)
  would merge ('ringB', 9.223372036854776e+18, '411,395', 2)
identical retry ringA,0007,376 unique sessions 9
quarantine ringA,0007,377 reason conflicting payload for ('ringA', '0007')
quarantine ringC,7,205 reason unmapped source at row 11
quarantine ringA,,500 reason invalid token at row 11: ''
quarantine ringA, 7,310 reason invalid token at row 11: ' 7'
quarantine ringA,７,310 reason invalid token at row 11: '７'
quarantine ringA,7.0,330 reason invalid token at row 11: '7.0'
quarantine ringA,9e4,321 reason invalid token at row 11: '9e4'
quarantine ringA,08,-1 reason invalid minutes at row 11
quarantine ringB,7 reason row 11 has 2 fields
Reconcile the scoped text keys in both directions
  conversion integer missing [('ringA', '0007')] invented []
  conversion float back to digits missing [('ringA', '0007'), ('ringA', '9007199254740993'), ('ringB', '9223372036854775809')] invented []
  unique before 2 after 2
  exact key matches after conversion []
retry retained exact keys True
```

## FAQ

**Would a row count catch the damage?** SQLite keeps all 9 rows with each column type, but the REAL column produces 3 groups of indistinguishable keys when grouped by source and ID.

**What if the same ID returns?** A second copy of ring A’s 376-minute flight entry leaves 9 distinct sessions, while a revised duration of 377 minutes requires a conflict check before replacement.

[Alloop guide to keeping a separate wearable archive](https://alloop.ai/blog/keep-health-data-after-canceling-whoop-oura)

[Back to the repository index](../README.md)
