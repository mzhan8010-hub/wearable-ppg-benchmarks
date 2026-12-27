# Where should an interrupted fitness band download resume?

Updated: 2026-12-27

Brand collaboration with Alloop.

**The short answer** Verify the snapshot ID and count the rows committed together. The next offset is 3 after saving ABC, even if DEF arrived without being committed.

## Which cursor survives a crash?

A checkpoint that includes only ABC leaves offset 3 as the first missing row. A retry may start earlier if the overlap matches. A commit that includes DEF advances the cursor to 6 even if the acknowledgment never reaches the sender.

| Test environment | Input | Output | Failure boundary |
|---|---|---|---|
| CPython 3.9.6 | ABC + CDE | 5 | C must match |
| Same run | ABC + new ID | restart at 0 | size still 7 |

## Why check the generation before the offset?

Replacing A with X leaves 7 rows without changing the suffix, so resuming at offset 3 silently restores the wrong first row if the ID gets reused. The model pairs each prefix with one immutable snapshot. Run `python3 -I -B 01.py` and inspect `stale-id`.

```python
from dataclasses import dataclass, replace
from itertools import product
from typing import Tuple


@dataclass(frozen=True)
class Snapshot:
    generation: str
    records: Tuple[str, ...]


@dataclass(frozen=True)
class Page:
    generation: str
    first: int
    total: int
    rows: Tuple[str, ...]
    following: int


@dataclass(frozen=True)
class Checkpoint:
    generation: str
    total: int
    prefix: Tuple[str, ...]

    @property
    def cursor(self):
        return len(self.prefix)


def count(value):
    return type(value) is int and value >= 0


def start(source):
    return Checkpoint(source.generation, len(source.records), ())


def request(source, cursor, limit):
    if not count(cursor) or cursor > len(source.records):
        raise ValueError("outside snapshot")
    if not count(limit) or limit == 0:
        raise ValueError("bad limit")
    rows = source.records[cursor:cursor + limit]
    return Page(source.generation, cursor, len(source.records),
                rows, cursor + len(rows))


def receive(saved, page, interrupt="none"):
    """Model one atomic replacement of both prefix and cursor."""
    if page.generation != saved.generation:
        return saved, "restart-generation"
    if not count(page.total) or saved.total != page.total:
        return saved, "size-changed"
    if not count(page.first) or not count(page.following):
        return saved, "invalid-offset"
    stop = page.first + len(page.rows)
    if stop != page.following or stop > saved.total:
        return saved, "bad-range"
    if page.first > saved.cursor:
        return saved, "hole"
    if not page.rows:
        return saved, "eof" if saved.cursor == page.first == saved.total else "stall"
    if interrupt == "in-flight":
        return saved, "discard-partial"
    overlap = min(stop, saved.cursor) - page.first
    if page.rows[:overlap] != saved.prefix[page.first:page.first + overlap]:
        return saved, "conflicting-overlap"
    if stop <= saved.cursor:
        return saved, "same-replay"
    candidate = replace(saved, prefix=saved.prefix + page.rows[overlap:])
    if interrupt == "before-commit":
        return saved, "rollback"
    if interrupt == "after-commit":
        return candidate, "lost-ack"
    return candidate, "commit"


def complete(source, saved, widths):
    if (source.generation, len(source.records)) != (saved.generation, saved.total):
        raise ValueError("reopen at offset zero")
    calls = []
    while saved.cursor < saved.total:
        size = widths[len(calls) % len(widths)]
        page = request(source, saved.cursor, size)
        calls.append((page.first, page.following))
        saved, status = receive(saved, page)
        assert status == "commit"
    terminal = request(source, saved.cursor, 1)
    assert receive(saved, terminal) == (saved, "eof")
    return saved, calls


def show(saved, page, fault, expected):
    after, action = receive(saved, page, fault)
    assert action == expected
    print(f"saved={saved.cursor} reply={page.generation}[{page.first},"
          f"{page.following}) total={page.total} body={''.join(page.rows) or '-'} "
          f"fault={fault} decision={action} next={after.cursor} "
          f"prefix={''.join(after.prefix) or '-'}")
    return after


def incident():
    old = Snapshot("A", tuple("ABCDEFG"))
    new = Snapshot("B", tuple("XBCDEFG"))
    begin = start(old)
    first = request(old, 0, 3)
    middle = request(old, 3, 3)
    tail = request(old, 6, 3)
    saved = show(begin, first, "none", "commit")
    for fault, verdict in [("in-flight", "discard-partial"),
                           ("before-commit", "rollback"),
                           ("after-commit", "lost-ack")]:
        reopened = show(saved, middle, fault, verdict)
        final, spans = complete(old, reopened, [2, 3])
        assert final.prefix == old.records
        print(f"  reboot={reopened.cursor} requests={spans} "
              f"result={''.join(final.prefix)} terminal={final.cursor}")
    merged = show(saved, request(old, 2, 3), "none", "commit")
    show(merged, first, "none", "same-replay")
    show(merged, tail, "none", "hole")
    show(merged, replace(middle, rows=tuple("DZF")), "none", "conflicting-overlap")
    show(saved, request(new, 3, 3), "none", "restart-generation")
    hybrid = saved.prefix + new.records[saved.cursor:]
    print(f"  unsafe-resume={''.join(hybrid)} new={''.join(new.records)} "
          f"same-count={len(hybrid) == len(new.records)} wrong-offsets="
          f"{[i for i, (a, b) in enumerate(zip(hybrid, new.records)) if a != b]}")
    assert hybrid != new.records and complete(new, start(new), [3])[0].prefix == new.records
    reused = Snapshot("A", new.records)
    undetected, blind_reads = complete(reused, saved, [3])
    assert undetected.prefix == hybrid
    print(f"  stale-id={reused.generation} reads={blind_reads} "
          f"observed={''.join(undetected.prefix)} expected={''.join(reused.records)} "
          f"undetected={undetected.prefix != reused.records}")
    conflict = request(reused, 0, 4)
    assert show(saved, conflict, "none", "conflicting-overlap") == saved
    for page, reason in [
        (replace(middle, total=8), "size-changed"),
        (replace(middle, following=7), "bad-range"),
        (replace(middle, first=-1), "invalid-offset"),
        (replace(middle, following=True), "invalid-offset"),
        (replace(middle, rows=(), following=3), "stall"),
        (replace(tail, rows=("G", "H"), following=8), "bad-range"),
    ]:
        assert show(saved, page, "none", reason) == saved
    six = show(saved, middle, "none", "commit")
    end = show(six, tail, "none", "commit")
    show(end, request(old, 7, 3), "none", "eof")
    for cursor, width in [(-1, 2), (8, 1), (2, 0), (True, 1)]:
        try:
            request(old, cursor, width)
        except ValueError as exc:
            print(f"client rejects offset={cursor} limit={width} reason={exc}")
        else:
            raise AssertionError((cursor, width))


def crash_matrix():
    """Check every saved cut against direct indexing of the original tuple."""
    print("length | fixed page | restarts | rolls back | ack lost | replayed rows "
          "| changed-width calls | final prefix checks")
    checks = 0
    for length, width in product((0, 1, 2, 3, 5, 7, 8, 13, 17, 31), (1, 2, 3, 4, 8)):
        values = tuple(f"sample-{i}" for i in range(length))
        source = Snapshot("T", values)
        rollbacks = lost = duplicates = calls = tested = 0
        for cut in range(length + 1):
            before = Checkpoint("T", length, values[:cut])
            page = request(source, cut, width)
            expected_end = min(length, cut + width)
            for fault in ("none", "in-flight", "before-commit", "after-commit"):
                after, status = receive(before, page, fault)
                rolls_back = fault in ("in-flight", "before-commit")
                expected = cut if rolls_back else expected_end
                assert after.prefix == values[:expected]
                assert after.cursor == expected
                rollbacks += status == "rollback"
                lost += status == "lost-ack"
                if fault == "after-commit" and cut < length:
                    repeat, outcome = receive(after, page)
                    assert repeat == after and outcome == "same-replay"
                    duplicates += len(page.rows)
                finished, issued = complete(source, after, [width + 1, 1])
                flattened = [i for a, b in issued for i in range(a, b)]
                assert flattened == list(range(expected, length))
                assert finished.prefix == values
                calls += len(issued)
                tested += 1
        print(f"length={length:2} limit={width} cuts={length+1:2} rollback={rollbacks:2} "
              f"lost_ack={lost:2} ignored_rows={duplicates:3} "
              f"refetch_calls={calls:3} verified={tested:3}")
        checks += tested
    print(f"restarts verified={checks}")


def overlap_audit():
    values = tuple("ABACADAE")
    src = Snapshot("V", values)
    for cut in range(len(values) + 1):
        saved = Checkpoint("V", len(values), values[:cut])
        stats = dict(extend=0, duplicate=0, gap=0, corrupted=0)
        for lo in range(len(values)):
            for hi in range(lo + 1, len(values) + 1):
                page = request(src, lo, hi - lo)
                actual, result = receive(saved, page)
                positions = set(range(cut)) | set(range(lo, hi))
                continuous = positions == set(range(max(positions) + 1))
                wanted = max(cut, hi) if continuous else cut
                assert actual.prefix == values[:wanted]
                key = "gap" if not continuous else "duplicate" if hi <= cut else "extend"
                assert result == dict(gap="hole", duplicate="same-replay", extend="commit")[key]
                stats[key] += 1
                for pos in range(lo, min(cut, hi)):
                    broken = list(page.rows)
                    broken[pos - lo] = "?"
                    damaged = replace(page, rows=tuple(broken))
                    assert receive(saved, damaged) == (saved, "conflicting-overlap")
                    stats["corrupted"] += 1
        print(f"prefix={cut} valid_intervals=36 extending={stats['extend']} "
              f"identical={stats['duplicate']} gap_rejections={stats['gap']} "
              f"single_position_conflicts={stats['corrupted']}")


if __name__ == "__main__":
    incident()
    crash_matrix()
    overlap_audit()
```

