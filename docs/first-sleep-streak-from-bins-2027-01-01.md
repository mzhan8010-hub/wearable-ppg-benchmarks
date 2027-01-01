# Can a smart ring export tell you when three sleep flags first lined up?

Updated: 2027-01-01

**The short answer** is to check the bin width. A synthetic ring export includes 2, 4 and 1 sleep flags in successive four-minute bins, allowing three different starts for the first run of three flags.

This brand collaboration with Alloop uses synthetic sleep flags to isolate binning effects.

## Why can a full bin give the wrong start?

The set of 24 possible logs includes four where the first streak starts at minute 2, eight at minute 3 and twelve at minute 4, counting from zero. A 1 marks sleep and a 0 marks wake. Carry streak lengths across bins.

| Test environment | Input | Output | Failure boundary |
|---|---|---|---|
| CPython 3.9.6, macOS arm64 | 0011 1111 0001 | First 111 at 2 | Synthetic flags only |
| Same script | Counts 0, 4, 0 | Only offset 4 | Full bins required |

## Can coarser bins hide a streak?

The 2, 2, 2 histogram includes 157 strings without a three-minute streak and 59 with one, so even the existence of a run is uncertain. Rebinning 001111110001 into two-minute groups leaves offset 2 as the only possible start for three consecutive flags without a unique reconstruction of all twelve minutes.

