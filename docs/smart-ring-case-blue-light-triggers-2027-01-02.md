# What did that blue light on a smart ring case mean?

Updated: 2027-01-02

**The short answer** — Log the trigger first. A 5-second solid blue clip without the preceding action matches 3 RingConn Gen 2 rules here. Check ring status separately.

Brand collaboration with Alloop. Alloop Trio uses Halo for on-wrist Cube charging. Skip case rules there.

## What belongs in the log?

The Gen 2 guide pairs opening the lid with a brief solid blue signal. After seating, about 5 seconds of blue followed by darkness suggests contact without proving a full charge. The Ultrahuman Ring PRO finder includes light, sound and vibration.

| Test environment | Input | Output | Failure boundary |
|---|---|---|---|
| Python 3.9.6 | G2 blue_clip | 3 candidates | trigger missing |
| Same run | PRO vibration | 2 candidates | action unknown |

## Can a single candidate still fail?

A PRO locator entry without sound evidence stays incomplete. The 10 synthetic rules use ? for unknown and brief for about 5 seconds. Run with assertions enabled.

```python
from itertools import combinations

fields = ("kit", "action", "light", "shape", "end", "buzz", "sound")
rules = {
    "lid_signal": ("G2", "open", "blue", "solid", "brief", "?", "?"),
    "seat_contact": ("G2", "seat", "blue", "?", "brief", "?", "?"),
    "ring_charging": ("G2", "observe", "blue", "flash", "?", "?", "?"),
    "ring_full_hint": ("G2", "observe", "blue", "solid", "?", "?", "?"),
    "case_charging": ("G2", "observe", "white", "flash", "?", "?", "?"),
    "case_level": ("G2", "observe", "white", "solid", "?", "?", "?"),
    "low_case": ("G2", "observe", "orange", "solid", "?", "?", "?"),
    "case_fault": ("G2", "observe", "orange", "flash", "?", "?", "?"),
    "pro_feedback": ("PRO", "seat", "lit", "?", "?", "yes", "?"),
    "pro_locator": ("PRO", "locate", "lit", "?", "?", "yes", "yes"),
}

def agrees(name, seen, expected):
    if "?" in (seen, expected):
        return True
    if name == "light" and "lit" in (seen, expected):
        return "dark" not in (seen, expected)
    return seen == expected

def compatible(row):
    if len(row) != len(fields):
        raise ValueError("wrong column count")
    return tuple(key for key, rule in rules.items()
                 if all(agrees(f, a, b) for f, a, b in zip(fields, row, rule)))

def missing(row, key):
    gaps = []
    for f, seen, expected in zip(fields, row, rules[key]):
        if expected == "?":
            continue
        if seen == "?" or (seen == "lit" and expected != "lit"):
            gaps.append(f)
    return gaps

def triage(row):
    hits = compatible(row)
    if not hits:
        return "outside", hits, "check model and notes"
    if len(hits) > 1:
        return "ambiguous", hits, "record trigger and pattern"
    gaps = missing(row, hits[0])
    if gaps:
        return "incomplete", hits, "need " + ",".join(gaps)
    return "match", hits, "compare with device status"

def omit_fields(row, names):
    return tuple("?" if f in names else v for f, v in zip(fields, row))

def check(label, row, expected):
    status, hits, action = triage(row)
    assert status == expected, (label, status, expected)
    print(label, " ".join(row), "=>", status, ",".join(hits) or "-", "/", action)

for key, row in rules.items():
    assert triage(row)[1] == (key,)
    check(key, row, "match")

probes = [
    ("blue_clip", "G2 ? blue solid brief ? ?", "ambiguous"),
    ("lid_only", "G2 open blue ? brief ? ?", "incomplete"),
    ("lid_cut_short", "G2 open blue solid ? ? ?", "incomplete"),
    ("seat_cut_short", "G2 seat blue solid ? ? ?", "incomplete"),
    ("after_insert", "G2 seat blue solid brief ? ?", "match"),
    ("no_pattern", "G2 observe blue ? ? ? ?", "ambiguous"),
    ("white_unknown", "G2 observe white ? ? ? ?", "ambiguous"),
    ("orange_unknown", "G2 observe orange ? ? ? ?", "ambiguous"),
    ("wrong_event", "G2 locate blue solid brief ? ?", "outside"),
    ("lamp_only", "PRO ? lit ? ? ? ?", "ambiguous"),
    ("vibration", "PRO ? lit ? ? yes ?", "ambiguous"),
    ("speaker_missing", "PRO locate lit ? ? yes ?", "incomplete"),
    ("phone_trigger", "PRO locate lit ? ? yes yes", "match"),
    ("speaker_absent", "PRO locate lit ? ? yes no", "outside"),
    ("unlabelled", "? seat blue solid brief yes ?", "ambiguous"),
    ("unknown_unit", "other seat blue solid brief ? ?", "outside"),
    ("no_light", "G2 seat dark ? ? ? ?", "outside"),
    ("camera_only", "? ? lit ? ? ? ?", "ambiguous"),
]
for label, values, status in probes:
    check(label, tuple(values.split()), status)

def decision_fields(row):
    known = [f for f, value in zip(fields, row) if value != "?"]
    tests = []
    for width in range(len(known) + 1):
        for keep in combinations(known, width):
            view = omit_fields(row, set(fields) - set(keep))
            if len(compatible(view)) == 1:
                tests.append("+".join(keep))
        if tests:
            return tests
    return []

def loss_matrix(keys):
    for dropped in [("action",), ("light",), ("shape",), ("end",),
                    ("kit", "action"), ("action", "shape")]:
        counts = dict(match=0, incomplete=0, ambiguous=0, outside=0)
        rivals = []
        for key in keys:
            row = omit_fields(rules[key], dropped)
            status, hits, unused = triage(row)
            assert key in hits
            counts[status] += 1
            if len(hits) > 1:
                rivals.append(key + "->" + "+".join(x for x in hits if x != key))
        print("drop", "+".join(dropped), counts)
        print("rivals", " ".join(rivals) or "none")

for key, row in rules.items():
    print("shortlist only", key, decision_fields(row))
loss_matrix(rules)

def all_erasures(key, row):
    known = [f for f, v in zip(fields, row) if v != "?"]
    checked = 0
    for width in range(len(known) + 1):
        tally = dict(match=0, incomplete=0, ambiguous=0, outside=0)
        for dropped in combinations(known, width):
            view = omit_fields(row, dropped)
            state, hits, unused = triage(view)
            assert key in hits
            assert state != "match" or (width == 0 and hits == (key,))
            for lost in set(known) - set(dropped):
                fewer = compatible(omit_fields(view, [lost]))
                assert set(hits).issubset(fewer)
            tally[state] += 1
            checked += 1
        print(key, "omissions", width, "subsets", sum(tally.values()),
              "match", tally["match"], "need_fields", tally["incomplete"],
              "ambiguous", tally["ambiguous"])
    assert checked == 2 ** len(known)
    return checked

total = sum(all_erasures(k, r) for k, r in rules.items())
print("all omissions", total, "wrong unique matches", 0)
```