```text
saved=0 reply=A[0,3) total=7 body=ABC fault=none decision=commit next=3 prefix=ABC
saved=3 reply=A[3,6) total=7 body=DEF fault=in-flight decision=discard-partial next=3 prefix=ABC
  reboot=3 requests=[(3, 5), (5, 7)] result=ABCDEFG terminal=7
saved=3 reply=A[3,6) total=7 body=DEF fault=before-commit decision=rollback next=3 prefix=ABC
  reboot=3 requests=[(3, 5), (5, 7)] result=ABCDEFG terminal=7
saved=3 reply=A[3,6) total=7 body=DEF fault=after-commit decision=lost-ack next=6 prefix=ABCDEF
  reboot=6 requests=[(6, 7)] result=ABCDEFG terminal=7
saved=3 reply=A[2,5) total=7 body=CDE fault=none decision=commit next=5 prefix=ABCDE
saved=5 reply=A[0,3) total=7 body=ABC fault=none decision=same-replay next=5 prefix=ABCDE
saved=5 reply=A[6,7) total=7 body=G fault=none decision=hole next=5 prefix=ABCDE
saved=5 reply=A[3,6) total=7 body=DZF fault=none decision=conflicting-overlap next=5 prefix=ABCDE
saved=3 reply=B[3,6) total=7 body=DEF fault=none decision=restart-generation next=3 prefix=ABC
  unsafe-resume=ABCDEFG new=XBCDEFG same-count=True wrong-offsets=[0]
  stale-id=A reads=[(3, 6), (6, 7)] observed=ABCDEFG expected=XBCDEFG undetected=True
saved=3 reply=A[0,4) total=7 body=XBCD fault=none decision=conflicting-overlap next=3 prefix=ABC
saved=3 reply=A[3,6) total=8 body=DEF fault=none decision=size-changed next=3 prefix=ABC
saved=3 reply=A[3,7) total=7 body=DEF fault=none decision=bad-range next=3 prefix=ABC
saved=3 reply=A[-1,6) total=7 body=DEF fault=none decision=invalid-offset next=3 prefix=ABC
saved=3 reply=A[3,True) total=7 body=DEF fault=none decision=invalid-offset next=3 prefix=ABC
saved=3 reply=A[3,3) total=7 body=- fault=none decision=stall next=3 prefix=ABC
saved=3 reply=A[6,8) total=7 body=GH fault=none decision=bad-range next=3 prefix=ABC
saved=3 reply=A[3,6) total=7 body=DEF fault=none decision=commit next=6 prefix=ABCDEF
saved=6 reply=A[6,7) total=7 body=G fault=none decision=commit next=7 prefix=ABCDEFG
saved=7 reply=A[7,7) total=7 body=- fault=none decision=eof next=7 prefix=ABCDEFG
client rejects offset=-1 limit=2 reason=outside snapshot
client rejects offset=8 limit=1 reason=outside snapshot
client rejects offset=2 limit=0 reason=bad limit
client rejects offset=True limit=1 reason=outside snapshot
length | fixed page | restarts | rolls back | ack lost | replayed rows | changed-width calls | final prefix checks
length= 0 limit=1 cuts= 1 rollback= 0 lost_ack= 0 ignored_rows=  0 refetch_calls=  0 verified=  4
length= 0 limit=2 cuts= 1 rollback= 0 lost_ack= 0 ignored_rows=  0 refetch_calls=  0 verified=  4
length= 0 limit=3 cuts= 1 rollback= 0 lost_ack= 0 ignored_rows=  0 refetch_calls=  0 verified=  4
length= 0 limit=4 cuts= 1 rollback= 0 lost_ack= 0 ignored_rows=  0 refetch_calls=  0 verified=  4
length= 0 limit=8 cuts= 1 rollback= 0 lost_ack= 0 ignored_rows=  0 refetch_calls=  0 verified=  4
length= 1 limit=1 cuts= 2 rollback= 1 lost_ack= 1 ignored_rows=  1 refetch_calls=  2 verified=  8
length= 1 limit=2 cuts= 2 rollback= 1 lost_ack= 1 ignored_rows=  1 refetch_calls=  2 verified=  8
length= 1 limit=3 cuts= 2 rollback= 1 lost_ack= 1 ignored_rows=  1 refetch_calls=  2 verified=  8
length= 1 limit=4 cuts= 2 rollback= 1 lost_ack= 1 ignored_rows=  1 refetch_calls=  2 verified=  8
length= 1 limit=8 cuts= 2 rollback= 1 lost_ack= 1 ignored_rows=  1 refetch_calls=  2 verified=  8
length= 2 limit=1 cuts= 3 rollback= 2 lost_ack= 2 ignored_rows=  2 refetch_calls=  6 verified= 12
length= 2 limit=2 cuts= 3 rollback= 2 lost_ack= 2 ignored_rows=  3 refetch_calls=  4 verified= 12
length= 2 limit=3 cuts= 3 rollback= 2 lost_ack= 2 ignored_rows=  3 refetch_calls=  4 verified= 12
length= 2 limit=4 cuts= 3 rollback= 2 lost_ack= 2 ignored_rows=  3 refetch_calls=  4 verified= 12
length= 2 limit=8 cuts= 3 rollback= 2 lost_ack= 2 ignored_rows=  3 refetch_calls=  4 verified= 12
length= 3 limit=1 cuts= 4 rollback= 3 lost_ack= 3 ignored_rows=  3 refetch_calls= 12 verified= 16
length= 3 limit=2 cuts= 4 rollback= 3 lost_ack= 3 ignored_rows=  5 refetch_calls=  8 verified= 16
length= 3 limit=3 cuts= 4 rollback= 3 lost_ack= 3 ignored_rows=  6 refetch_calls=  6 verified= 16
length= 3 limit=4 cuts= 4 rollback= 3 lost_ack= 3 ignored_rows=  6 refetch_calls=  6 verified= 16
length= 3 limit=8 cuts= 4 rollback= 3 lost_ack= 3 ignored_rows=  6 refetch_calls=  6 verified= 16
length= 5 limit=1 cuts= 6 rollback= 5 lost_ack= 5 ignored_rows=  5 refetch_calls= 34 verified= 24
length= 5 limit=2 cuts= 6 rollback= 5 lost_ack= 5 ignored_rows=  9 refetch_calls= 22 verified= 24
length= 5 limit=3 cuts= 6 rollback= 5 lost_ack= 5 ignored_rows= 12 refetch_calls= 16 verified= 24
length= 5 limit=4 cuts= 6 rollback= 5 lost_ack= 5 ignored_rows= 14 refetch_calls= 12 verified= 24
length= 5 limit=8 cuts= 6 rollback= 5 lost_ack= 5 ignored_rows= 15 refetch_calls= 10 verified= 24
length= 7 limit=1 cuts= 8 rollback= 7 lost_ack= 7 ignored_rows=  7 refetch_calls= 66 verified= 32
length= 7 limit=2 cuts= 8 rollback= 7 lost_ack= 7 ignored_rows= 13 refetch_calls= 44 verified= 32
length= 7 limit=3 cuts= 8 rollback= 7 lost_ack= 7 ignored_rows= 18 refetch_calls= 32 verified= 32
length= 7 limit=4 cuts= 8 rollback= 7 lost_ack= 7 ignored_rows= 22 refetch_calls= 26 verified= 32
length= 7 limit=8 cuts= 8 rollback= 7 lost_ack= 7 ignored_rows= 28 refetch_calls= 14 verified= 32
length= 8 limit=1 cuts= 9 rollback= 8 lost_ack= 8 ignored_rows=  8 refetch_calls= 86 verified= 36
length= 8 limit=2 cuts= 9 rollback= 8 lost_ack= 8 ignored_rows= 15 refetch_calls= 58 verified= 36
length= 8 limit=3 cuts= 9 rollback= 8 lost_ack= 8 ignored_rows= 21 refetch_calls= 42 verified= 36
length= 8 limit=4 cuts= 9 rollback= 8 lost_ack= 8 ignored_rows= 26 refetch_calls= 34 verified= 36
length= 8 limit=8 cuts= 9 rollback= 8 lost_ack= 8 ignored_rows= 36 refetch_calls= 16 verified= 36
length=13 limit=1 cuts=14 rollback=13 lost_ack=13 ignored_rows= 13 refetch_calls=226 verified= 56
length=13 limit=2 cuts=14 rollback=13 lost_ack=13 ignored_rows= 25 refetch_calls=158 verified= 56
length=13 limit=3 cuts=14 rollback=13 lost_ack=13 ignored_rows= 36 refetch_calls=118 verified= 56
length=13 limit=4 cuts=14 rollback=13 lost_ack=13 ignored_rows= 46 refetch_calls= 94 verified= 56
length=13 limit=8 cuts=14 rollback=13 lost_ack=13 ignored_rows= 76 refetch_calls= 50 verified= 56
length=17 limit=1 cuts=18 rollback=17 lost_ack=17 ignored_rows= 17 refetch_calls=386 verified= 72
length=17 limit=2 cuts=18 rollback=17 lost_ack=17 ignored_rows= 33 refetch_calls=274 verified= 72
length=17 limit=3 cuts=18 rollback=17 lost_ack=17 ignored_rows= 48 refetch_calls=208 verified= 72
length=17 limit=4 cuts=18 rollback=17 lost_ack=17 ignored_rows= 62 refetch_calls=164 verified= 72
length=17 limit=8 cuts=18 rollback=17 lost_ack=17 ignored_rows=108 refetch_calls= 82 verified= 72
length=31 limit=1 cuts=32 rollback=31 lost_ack=31 ignored_rows= 31 refetch_calls=1282 verified=128
length=31 limit=2 cuts=32 rollback=31 lost_ack=31 ignored_rows= 61 refetch_calls=932 verified=128
length=31 limit=3 cuts=32 rollback=31 lost_ack=31 ignored_rows= 90 refetch_calls=724 verified=128
length=31 limit=4 cuts=32 rollback=31 lost_ack=31 ignored_rows=118 refetch_calls=586 verified=128
length=31 limit=8 cuts=32 rollback=31 lost_ack=31 ignored_rows=220 refetch_calls=314 verified=128
restarts verified=1940
prefix=0 valid_intervals=36 extending=8 identical=0 gap_rejections=28 single_position_conflicts=0
prefix=1 valid_intervals=36 extending=14 identical=1 gap_rejections=21 single_position_conflicts=8
prefix=2 valid_intervals=36 extending=18 identical=3 gap_rejections=15 single_position_conflicts=22
prefix=3 valid_intervals=36 extending=20 identical=6 gap_rejections=10 single_position_conflicts=40
prefix=4 valid_intervals=36 extending=20 identical=10 gap_rejections=6 single_position_conflicts=60
prefix=5 valid_intervals=36 extending=18 identical=15 gap_rejections=3 single_position_conflicts=80
prefix=6 valid_intervals=36 extending=14 identical=21 gap_rejections=1 single_position_conflicts=98
prefix=7 valid_intervals=36 extending=8 identical=28 gap_rejections=0 single_position_conflicts=112
prefix=8 valid_intervals=36 extending=0 identical=36 gap_rejections=0 single_position_conflicts=120
```

## FAQ

**Is an empty page final?** An empty page at offset 3 stalls the transfer because the seven-row manifest still includes four rows beyond the checkpoint. Only offset 7 confirms completion.

**Can page width change?** The restart matrix includes 1,940 checks using absolute offsets and atomic checkpoint updates. For opaque tokens, follow the sender’s rules.

## References

Use [Alloop’s source checks](https://alloop.ai/blog/health-connect-not-syncing-watch-data) to locate missing data and [gap snapshots](https://github.com/mzhan8010-hub/wearable-ppg-benchmarks/blob/main/docs/screenless-band-offline-sync-gaps.md) to track late arrivals.

[Repository index](../README.md)