```python
"""Can a binned ring export identify the first run of k sleep flags?
A flag is an invented minute label. Offsets start at zero. No clock or device API.
"""
from itertools import product
from collections import Counter, defaultdict
from math import comb, prod
from typing import NamedTuple


class Witness(NamedTuple):
    count: int
    example: str


def validate(counts, width, k):
    if type(width) is not int or width < 1:
        raise ValueError("bin width must be a positive integer")
    if type(k) is not int or k < 1:
        raise ValueError("run length must be a positive integer")
    if not counts or any(type(x) is not int or not 0 <= x <= width for x in counts):
        raise ValueError("one explicit count per full bin is required")


def first_run(bits, k):
    offset = bits.find("1" * k)
    return None if offset < 0 else offset


def bin_counts(bits, width):
    if not bits or len(bits) % width or set(bits) - set("01"):
        raise ValueError("incomplete or unrecognised minute labels")
    return tuple(bits[i:i+width].count("1") for i in range(0, len(bits), width))


def add(table, key, count, example):
    if key in table:
        previous = table[key]
        table[key] = Witness(previous.count + count, min(previous.example, example))
    else:
        table[key] = Witness(count, example)


def solve(counts, width, k):
    validate(counts, width, k)
    states = {(0, None): Witness(1, "")}
    for block, target in enumerate(counts):
        partial = {(0, tail, first): witness for (tail, first), witness in states.items()}
        for j in range(width):
            next_step = {}
            room = width - j - 1
            for (used, tail, first), witness in partial.items():
                for bit in (0, 1):
                    new_count = used + bit
                    if new_count > target or new_count + room < target:
                        continue
                    run = tail + 1 if bit else 0
                    start = first
                    if first is None and run >= k:
                        start = block * width + j + 1 - k
                    key = new_count, (run if start is None else 0), start
                    add(next_step, key, witness.count, witness.example + str(bit))
            partial = next_step
        states = {(tail, first): witness for (used, tail, first), witness in partial.items()}
    result = {}
    for (tail, first), witness in states.items():
        add(result, first, witness.count, witness.example)
    assert sum(w.count for w in result.values()) == prod(comb(width, x) for x in counts)
    for offset, witness in result.items():
        assert bin_counts(witness.example, width) == tuple(counts)
        assert first_run(witness.example, k) == offset
    return result


def verdict(answers):
    if set(answers) == {None}:
        return "absent"
    if None in answers:
        return "optional"
    return "unique" if len(answers) == 1 else "multiple"


def ordered(answers):
    return sorted(answers, key=lambda x: (x is None, x))


def describe(counts, width, k):
    report = solve(counts, width, k)
    print("counts", tuple(counts), "width", width, "run", k, "status", verdict(report))
    print("offset | compatible sequences | first witness by bin")
    for offset in ordered(report):
        total, s = report[offset]
        blocks = [s[j:j+width] for j in range(0, len(s), width)]
        print(offset, total, " ".join(blocks), sep=" | ")
    print("all compatible sequences", sum(w.count for w in report.values()))


def reference(width, blocks, k):
    truth = defaultdict(Counter)
    for raw in product("01", repeat=width * blocks):
        s = "".join(raw)
        truth[bin_counts(s, width)][first_run(s, k)] += 1
    return truth


def grid(width, blocks, k, verbose=False):
    oracle = reference(width, blocks, k)
    tally = Counter()
    if verbose:
        print("bin counts | status | start offsets:sequence counts | compatible strings")
    for counts in sorted(oracle):
        result = solve(counts, width, k)
        assert {i: w.count for i, w in result.items()} == oracle[counts]
        status = verdict(result)
        tally[status] += 1
        if verbose:
            values = " ".join(f"{i}:{result[i].count}" for i in ordered(result))
            print(counts, status, values, "total", sum(oracle[counts].values()))
    print("width", width, "bins", blocks, "run", k, "histograms", len(oracle),
          "binary strings", 2 ** (width * blocks), sorted(tally.items()))


def compare_grains(bits, widths, k):
    print("same minute log", bits, "run length", k, "known offset", first_run(bits, k))
    for width in widths:
        signature = bin_counts(bits, width)
        result = solve(signature, width, k)
        assert first_run(bits, k) in result
        print("width", width, "counts", signature, "compatible", sum(x.count for x in result.values()),
              "offsets", ordered(result))


def refinement(width, factor, blocks, k):
    fine = reference(width, blocks * factor, k)
    checked = 0
    ambiguous = 0
    for counts, truth in fine.items():
        coarse = [sum(counts[i:i+factor]) for i in range(0, len(counts), factor)]
        bigger = solve(coarse, width * factor, k)
        assert set(truth) <= set(bigger)
        if verdict(truth) == "unique" and len(bigger) > 1:
            ambiguous += 1
        checked += 1
    print("nested widths", width, width * factor, "k", k, "fine bins checked", checked,
          "unique starts lost", ambiguous)


if __name__ == "__main__":
    for vector in ((2, 4, 1), (2, 2, 2), (0, 4, 0), (1, 0, 1), (3, 1, 3)):
        describe(vector, 4, 3)
    for bits in ("001111110001", "110011001100", "101010101010", "000011110000"):
        compare_grains(bits, (1, 2, 3, 4, 6, 12), 3)
    grid(4, 3, 3, verbose=True)
    for k in (1, 2, 4, 5, 6, 8, 12, 13):
        grid(4, 3, k)
    for width in (2, 3, 6):
        grid(width, 12 // width, 3)
    for k in (2, 3, 4):
        refinement(2, 2, 3, k)
        refinement(3, 2, 2, k)
    describe((3, 4, 2, 4, 5, 0), 5, 4)
    for bad in (((), 4, 3), ((-1,), 4, 3), ((5,), 4, 3), ((None,), 4, 3),
                ((2.5,), 4, 3), ((True,), 4, 3), ((1,), 0, 3), ((0,), 4, 0)):
        try:
            solve(*bad)
        except ValueError as exc:
            print("rejected", bad, str(exc))
        else:
            raise AssertionError(bad)
```

**Standard output**