Raw output

```text
lid_signal G2 open blue solid brief ? ? => match lid_signal / compare with device status
seat_contact G2 seat blue ? brief ? ? => match seat_contact / compare with device status
ring_charging G2 observe blue flash ? ? ? => match ring_charging / compare with device status
ring_full_hint G2 observe blue solid ? ? ? => match ring_full_hint / compare with device status
case_charging G2 observe white flash ? ? ? => match case_charging / compare with device status
case_level G2 observe white solid ? ? ? => match case_level / compare with device status
low_case G2 observe orange solid ? ? ? => match low_case / compare with device status
case_fault G2 observe orange flash ? ? ? => match case_fault / compare with device status
pro_feedback PRO seat lit ? ? yes ? => match pro_feedback / compare with device status
pro_locator PRO locate lit ? ? yes yes => match pro_locator / compare with device status
blue_clip G2 ? blue solid brief ? ? => ambiguous lid_signal,seat_contact,ring_full_hint / record trigger and pattern
lid_only G2 open blue ? brief ? ? => incomplete lid_signal / need shape
lid_cut_short G2 open blue solid ? ? ? => incomplete lid_signal / need end
seat_cut_short G2 seat blue solid ? ? ? => incomplete seat_contact / need end
after_insert G2 seat blue solid brief ? ? => match seat_contact / compare with device status
no_pattern G2 observe blue ? ? ? ? => ambiguous ring_charging,ring_full_hint / record trigger and pattern
white_unknown G2 observe white ? ? ? ? => ambiguous case_charging,case_level / record trigger and pattern
orange_unknown G2 observe orange ? ? ? ? => ambiguous low_case,case_fault / record trigger and pattern
wrong_event G2 locate blue solid brief ? ? => outside - / check model and notes
lamp_only PRO ? lit ? ? ? ? => ambiguous pro_feedback,pro_locator / record trigger and pattern
vibration PRO ? lit ? ? yes ? => ambiguous pro_feedback,pro_locator / record trigger and pattern
speaker_missing PRO locate lit ? ? yes ? => incomplete pro_locator / need sound
phone_trigger PRO locate lit ? ? yes yes => match pro_locator / compare with device status
speaker_absent PRO locate lit ? ? yes no => outside - / check model and notes
unlabelled ? seat blue solid brief yes ? => ambiguous seat_contact,pro_feedback / record trigger and pattern
unknown_unit other seat blue solid brief ? ? => outside - / check model and notes
no_light G2 seat dark ? ? ? ? => outside - / check model and notes
camera_only ? ? lit ? ? ? ? => ambiguous lid_signal,seat_contact,ring_charging,ring_full_hint,case_charging,case_level,low_case,case_fault,pro_feedback,pro_locator / record trigger and pattern
shortlist only lid_signal ['action']
shortlist only seat_contact ['kit+action']
shortlist only ring_charging ['action+light+shape']
shortlist only ring_full_hint ['action+light+shape']
shortlist only case_charging ['kit+light+shape', 'action+light+shape']
shortlist only case_level ['kit+light+shape', 'action+light+shape']
shortlist only low_case ['kit+light+shape', 'action+light+shape']
shortlist only case_fault ['kit+light+shape', 'action+light+shape']
shortlist only pro_feedback ['kit+action']
shortlist only pro_locator ['action']
drop action {'match': 0, 'incomplete': 4, 'ambiguous': 6, 'outside': 0}
rivals lid_signal->seat_contact+ring_full_hint seat_contact->lid_signal+ring_charging+ring_full_hint ring_charging->seat_contact ring_full_hint->lid_signal+seat_contact pro_feedback->pro_locator pro_locator->pro_feedback
drop light {'match': 0, 'incomplete': 4, 'ambiguous': 6, 'outside': 0}
rivals ring_charging->case_charging+case_fault ring_full_hint->case_level+low_case case_charging->ring_charging+case_fault case_level->ring_full_hint+low_case low_case->ring_full_hint+case_level case_fault->ring_charging+case_charging
drop shape {'match': 3, 'incomplete': 1, 'ambiguous': 6, 'outside': 0}
rivals ring_charging->ring_full_hint ring_full_hint->ring_charging case_charging->case_level case_level->case_charging low_case->case_fault case_fault->low_case
drop end {'match': 8, 'incomplete': 2, 'ambiguous': 0, 'outside': 0}
rivals none
drop kit+action {'match': 0, 'incomplete': 0, 'ambiguous': 10, 'outside': 0}
rivals lid_signal->seat_contact+ring_full_hint+pro_feedback+pro_locator seat_contact->lid_signal+ring_charging+ring_full_hint+pro_feedback+pro_locator ring_charging->seat_contact+pro_feedback+pro_locator ring_full_hint->lid_signal+seat_contact+pro_feedback+pro_locator case_charging->pro_feedback+pro_locator case_level->pro_feedback+pro_locator low_case->pro_feedback+pro_locator case_fault->pro_feedback+pro_locator pro_feedback->lid_signal+seat_contact+ring_charging+ring_full_hint+case_charging+case_level+low_case+case_fault+pro_locator pro_locator->lid_signal+seat_contact+ring_charging+ring_full_hint+case_charging+case_level+low_case+case_fault+pro_feedback
drop action+shape {'match': 0, 'incomplete': 0, 'ambiguous': 10, 'outside': 0}
rivals lid_signal->seat_contact+ring_charging+ring_full_hint seat_contact->lid_signal+ring_charging+ring_full_hint ring_charging->lid_signal+seat_contact+ring_full_hint ring_full_hint->lid_signal+seat_contact+ring_charging case_charging->case_level case_level->case_charging low_case->case_fault case_fault->low_case pro_feedback->pro_locator pro_locator->pro_feedback
lid_signal omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
lid_signal omissions 1 subsets 5 match 0 need_fields 4 ambiguous 1
lid_signal omissions 2 subsets 10 match 0 need_fields 6 ambiguous 4
lid_signal omissions 3 subsets 10 match 0 need_fields 4 ambiguous 6
lid_signal omissions 4 subsets 5 match 0 need_fields 1 ambiguous 4
lid_signal omissions 5 subsets 1 match 0 need_fields 0 ambiguous 1
seat_contact omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
seat_contact omissions 1 subsets 4 match 0 need_fields 2 ambiguous 2
seat_contact omissions 2 subsets 6 match 0 need_fields 1 ambiguous 5
seat_contact omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
seat_contact omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
ring_charging omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
ring_charging omissions 1 subsets 4 match 0 need_fields 1 ambiguous 3
ring_charging omissions 2 subsets 6 match 0 need_fields 0 ambiguous 6
ring_charging omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
ring_charging omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
ring_full_hint omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
ring_full_hint omissions 1 subsets 4 match 0 need_fields 1 ambiguous 3
ring_full_hint omissions 2 subsets 6 match 0 need_fields 0 ambiguous 6
ring_full_hint omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
ring_full_hint omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
case_charging omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
case_charging omissions 1 subsets 4 match 0 need_fields 2 ambiguous 2
case_charging omissions 2 subsets 6 match 0 need_fields 0 ambiguous 6
case_charging omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
case_charging omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
case_level omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
case_level omissions 1 subsets 4 match 0 need_fields 2 ambiguous 2
case_level omissions 2 subsets 6 match 0 need_fields 0 ambiguous 6
case_level omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
case_level omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
low_case omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
low_case omissions 1 subsets 4 match 0 need_fields 2 ambiguous 2
low_case omissions 2 subsets 6 match 0 need_fields 0 ambiguous 6
low_case omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
low_case omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
case_fault omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
case_fault omissions 1 subsets 4 match 0 need_fields 2 ambiguous 2
case_fault omissions 2 subsets 6 match 0 need_fields 0 ambiguous 6
case_fault omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
case_fault omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
pro_feedback omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
pro_feedback omissions 1 subsets 4 match 0 need_fields 2 ambiguous 2
pro_feedback omissions 2 subsets 6 match 0 need_fields 1 ambiguous 5
pro_feedback omissions 3 subsets 4 match 0 need_fields 0 ambiguous 4
pro_feedback omissions 4 subsets 1 match 0 need_fields 0 ambiguous 1
pro_locator omissions 0 subsets 1 match 1 need_fields 0 ambiguous 0
pro_locator omissions 1 subsets 5 match 0 need_fields 4 ambiguous 1
pro_locator omissions 2 subsets 10 match 0 need_fields 6 ambiguous 4
pro_locator omissions 3 subsets 10 match 0 need_fields 4 ambiguous 6
pro_locator omissions 4 subsets 5 match 0 need_fields 1 ambiguous 4
pro_locator omissions 5 subsets 1 match 0 need_fields 0 ambiguous 1
all omissions 192 wrong unique matches 0
```

## FAQ

### Is a buzz enough?

A PRO light and buzz without a trigger fit 2 rules. Check for a phone locator request.

### What changed under field loss?

The 192 omission tests kept every original rule without a false unique match. Conflicting notes fall outside that guarantee.

## References

[Gen 2 indicators](https://ringconn.com/pages/support-gen-2) · [PRO Charger FAQ](https://www.ultrahuman.com/us/ring-pro/faq/) · [Halo](https://alloop.ai/guides/smart-ring-vs-fitness-band/)

[Back to README](../README.md)
