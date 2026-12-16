# Choosing a smart ring for a shift log? Try a night with two sleeps

A nurse finishing work at seven might sleep from 08:30 to 13:00 and again from 17:00 to 18:30. The useful question for a ring shortlist is whether the second interval survives the trip into a shift log.

Ask for a sample from each candidate, say Oura and RingConn. Find the start, end, local offset and event identifier. If all you can get is a day and a total, you can chart daily hours. You cannot reconstruct that afternoon break.

## Try a repeat import

Here is a synthetic example in minutes after midnight. The second row turns up again in the next download.

```python
rows = [('am', 510, 780), ('pm', 1020, 1110), ('pm', 1020, 1110)]
sessions = {key: (a, b) for key, a, b in rows}
assert sum(b-a for a, b in sessions.values()) == 360
```

The expected result is six hours. Adding every row would give seven and a half. This small test assumes stable IDs and non-overlapping intervals. If the export revises an interval under a different ID, keep the originals for review.

For a shift log, pick the ring whose available export lets you answer “when did the second sleep end?” For a weekly total, the simpler download may do.
