# Two smart rings agree on 80% of sleep labels. Did any deep minutes match?
Updated: 2026-12-30

The short answer is that 80% alone cannot tell you. Among paired minutes, divide shared deep minutes by minutes either ring calls deep.

Brand collaboration with Alloop.

## What hides behind eight matches?

Ring A marks the last 2 of 10 minutes deep, while ring B marks every minute light, so every match comes from the light stage. Changing only ring B’s last 4 minutes from light to deep keeps overall agreement at 80% but raises deep overlap from zero to one half.

|Environment|Input|Output|Limit|
|---|---|---|---|
|Python 3.9.6|Synthetic minutes|Stage overlap|No reference scorer|

```python
from collections import Counter
from itertools import combinations, product
from fractions import Fraction


stages = "WLRD"
symbols = set(stages + "-")  # awake, light, REM, deep, missing


def ratio(top, bottom):
    return str(Fraction(top, bottom)) if bottom else "undefined"


def compare(a, b):
    if len(a) != len(b) or not a:
        raise ValueError("need equal, nonempty time grids")
    if (set(a) | set(b)) - symbols:
        raise ValueError("unknown label")
    matrix = Counter()
    only_a, only_b, neither = [], [], []
    for minute, (left, right) in enumerate(zip(a, b)):
        if left == right == "-":
            neither.append(minute)
        elif left == "-":
            only_b.append(minute)
        elif right == "-":
            only_a.append(minute)
        else:
            matrix[left, right] += 1
    paired = sum(matrix.values())
    same = sum(matrix[s, s] for s in stages)
    assert paired + len(only_a) + len(only_b) + len(neither) == len(a)
    return matrix, paired, same, only_a, only_b, neither


def stage_counts(matrix, label):
    shared = matrix[label, label]
    count_a = sum(matrix[label, s] for s in stages)
    count_b = sum(matrix[s, label] for s in stages)
    union = count_a + count_b - shared
    return count_a, count_b, shared, union


def spans(seq, label):
    result = []
    start = None
    for position, value in enumerate(seq + "!"):
        if value == label and start is None:
            start = position
        elif value != label and start is not None:
            result.append((start, position))
            start = None
    return result


def report(name, a, b):
    m, n, same, left, right, empty = compare(a, b)
    print(name, "A", a, "B", b)
    print("  coverage", ratio(n, len(a)), "agreement", ratio(same, n),
          "A only", left, "B only", right, "neither", empty)
    print("  A vs B: W L R D | A B shared union | shared/union shared/A shared/B")
    for label in stages:
        x, y, shared, union = stage_counts(m, label)
        print(" ", label, *(m[label, s] for s in stages), "|", x, y, shared, union,
              "|", ratio(shared, union), ratio(shared, x), ratio(shared, y))
    print("  deep runs [start,end)", spans(a, "D"), spans(b, "D"))
    print("  paired disagreements", [(i, x + ">" + y) for i, (x, y)
                                         in enumerate(zip(a, b)) if x != y and "-" not in (x, y)])
    return m


def bounds(a, b, label):
    # Fill missing cells with either the target or a different stage.
    # Cells can be completed independently. Count attainable overlaps exactly.
    possible = {(0, 0)}
    for left, right in zip(a, b):
        x = (0, 1) if left == "-" else (int(left == label),)
        y = (0, 1) if right == "-" else (int(right == label),)
        possible = {(n + u*v, d + max(u, v)) for n, d in possible
                    for u in x for v in y}
    values = sorted({Fraction(n, d) for n, d in possible if d})
    return (str(values[0]), str(values[-1])) if values else (), (0, 0) in possible


def completions(text):
    """Check the dynamic program against literal set intersections on short grids."""
    choices = ["LD" if c == "-" else c for c in text]
    for trial in product(*choices):
        yield {i for i, c in enumerate(trial) if c == "D"}


def brute(a, b):
    values = set()
    zero = False
    for x, y in product(completions(a), completions(b)):
        if x | y:
            values.add(Fraction(len(x & y), len(x | y)))
        else:
            zero = True
    return (str(min(values)), str(max(values))) if values else (), zero


def across_nights(examples):
    """Do not silently switch from a typical night to a typical pooled minute."""
    overall_matches = overall_count = deep_same = deep_any = 0
    by_night, by_stage = [], []
    for label, left, right in examples:
        matrix, n, same, *_ = compare(left, right)
        _, _, intersection, union = stage_counts(matrix, "D")
        if n:
            by_night.append(Fraction(same, n))
        if union:
            by_stage.append(Fraction(intersection, union))
        overall_matches += same
        overall_count += n
        deep_same += intersection
        deep_any += union
        print("add", label, "paired", n, "deep denominator", union,
              "running pooled agreement", ratio(overall_matches, overall_count),
              "running pooled deep overlap", ratio(deep_same, deep_any))
    print("eligible nights", len(by_night), "of", len(examples),
          "equal-night agreement", ratio(sum(by_night), len(by_night)))
    print("nights with a deep label in paired rows", len(by_stage), "of", len(examples),
          "equal-night deep overlap", ratio(sum(by_stage), len(by_stage)))
    assert overall_matches <= overall_count
    assert deep_same <= deep_any
    return overall_matches, overall_count, deep_same, deep_any


if __name__ == "__main__":
    examples = [
        ("no deep in B", "LLLLLLLLDD", "LLLLLLLLLL"),
        ("extra deep in B", "LLLLLLLLDD", "LLLLLLDDDD"),
        ("one shared deep", "LLLLLLLLDD", "LLLLLLLDDL"),
        ("matching totals", "LLLLLLLLDD", "DDLLLLLLLL"),
        ("masked disagreement", "LLLLLLLLDD", "LLLLLLLL--"),
        ("partial coverage", "WLLLDDRRWL", "-LLL-DLRW-"),
        ("no paired rows", "WW--", "--DD"),
        ("no deep on either side", "WL-R", "WL-R"),
        ("all unavailable", "----", "----"),
    ]
    for name, a, b in examples:
        matrix = report(name, a, b)
        interval, empty_possible = bounds(a, b, "D")
        print("  full-grid deep overlap range", interval, "undefined possible", empty_possible)
        reverse = compare(b, a)[0]
        for label in stages:
            x, y, common, union = stage_counts(matrix, label)
            assert stage_counts(reverse, label) == (y, x, common, union)
            assert common <= min(x, y) <= max(x, y) <= union

    # How many binary traces produce 80% agreement with this fixed A?
    base = examples[0][1]
    histogram = Counter()
    witnesses = {}
    for errors in combinations(range(len(base)), 2):
        trial = list(base)
        for pos in errors:
            trial[pos] = "D" if trial[pos] == "L" else "L"
        b = "".join(trial)
        m, paired, same, *_ = compare(base, b)
        assert (paired, same) == (10, 8)
        state = stage_counts(m, "D")
        histogram[state] += 1
        witnesses.setdefault(state, b)
    print("8/10 matches with two allowed labels")
    for state, count in sorted(histogram.items()):
        print("A B shared union", state, "overlap", ratio(*state[2:]),
              "traces", count, "example", witnesses[state])
    assert sum(histogram.values()) == 45

    for length in range(1, 5):
        pairs = 0
        for cells in product("LD-", repeat=2*length):
            a, b = "".join(cells[:length]), "".join(cells[length:])
            assert bounds(a, b, "D") == brute(a, b)
            pairs += 1
        print("length", length, "verified grid pairs", pairs)

    # A lag scan is a clock diagnostic only. Keep the original grid for reporting.
    a, b = "WLLDDRRLLW", "WWLLDDRRLL"
    for lag in range(-3, 4):
        rows = [(a[i], b[i + lag]) for i in range(len(a)) if 0 <= i + lag < len(b)]
        left, right = ("".join(col) for col in zip(*rows))
        m, paired, same, *_ = compare(left, right)
        print("lag", lag, "paired", paired, "same", same, "agreement", ratio(same, paired),
              "deep overlap", ratio(*stage_counts(m, "D")[2:]))
    for a, b in [("", ""), ("L", "DL"), ("D?", "LL")]:
        try:
            compare(a, b)
        except ValueError as exc:
            print("cannot compare", repr(a), repr(b), str(exc))
        else:
            raise AssertionError((a, b))

    pooled = across_nights(examples)
    assert pooled == (47, 58, 4, 14)

    # Show all completions for the missing tail; the interval is not continuous.
    name, x, y = examples[4]
    for suffix in product("LD", repeat=2):
        trial = y[:-2] + "".join(suffix)
        table, size, correct, *_ = compare(x, trial)
        print("tail", trial[-2:], "agreement", ratio(correct, size),
              "deep overlap", ratio(*stage_counts(table, "D")[2:]))
```

