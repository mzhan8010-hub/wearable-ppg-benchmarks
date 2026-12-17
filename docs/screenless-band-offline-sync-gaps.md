# Benchmarking Screenless Band Offline Sync Gaps with a Minimal Python Validator

Updated: 2026-12-17

**TL;DR** Check the archive at the time you need it. Five minutes of data are missing after 10 seconds, and one is still missing after 60 seconds.

If you leave your phone in a locker during a workout, a perfectly reconciled export at dinner can still be a disappointing result. You needed the last set in your training log before you left the gym. For that use case I would pick the band whose export lets me measure how long each hole stayed open. A runner who checks a weekly total on Sunday could reasonably make a different choice from exactly the same benchmark.

Here is a small fixture you can put in a repository alongside an importer. It has two deadlines, a retry, a late arrival and a hole that stays open. The benchmark measures the state of a local archive at each deadline. There is no radio involved. That distinction matters when you have to decide which part of a sync pipeline deserves another afternoon of debugging.

## When should the sync clock start?

Suppose a band was expected to produce twelve consecutive minute summaries while its phone was away. The identifiers run from zero through eleven. Write that range down independently. If you derive the expected range from the file you are testing, a missing first minute or a missing last minute can disappear from the test entirely.

Call the instant of reconnection second zero. Each tuple contains a record identifier and the elapsed seconds when the importer first had a chance to see that particular copy. A second copy of identifier two shows up quite late. A dictionary comprehension that keeps the last arrival would make the very first snapshot look worse every time you replayed the final file.

Run this with Python 3. The standard library is enough. The small trick in the last loop is to subtract the position of each missing identifier from its value. Consecutive integers give the same difference, so each group represents a continuous hole.

~~~python
from itertools import groupby

expected = set(range(12))
arrivals = [(0,1),(1,1),(2,2),(5,4),(6,5),(9,6),(10,7),
            (3,21),(4,29),(2,40),(7,44),(8,46)]
first = {}
for key, sec in arrivals:
    first[key] = min(first.get(key, sec), sec)
for deadline in (10, 30, 60):
    seen = {k for k,t in first.items() if t <= deadline}
    gaps = sorted(expected-seen)
    runs = [len(list(g)) for _,g in
            groupby(enumerate(gaps), lambda p: p[1]-p[0])]
    print(deadline, "missing", gaps, "longest", max(runs, default=0))
~~~

Local output

~~~text
10 missing [3, 4, 7, 8, 11] longest 2
30 missing [7, 8, 11] longest 2
60 missing [11] longest 1
~~~

| Environment | Input | Output | Boundary |
| --- | --- | --- | --- |
| Python 3, local replay | IDs 0–11 at 10 s | 5 missing, longest gap 2 min | First arrival per ID |
| Same replay | At 30 s | 3 missing, longest gap 2 min | The retry cannot move an earlier arrival |
| Same replay | At 60 s | Only ID 11 missing | Assumes the final minute was due |

## What would change the decision?

At ten seconds there are five missing summaries. Two pairs sit inside the workout and one minute is missing at the end. By thirty seconds the first pair has arrived. The total has improved, yet the longest interruption is still two minutes. If the second pair happens to bracket the only hard interval of the session, the extra rows have done very little for the person standing in the locker room.

At sixty seconds the interior is complete. Identifier eleven is still missing. This is a useful point to stop and ask what the device was supposed to record at the end of the session. If the recording contract excludes a partial final minute, eleven may never have been due. Change the expected set only after checking that rule. Keep the original run with the test notes so another developer can see why the denominator changed.

There is a cheap regression test here. Append another copy of record two at second ninety and run the file again. All three lines should stay identical. Then append record eleven at second sixty. Only the last line should change, and its longest gap should become zero. This checks both the inclusive deadline and the empty result that tends to break a first version of this function.

## How do you time a real importer?

Start with a short connected session to establish how identifiers behave across pauses. Look for a reset when you start another workout. If that happens, make the session identifier part of the key before running the validator. Preserve the order in which copies arrived even if your application normally sorts everything by exercise time. A sorted chart is a poor place to reconstruct a retry.

If all you can download is a final file, take separate snapshots at the deadlines. A row absent from one snapshot and present in the next gives you an interval for its arrival. Report that interval. Assigning the second snapshot's timestamp to every new row would manufacture a burst of simultaneous arrivals. Also record how long each download took. A slow export can easily consume much of a short observation window.

For a comparison, repeat the same workout schedule with the same phone settings and the same definition of reconnection. Keep separate columns for final completeness, time to close the specific gap you care about and the number of sessions that never closed it during observation. A median over successful runs alone quietly removes the experiences most likely to make someone abandon the workflow.

For a continuous gap that crosses the deadline, keep both units visible. The length printed here counts absent workout minutes. The deadline counts seconds spent waiting for the phone. A hole two minutes wide can disappear after just one more second of waiting.

I would keep this validator even if the band changed. It catches an easy mistake in my own importer, it can run on anonymous fixtures, and every failed assertion points to a small set of identifiers I can inspect. Its scope ends at delivery of consumer activity records. A complete sequence says nothing about how well the underlying sensor captured the workout.

## FAQ

### Can I time backfill from a single finished export?

Only if the export records arrival times. Otherwise, save successive snapshots and report the interval in which each row appeared.

### Does a missing last minute prove a disconnect?

No. Check whether the recorder closes a partial minute before counting that minute as missing.

Use the [screenless tracker comparison](https://alloop.ai/guides/screenless-fitness-trackers) to narrow down how you want to wear the device. For the importer, [keep event and receipt times separate during a Bluetooth outage](https://dev.to/kchen94/which-timestamp-survives-a-bluetooth-outage-offline-first-wearable-logs-in-2026-20oj). Before reporting a weekly trend, [count the days with usable data](weekly-wearable-csv-coverage.md).
