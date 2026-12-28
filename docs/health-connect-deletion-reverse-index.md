# Which screenless band row should a Health Connect deletion remove?

Updated: 2026-12-28

**The short answer** — Look up the saved ID and verify the row before removing it. Replaying hc-17 twice removes one walk without touching the local note.

Written in partnership with Alloop. The Python test uses invented records.

## Why keep a reverse index for a mixed feed?

Health Connect sends a deletion ID without the record type, so save both when importing a walk or sleep record. The clean index pairs hc-17 with walk/w1 alone, letting the receiver remove that walk while keeping two other synced rows and a private note.

| Test environment | Input | Output | Failure boundary |
|---|---|---|---|
| Python 3.9.6 | 48 isolated events | 18 removals | 6 collisions held |
| Same interpreter | walk stream, hc-23 | wrong-stream | sleep row retained |

## What happens if the local index is wrong?

The damaged index includes two targets for hc-17, so the receiver holds both rows even when the feed names one type. A pointer to walk/w1 also fails the hc-17 check after an ID change, leaving the replacement intact without trusting the old address.

```python
from collections import Counter
from itertools import product

"""Mock receiving store. No Android dependencies or live health records.
Each entry is (data type, local row, synchronized Health Connect ID).
A local note is deliberately outside the synchronization index."""
BASE = (("walk", "w1", "hc-17"), ("sleep", "s1", "hc-23"),
        ("walk", "w2", "hc-42"), ("note", "memo", None))
KINDS = ("walk", "sleep")
EVENTS = ("hc-17", "hc-23", "hc-42", "hc-new")


def build(rows):
    local = {}
    reverse = {}
    for kind, key, remote in rows:
        address = kind, key
        if address in local:
            raise ValueError("duplicate local key")
        local[address] = remote
        if remote is not None:
            if not isinstance(remote, str) or not remote.strip():
                raise ValueError("bad remote ID")
            reverse.setdefault(remote, set()).add(address)
    return local, reverse


def receive(local, reverse, remote, stream=None):
    if stream is not None and stream not in KINDS:
        raise ValueError("bad stream")
    if not isinstance(remote, str) or not remote.strip():
        return "invalid", ()
    addresses = reverse.get(remote, set())
    candidates = tuple(sorted(addresses))
    if not addresses:
        return "unresolved", candidates
    if len(addresses) != 1:
        return "collision", candidates
    address, = addresses
    if stream is not None and address[0] != stream:
        return "wrong-stream", candidates
    if local.get(address) != remote:
        return "stale-index", candidates
    del local[address]
    del reverse[remote]
    return "removed", candidates


def reference(rows, remote, stream):
    # Independent scan of the original rows, with no reverse lookup.
    hits = [(kind, key) for kind, key, value in rows if value == remote]
    if len(hits) != 1:
        return set()
    if stream is not None and hits[0][0] != stream:
        return set()
    return set(hits)


def display(keys):
    return ",".join(kind + "/" + key for kind, key in sorted(keys)) or "-"


def check_step(local, reverse, remote, stream):
    before = local.copy()
    expected = reference([(k, i, v) for (k, i), v in before.items()],
                         remote, stream)
    result, matches = receive(local, reverse, remote, stream)
    removed = before.keys() - local.keys()
    assert expected == removed
    assert (result == "removed") == (len(removed) == 1)
    assert local == {k: v for k, v in before.items() if k not in removed}
    assert ("note", "memo") in local
    assert all((value is None or key in reverse[value])
               for key, value in local.items())
    return result, matches, removed


def damaged_store():
    # These are deliberately inconsistent local states, not platform behavior.
    return {
        "clean": BASE,
        "same-type": BASE + (("walk", "w3", "hc-17"),),
        "cross-type": BASE + (("sleep", "s2", "hc-17"),),
        "missing": tuple(row for row in BASE if row[2] != "hc-17"),
    }


print("Single-event matrix | stream * means ID only | each row starts fresh")
print("store stream id => verdict | candidates | removed | surviving local rows")
tally = Counter()
for label, rows in damaged_store().items():
    for stream, remote in product((None,) + KINDS, EVENTS):
        table, index = build(rows)
        decision, found, gone = check_step(table, index, remote, stream)
        tally[decision] += 1
        print(label, stream or "*", remote, "=>", decision, "|", display(found),
              "|", display(gone), "|", display(table))
print("matrix:", sorted(tally.items()))


def path(rows, events, stream=None):
    table, index = build(rows)
    deleted, results = [], []
    for remote in events:
        result, _, gone = check_step(table, index, remote, stream)
        results.append(result)
        deleted.extend(gone)
    assert len(set(deleted)) == len(deleted)
    return tuple(results), display(deleted), display(table)


print("Ordered pairs | first,second | verdicts | removed overall | remaining")
for label, rows in damaged_store().items():
    for first, second in product(EVENTS, repeat=2):
        results, deleted, left = path(rows, (first, second))
        print(label, first, second, "|", "/".join(results), "|", deleted,
              "|", left)
        reversed_path = path(rows, (second, first))
        assert (deleted, left) == reversed_path[1:]


print("Exhaustive length-four replay | store stream | sequences by delete count")
for label, rows in damaged_store().items():
    for stream in (None,) + KINDS:
        histogram = Counter()
        outcomes = Counter()
        for sequence in product(EVENTS, repeat=4):
            decisions, removed, remaining = path(rows, sequence, stream)
            transitions = decisions.count("removed")
            histogram[transitions] += 1
            outcomes.update(decisions)
            # A second pass over IDs already consumed cannot remove another row.
            twice = path(rows, sequence * 2, stream)
            assert "removed" not in twice[0][4:]
            assert twice[1:] == (removed, remaining)
        assert sum(histogram.values()) == len(EVENTS) ** 4
        print(label, stream or "*", "|", sorted(histogram.items()),
              "| events", sorted(outcomes.items()))

print("Fault injection | token scope cannot repair a damaged ID index")
for address in (("walk", "w1"), ("walk", "w2"), ("sleep", "s1")):
    for fault in ("missing-row", "renamed", "bad-pointer", "no-pointer"):
        table, index = build(BASE)
        remote = table[address]
        if fault == "missing-row":
            del table[address]
        elif fault == "renamed":
            table[address] = "hc-replaced"
        elif fault == "bad-pointer":
            index[remote] = {("note", "memo")}
        else:
            del index[remote]
        before = table.copy()
        result, matches = receive(table, index, remote)
        assert result == ("unresolved" if fault == "no-pointer" else "stale-index")
        assert before == table
        print(remote, fault, "=>", result, "| indexed", display(matches),
              "| kept", display(table))
for invalid in (None, "", " ", 17, False):
    table, index = build(BASE)
    assert receive(table, index, invalid)[0] == "invalid"
    assert table == build(BASE)[0]
print("invalid ID checks:", 5, "unchanged")
```

