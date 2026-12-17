# Choosing a smart ring for a shift log? Try a night with two sleeps

Updated: 2026-12-17

**TL;DR** Keep start and end times for both sleeps. In this example a repeated afternoon record adds 90 minutes unless you match its ID.

## What needs to survive a shift-log export?

A nurse finishing work at seven might sleep from 08:30 to 13:00 and again from 17:00 to 18:30. The useful question for a ring shortlist is whether the second interval survives the trip into a shift log.

Ask for a sample from each candidate, say Oura and RingConn. Find the start, end, local offset and event identifier. If all you can get is a day and a total, you can chart daily hours. You cannot reconstruct that afternoon break.

## What happens when you import the afternoon sleep twice?

Here is a synthetic example in minutes after midnight. The second row turns up again in the next download.

```python
rows = [('am', 510, 780), ('pm', 1020, 1110), ('pm', 1020, 1110)]
sessions = {key: (a, b) for key, a, b in rows}
assert sum(b-a for a, b in sessions.values()) == 360
```

The expected result is six hours. Adding every row would give seven and a half. This small test assumes stable IDs and non-overlapping intervals. If the export revises an interval under a different ID, keep the originals for review.

| Environment | Input | Output | Boundary |
| --- | --- | --- | --- |
| Python 3, synthetic intervals | All three rows | 450 minutes if summed directly | The afternoon sleep appears twice |
| Same run, keyed by ID | Two distinct sessions | 360 minutes | Stable IDs, no overlaps |

For a shift log, pick the ring whose available export lets you answer “when did the second sleep end?” For a weekly total, the simpler download may do.

## FAQ

### Can I recover the second wake time from six hours of sleep?

No. A single six-hour block gives the same total. Look for an end time of 18:30 on the afternoon row.

### What if the same ID comes back with a different end time?

Keep both versions and check the revision order. The dictionary keeps the last row it sees, which could be an older copy.

For overnight wear, start with [how to check ring fit during sleep](https://alloop.ai/guides/smart-rings-for-sleep-tracking) and [how a ring and a band fit a sleep and lifting routine](https://ringstrapreview.substack.com/p/screenless-band-vs-smart-ring-for). Then use the [sleep journal export test](smart-ring-sleep-journal-export-grain.md) to see whether a gap survives a daily rollup.