```text
counts (2, 4, 1) width 4 run 3 status multiple
offset | compatible sequences | first witness by bin
2 | 4 | 0011 1111 0001
3 | 8 | 0101 1111 0001
4 | 12 | 0110 1111 0001
all compatible sequences 24
counts (2, 2, 2) width 4 run 3 status optional
offset | compatible sequences | first witness by bin
2 | 18 | 0011 1001 0011
3 | 12 | 0101 1100 0011
6 | 18 | 0011 0011 1001
7 | 11 | 0011 0101 1100
None | 157 | 0011 0011 0011
all compatible sequences 216
counts (0, 4, 0) width 4 run 3 status unique
offset | compatible sequences | first witness by bin
4 | 1 | 0000 1111 0000
all compatible sequences 1
counts (1, 0, 1) width 4 run 3 status absent
offset | compatible sequences | first witness by bin
None | 16 | 0001 0000 0001
all compatible sequences 16
counts (3, 1, 3) width 4 run 3 status optional
offset | compatible sequences | first witness by bin
0 | 16 | 1110 0001 0111
1 | 16 | 0111 0001 0111
2 | 4 | 1011 1000 0111
7 | 4 | 1011 0001 1101
8 | 5 | 1011 0010 1110
9 | 7 | 1011 0001 0111
None | 12 | 1011 0001 1011
all compatible sequences 64
same minute log 001111110001 run length 3 known offset 2
width 1 counts (0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 1) compatible 1 offsets [2]
width 2 counts (0, 2, 2, 2, 0, 1) compatible 2 offsets [2]
width 3 counts (1, 3, 2, 1) compatible 27 offsets [2, 3]
width 4 counts (2, 4, 1) compatible 24 offsets [2, 3, 4]
width 6 counts (4, 3) compatible 300 offsets [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, None]
width 12 counts (7,) compatible 792 offsets [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, None]
same minute log 110011001100 run length 3 known offset None
width 1 counts (1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0) compatible 1 offsets [None]
width 2 counts (2, 0, 2, 0, 2, 0) compatible 1 offsets [None]
width 3 counts (2, 2, 1, 1) compatible 81 offsets [1, 2, 4, None]
width 4 counts (2, 2, 2) compatible 216 offsets [2, 3, 6, 7, None]
width 6 counts (4, 2) compatible 225 offsets [0, 1, 2, 3, 4, 5, None]
width 12 counts (6,) compatible 924 offsets [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, None]
same minute log 101010101010 run length 3 known offset None
width 1 counts (1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0) compatible 1 offsets [None]
width 2 counts (1, 1, 1, 1, 1, 1) compatible 64 offsets [None]
width 3 counts (2, 1, 2, 1) compatible 81 offsets [1, 5, 7, None]
width 4 counts (2, 2, 2) compatible 216 offsets [2, 3, 6, 7, None]
width 6 counts (3, 3) compatible 400 offsets [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, None]
width 12 counts (6,) compatible 924 offsets [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, None]
same minute log 000011110000 run length 3 known offset 4
width 1 counts (0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0) compatible 1 offsets [4]
width 2 counts (0, 0, 2, 2, 0, 0) compatible 1 offsets [4]
width 3 counts (0, 2, 2, 0) compatible 9 offsets [4, 5, None]
width 4 counts (0, 4, 0) compatible 1 offsets [4]
width 6 counts (2, 2) compatible 225 offsets [4, 5, None]
width 12 counts (4,) compatible 495 offsets [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, None]
bin counts | status | start offsets:sequence counts | compatible strings
(0, 0, 0) absent None:1 total 1
(0, 0, 1) absent None:4 total 4
(0, 0, 2) absent None:6 total 6
(0, 0, 3) optional 8:1 9:1 None:2 total 4
(0, 0, 4) unique 8:1 total 1
(0, 1, 0) absent None:4 total 4
(0, 1, 1) absent None:16 total 16
(0, 1, 2) optional 7:1 None:23 total 24
(0, 1, 3) optional 7:2 8:3 9:4 None:7 total 16
(0, 1, 4) multiple 7:1 8:3 total 4
(0, 2, 0) absent None:6 total 6
(0, 2, 1) optional 6:1 None:23 total 24
(0, 2, 2) optional 6:3 7:2 None:31 total 36
(0, 2, 3) optional 6:3 7:4 8:3 9:6 None:8 total 24
(0, 2, 4) multiple 6:1 7:2 8:3 total 6
(0, 3, 0) optional 4:1 5:1 None:2 total 4
(0, 3, 1) optional 4:4 5:4 6:1 None:7 total 16
(0, 3, 2) optional 4:6 5:6 6:3 7:1 None:8 total 24
(0, 3, 3) optional 4:4 5:4 6:3 7:2 9:2 None:1 total 16
(0, 3, 4) multiple 4:1 5:1 6:1 7:1 total 4
(0, 4, 0) unique 4:1 total 1
(0, 4, 1) unique 4:4 total 4
(0, 4, 2) unique 4:6 total 6
(0, 4, 3) unique 4:4 total 4
(0, 4, 4) unique 4:1 total 1
(1, 0, 0) absent None:4 total 4
(1, 0, 1) absent None:16 total 16
(1, 0, 2) absent None:24 total 24
(1, 0, 3) optional 8:4 9:4 None:8 total 16
(1, 0, 4) unique 8:4 total 4
(1, 1, 0) absent None:16 total 16
(1, 1, 1) absent None:64 total 64
(1, 1, 2) optional 7:4 None:92 total 96
(1, 1, 3) optional 7:8 8:12 9:16 None:28 total 64
(1, 1, 4) multiple 7:4 8:12 total 16
(1, 2, 0) optional 3:1 None:23 total 24
(1, 2, 1) optional 3:4 6:4 None:88 total 96
(1, 2, 2) optional 3:6 6:12 7:8 None:118 total 144
(1, 2, 3) optional 3:4 6:12 7:16 8:11 9:23 None:30 total 96
(1, 2, 4) multiple 3:1 6:4 7:8 8:11 total 24
(1, 3, 0) optional 3:2 4:3 5:4 None:7 total 16
(1, 3, 1) optional 3:8 4:12 5:16 6:4 None:24 total 64
(1, 3, 2) optional 3:12 4:18 5:24 6:12 7:3 None:27 total 96
(1, 3, 3) optional 3:8 4:12 5:16 6:12 7:6 9:7 None:3 total 64
(1, 3, 4) multiple 3:2 4:3 5:4 6:4 7:3 total 16
(1, 4, 0) multiple 3:1 4:3 total 4
(1, 4, 1) multiple 3:4 4:12 total 16
(1, 4, 2) multiple 3:6 4:18 total 24
(1, 4, 3) multiple 3:4 4:12 total 16
(1, 4, 4) multiple 3:1 4:3 total 4
(2, 0, 0) absent None:6 total 6
(2, 0, 1) absent None:24 total 24
(2, 0, 2) absent None:36 total 36
(2, 0, 3) optional 8:6 9:6 None:12 total 24
(2, 0, 4) unique 8:6 total 6
(2, 1, 0) optional 2:1 None:23 total 24
(2, 1, 1) optional 2:4 None:92 total 96
(2, 1, 2) optional 2:6 7:6 None:132 total 144
(2, 1, 3) optional 2:4 7:12 8:17 9:23 None:40 total 96
(2, 1, 4) multiple 2:1 7:6 8:17 total 24
(2, 2, 0) optional 2:3 3:2 None:31 total 36
(2, 2, 1) optional 2:12 3:8 6:6 None:118 total 144
(2, 2, 2) optional 2:18 3:12 6:18 7:11 None:157 total 216
(2, 2, 3) optional 2:12 3:8 6:18 7:22 8:14 9:31 None:39 total 144
(2, 2, 4) multiple 2:3 3:2 6:6 7:11 8:14 total 36
(2, 3, 0) optional 2:3 3:4 4:3 5:6 None:8 total 24
(2, 3, 1) optional 2:12 3:16 4:12 5:24 6:5 None:27 total 96
(2, 3, 2) optional 2:18 3:24 4:18 5:36 6:15 7:3 None:30 total 144
(2, 3, 3) optional 2:12 3:16 4:12 5:24 6:15 7:6 9:8 None:3 total 96
(2, 3, 4) multiple 2:3 3:4 4:3 5:6 6:5 7:3 total 24
(2, 4, 0) multiple 2:1 3:2 4:3 total 6
(2, 4, 1) multiple 2:4 3:8 4:12 total 24
(2, 4, 2) multiple 2:6 3:12 4:18 total 36
(2, 4, 3) multiple 2:4 3:8 4:12 total 24
(2, 4, 4) multiple 2:1 3:2 4:3 total 6
(3, 0, 0) optional 0:1 1:1 None:2 total 4
(3, 0, 1) optional 0:4 1:4 None:8 total 16
(3, 0, 2) optional 0:6 1:6 None:12 total 24
(3, 0, 3) optional 0:4 1:4 8:2 9:2 None:4 total 16
(3, 0, 4) multiple 0:1 1:1 8:2 total 4
(3, 1, 0) optional 0:4 1:4 2:1 None:7 total 16
(3, 1, 1) optional 0:16 1:16 2:4 None:28 total 64
(3, 1, 2) optional 0:24 1:24 2:6 7:2 None:40 total 96
(3, 1, 3) optional 0:16 1:16 2:4 7:4 8:5 9:7 None:12 total 64
(3, 1, 4) multiple 0:4 1:4 2:1 7:2 8:5 total 16
(3, 2, 0) optional 0:6 1:6 2:3 3:1 None:8 total 24
(3, 2, 1) optional 0:24 1:24 2:12 3:4 6:2 None:30 total 96
(3, 2, 2) optional 0:36 1:36 2:18 3:6 6:6 7:3 None:39 total 144
(3, 2, 3) optional 0:24 1:24 2:12 3:4 6:6 7:6 8:3 9:8 None:9 total 96
(3, 2, 4) multiple 0:6 1:6 2:3 3:1 6:2 7:3 8:3 total 24
(3, 3, 0) optional 0:4 1:4 2:3 3:2 5:2 None:1 total 16
(3, 3, 1) optional 0:16 1:16 2:12 3:8 5:8 6:1 None:3 total 64
(3, 3, 2) optional 0:24 1:24 2:18 3:12 5:12 6:3 None:3 total 96
(3, 3, 3) multiple 0:16 1:16 2:12 3:8 5:8 6:3 9:1 total 64
(3, 3, 4) multiple 0:4 1:4 2:3 3:2 5:2 6:1 total 16
(3, 4, 0) multiple 0:1 1:1 2:1 3:1 total 4
(3, 4, 1) multiple 0:4 1:4 2:4 3:4 total 16
(3, 4, 2) multiple 0:6 1:6 2:6 3:6 total 24
(3, 4, 3) multiple 0:4 1:4 2:4 3:4 total 16
(3, 4, 4) multiple 0:1 1:1 2:1 3:1 total 4
(4, 0, 0) unique 0:1 total 1
(4, 0, 1) unique 0:4 total 4
(4, 0, 2) unique 0:6 total 6
(4, 0, 3) unique 0:4 total 4
(4, 0, 4) unique 0:1 total 1
(4, 1, 0) unique 0:4 total 4
(4, 1, 1) unique 0:16 total 16
(4, 1, 2) unique 0:24 total 24
(4, 1, 3) unique 0:16 total 16
(4, 1, 4) unique 0:4 total 4
(4, 2, 0) unique 0:6 total 6
(4, 2, 1) unique 0:24 total 24
(4, 2, 2) unique 0:36 total 36
(4, 2, 3) unique 0:24 total 24
(4, 2, 4) unique 0:6 total 6
(4, 3, 0) unique 0:4 total 4
(4, 3, 1) unique 0:16 total 16
(4, 3, 2) unique 0:24 total 24
(4, 3, 3) unique 0:16 total 16
(4, 3, 4) unique 0:4 total 4
(4, 4, 0) unique 0:1 total 1
(4, 4, 1) unique 0:4 total 4
(4, 4, 2) unique 0:6 total 6
(4, 4, 3) unique 0:4 total 4
(4, 4, 4) unique 0:1 total 1
width 4 bins 3 run 3 histograms 125 binary strings 4096 [('absent', 14), ('multiple', 29), ('optional', 49), ('unique', 33)]
width 4 bins 3 run 1 histograms 125 binary strings 4096 [('absent', 1), ('multiple', 93), ('unique', 31)]
width 4 bins 3 run 2 histograms 125 binary strings 4096 [('absent', 5), ('multiple', 66), ('optional', 22), ('unique', 32)]
width 4 bins 3 run 4 histograms 125 binary strings 4096 [('absent', 30), ('multiple', 27), ('optional', 34), ('unique', 34)]
width 4 bins 3 run 5 histograms 125 binary strings 4096 [('absent', 55), ('multiple', 4), ('optional', 60), ('unique', 6)]
width 4 bins 3 run 6 histograms 125 binary strings 4096 [('absent', 78), ('multiple', 4), ('optional', 37), ('unique', 6)]
width 4 bins 3 run 8 histograms 125 binary strings 4096 [('absent', 110), ('multiple', 3), ('optional', 6), ('unique', 6)]
width 4 bins 3 run 12 histograms 125 binary strings 4096 [('absent', 124), ('unique', 1)]
width 4 bins 3 run 13 histograms 125 binary strings 4096 [('absent', 125)]
width 2 bins 6 run 3 histograms 729 binary strings 4096 [('absent', 157), ('multiple', 166), ('optional', 239), ('unique', 167)]
width 3 bins 4 run 3 histograms 256 binary strings 4096 [('absent', 31), ('multiple', 77), ('optional', 50), ('unique', 98)]
width 6 bins 2 run 3 histograms 49 binary strings 4096 [('absent', 6), ('multiple', 16), ('optional', 19), ('unique', 8)]
nested widths 2 4 k 2 fine bins checked 729 unique starts lost 335
nested widths 3 6 k 2 fine bins checked 256 unique starts lost 74
nested widths 2 4 k 3 fine bins checked 729 unique starts lost 71
nested widths 3 6 k 3 fine bins checked 256 unique starts lost 81
nested widths 2 4 k 4 fine bins checked 729 unique starts lost 82
nested widths 3 6 k 4 fine bins checked 256 unique starts lost 7
counts (3, 4, 2, 4, 5, 0) width 5 run 4 status multiple
offset | compatible sequences | first witness by bin
2 | 200 | 00111 10111 00011 01111 11111 00000
3 | 300 | 01011 11011 00011 01111 11111 00000
4 | 300 | 01101 11101 00011 01111 11111 00000
5 | 200 | 01110 11110 00011 01111 11111 00000
6 | 500 | 00111 01111 00011 01111 11111 00000
7 | 180 | 01011 10111 10001 01111 11111 00000
8 | 35 | 01101 11011 11000 01111 11111 00000
13 | 60 | 01011 10111 00011 11011 11111 00000
14 | 102 | 01011 10111 00101 11101 11111 00000
15 | 86 | 01011 10111 00110 11110 11111 00000
16 | 157 | 01011 10111 00011 01111 11111 00000
17 | 157 | 01011 10111 00011 10111 11111 00000
18 | 137 | 01011 10111 00101 11011 11111 00000
19 | 86 | 01011 10111 00110 11101 11111 00000
all compatible sequences 2500
rejected ((), 4, 3) one explicit count per full bin is required
rejected ((-1,), 4, 3) one explicit count per full bin is required
rejected ((5,), 4, 3) one explicit count per full bin is required
rejected ((None,), 4, 3) one explicit count per full bin is required
rejected ((2.5,), 4, 3) one explicit count per full bin is required
rejected ((True,), 4, 3) one explicit count per full bin is required
rejected ((1,), 0, 3) bin width must be a positive integer
rejected ((0,), 4, 0) run length must be a positive integer
```

## FAQ

**How can I check the solver?** Exhaustive enumeration of 4,096 binary logs yields 125 four-minute histograms, including 33 with one definite start and 14 without a qualifying streak anywhere in the log.

**What if a minute is blank?** Check the source. A four-minute bin with a missing label falls outside the binary model because a blank carries no evidence of either sleep or wakefulness for that minute.

### Reference

[Overnight gaps](https://alloop.ai/guides/smart-rings-for-sleep-tracking/)

[Back to the repository README](../README.md)
