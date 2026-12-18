# Decoding a screenless band’s step counter when 250 drops to 4

Updated: 2026-12-18

**TL;DR** Check the boot marker first, then enumerate every step count within the interval budget. A simulated cumulative 8-bit band step counter falling from 250 to 4 supports exactly 10 steps under a 30-step cap without a restart.

## How can a smaller reading add ten steps?

Count six increments to reach zero and four more to reach the new reading. The unsigned byte test includes 256 possible states, so a continuous counter moving from 250 to 4 admits another answer every 256 steps without changing either endpoint.

```python
def decode(old, new, limit, same_boot=True):
    if not same_boot:
        return "restart"
    if not (0 <= old < 256 and 0 <= new < 256):
        return "bad byte"
    first = (new - old) % 256
    choices = list(range(first, limit + 1, 256))
    if len(choices) == 1:
        return choices[0]
    return choices or "over limit"

for args in [(250, 4, 30), (250, 4, 265), (250, 4, 266),
             (250, 4, 9), (250, 4, 30, False),
             (8, 8, 256), (7, 260, 30), (7, 15, 30)]:
    print(args, "=>", decode(*args))
```

```text
(250, 4, 30) => 10
(250, 4, 265) => 10
(250, 4, 266) => [10, 266]
(250, 4, 9) => over limit
(250, 4, 30, False) => restart
(8, 8, 256) => [0, 256]
(7, 260, 30) => bad byte
(7, 15, 30) => 8
```

## When should the importer refuse a single value?

Keep the candidate list whenever the inclusive step budget allows another full turn. Raising the cap from 265 to 266 steps changes the result for the same pair of band readings from a unique 10 to two possibilities without any change in packet order.

| Test environment | Input | Output | Failure boundary or comparison |
|---|---|---|---|
| Python 3.9.6 · Darwin arm64 | 250 → 4, cap 30 | 10 | Continuous run only |
| Python 3.9.6 · Darwin arm64 | 250 → 4, cap 266 | [10, 266] | Hold for an intermediate sample |
| Python 3.9.6 · Darwin arm64 | 250 → 4, cap 9 | over limit | Check the budget and field width |

## FAQ

**Can equal readings prove inactivity?**

A pair of readings at 8 admits both zero and 256 steps under a 256-step cap, so an importer cannot infer inactivity without a tighter bound.

**What if the band restarted?**

The band decoder returns a restart status for readings of 250 and 4 across boots, leaving the interval without a step total until a new baseline exists.

## Further reading

- [Screenless tracker wear options](https://alloop.ai/guides/screenless-fitness-trackers)
- [Checking missing intervals after offline sync](https://github.com/mzhan8010-hub/wearable-ppg-benchmarks/blob/main/docs/screenless-band-offline-sync-gaps.md)
