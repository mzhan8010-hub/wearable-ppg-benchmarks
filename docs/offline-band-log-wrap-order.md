# Which offline band record comes first after a wrap?

Updated: 2026-12-26

**TL;DR** In the full five-cell simulation, slot 2 is both the start and the next write. Replay without a live count can include stale records.

Brand collaboration with Alloop.

## Why keep just two records?

A live count of 2 includes only records 15 and 16 in the five occupied cells because the write index points to slot 2. Modular subtraction of the live count from the write index gives the first slot, 0 in the two-record example.

| Test environment | Input | Output | Failure boundary |
|---|---|---|---|
| Mac arm64, Python 3.9.6 | write 2, used 5 | 12–16 | Full |
| Same cells | 2, 0 | [] | Stale |
| Same cells | 4, 5 | 14,15,16,12,13 | Rotated |

```python
from collections import deque
from dataclasses import dataclass
from itertools import product
import platform


@dataclass(frozen=True)
class Snapshot:
    cells: tuple
    write: int
    used: int


def read_log(snap):
    capacity = len(snap.cells)
    if capacity == 0:
        raise ValueError("no cells")
    if type(snap.write) is not int or not 0 <= snap.write < capacity:
        raise ValueError("bad next-write index")
    if type(snap.used) is not int or not 0 <= snap.used <= capacity:
        raise ValueError("bad live count")
    start = (snap.write - snap.used) % capacity
    path = [(start + i) % capacity for i in range(snap.used)]
    records = [snap.cells[p] for p in path]
    if any(item is None for item in records):
        raise ValueError("hole inside live span")
    return path, records


def snapshot(capacity, first, stream):
    cells = [None] * capacity
    for offset, record in enumerate(stream):
        cells[(first + offset) % capacity] = record
    return Snapshot(tuple(cells), (first + len(stream)) % capacity,
                    min(len(stream), capacity))


def show(label, snap):
    print(label, "cells", snap.cells, "write", snap.write, "used", snap.used)
    try:
        path, log = read_log(snap)
        print("  read slots", path, "records", log)
    except ValueError as exc:
        print("  stop:", exc)


def sweep():
    checked = 0
    for size in range(1, 9):
        counts = dict(empty=0, partial=0, full=0, overwritten=0)
        naive_failures = 0
        for origin, writes in product(range(size), range(3 * size + 1)):
            stream = list(range(writes))
            snap = snapshot(size, origin, stream)
            path, replay = read_log(snap)
            reference = list(deque(stream, maxlen=size))
            assert replay == reference
            assert len(set(path)) == len(reference)
            naive_failures += [x for x in snap.cells if x is not None] != reference
            if writes == 0:
                key = "empty"
            elif writes < size:
                key = "partial"
            elif writes == size:
                key = "full"
            else:
                key = "overwritten"
            counts[key] += 1
            checked += 1
        print("capacity", size, counts, "physical-order errors", naive_failures)
    print("deque comparisons", checked)


def plausible_orders(cells, live, prefix=(), suffix=()):
    """Independent anchors must refer to the retained part of the log."""
    if type(live) is not int or not 0 <= live <= len(cells):
        raise ValueError("need a trusted count")
    possibilities = {}
    for cursor in range(len(cells)):
        try:
            path, records = read_log(Snapshot(cells, cursor, live))
        except ValueError:
            continue
        if prefix and tuple(records[:len(prefix)]) != prefix:
            continue
        if suffix and tuple(records[-len(suffix):]) != suffix:
            continue
        values = tuple(records)
        possibilities.setdefault(values, []).append(cursor)
    return possibilities


def explain(cells, live, prefix=(), suffix=()):
    print("cells", cells, "live", live, "first", prefix, "last", suffix)
    orders = plausible_orders(cells, live, prefix, suffix)
    for sequence, pointers in orders.items():
        print("  write", pointers, "=>", sequence)
    if not orders:
        action = "check anchors or missing cells"
    elif len(orders) > 1:
        action = "ambiguous: retain the snapshot"
    elif len(next(iter(orders.values()))) > 1:
        action = "values known, pointer ambiguous"
    else:
        action = "unique under supplied constraints"
    print(" ", action)


def stable_read(before, after, cells):
    """Toy protocol: a single writer owns odd generations. No wrap."""
    epoch, cursor, count = before
    if epoch % 2:
        return "retry: writer active"
    if before != after:
        return "retry: metadata changed"
    return read_log(Snapshot(cells, cursor, count))[1]


def interrupted_read():
    old = (10, 11, 12, 13)
    new = (14, 15, 16, 17)
    even = (6, 0, 4)
    busy = (7, 0, 4)
    done = (8, 0, 4)
    print("metadata = generation, write, used")
    for label, a, b, cells in (
        ("stable old", even, even, old),
        ("in progress", busy, busy, new),
        ("cursor moved", even, (8, 1, 4), (14, 11, 12, 13)),
        ("full turn", even, done, old[:2] + new[2:]),
        ("stable new", done, done, new),
    ):
        print(label, a, b, cells)
        print("  cursor/count match", a[1:] == b[1:],
              "decision", stable_read(a, b, cells))
    print("split point | copied cells | naive replay | generation check")
    for split in range(1, len(old)):
        mixed = old[:split] + new[split:]
        naive = read_log(Snapshot(mixed, 0, 4))[1]
        print(split, mixed, naive, stable_read(even, done, mixed))
        assert naive != list(old) and naive != list(new)


def rotation_audit():
    print("fully live binary logs, repeated sample values allowed")
    print("capacity | orders from no anchors | suffix needed to recover values")
    for n in range(1, 9):
        diversity = {}
        required = {}
        for values in product((0, 1), repeat=n):
            alternatives = plausible_orders(values, n)
            kinds = len(alternatives)
            diversity[kinds] = diversity.get(kinds, 0) + 1
            for length in range(n + 1):
                suffix = values[n - length:]
                surviving = [seq for seq in alternatives if seq[n - length:] == suffix]
                assert values in surviving
                if len(surviving) == 1:
                    required[length] = required.get(length, 0) + 1
                    break
        assert sum(required.values()) == 2 ** n
        print(n, dict(sorted(diversity.items())), dict(sorted(required.items())))


if __name__ == "__main__":
    print(platform.python_implementation(), platform.python_version(),
          platform.system(), platform.machine(), "synthetic offline band log")
    disk = (15, 16, 12, 13, 14)
    for live in (0, 2, 5):
        show("same image", Snapshot(disk, 2, live))
    show("other cursor", Snapshot(disk, 4, 5))
    show("repeated values", Snapshot((0, 7, 7, 0), 1, 4))
    show("unused hole", Snapshot((None, 8, 9, None), 3, 2))
    show("live hole", Snapshot((None, 8, 9, None), 3, 3))
    show("outside", Snapshot(disk, 5, 3))
    show("unknown count", Snapshot(disk, 2, None))
    show("too many", Snapshot(disk, 1, 6))
    show("empty storage", Snapshot((), 0, 0))
    stream = tuple(range(10, 20))
    print("writing", stream, "to 4 cells starting at slot 3")
    for end in range(len(stream) + 1):
        show("after " + str(end), snapshot(4, 3, stream[:end]))
    sweep()

    print("missing cursor: try all next-write positions")
    explain(disk, 5)
    explain(disk, 5, suffix=(15, 16))
    explain(disk, 5, prefix=(12,), suffix=(14,))
    explain((0, 7, 7, 0), 4, suffix=(0,))
    explain((0, 7, 7, 0), 4, suffix=(0, 0))
    explain((1, 2, 1, 2), 4, prefix=(1,))
    explain((5, 5, 5), 3)
    explain((None, 8, 9, None), 2)
    explain((None, 8, 9, None), 3)
    explain((5, 6, 7), 0)
    interrupted_read()
    rotation_audit()

    print("same integer label, two cursor conventions")
    for position in (0, 2, 4):
        following = (position + 1) % len(disk)
        a = read_log(Snapshot(disk, position, len(disk)))[1]
        b = read_log(Snapshot(disk, following, len(disk)))[1]
        print("label", position, "next write", a, "last written", b)
        assert a[1:] + a[:1] == b
    print("trusted oldest label, ambiguous physical copies")
    explain((12, 16, 12, 13, 14), 5, prefix=(12,))
    explain((12, 16, 12, 13, 14), 5, prefix=(12, 13))
```