```text
Single-event matrix | stream * means ID only | each row starts fresh
store stream id => verdict | candidates | removed | surviving local rows
clean * hc-17 => removed | walk/w1 | walk/w1 | note/memo,sleep/s1,walk/w2
clean * hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,walk/w1,walk/w2
clean * hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1,walk/w1
clean * hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w1,walk/w2
clean walk hc-17 => removed | walk/w1 | walk/w1 | note/memo,sleep/s1,walk/w2
clean walk hc-23 => wrong-stream | sleep/s1 | - | note/memo,sleep/s1,walk/w1,walk/w2
clean walk hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1,walk/w1
clean walk hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w1,walk/w2
clean sleep hc-17 => wrong-stream | walk/w1 | - | note/memo,sleep/s1,walk/w1,walk/w2
clean sleep hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,walk/w1,walk/w2
clean sleep hc-42 => wrong-stream | walk/w2 | - | note/memo,sleep/s1,walk/w1,walk/w2
clean sleep hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w1,walk/w2
same-type * hc-17 => collision | walk/w1,walk/w3 | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type * hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type * hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type * hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type walk hc-17 => collision | walk/w1,walk/w3 | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type walk hc-23 => wrong-stream | sleep/s1 | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type walk hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type walk hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type sleep hc-17 => collision | walk/w1,walk/w3 | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type sleep hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type sleep hc-42 => wrong-stream | walk/w2 | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type sleep hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
cross-type * hc-17 => collision | sleep/s2,walk/w1 | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type * hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type * hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type * hc-new => unresolved | - | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type walk hc-17 => collision | sleep/s2,walk/w1 | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type walk hc-23 => wrong-stream | sleep/s1 | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type walk hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type walk hc-new => unresolved | - | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type sleep hc-17 => collision | sleep/s2,walk/w1 | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type sleep hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type sleep hc-42 => wrong-stream | walk/w2 | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type sleep hc-new => unresolved | - | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
missing * hc-17 => unresolved | - | - | note/memo,sleep/s1,walk/w2
missing * hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,walk/w2
missing * hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1
missing * hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w2
missing walk hc-17 => unresolved | - | - | note/memo,sleep/s1,walk/w2
missing walk hc-23 => wrong-stream | sleep/s1 | - | note/memo,sleep/s1,walk/w2
missing walk hc-42 => removed | walk/w2 | walk/w2 | note/memo,sleep/s1
missing walk hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w2
missing sleep hc-17 => unresolved | - | - | note/memo,sleep/s1,walk/w2
missing sleep hc-23 => removed | sleep/s1 | sleep/s1 | note/memo,walk/w2
missing sleep hc-42 => wrong-stream | walk/w2 | - | note/memo,sleep/s1,walk/w2
missing sleep hc-new => unresolved | - | - | note/memo,sleep/s1,walk/w2
matrix: [('collision', 6), ('removed', 18), ('unresolved', 15), ('wrong-stream', 9)]
Ordered pairs | first,second | verdicts | removed overall | remaining
clean hc-17 hc-17 | removed/unresolved | walk/w1 | note/memo,sleep/s1,walk/w2
clean hc-17 hc-23 | removed/removed | sleep/s1,walk/w1 | note/memo,walk/w2
clean hc-17 hc-42 | removed/removed | walk/w1,walk/w2 | note/memo,sleep/s1
clean hc-17 hc-new | removed/unresolved | walk/w1 | note/memo,sleep/s1,walk/w2
clean hc-23 hc-17 | removed/removed | sleep/s1,walk/w1 | note/memo,walk/w2
clean hc-23 hc-23 | removed/unresolved | sleep/s1 | note/memo,walk/w1,walk/w2
clean hc-23 hc-42 | removed/removed | sleep/s1,walk/w2 | note/memo,walk/w1
clean hc-23 hc-new | removed/unresolved | sleep/s1 | note/memo,walk/w1,walk/w2
clean hc-42 hc-17 | removed/removed | walk/w1,walk/w2 | note/memo,sleep/s1
clean hc-42 hc-23 | removed/removed | sleep/s1,walk/w2 | note/memo,walk/w1
clean hc-42 hc-42 | removed/unresolved | walk/w2 | note/memo,sleep/s1,walk/w1
clean hc-42 hc-new | removed/unresolved | walk/w2 | note/memo,sleep/s1,walk/w1
clean hc-new hc-17 | unresolved/removed | walk/w1 | note/memo,sleep/s1,walk/w2
clean hc-new hc-23 | unresolved/removed | sleep/s1 | note/memo,walk/w1,walk/w2
clean hc-new hc-42 | unresolved/removed | walk/w2 | note/memo,sleep/s1,walk/w1
clean hc-new hc-new | unresolved/unresolved | - | note/memo,sleep/s1,walk/w1,walk/w2
same-type hc-17 hc-17 | collision/collision | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type hc-17 hc-23 | collision/removed | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type hc-17 hc-42 | collision/removed | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type hc-17 hc-new | collision/unresolved | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type hc-23 hc-17 | removed/collision | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type hc-23 hc-23 | removed/unresolved | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type hc-23 hc-42 | removed/removed | sleep/s1,walk/w2 | note/memo,walk/w1,walk/w3
same-type hc-23 hc-new | removed/unresolved | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type hc-42 hc-17 | removed/collision | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type hc-42 hc-23 | removed/removed | sleep/s1,walk/w2 | note/memo,walk/w1,walk/w3
same-type hc-42 hc-42 | removed/unresolved | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type hc-42 hc-new | removed/unresolved | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type hc-new hc-17 | unresolved/collision | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
same-type hc-new hc-23 | unresolved/removed | sleep/s1 | note/memo,walk/w1,walk/w2,walk/w3
same-type hc-new hc-42 | unresolved/removed | walk/w2 | note/memo,sleep/s1,walk/w1,walk/w3
same-type hc-new hc-new | unresolved/unresolved | - | note/memo,sleep/s1,walk/w1,walk/w2,walk/w3
cross-type hc-17 hc-17 | collision/collision | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type hc-17 hc-23 | collision/removed | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type hc-17 hc-42 | collision/removed | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type hc-17 hc-new | collision/unresolved | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type hc-23 hc-17 | removed/collision | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type hc-23 hc-23 | removed/unresolved | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type hc-23 hc-42 | removed/removed | sleep/s1,walk/w2 | note/memo,sleep/s2,walk/w1
cross-type hc-23 hc-new | removed/unresolved | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type hc-42 hc-17 | removed/collision | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type hc-42 hc-23 | removed/removed | sleep/s1,walk/w2 | note/memo,sleep/s2,walk/w1
cross-type hc-42 hc-42 | removed/unresolved | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type hc-42 hc-new | removed/unresolved | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type hc-new hc-17 | unresolved/collision | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
cross-type hc-new hc-23 | unresolved/removed | sleep/s1 | note/memo,sleep/s2,walk/w1,walk/w2
cross-type hc-new hc-42 | unresolved/removed | walk/w2 | note/memo,sleep/s1,sleep/s2,walk/w1
cross-type hc-new hc-new | unresolved/unresolved | - | note/memo,sleep/s1,sleep/s2,walk/w1,walk/w2
missing hc-17 hc-17 | unresolved/unresolved | - | note/memo,sleep/s1,walk/w2
missing hc-17 hc-23 | unresolved/removed | sleep/s1 | note/memo,walk/w2
missing hc-17 hc-42 | unresolved/removed | walk/w2 | note/memo,sleep/s1
missing hc-17 hc-new | unresolved/unresolved | - | note/memo,sleep/s1,walk/w2
missing hc-23 hc-17 | removed/unresolved | sleep/s1 | note/memo,walk/w2
missing hc-23 hc-23 | removed/unresolved | sleep/s1 | note/memo,walk/w2
missing hc-23 hc-42 | removed/removed | sleep/s1,walk/w2 | note/memo
missing hc-23 hc-new | removed/unresolved | sleep/s1 | note/memo,walk/w2
missing hc-42 hc-17 | removed/unresolved | walk/w2 | note/memo,sleep/s1
missing hc-42 hc-23 | removed/removed | sleep/s1,walk/w2 | note/memo
missing hc-42 hc-42 | removed/unresolved | walk/w2 | note/memo,sleep/s1
missing hc-42 hc-new | removed/unresolved | walk/w2 | note/memo,sleep/s1
missing hc-new hc-17 | unresolved/unresolved | - | note/memo,sleep/s1,walk/w2
missing hc-new hc-23 | unresolved/removed | sleep/s1 | note/memo,walk/w2
missing hc-new hc-42 | unresolved/removed | walk/w2 | note/memo,sleep/s1
missing hc-new hc-new | unresolved/unresolved | - | note/memo,sleep/s1,walk/w2
Exhaustive length-four replay | store stream | sequences by delete count
clean * | [(0, 1), (1, 45), (2, 150), (3, 60)] | events [('removed', 525), ('unresolved', 499)]
clean walk | [(0, 16), (1, 130), (2, 110)] | events [('removed', 350), ('unresolved', 418), ('wrong-stream', 256)]
clean sleep | [(0, 81), (1, 175)] | events [('removed', 175), ('unresolved', 337), ('wrong-stream', 512)]
same-type * | [(0, 16), (1, 130), (2, 110)] | events [('collision', 256), ('removed', 350), ('unresolved', 418)]
same-type walk | [(0, 81), (1, 175)] | events [('collision', 256), ('removed', 175), ('unresolved', 337), ('wrong-stream', 256)]
same-type sleep | [(0, 81), (1, 175)] | events [('collision', 256), ('removed', 175), ('unresolved', 337), ('wrong-stream', 256)]
cross-type * | [(0, 16), (1, 130), (2, 110)] | events [('collision', 256), ('removed', 350), ('unresolved', 418)]
cross-type walk | [(0, 81), (1, 175)] | events [('collision', 256), ('removed', 175), ('unresolved', 337), ('wrong-stream', 256)]
cross-type sleep | [(0, 81), (1, 175)] | events [('collision', 256), ('removed', 175), ('unresolved', 337), ('wrong-stream', 256)]
missing * | [(0, 16), (1, 130), (2, 110)] | events [('removed', 350), ('unresolved', 674)]
missing walk | [(0, 81), (1, 175)] | events [('removed', 175), ('unresolved', 593), ('wrong-stream', 256)]
missing sleep | [(0, 81), (1, 175)] | events [('removed', 175), ('unresolved', 593), ('wrong-stream', 256)]
Fault injection | token scope cannot repair a damaged ID index
hc-17 missing-row => stale-index | indexed walk/w1 | kept note/memo,sleep/s1,walk/w2
hc-17 renamed => stale-index | indexed walk/w1 | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-17 bad-pointer => stale-index | indexed note/memo | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-17 no-pointer => unresolved | indexed - | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-42 missing-row => stale-index | indexed walk/w2 | kept note/memo,sleep/s1,walk/w1
hc-42 renamed => stale-index | indexed walk/w2 | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-42 bad-pointer => stale-index | indexed note/memo | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-42 no-pointer => unresolved | indexed - | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-23 missing-row => stale-index | indexed sleep/s1 | kept note/memo,walk/w1,walk/w2
hc-23 renamed => stale-index | indexed sleep/s1 | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-23 bad-pointer => stale-index | indexed note/memo | kept note/memo,sleep/s1,walk/w1,walk/w2
hc-23 no-pointer => unresolved | indexed - | kept note/memo,sleep/s1,walk/w1,walk/w2
invalid ID checks: 5 unchanged
```

## FAQ

**Can a missing ID prove a replay?** A second hc-17 and a first event without a saved mapping both return unresolved. Check the import history before closing either case.

**Does a unique hit prove the index is complete?** A hidden second copy of hc-17 can escape a one-row lookup. Rebuild the index from all rows and compare with the scan before applying deletions.

[Android’s deletion payload](https://developer.android.com/health-and-fitness/health-connect/sync-data) · [Alloop’s source and date checks for missing entries](https://alloop.ai/blog/health-connect-not-syncing-watch-data)

[Back to the index](../README.md)
