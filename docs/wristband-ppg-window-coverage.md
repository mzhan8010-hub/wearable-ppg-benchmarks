# Can complete wristband PPG windows verify cuffless blood pressure?

Updated: 2026-12-29

**The short answer** No. Check export continuity first. The script never estimates pressure.

Brand partnership with Alloop.

## What does coverage hide?

Nine usable slots out of 12 allow anywhere from one to seven overlapping 30-second plots in the synthetic wristband export. Rebuild the original planned timeline, separate weak readings from absent rows and mark valid starts without joining across a gap.

| Test environment | Input | Output | Limit or comparison |
|---|---|---|---|
| Python 3.9.6 | 9 adjacent slots | 7 starts | 10 seconds per slot |
| macOS arm64 | distributed fixture | 1 start | Overlaps allowed |

```python
from collections import Counter
from itertools import groupby, product
from math import isfinite

#: Synthetic band export. A row contains a slot, optical amplitude and quality.
#: Slots are 10 seconds wide. The plan comes from the fixture, never the last row.
def inspect(rows, size, cutoff):
    if type(size) is not int or size <= 0:
        raise ValueError("missing-plan")
    if not 0 <= cutoff <= 1:
        raise ValueError("invalid-limit")
    by_slot = {}
    outside = []
    for slot, amplitude, quality in rows:
        if type(slot) is not int:
            raise ValueError("fractional-slot")
        if not 0 <= slot < size:
            outside.append(slot)
            continue
        by_slot.setdefault(slot, []).append((amplitude, quality))

    states = []
    for slot in range(size):
        values = by_slot.get(slot, [])
        if not values:
            state = "absent"
        elif len(set(values)) != 1:
            state = "conflict"
        else:
            amplitude, quality = values[0]
            if not all(type(v) in (float, int) and isfinite(v)
                       for v in (quality, amplitude)) or not 0 <= quality <= 1:
                state = "invalid"
            elif quality < cutoff:
                state = "weak"
            else:
                state = "usable"
        states.append(state)

    def segments(keys):
        offset = 0
        for name, entries in groupby(keys):
            width = sum(1 for _ in entries)
            yield name, offset, offset + width
            offset += width

    def intervals(target):
        return [(a * 10, b * 10) for match, a, b in
                segments(s == target for s in states) if match]

    runs = intervals("usable")
    blocked = [(10*a, 10*b) for match, a, b in
               segments(s != "usable" for s in states) if match]
    # A downstream plot needs contiguous triples, including overlapping triples.
    starts = [i for i in range(size - 2)
              if states[i:i+3] == ["usable"] * 3]
    counts = Counter(states)
    assert len(starts) == sum(max(0, (b-a)//10 - 2) for a, b in runs)
    assert sum(counts.values()) == size
    return dict(states=states, counts=counts, outside=sorted(outside),
                replay=sum(len(v) - len(set(v)) for v in by_slot.values()),
                usable=runs, blocked=blocked, starts=starts,
                longest=max((b-a for a, b in blocked), default=0))


def fixture(pattern):
    points = []
    for i, mark in enumerate(pattern):
        if mark == "-":
            continue
        level = {"w": .59, "b": .60, "m": .78, "!": 1.04}.get(mark, .92)
        value = (i, 200 + i % 5, level)
        points.append(value)
        if mark == "r":
            points.append(value)
        if mark == "x":
            points.append((i, 999, level))
    return points


cases = {
    "continuous": "++++++++++++",
    "left-edge": "---+++++++++",
    "right-edge": "+++++++++---",
    "middle": "+++++---++++",
    "distributed": "++-++-++-+++",
    "every-third": "++-++-++-++-",
    "first-replay": "r+++++r+++++",
    "two-values": "++++x+++++++",
    "bad-score": "++!++++!++++",
    "all-weak": "wwwwwwwwwwww",
    "empty": "------------",
    "no-rows-in-center": "++ww----ww++",
    "at-limit": "bbbmmbbbmmmb",
    "mixed-quality": "wbm+wbm+wbm+",
    "split-repair": "+++x-r!+wmb+",
    "short-export": "+-+",
}
for name, pattern in cases.items():
    rows = fixture(pattern)
    if name == "short-export":
        rows.extend([(-1, 201, .9), (3, 205, .9)])
    for limit in ((.6, .8) if set(pattern) & set("bm") else (.6,)):
        report = inspect(rows, len(pattern), limit)
        assert report == inspect(list(reversed(rows)), len(pattern), limit)
        good = report["counts"]["usable"]
        print(name, pattern, "limit", limit, "raw", len(rows),
              "repeat", report["replay"], "outside", report["outside"])
        print("  usable slots", good, "/", len(pattern), dict(report["counts"]))
        print("  usable seconds [start,end)", report["usable"],
              "blocked", report["blocked"], "longest break s", report["longest"])
        print("  valid 30s plot starts (slot)", report["starts"])

#: Independent cross-check: enumerate all binary traces of the same duration.
#: Group by good-slot count and bound the number of distinct plot positions.
ranges = {}
for mask in product("+-", repeat=12):
    entry = inspect(fixture(mask), 12, .6)
    expected = [i for i in range(10) if "-" not in mask[i:i+3]]
    assert entry["starts"] == expected
    ranges.setdefault(mask.count("+"), Counter())[len(expected)] += 1
for good, counts in sorted(ranges.items()):
    print("slots", good, "traces", sum(counts.values()),
          "triples -> frequency", dict(sorted(counts.items())))
#: The longest outage does not determine how many positions remain either.
#: Keep the two extremal witnesses for each gap length at fixed coverage.
for used in (7, 8, 9, 10):
    groups = {}
    for mask in product("+-", repeat=12):
        if mask.count("+") != used:
            continue
        report = inspect(fixture(mask), 12, .6)
        key = report["longest"]
        groups.setdefault(key, []).append((len(report["starts"]), "".join(mask)))
    for seconds, witnesses in sorted(groups.items()):
        print("good", used, "longest (s)", seconds, "patterns", len(witnesses),
              "min witness", min(witnesses), "max witness", max(witnesses))
for args in [([], 0, .6), ([], 12, 1.1), ([(.5, 1, .8)], 12, .6)]:
    try:
        inspect(*args)
    except ValueError as exc:
        print("rejected", args, str(exc))
    else:
        raise AssertionError("accepted invalid input")

#: Check how a single restored slot changes this particular fragmented plot.
base = "++-++-++-++-"
for hole, symbol in enumerate(base):
    if symbol == "-":
        restored = base[:hole] + "+" + base[hole+1:]
        result = inspect(fixture(restored), len(base), .6)
        print("restored slot", hole, "trace", restored, "new starts", result["starts"],
              "remaining outages", result["blocked"])
```