## What if one ring drops both deep minutes?

Paired agreement reaches 100% when ring B omits the last 2 minutes, yet the eight remaining pairs tell us nothing about agreement during deep sleep. Filling the two gaps with light or deep labels gives exactly three possible deep overlap scores over all 10 minutes, namely 0, 1/2 and 1.

```text
no deep in B A LLLLLLLLDD B LLLLLLLLLL
  coverage 1 agreement 4/5 A only [] B only [] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 8 0 0 | 8 10 8 10 | 4/5 1 4/5
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 2 0 0 | 2 0 0 2 | 0 0 undefined
  deep runs [start,end) [(8, 10)] []
  paired disagreements [(8, 'D>L'), (9, 'D>L')]
  full-grid deep overlap range ('0', '0') undefined possible False
extra deep in B A LLLLLLLLDD B LLLLLLDDDD
  coverage 1 agreement 4/5 A only [] B only [] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 6 0 2 | 8 6 6 8 | 3/4 3/4 1
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 0 0 2 | 2 4 2 4 | 1/2 1 1/2
  deep runs [start,end) [(8, 10)] [(6, 10)]
  paired disagreements [(6, 'L>D'), (7, 'L>D')]
  full-grid deep overlap range ('1/2', '1/2') undefined possible False
one shared deep A LLLLLLLLDD B LLLLLLLDDL
  coverage 1 agreement 4/5 A only [] B only [] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 7 0 1 | 8 8 7 9 | 7/9 7/8 7/8
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 1 0 1 | 2 2 1 3 | 1/3 1/2 1/2
  deep runs [start,end) [(8, 10)] [(7, 9)]
  paired disagreements [(7, 'L>D'), (9, 'D>L')]
  full-grid deep overlap range ('1/3', '1/3') undefined possible False
matching totals A LLLLLLLLDD B DDLLLLLLLL
  coverage 1 agreement 3/5 A only [] B only [] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 6 0 2 | 8 8 6 10 | 3/5 3/4 3/4
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 2 0 0 | 2 2 0 4 | 0 0 0
  deep runs [start,end) [(8, 10)] [(0, 2)]
  paired disagreements [(0, 'L>D'), (1, 'L>D'), (8, 'D>L'), (9, 'D>L')]
  full-grid deep overlap range ('0', '0') undefined possible False
masked disagreement A LLLLLLLLDD B LLLLLLLL--
  coverage 4/5 agreement 1 A only [8, 9] B only [] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 8 0 0 | 8 8 8 8 | 1 1 1
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  deep runs [start,end) [(8, 10)] []
  paired disagreements []
  full-grid deep overlap range ('0', '1') undefined possible False
partial coverage A WLLLDDRRWL B -LLL-DLRW-
  coverage 7/10 agreement 6/7 A only [0, 4, 9] B only [] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 1 0 0 0 | 1 1 1 1 | 1 1 1
  L 0 3 0 0 | 3 4 3 4 | 3/4 1 3/4
  R 0 1 1 0 | 2 1 1 2 | 1/2 1/2 1
  D 0 0 0 1 | 1 1 1 1 | 1 1 1
  deep runs [start,end) [(4, 6)] [(5, 6)]
  paired disagreements [(6, 'R>L')]
  full-grid deep overlap range ('1/4', '1') undefined possible False
no paired rows A WW-- B --DD
  coverage 0 agreement undefined A only [0, 1] B only [2, 3] neither []
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  deep runs [start,end) [] [(2, 4)]
  paired disagreements []
  full-grid deep overlap range ('0', '1') undefined possible False
no deep on either side A WL-R B WL-R
  coverage 3/4 agreement 1 A only [] B only [] neither [2]
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 1 0 0 0 | 1 1 1 1 | 1 1 1
  L 0 1 0 0 | 1 1 1 1 | 1 1 1
  R 0 0 1 0 | 1 1 1 1 | 1 1 1
  D 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  deep runs [start,end) [] []
  paired disagreements []
  full-grid deep overlap range ('0', '1') undefined possible True
all unavailable A ---- B ----
  coverage 0 agreement undefined A only [] B only [] neither [0, 1, 2, 3]
  A vs B: W L R D | A B shared union | shared/union shared/A shared/B
  W 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  L 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  R 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  D 0 0 0 0 | 0 0 0 0 | undefined undefined undefined
  deep runs [start,end) [] []
  paired disagreements []
  full-grid deep overlap range ('0', '1') undefined possible True
8/10 matches with two allowed labels
A B shared union (2, 0, 0, 2) overlap 0 traces 1 example LLLLLLLLLL
A B shared union (2, 2, 1, 3) overlap 1/3 traces 16 example DLLLLLLLLD
A B shared union (2, 4, 2, 4) overlap 1/2 traces 28 example DDLLLLLLDD
length 1 verified grid pairs 9
length 2 verified grid pairs 81
length 3 verified grid pairs 729
length 4 verified grid pairs 6561
lag -3 paired 7 same 0 agreement 0 deep overlap 0
lag -2 paired 8 same 0 agreement 0 deep overlap 0
lag -1 paired 9 same 0 agreement 0 deep overlap 0
lag 0 paired 10 same 5 agreement 1/2 deep overlap 1/3
lag 1 paired 9 same 9 agreement 1 deep overlap 1
lag 2 paired 8 same 4 agreement 1/2 deep overlap 1/3
lag 3 paired 7 same 0 agreement 0 deep overlap 0
cannot compare '' '' need equal, nonempty time grids
cannot compare 'L' 'DL' need equal, nonempty time grids
cannot compare 'D?' 'LL' unknown label
add no deep in B paired 10 deep denominator 2 running pooled agreement 4/5 running pooled deep overlap 0
add extra deep in B paired 10 deep denominator 4 running pooled agreement 4/5 running pooled deep overlap 1/3
add one shared deep paired 10 deep denominator 3 running pooled agreement 4/5 running pooled deep overlap 1/3
add matching totals paired 10 deep denominator 4 running pooled agreement 3/4 running pooled deep overlap 3/13
add masked disagreement paired 8 deep denominator 0 running pooled agreement 19/24 running pooled deep overlap 3/13
add partial coverage paired 7 deep denominator 1 running pooled agreement 4/5 running pooled deep overlap 2/7
add no paired rows paired 0 deep denominator 0 running pooled agreement 4/5 running pooled deep overlap 2/7
add no deep on either side paired 3 deep denominator 0 running pooled agreement 47/58 running pooled deep overlap 2/7
add all unavailable paired 0 deep denominator 0 running pooled agreement 47/58 running pooled deep overlap 2/7
eligible nights 7 of 9 equal-night agreement 41/49
nights with a deep label in paired rows 5 of 9 equal-night deep overlap 11/30
tail LL agreement 4/5 deep overlap 0
tail LD agreement 9/10 deep overlap 1/2
tail DL agreement 9/10 deep overlap 1/2
tail DD agreement 1 deep overlap 1
```

## FAQ

**Both deep counts zero?** With 0 paired minutes marked deep by either ring, the overlap denominator vanishes. Report an undefined ratio.

**Shift by one minute?** Shifting the second ring by 1 minute changes 5 matches in 10 pairs to 9 in 9, so verify the clocks before dropping edge samples.

[Alloop guide to stage estimates](https://alloop.ai/blog/how-much-deep-sleep-do-you-need)

[Back to the index](../README.md)