## How do I check the order?

The queue check includes 648 histories across capacities 1 through 8, with each write starting from a known position. After writes 10 through 19 starting at slot 3, a four-cell replay includes records 16 through 19 in order, while a physical scan starts at 19.

```text
CPython 3.9.6 Darwin arm64 synthetic offline band log
same image cells (15, 16, 12, 13, 14) write 2 used 0
  read slots [] records []
same image cells (15, 16, 12, 13, 14) write 2 used 2
  read slots [0, 1] records [15, 16]
same image cells (15, 16, 12, 13, 14) write 2 used 5
  read slots [2, 3, 4, 0, 1] records [12, 13, 14, 15, 16]
other cursor cells (15, 16, 12, 13, 14) write 4 used 5
  read slots [4, 0, 1, 2, 3] records [14, 15, 16, 12, 13]
repeated values cells (0, 7, 7, 0) write 1 used 4
  read slots [1, 2, 3, 0] records [7, 7, 0, 0]
unused hole cells (None, 8, 9, None) write 3 used 2
  read slots [1, 2] records [8, 9]
live hole cells (None, 8, 9, None) write 3 used 3
  stop: hole inside live span
outside cells (15, 16, 12, 13, 14) write 5 used 3
  stop: bad next-write index
unknown count cells (15, 16, 12, 13, 14) write 2 used None
  stop: bad live count
too many cells (15, 16, 12, 13, 14) write 1 used 6
  stop: bad live count
empty storage cells () write 0 used 0
  stop: no cells
writing (10, 11, 12, 13, 14, 15, 16, 17, 18, 19) to 4 cells starting at slot 3
after 0 cells (None, None, None, None) write 3 used 0
  read slots [] records []
after 1 cells (None, None, None, 10) write 0 used 1
  read slots [3] records [10]
after 2 cells (11, None, None, 10) write 1 used 2
  read slots [3, 0] records [10, 11]
after 3 cells (11, 12, None, 10) write 2 used 3
  read slots [3, 0, 1] records [10, 11, 12]
after 4 cells (11, 12, 13, 10) write 3 used 4
  read slots [3, 0, 1, 2] records [10, 11, 12, 13]
after 5 cells (11, 12, 13, 14) write 0 used 4
  read slots [0, 1, 2, 3] records [11, 12, 13, 14]
after 6 cells (15, 12, 13, 14) write 1 used 4
  read slots [1, 2, 3, 0] records [12, 13, 14, 15]
after 7 cells (15, 16, 13, 14) write 2 used 4
  read slots [2, 3, 0, 1] records [13, 14, 15, 16]
after 8 cells (15, 16, 17, 14) write 3 used 4
  read slots [3, 0, 1, 2] records [14, 15, 16, 17]
after 9 cells (15, 16, 17, 18) write 0 used 4
  read slots [0, 1, 2, 3] records [15, 16, 17, 18]
after 10 cells (19, 16, 17, 18) write 1 used 4
  read slots [1, 2, 3, 0] records [16, 17, 18, 19]
capacity 1 {'empty': 1, 'partial': 0, 'full': 1, 'overwritten': 2} physical-order errors 0
capacity 2 {'empty': 2, 'partial': 2, 'full': 2, 'overwritten': 8} physical-order errors 5
capacity 3 {'empty': 3, 'partial': 6, 'full': 3, 'overwritten': 18} physical-order errors 15
capacity 4 {'empty': 4, 'partial': 12, 'full': 4, 'overwritten': 32} physical-order errors 30
capacity 5 {'empty': 5, 'partial': 20, 'full': 5, 'overwritten': 50} physical-order errors 50
capacity 6 {'empty': 6, 'partial': 30, 'full': 6, 'overwritten': 72} physical-order errors 75
capacity 7 {'empty': 7, 'partial': 42, 'full': 7, 'overwritten': 98} physical-order errors 105
capacity 8 {'empty': 8, 'partial': 56, 'full': 8, 'overwritten': 128} physical-order errors 140
deque comparisons 648
missing cursor: try all next-write positions
cells (15, 16, 12, 13, 14) live 5 first () last ()
  write [0] => (15, 16, 12, 13, 14)
  write [1] => (16, 12, 13, 14, 15)
  write [2] => (12, 13, 14, 15, 16)
  write [3] => (13, 14, 15, 16, 12)
  write [4] => (14, 15, 16, 12, 13)
  ambiguous: retain the snapshot
cells (15, 16, 12, 13, 14) live 5 first () last (15, 16)
  write [2] => (12, 13, 14, 15, 16)
  unique under supplied constraints
cells (15, 16, 12, 13, 14) live 5 first (12,) last (14,)
  check anchors or missing cells
cells (0, 7, 7, 0) live 4 first () last (0,)
  write [0] => (0, 7, 7, 0)
  write [1] => (7, 7, 0, 0)
  ambiguous: retain the snapshot
cells (0, 7, 7, 0) live 4 first () last (0, 0)
  write [1] => (7, 7, 0, 0)
  unique under supplied constraints
cells (1, 2, 1, 2) live 4 first (1,) last ()
  write [0, 2] => (1, 2, 1, 2)
  values known, pointer ambiguous
cells (5, 5, 5) live 3 first () last ()
  write [0, 1, 2] => (5, 5, 5)
  values known, pointer ambiguous
cells (None, 8, 9, None) live 2 first () last ()
  write [3] => (8, 9)
  unique under supplied constraints
cells (None, 8, 9, None) live 3 first () last ()
  check anchors or missing cells
cells (5, 6, 7) live 0 first () last ()
  write [0, 1, 2] => ()
  values known, pointer ambiguous
metadata = generation, write, used
stable old (6, 0, 4) (6, 0, 4) (10, 11, 12, 13)
  cursor/count match True decision [10, 11, 12, 13]
in progress (7, 0, 4) (7, 0, 4) (14, 15, 16, 17)
  cursor/count match True decision retry: writer active
cursor moved (6, 0, 4) (8, 1, 4) (14, 11, 12, 13)
  cursor/count match False decision retry: metadata changed
full turn (6, 0, 4) (8, 0, 4) (10, 11, 16, 17)
  cursor/count match True decision retry: metadata changed
stable new (8, 0, 4) (8, 0, 4) (14, 15, 16, 17)
  cursor/count match True decision [14, 15, 16, 17]
split point | copied cells | naive replay | generation check
1 (10, 15, 16, 17) [10, 15, 16, 17] retry: metadata changed
2 (10, 11, 16, 17) [10, 11, 16, 17] retry: metadata changed
3 (10, 11, 12, 17) [10, 11, 12, 17] retry: metadata changed
fully live binary logs, repeated sample values allowed
capacity | orders from no anchors | suffix needed to recover values
1 {1: 2} {0: 2}
2 {1: 2, 2: 2} {0: 2, 1: 2}
3 {1: 2, 3: 6} {0: 2, 1: 2, 2: 4}
4 {1: 2, 2: 2, 4: 12} {0: 2, 1: 4, 2: 6, 3: 4}
5 {1: 2, 5: 30} {0: 2, 1: 2, 2: 10, 3: 10, 4: 8}
6 {1: 2, 2: 2, 3: 6, 6: 54} {0: 2, 1: 6, 2: 18, 3: 24, 4: 10, 5: 4}
7 {1: 2, 7: 126} {0: 2, 1: 2, 2: 20, 3: 48, 4: 26, 5: 18, 6: 12}
8 {1: 2, 2: 2, 4: 12, 8: 240} {0: 2, 1: 6, 2: 34, 3: 92, 4: 64, 5: 32, 6: 18, 7: 8}
same integer label, two cursor conventions
label 0 next write [15, 16, 12, 13, 14] last written [16, 12, 13, 14, 15]
label 2 next write [12, 13, 14, 15, 16] last written [13, 14, 15, 16, 12]
label 4 next write [14, 15, 16, 12, 13] last written [15, 16, 12, 13, 14]
trusted oldest label, ambiguous physical copies
cells (12, 16, 12, 13, 14) live 5 first (12,) last ()
  write [0] => (12, 16, 12, 13, 14)
  write [2] => (12, 13, 14, 12, 16)
  ambiguous: retain the snapshot
cells (12, 16, 12, 13, 14) live 5 first (12, 13) last ()
  write [2] => (12, 13, 14, 12, 16)
  unique under supplied constraints
```

**FAQ**

**Sort equal samples?** A log with two zeros and two sevens has no unique start without a cursor or other evidence.

**Missing count?** Stop. A live count of 0 allows five occupied cells without a single current record.

[Alloop phone sync checks](https://alloop.ai/blog/health-connect-not-syncing-watch-data)  
[Byte limits](https://subscriptionfreetech.hashnode.dev/how-much-band-history-fits-in-a-rolling-byte-budget)

[Back to the project index](../README.md)