```text
continuous ++++++++++++ limit 0.6 raw 12 repeat 0 outside []
  usable slots 12 / 12 {'usable': 12}
  usable seconds [start,end) [(0, 120)] blocked [] longest break s 0
  valid 30s plot starts (slot) [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
left-edge ---+++++++++ limit 0.6 raw 9 repeat 0 outside []
  usable slots 9 / 12 {'absent': 3, 'usable': 9}
  usable seconds [start,end) [(30, 120)] blocked [(0, 30)] longest break s 30
  valid 30s plot starts (slot) [3, 4, 5, 6, 7, 8, 9]
right-edge +++++++++--- limit 0.6 raw 9 repeat 0 outside []
  usable slots 9 / 12 {'usable': 9, 'absent': 3}
  usable seconds [start,end) [(0, 90)] blocked [(90, 120)] longest break s 30
  valid 30s plot starts (slot) [0, 1, 2, 3, 4, 5, 6]
middle +++++---++++ limit 0.6 raw 9 repeat 0 outside []
  usable slots 9 / 12 {'usable': 9, 'absent': 3}
  usable seconds [start,end) [(0, 50), (80, 120)] blocked [(50, 80)] longest break s 30
  valid 30s plot starts (slot) [0, 1, 2, 8, 9]
distributed ++-++-++-+++ limit 0.6 raw 9 repeat 0 outside []
  usable slots 9 / 12 {'usable': 9, 'absent': 3}
  usable seconds [start,end) [(0, 20), (30, 50), (60, 80), (90, 120)] blocked [(20, 30), (50, 60), (80, 90)] longest break s 10
  valid 30s plot starts (slot) [9]
every-third ++-++-++-++- limit 0.6 raw 8 repeat 0 outside []
  usable slots 8 / 12 {'usable': 8, 'absent': 4}
  usable seconds [start,end) [(0, 20), (30, 50), (60, 80), (90, 110)] blocked [(20, 30), (50, 60), (80, 90), (110, 120)] longest break s 10
  valid 30s plot starts (slot) []
first-replay r+++++r+++++ limit 0.6 raw 14 repeat 2 outside []
  usable slots 12 / 12 {'usable': 12}
  usable seconds [start,end) [(0, 120)] blocked [] longest break s 0
  valid 30s plot starts (slot) [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
two-values ++++x+++++++ limit 0.6 raw 13 repeat 0 outside []
  usable slots 11 / 12 {'usable': 11, 'conflict': 1}
  usable seconds [start,end) [(0, 40), (50, 120)] blocked [(40, 50)] longest break s 10
  valid 30s plot starts (slot) [0, 1, 5, 6, 7, 8, 9]
bad-score ++!++++!++++ limit 0.6 raw 12 repeat 0 outside []
  usable slots 10 / 12 {'usable': 10, 'invalid': 2}
  usable seconds [start,end) [(0, 20), (30, 70), (80, 120)] blocked [(20, 30), (70, 80)] longest break s 10
  valid 30s plot starts (slot) [3, 4, 8, 9]
all-weak wwwwwwwwwwww limit 0.6 raw 12 repeat 0 outside []
  usable slots 0 / 12 {'weak': 12}
  usable seconds [start,end) [] blocked [(0, 120)] longest break s 120
  valid 30s plot starts (slot) []
empty ------------ limit 0.6 raw 0 repeat 0 outside []
  usable slots 0 / 12 {'absent': 12}
  usable seconds [start,end) [] blocked [(0, 120)] longest break s 120
  valid 30s plot starts (slot) []
no-rows-in-center ++ww----ww++ limit 0.6 raw 8 repeat 0 outside []
  usable slots 4 / 12 {'usable': 4, 'weak': 4, 'absent': 4}
  usable seconds [start,end) [(0, 20), (100, 120)] blocked [(20, 100)] longest break s 80
  valid 30s plot starts (slot) []
at-limit bbbmmbbbmmmb limit 0.6 raw 12 repeat 0 outside []
  usable slots 12 / 12 {'usable': 12}
  usable seconds [start,end) [(0, 120)] blocked [] longest break s 0
  valid 30s plot starts (slot) [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
at-limit bbbmmbbbmmmb limit 0.8 raw 12 repeat 0 outside []
  usable slots 0 / 12 {'weak': 12}
  usable seconds [start,end) [] blocked [(0, 120)] longest break s 120
  valid 30s plot starts (slot) []
mixed-quality wbm+wbm+wbm+ limit 0.6 raw 12 repeat 0 outside []
  usable slots 9 / 12 {'weak': 3, 'usable': 9}
  usable seconds [start,end) [(10, 40), (50, 80), (90, 120)] blocked [(0, 10), (40, 50), (80, 90)] longest break s 10
  valid 30s plot starts (slot) [1, 5, 9]
mixed-quality wbm+wbm+wbm+ limit 0.8 raw 12 repeat 0 outside []
  usable slots 3 / 12 {'weak': 9, 'usable': 3}
  usable seconds [start,end) [(30, 40), (70, 80), (110, 120)] blocked [(0, 30), (40, 70), (80, 110)] longest break s 30
  valid 30s plot starts (slot) []
split-repair +++x-r!+wmb+ limit 0.6 raw 13 repeat 1 outside []
  usable slots 8 / 12 {'usable': 8, 'conflict': 1, 'absent': 1, 'invalid': 1, 'weak': 1}
  usable seconds [start,end) [(0, 30), (50, 60), (70, 80), (90, 120)] blocked [(30, 50), (60, 70), (80, 90)] longest break s 20
  valid 30s plot starts (slot) [0, 9]
split-repair +++x-r!+wmb+ limit 0.8 raw 13 repeat 1 outside []
  usable slots 6 / 12 {'usable': 6, 'conflict': 1, 'absent': 1, 'invalid': 1, 'weak': 3}
  usable seconds [start,end) [(0, 30), (50, 60), (70, 80), (110, 120)] blocked [(30, 50), (60, 70), (80, 110)] longest break s 30
  valid 30s plot starts (slot) [0]
short-export +-+ limit 0.6 raw 4 repeat 0 outside [-1, 3]
  usable slots 2 / 3 {'usable': 2, 'absent': 1}
  usable seconds [start,end) [(0, 10), (20, 30)] blocked [(10, 20)] longest break s 10
  valid 30s plot starts (slot) []
slots 0 traces 1 triples -> frequency {0: 1}
slots 1 traces 12 triples -> frequency {0: 12}
slots 2 traces 66 triples -> frequency {0: 66}
slots 3 traces 220 triples -> frequency {0: 210, 1: 10}
slots 4 traces 495 triples -> frequency {0: 414, 1: 72, 2: 9}
slots 5 traces 792 triples -> frequency {0: 504, 1: 224, 2: 56, 3: 8}
slots 6 traces 924 triples -> frequency {0: 357, 1: 350, 2: 168, 3: 42, 4: 7}
slots 7 traces 792 triples -> frequency {0: 126, 1: 270, 2: 240, 3: 120, 4: 30, 5: 6}
slots 8 traces 495 triples -> frequency {0: 15, 1: 80, 2: 155, 3: 140, 4: 80, 5: 20, 6: 5}
slots 9 traces 220 triples -> frequency {1: 4, 2: 24, 3: 64, 4: 64, 5: 48, 6: 12, 7: 4}
slots 10 traces 66 triples -> frequency {4: 15, 5: 18, 6: 24, 7: 6, 8: 3}
slots 11 traces 12 triples -> frequency {7: 8, 8: 2, 9: 2}
slots 12 traces 1 triples -> frequency {10: 1}
good 7 longest (s) 10 patterns 56 min witness (0, '++-++-+-+-+-') max witness (2, '-+-+-+-++++-')
good 7 longest (s) 20 patterns 448 min witness (0, '++-++-++-+--') max witness (4, '--+--++++++-')
good 7 longest (s) 30 patterns 224 min witness (0, '++-++-++---+') max witness (5, '---+++++++--')
good 7 longest (s) 40 patterns 56 min witness (1, '+++-++----++') max witness (5, '----+++++++-')
good 7 longest (s) 50 patterns 8 min witness (3, '+++++-----++') max witness (5, '-----+++++++')
good 8 longest (s) 10 patterns 126 min witness (0, '++-++-++-++-') max witness (4, '-+-+-++++++-')
good 8 longest (s) 20 patterns 288 min witness (0, '++-++-++--++') max witness (6, '--++++++++--')
good 8 longest (s) 30 patterns 72 min witness (2, '++++-++---++') max witness (6, '---++++++++-')
good 8 longest (s) 40 patterns 9 min witness (4, '++++++----++') max witness (6, '----++++++++')
good 9 longest (s) 10 patterns 120 min witness (1, '+++-++-++-++') max witness (6, '-+-++++++++-')
good 9 longest (s) 20 patterns 90 min witness (3, '+++++-++--++') max witness (7, '--+++++++++-')
good 9 longest (s) 30 patterns 10 min witness (5, '+++++++---++') max witness (7, '---+++++++++')
good 10 longest (s) 10 patterns 55 min witness (4, '++++++-++-++') max witness (8, '-++++++++++-')
good 10 longest (s) 20 patterns 11 min witness (6, '++++++++--++') max witness (8, '--++++++++++')
rejected ([], 0, 0.6) missing-plan
rejected ([], 12, 1.1) invalid-limit
rejected ([(0.5, 1, 0.8)], 12, 0.6) fractional-slot
restored slot 2 trace +++++-++-++- new starts [0, 1, 2] remaining outages [(50, 60), (80, 90), (110, 120)]
restored slot 5 trace ++-+++++-++- new starts [3, 4, 5] remaining outages [(20, 30), (80, 90), (110, 120)]
restored slot 8 trace ++-++-+++++- new starts [6, 7, 8] remaining outages [(20, 30), (50, 60), (110, 120)]
restored slot 11 trace ++-++-++-+++ new starts [9] remaining outages [(20, 30), (50, 60), (80, 90)]
```

## FAQ · Can replays help?

The replay fixture includes 14 rows but only 12 distinct slots, leaving the same ten plot starts as a complete file. Two conflicting values for slot 4 block three potential starts. Inspect the conflicting payloads before selecting a replacement row.

## What if all pass?

A complete two-minute trace includes ten plotting windows without a single paired pressure reference or validation result. Keep the report limited to export continuity. Without an external sampling plan, even the number of absent slots in the export is unknown.

[Back to the index](../README.md)
