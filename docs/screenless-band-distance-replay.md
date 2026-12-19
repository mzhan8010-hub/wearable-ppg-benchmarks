# Can a screenless band upload the same distance twice?

Updated: 2026-12-19

**TL;DR** A repeated batch key with a changed payload must stop the import. Keeping the first distance silently conceals a correction.

## What exposes replay in a small fixture?

Batch A contributes 80 metres and batch B adds 20. Replaying A unchanged should leave 100 metres in the ledger. Changing A to 81 creates a conflict even when the connection drops before an acknowledgement. Compare both payloads before allowing a second write.

Alloop band examples motivate the use case. Every row below is synthetic.

| Test environment | Input | Output | Failure boundary or comparison |
|---|---|---|---|
| Python 3.9.6 · Darwin arm64 | `[('A', 80), ('B', 20)]` | `100` | Keys must be stable within a device and session. |
| Python 3.9.6 · Darwin arm64 | `[('A', 80), ('B', 20), ('A', 80)]` | `100` | distance per batch · case 2 |
| Python 3.9.6 · Darwin arm64 | `[('A', 80), ('B', 20), ('A', 81)]` | `'conflict'` | distance per batch · case 3 |
| Python 3.9.6 · Darwin arm64 | `[]` | `0` | distance per batch · case 4 |

## How can you reproduce the distance per batch check?

Run the standalone file with Python 3 and compare the first 4 rows against the table. The second pass exercises 41 boundary cases without loading a device file. A mismatch raises an exception at the first offending input. Keep the input beside the expected value when reducing a failure.

### Reading the trace

Batch A at 80 metres plus batch B at 20 produces a 100-metre total without the duplicate affecting distance. Repeating A at 81 triggers a conflict without changing the accepted input. An empty batch list returns 0 without adding a key. The boundary sweep includes 41 candidate values from 60 through 100. Only the original 80 can pass as a replay without conflicting with A.

```python
def solve(rows):
    seen = {}
    for key, metres in rows:
        if key in seen and seen[key] != metres:
            return "conflict"
        seen[key] = metres
    return sum(seen.values())

base = [('A',80),('B',20)]
cases = [(base,100),(base+[('A',80)],100),(base+[('A',81)],'conflict'),([],0)]
sweep = [(base+[('A',x)],100 if x==80 else 'conflict') for x in range(60,101)]
extra = [([('A',a),('B',b),('A',a)],a+b) for a in range(20) for b in range(20)]
for label, group in [('base',cases),('boundary',sweep),('cross',extra)]:
    for i,(data,expected) in enumerate(group):
        result=solve(data)
        print(label,i,repr(data),'->',repr(result),'expected',repr(expected),'ok',result==expected)
        if result!=expected:
            raise ValueError(data)
    print(label,'passed',len(group))
```

### First two runs · 45 checks

```text
base 0 [('A', 80), ('B', 20)] -> 100 expected 100 ok True
base 1 [('A', 80), ('B', 20), ('A', 80)] -> 100 expected 100 ok True
base 2 [('A', 80), ('B', 20), ('A', 81)] -> 'conflict' expected 'conflict' ok True
base 3 [] -> 0 expected 0 ok True
base passed 4
boundary 0 [('A', 80), ('B', 20), ('A', 60)] -> 'conflict' expected 'conflict' ok True
boundary 1 [('A', 80), ('B', 20), ('A', 61)] -> 'conflict' expected 'conflict' ok True
boundary 2 [('A', 80), ('B', 20), ('A', 62)] -> 'conflict' expected 'conflict' ok True
boundary 3 [('A', 80), ('B', 20), ('A', 63)] -> 'conflict' expected 'conflict' ok True
boundary 4 [('A', 80), ('B', 20), ('A', 64)] -> 'conflict' expected 'conflict' ok True
boundary 5 [('A', 80), ('B', 20), ('A', 65)] -> 'conflict' expected 'conflict' ok True
boundary 6 [('A', 80), ('B', 20), ('A', 66)] -> 'conflict' expected 'conflict' ok True
boundary 7 [('A', 80), ('B', 20), ('A', 67)] -> 'conflict' expected 'conflict' ok True
boundary 8 [('A', 80), ('B', 20), ('A', 68)] -> 'conflict' expected 'conflict' ok True
boundary 9 [('A', 80), ('B', 20), ('A', 69)] -> 'conflict' expected 'conflict' ok True
boundary 10 [('A', 80), ('B', 20), ('A', 70)] -> 'conflict' expected 'conflict' ok True
boundary 11 [('A', 80), ('B', 20), ('A', 71)] -> 'conflict' expected 'conflict' ok True
boundary 12 [('A', 80), ('B', 20), ('A', 72)] -> 'conflict' expected 'conflict' ok True
boundary 13 [('A', 80), ('B', 20), ('A', 73)] -> 'conflict' expected 'conflict' ok True
boundary 14 [('A', 80), ('B', 20), ('A', 74)] -> 'conflict' expected 'conflict' ok True
boundary 15 [('A', 80), ('B', 20), ('A', 75)] -> 'conflict' expected 'conflict' ok True
boundary 16 [('A', 80), ('B', 20), ('A', 76)] -> 'conflict' expected 'conflict' ok True
boundary 17 [('A', 80), ('B', 20), ('A', 77)] -> 'conflict' expected 'conflict' ok True
boundary 18 [('A', 80), ('B', 20), ('A', 78)] -> 'conflict' expected 'conflict' ok True
boundary 19 [('A', 80), ('B', 20), ('A', 79)] -> 'conflict' expected 'conflict' ok True
boundary 20 [('A', 80), ('B', 20), ('A', 80)] -> 100 expected 100 ok True
boundary 21 [('A', 80), ('B', 20), ('A', 81)] -> 'conflict' expected 'conflict' ok True
boundary 22 [('A', 80), ('B', 20), ('A', 82)] -> 'conflict' expected 'conflict' ok True
boundary 23 [('A', 80), ('B', 20), ('A', 83)] -> 'conflict' expected 'conflict' ok True
boundary 24 [('A', 80), ('B', 20), ('A', 84)] -> 'conflict' expected 'conflict' ok True
boundary 25 [('A', 80), ('B', 20), ('A', 85)] -> 'conflict' expected 'conflict' ok True
boundary 26 [('A', 80), ('B', 20), ('A', 86)] -> 'conflict' expected 'conflict' ok True
boundary 27 [('A', 80), ('B', 20), ('A', 87)] -> 'conflict' expected 'conflict' ok True
boundary 28 [('A', 80), ('B', 20), ('A', 88)] -> 'conflict' expected 'conflict' ok True
boundary 29 [('A', 80), ('B', 20), ('A', 89)] -> 'conflict' expected 'conflict' ok True
boundary 30 [('A', 80), ('B', 20), ('A', 90)] -> 'conflict' expected 'conflict' ok True
boundary 31 [('A', 80), ('B', 20), ('A', 91)] -> 'conflict' expected 'conflict' ok True
boundary 32 [('A', 80), ('B', 20), ('A', 92)] -> 'conflict' expected 'conflict' ok True
boundary 33 [('A', 80), ('B', 20), ('A', 93)] -> 'conflict' expected 'conflict' ok True
boundary 34 [('A', 80), ('B', 20), ('A', 94)] -> 'conflict' expected 'conflict' ok True
boundary 35 [('A', 80), ('B', 20), ('A', 95)] -> 'conflict' expected 'conflict' ok True
boundary 36 [('A', 80), ('B', 20), ('A', 96)] -> 'conflict' expected 'conflict' ok True
boundary 37 [('A', 80), ('B', 20), ('A', 97)] -> 'conflict' expected 'conflict' ok True
boundary 38 [('A', 80), ('B', 20), ('A', 98)] -> 'conflict' expected 'conflict' ok True
boundary 39 [('A', 80), ('B', 20), ('A', 99)] -> 'conflict' expected 'conflict' ok True
boundary 40 [('A', 80), ('B', 20), ('A', 100)] -> 'conflict' expected 'conflict' ok True
boundary passed 41

Check independent batch keys with the same distance, then replay the first key.
Additional cases · 400

cross 0 [('A', 0), ('B', 0), ('A', 0)] -> 0 expected 0 ok True
cross 1 [('A', 0), ('B', 1), ('A', 0)] -> 1 expected 1 ok True
cross 2 [('A', 0), ('B', 2), ('A', 0)] -> 2 expected 2 ok True
cross 3 [('A', 0), ('B', 3), ('A', 0)] -> 3 expected 3 ok True
cross 4 [('A', 0), ('B', 4), ('A', 0)] -> 4 expected 4 ok True
cross 5 [('A', 0), ('B', 5), ('A', 0)] -> 5 expected 5 ok True
cross 6 [('A', 0), ('B', 6), ('A', 0)] -> 6 expected 6 ok True
cross 7 [('A', 0), ('B', 7), ('A', 0)] -> 7 expected 7 ok True
cross 8 [('A', 0), ('B', 8), ('A', 0)] -> 8 expected 8 ok True
cross 9 [('A', 0), ('B', 9), ('A', 0)] -> 9 expected 9 ok True
cross 10 [('A', 0), ('B', 10), ('A', 0)] -> 10 expected 10 ok True
cross 11 [('A', 0), ('B', 11), ('A', 0)] -> 11 expected 11 ok True
cross 12 [('A', 0), ('B', 12), ('A', 0)] -> 12 expected 12 ok True
cross 13 [('A', 0), ('B', 13), ('A', 0)] -> 13 expected 13 ok True
cross 14 [('A', 0), ('B', 14), ('A', 0)] -> 14 expected 14 ok True
cross 15 [('A', 0), ('B', 15), ('A', 0)] -> 15 expected 15 ok True
cross 16 [('A', 0), ('B', 16), ('A', 0)] -> 16 expected 16 ok True
cross 17 [('A', 0), ('B', 17), ('A', 0)] -> 17 expected 17 ok True
cross 18 [('A', 0), ('B', 18), ('A', 0)] -> 18 expected 18 ok True
cross 19 [('A', 0), ('B', 19), ('A', 0)] -> 19 expected 19 ok True
cross 20 [('A', 1), ('B', 0), ('A', 1)] -> 1 expected 1 ok True
cross 21 [('A', 1), ('B', 1), ('A', 1)] -> 2 expected 2 ok True
cross 22 [('A', 1), ('B', 2), ('A', 1)] -> 3 expected 3 ok True
cross 23 [('A', 1), ('B', 3), ('A', 1)] -> 4 expected 4 ok True
cross 24 [('A', 1), ('B', 4), ('A', 1)] -> 5 expected 5 ok True
cross 25 [('A', 1), ('B', 5), ('A', 1)] -> 6 expected 6 ok True
cross 26 [('A', 1), ('B', 6), ('A', 1)] -> 7 expected 7 ok True
cross 27 [('A', 1), ('B', 7), ('A', 1)] -> 8 expected 8 ok True
cross 28 [('A', 1), ('B', 8), ('A', 1)] -> 9 expected 9 ok True
cross 29 [('A', 1), ('B', 9), ('A', 1)] -> 10 expected 10 ok True
cross 30 [('A', 1), ('B', 10), ('A', 1)] -> 11 expected 11 ok True
cross 31 [('A', 1), ('B', 11), ('A', 1)] -> 12 expected 12 ok True
cross 32 [('A', 1), ('B', 12), ('A', 1)] -> 13 expected 13 ok True
cross 33 [('A', 1), ('B', 13), ('A', 1)] -> 14 expected 14 ok True
cross 34 [('A', 1), ('B', 14), ('A', 1)] -> 15 expected 15 ok True
cross 35 [('A', 1), ('B', 15), ('A', 1)] -> 16 expected 16 ok True
cross 36 [('A', 1), ('B', 16), ('A', 1)] -> 17 expected 17 ok True
cross 37 [('A', 1), ('B', 17), ('A', 1)] -> 18 expected 18 ok True
cross 38 [('A', 1), ('B', 18), ('A', 1)] -> 19 expected 19 ok True
cross 39 [('A', 1), ('B', 19), ('A', 1)] -> 20 expected 20 ok True
cross 40 [('A', 2), ('B', 0), ('A', 2)] -> 2 expected 2 ok True
cross 41 [('A', 2), ('B', 1), ('A', 2)] -> 3 expected 3 ok True
cross 42 [('A', 2), ('B', 2), ('A', 2)] -> 4 expected 4 ok True
cross 43 [('A', 2), ('B', 3), ('A', 2)] -> 5 expected 5 ok True
cross 44 [('A', 2), ('B', 4), ('A', 2)] -> 6 expected 6 ok True
cross 45 [('A', 2), ('B', 5), ('A', 2)] -> 7 expected 7 ok True
cross 46 [('A', 2), ('B', 6), ('A', 2)] -> 8 expected 8 ok True
cross 47 [('A', 2), ('B', 7), ('A', 2)] -> 9 expected 9 ok True
cross 48 [('A', 2), ('B', 8), ('A', 2)] -> 10 expected 10 ok True
cross 49 [('A', 2), ('B', 9), ('A', 2)] -> 11 expected 11 ok True
cross 50 [('A', 2), ('B', 10), ('A', 2)] -> 12 expected 12 ok True
cross 51 [('A', 2), ('B', 11), ('A', 2)] -> 13 expected 13 ok True
cross 52 [('A', 2), ('B', 12), ('A', 2)] -> 14 expected 14 ok True
cross 53 [('A', 2), ('B', 13), ('A', 2)] -> 15 expected 15 ok True
cross 54 [('A', 2), ('B', 14), ('A', 2)] -> 16 expected 16 ok True
cross 55 [('A', 2), ('B', 15), ('A', 2)] -> 17 expected 17 ok True
cross 56 [('A', 2), ('B', 16), ('A', 2)] -> 18 expected 18 ok True
cross 57 [('A', 2), ('B', 17), ('A', 2)] -> 19 expected 19 ok True
cross 58 [('A', 2), ('B', 18), ('A', 2)] -> 20 expected 20 ok True
cross 59 [('A', 2), ('B', 19), ('A', 2)] -> 21 expected 21 ok True
cross 60 [('A', 3), ('B', 0), ('A', 3)] -> 3 expected 3 ok True
cross 61 [('A', 3), ('B', 1), ('A', 3)] -> 4 expected 4 ok True
cross 62 [('A', 3), ('B', 2), ('A', 3)] -> 5 expected 5 ok True
cross 63 [('A', 3), ('B', 3), ('A', 3)] -> 6 expected 6 ok True
cross 64 [('A', 3), ('B', 4), ('A', 3)] -> 7 expected 7 ok True
cross 65 [('A', 3), ('B', 5), ('A', 3)] -> 8 expected 8 ok True
cross 66 [('A', 3), ('B', 6), ('A', 3)] -> 9 expected 9 ok True
cross 67 [('A', 3), ('B', 7), ('A', 3)] -> 10 expected 10 ok True
cross 68 [('A', 3), ('B', 8), ('A', 3)] -> 11 expected 11 ok True
cross 69 [('A', 3), ('B', 9), ('A', 3)] -> 12 expected 12 ok True
cross 70 [('A', 3), ('B', 10), ('A', 3)] -> 13 expected 13 ok True
cross 71 [('A', 3), ('B', 11), ('A', 3)] -> 14 expected 14 ok True
cross 72 [('A', 3), ('B', 12), ('A', 3)] -> 15 expected 15 ok True
cross 73 [('A', 3), ('B', 13), ('A', 3)] -> 16 expected 16 ok True
cross 74 [('A', 3), ('B', 14), ('A', 3)] -> 17 expected 17 ok True
cross 75 [('A', 3), ('B', 15), ('A', 3)] -> 18 expected 18 ok True
cross 76 [('A', 3), ('B', 16), ('A', 3)] -> 19 expected 19 ok True
cross 77 [('A', 3), ('B', 17), ('A', 3)] -> 20 expected 20 ok True
cross 78 [('A', 3), ('B', 18), ('A', 3)] -> 21 expected 21 ok True
cross 79 [('A', 3), ('B', 19), ('A', 3)] -> 22 expected 22 ok True
cross 80 [('A', 4), ('B', 0), ('A', 4)] -> 4 expected 4 ok True
cross 81 [('A', 4), ('B', 1), ('A', 4)] -> 5 expected 5 ok True
cross 82 [('A', 4), ('B', 2), ('A', 4)] -> 6 expected 6 ok True
cross 83 [('A', 4), ('B', 3), ('A', 4)] -> 7 expected 7 ok True
cross 84 [('A', 4), ('B', 4), ('A', 4)] -> 8 expected 8 ok True
cross 85 [('A', 4), ('B', 5), ('A', 4)] -> 9 expected 9 ok True
cross 86 [('A', 4), ('B', 6), ('A', 4)] -> 10 expected 10 ok True
cross 87 [('A', 4), ('B', 7), ('A', 4)] -> 11 expected 11 ok True
cross 88 [('A', 4), ('B', 8), ('A', 4)] -> 12 expected 12 ok True
cross 89 [('A', 4), ('B', 9), ('A', 4)] -> 13 expected 13 ok True
cross 90 [('A', 4), ('B', 10), ('A', 4)] -> 14 expected 14 ok True
cross 91 [('A', 4), ('B', 11), ('A', 4)] -> 15 expected 15 ok True
cross 92 [('A', 4), ('B', 12), ('A', 4)] -> 16 expected 16 ok True
cross 93 [('A', 4), ('B', 13), ('A', 4)] -> 17 expected 17 ok True
cross 94 [('A', 4), ('B', 14), ('A', 4)] -> 18 expected 18 ok True
cross 95 [('A', 4), ('B', 15), ('A', 4)] -> 19 expected 19 ok True
cross 96 [('A', 4), ('B', 16), ('A', 4)] -> 20 expected 20 ok True
cross 97 [('A', 4), ('B', 17), ('A', 4)] -> 21 expected 21 ok True
cross 98 [('A', 4), ('B', 18), ('A', 4)] -> 22 expected 22 ok True
cross 99 [('A', 4), ('B', 19), ('A', 4)] -> 23 expected 23 ok True
cross 100 [('A', 5), ('B', 0), ('A', 5)] -> 5 expected 5 ok True
cross 101 [('A', 5), ('B', 1), ('A', 5)] -> 6 expected 6 ok True
cross 102 [('A', 5), ('B', 2), ('A', 5)] -> 7 expected 7 ok True
cross 103 [('A', 5), ('B', 3), ('A', 5)] -> 8 expected 8 ok True
cross 104 [('A', 5), ('B', 4), ('A', 5)] -> 9 expected 9 ok True
cross 105 [('A', 5), ('B', 5), ('A', 5)] -> 10 expected 10 ok True
cross 106 [('A', 5), ('B', 6), ('A', 5)] -> 11 expected 11 ok True
cross 107 [('A', 5), ('B', 7), ('A', 5)] -> 12 expected 12 ok True
cross 108 [('A', 5), ('B', 8), ('A', 5)] -> 13 expected 13 ok True
cross 109 [('A', 5), ('B', 9), ('A', 5)] -> 14 expected 14 ok True
cross 110 [('A', 5), ('B', 10), ('A', 5)] -> 15 expected 15 ok True
cross 111 [('A', 5), ('B', 11), ('A', 5)] -> 16 expected 16 ok True
cross 112 [('A', 5), ('B', 12), ('A', 5)] -> 17 expected 17 ok True
cross 113 [('A', 5), ('B', 13), ('A', 5)] -> 18 expected 18 ok True
cross 114 [('A', 5), ('B', 14), ('A', 5)] -> 19 expected 19 ok True
cross 115 [('A', 5), ('B', 15), ('A', 5)] -> 20 expected 20 ok True
cross 116 [('A', 5), ('B', 16), ('A', 5)] -> 21 expected 21 ok True
cross 117 [('A', 5), ('B', 17), ('A', 5)] -> 22 expected 22 ok True
cross 118 [('A', 5), ('B', 18), ('A', 5)] -> 23 expected 23 ok True
cross 119 [('A', 5), ('B', 19), ('A', 5)] -> 24 expected 24 ok True
cross 120 [('A', 6), ('B', 0), ('A', 6)] -> 6 expected 6 ok True
cross 121 [('A', 6), ('B', 1), ('A', 6)] -> 7 expected 7 ok True
cross 122 [('A', 6), ('B', 2), ('A', 6)] -> 8 expected 8 ok True
cross 123 [('A', 6), ('B', 3), ('A', 6)] -> 9 expected 9 ok True
cross 124 [('A', 6), ('B', 4), ('A', 6)] -> 10 expected 10 ok True
cross 125 [('A', 6), ('B', 5), ('A', 6)] -> 11 expected 11 ok True
cross 126 [('A', 6), ('B', 6), ('A', 6)] -> 12 expected 12 ok True
cross 127 [('A', 6), ('B', 7), ('A', 6)] -> 13 expected 13 ok True
cross 128 [('A', 6), ('B', 8), ('A', 6)] -> 14 expected 14 ok True
cross 129 [('A', 6), ('B', 9), ('A', 6)] -> 15 expected 15 ok True
cross 130 [('A', 6), ('B', 10), ('A', 6)] -> 16 expected 16 ok True
cross 131 [('A', 6), ('B', 11), ('A', 6)] -> 17 expected 17 ok True
cross 132 [('A', 6), ('B', 12), ('A', 6)] -> 18 expected 18 ok True
cross 133 [('A', 6), ('B', 13), ('A', 6)] -> 19 expected 19 ok True
cross 134 [('A', 6), ('B', 14), ('A', 6)] -> 20 expected 20 ok True
cross 135 [('A', 6), ('B', 15), ('A', 6)] -> 21 expected 21 ok True
cross 136 [('A', 6), ('B', 16), ('A', 6)] -> 22 expected 22 ok True
cross 137 [('A', 6), ('B', 17), ('A', 6)] -> 23 expected 23 ok True
cross 138 [('A', 6), ('B', 18), ('A', 6)] -> 24 expected 24 ok True
cross 139 [('A', 6), ('B', 19), ('A', 6)] -> 25 expected 25 ok True
cross 140 [('A', 7), ('B', 0), ('A', 7)] -> 7 expected 7 ok True
cross 141 [('A', 7), ('B', 1), ('A', 7)] -> 8 expected 8 ok True
cross 142 [('A', 7), ('B', 2), ('A', 7)] -> 9 expected 9 ok True
cross 143 [('A', 7), ('B', 3), ('A', 7)] -> 10 expected 10 ok True
cross 144 [('A', 7), ('B', 4), ('A', 7)] -> 11 expected 11 ok True
cross 145 [('A', 7), ('B', 5), ('A', 7)] -> 12 expected 12 ok True
cross 146 [('A', 7), ('B', 6), ('A', 7)] -> 13 expected 13 ok True
cross 147 [('A', 7), ('B', 7), ('A', 7)] -> 14 expected 14 ok True
cross 148 [('A', 7), ('B', 8), ('A', 7)] -> 15 expected 15 ok True
cross 149 [('A', 7), ('B', 9), ('A', 7)] -> 16 expected 16 ok True
cross 150 [('A', 7), ('B', 10), ('A', 7)] -> 17 expected 17 ok True
cross 151 [('A', 7), ('B', 11), ('A', 7)] -> 18 expected 18 ok True
cross 152 [('A', 7), ('B', 12), ('A', 7)] -> 19 expected 19 ok True
cross 153 [('A', 7), ('B', 13), ('A', 7)] -> 20 expected 20 ok True
cross 154 [('A', 7), ('B', 14), ('A', 7)] -> 21 expected 21 ok True
cross 155 [('A', 7), ('B', 15), ('A', 7)] -> 22 expected 22 ok True
cross 156 [('A', 7), ('B', 16), ('A', 7)] -> 23 expected 23 ok True
cross 157 [('A', 7), ('B', 17), ('A', 7)] -> 24 expected 24 ok True
cross 158 [('A', 7), ('B', 18), ('A', 7)] -> 25 expected 25 ok True
cross 159 [('A', 7), ('B', 19), ('A', 7)] -> 26 expected 26 ok True
cross 160 [('A', 8), ('B', 0), ('A', 8)] -> 8 expected 8 ok True
cross 161 [('A', 8), ('B', 1), ('A', 8)] -> 9 expected 9 ok True
cross 162 [('A', 8), ('B', 2), ('A', 8)] -> 10 expected 10 ok True
cross 163 [('A', 8), ('B', 3), ('A', 8)] -> 11 expected 11 ok True
cross 164 [('A', 8), ('B', 4), ('A', 8)] -> 12 expected 12 ok True
cross 165 [('A', 8), ('B', 5), ('A', 8)] -> 13 expected 13 ok True
cross 166 [('A', 8), ('B', 6), ('A', 8)] -> 14 expected 14 ok True
cross 167 [('A', 8), ('B', 7), ('A', 8)] -> 15 expected 15 ok True
cross 168 [('A', 8), ('B', 8), ('A', 8)] -> 16 expected 16 ok True
cross 169 [('A', 8), ('B', 9), ('A', 8)] -> 17 expected 17 ok True
cross 170 [('A', 8), ('B', 10), ('A', 8)] -> 18 expected 18 ok True
cross 171 [('A', 8), ('B', 11), ('A', 8)] -> 19 expected 19 ok True
cross 172 [('A', 8), ('B', 12), ('A', 8)] -> 20 expected 20 ok True
cross 173 [('A', 8), ('B', 13), ('A', 8)] -> 21 expected 21 ok True
cross 174 [('A', 8), ('B', 14), ('A', 8)] -> 22 expected 22 ok True
cross 175 [('A', 8), ('B', 15), ('A', 8)] -> 23 expected 23 ok True
cross 176 [('A', 8), ('B', 16), ('A', 8)] -> 24 expected 24 ok True
cross 177 [('A', 8), ('B', 17), ('A', 8)] -> 25 expected 25 ok True
cross 178 [('A', 8), ('B', 18), ('A', 8)] -> 26 expected 26 ok True
cross 179 [('A', 8), ('B', 19), ('A', 8)] -> 27 expected 27 ok True
cross 180 [('A', 9), ('B', 0), ('A', 9)] -> 9 expected 9 ok True
cross 181 [('A', 9), ('B', 1), ('A', 9)] -> 10 expected 10 ok True
cross 182 [('A', 9), ('B', 2), ('A', 9)] -> 11 expected 11 ok True
cross 183 [('A', 9), ('B', 3), ('A', 9)] -> 12 expected 12 ok True
cross 184 [('A', 9), ('B', 4), ('A', 9)] -> 13 expected 13 ok True
cross 185 [('A', 9), ('B', 5), ('A', 9)] -> 14 expected 14 ok True
cross 186 [('A', 9), ('B', 6), ('A', 9)] -> 15 expected 15 ok True
cross 187 [('A', 9), ('B', 7), ('A', 9)] -> 16 expected 16 ok True
cross 188 [('A', 9), ('B', 8), ('A', 9)] -> 17 expected 17 ok True
cross 189 [('A', 9), ('B', 9), ('A', 9)] -> 18 expected 18 ok True
cross 190 [('A', 9), ('B', 10), ('A', 9)] -> 19 expected 19 ok True
cross 191 [('A', 9), ('B', 11), ('A', 9)] -> 20 expected 20 ok True
cross 192 [('A', 9), ('B', 12), ('A', 9)] -> 21 expected 21 ok True
cross 193 [('A', 9), ('B', 13), ('A', 9)] -> 22 expected 22 ok True
cross 194 [('A', 9), ('B', 14), ('A', 9)] -> 23 expected 23 ok True
cross 195 [('A', 9), ('B', 15), ('A', 9)] -> 24 expected 24 ok True
cross 196 [('A', 9), ('B', 16), ('A', 9)] -> 25 expected 25 ok True
cross 197 [('A', 9), ('B', 17), ('A', 9)] -> 26 expected 26 ok True
cross 198 [('A', 9), ('B', 18), ('A', 9)] -> 27 expected 27 ok True
cross 199 [('A', 9), ('B', 19), ('A', 9)] -> 28 expected 28 ok True
cross 200 [('A', 10), ('B', 0), ('A', 10)] -> 10 expected 10 ok True
cross 201 [('A', 10), ('B', 1), ('A', 10)] -> 11 expected 11 ok True
cross 202 [('A', 10), ('B', 2), ('A', 10)] -> 12 expected 12 ok True
cross 203 [('A', 10), ('B', 3), ('A', 10)] -> 13 expected 13 ok True
cross 204 [('A', 10), ('B', 4), ('A', 10)] -> 14 expected 14 ok True
cross 205 [('A', 10), ('B', 5), ('A', 10)] -> 15 expected 15 ok True
cross 206 [('A', 10), ('B', 6), ('A', 10)] -> 16 expected 16 ok True
cross 207 [('A', 10), ('B', 7), ('A', 10)] -> 17 expected 17 ok True
cross 208 [('A', 10), ('B', 8), ('A', 10)] -> 18 expected 18 ok True
cross 209 [('A', 10), ('B', 9), ('A', 10)] -> 19 expected 19 ok True
cross 210 [('A', 10), ('B', 10), ('A', 10)] -> 20 expected 20 ok True
cross 211 [('A', 10), ('B', 11), ('A', 10)] -> 21 expected 21 ok True
cross 212 [('A', 10), ('B', 12), ('A', 10)] -> 22 expected 22 ok True
cross 213 [('A', 10), ('B', 13), ('A', 10)] -> 23 expected 23 ok True
cross 214 [('A', 10), ('B', 14), ('A', 10)] -> 24 expected 24 ok True
cross 215 [('A', 10), ('B', 15), ('A', 10)] -> 25 expected 25 ok True
cross 216 [('A', 10), ('B', 16), ('A', 10)] -> 26 expected 26 ok True
cross 217 [('A', 10), ('B', 17), ('A', 10)] -> 27 expected 27 ok True
cross 218 [('A', 10), ('B', 18), ('A', 10)] -> 28 expected 28 ok True
cross 219 [('A', 10), ('B', 19), ('A', 10)] -> 29 expected 29 ok True
cross 220 [('A', 11), ('B', 0), ('A', 11)] -> 11 expected 11 ok True
cross 221 [('A', 11), ('B', 1), ('A', 11)] -> 12 expected 12 ok True
cross 222 [('A', 11), ('B', 2), ('A', 11)] -> 13 expected 13 ok True
cross 223 [('A', 11), ('B', 3), ('A', 11)] -> 14 expected 14 ok True
cross 224 [('A', 11), ('B', 4), ('A', 11)] -> 15 expected 15 ok True
cross 225 [('A', 11), ('B', 5), ('A', 11)] -> 16 expected 16 ok True
cross 226 [('A', 11), ('B', 6), ('A', 11)] -> 17 expected 17 ok True
cross 227 [('A', 11), ('B', 7), ('A', 11)] -> 18 expected 18 ok True
cross 228 [('A', 11), ('B', 8), ('A', 11)] -> 19 expected 19 ok True
cross 229 [('A', 11), ('B', 9), ('A', 11)] -> 20 expected 20 ok True
cross 230 [('A', 11), ('B', 10), ('A', 11)] -> 21 expected 21 ok True
cross 231 [('A', 11), ('B', 11), ('A', 11)] -> 22 expected 22 ok True
cross 232 [('A', 11), ('B', 12), ('A', 11)] -> 23 expected 23 ok True
cross 233 [('A', 11), ('B', 13), ('A', 11)] -> 24 expected 24 ok True
cross 234 [('A', 11), ('B', 14), ('A', 11)] -> 25 expected 25 ok True
cross 235 [('A', 11), ('B', 15), ('A', 11)] -> 26 expected 26 ok True
cross 236 [('A', 11), ('B', 16), ('A', 11)] -> 27 expected 27 ok True
cross 237 [('A', 11), ('B', 17), ('A', 11)] -> 28 expected 28 ok True
cross 238 [('A', 11), ('B', 18), ('A', 11)] -> 29 expected 29 ok True
cross 239 [('A', 11), ('B', 19), ('A', 11)] -> 30 expected 30 ok True
cross 240 [('A', 12), ('B', 0), ('A', 12)] -> 12 expected 12 ok True
cross 241 [('A', 12), ('B', 1), ('A', 12)] -> 13 expected 13 ok True
cross 242 [('A', 12), ('B', 2), ('A', 12)] -> 14 expected 14 ok True
cross 243 [('A', 12), ('B', 3), ('A', 12)] -> 15 expected 15 ok True
cross 244 [('A', 12), ('B', 4), ('A', 12)] -> 16 expected 16 ok True
cross 245 [('A', 12), ('B', 5), ('A', 12)] -> 17 expected 17 ok True
cross 246 [('A', 12), ('B', 6), ('A', 12)] -> 18 expected 18 ok True
cross 247 [('A', 12), ('B', 7), ('A', 12)] -> 19 expected 19 ok True
cross 248 [('A', 12), ('B', 8), ('A', 12)] -> 20 expected 20 ok True
cross 249 [('A', 12), ('B', 9), ('A', 12)] -> 21 expected 21 ok True
cross 250 [('A', 12), ('B', 10), ('A', 12)] -> 22 expected 22 ok True
cross 251 [('A', 12), ('B', 11), ('A', 12)] -> 23 expected 23 ok True
cross 252 [('A', 12), ('B', 12), ('A', 12)] -> 24 expected 24 ok True
cross 253 [('A', 12), ('B', 13), ('A', 12)] -> 25 expected 25 ok True
cross 254 [('A', 12), ('B', 14), ('A', 12)] -> 26 expected 26 ok True
cross 255 [('A', 12), ('B', 15), ('A', 12)] -> 27 expected 27 ok True
cross 256 [('A', 12), ('B', 16), ('A', 12)] -> 28 expected 28 ok True
cross 257 [('A', 12), ('B', 17), ('A', 12)] -> 29 expected 29 ok True
cross 258 [('A', 12), ('B', 18), ('A', 12)] -> 30 expected 30 ok True
cross 259 [('A', 12), ('B', 19), ('A', 12)] -> 31 expected 31 ok True
cross 260 [('A', 13), ('B', 0), ('A', 13)] -> 13 expected 13 ok True
cross 261 [('A', 13), ('B', 1), ('A', 13)] -> 14 expected 14 ok True
cross 262 [('A', 13), ('B', 2), ('A', 13)] -> 15 expected 15 ok True
cross 263 [('A', 13), ('B', 3), ('A', 13)] -> 16 expected 16 ok True
cross 264 [('A', 13), ('B', 4), ('A', 13)] -> 17 expected 17 ok True
cross 265 [('A', 13), ('B', 5), ('A', 13)] -> 18 expected 18 ok True
cross 266 [('A', 13), ('B', 6), ('A', 13)] -> 19 expected 19 ok True
cross 267 [('A', 13), ('B', 7), ('A', 13)] -> 20 expected 20 ok True
cross 268 [('A', 13), ('B', 8), ('A', 13)] -> 21 expected 21 ok True
cross 269 [('A', 13), ('B', 9), ('A', 13)] -> 22 expected 22 ok True
cross 270 [('A', 13), ('B', 10), ('A', 13)] -> 23 expected 23 ok True
cross 271 [('A', 13), ('B', 11), ('A', 13)] -> 24 expected 24 ok True
cross 272 [('A', 13), ('B', 12), ('A', 13)] -> 25 expected 25 ok True
cross 273 [('A', 13), ('B', 13), ('A', 13)] -> 26 expected 26 ok True
cross 274 [('A', 13), ('B', 14), ('A', 13)] -> 27 expected 27 ok True
cross 275 [('A', 13), ('B', 15), ('A', 13)] -> 28 expected 28 ok True
cross 276 [('A', 13), ('B', 16), ('A', 13)] -> 29 expected 29 ok True
cross 277 [('A', 13), ('B', 17), ('A', 13)] -> 30 expected 30 ok True
cross 278 [('A', 13), ('B', 18), ('A', 13)] -> 31 expected 31 ok True
cross 279 [('A', 13), ('B', 19), ('A', 13)] -> 32 expected 32 ok True
cross 280 [('A', 14), ('B', 0), ('A', 14)] -> 14 expected 14 ok True
cross 281 [('A', 14), ('B', 1), ('A', 14)] -> 15 expected 15 ok True
cross 282 [('A', 14), ('B', 2), ('A', 14)] -> 16 expected 16 ok True
cross 283 [('A', 14), ('B', 3), ('A', 14)] -> 17 expected 17 ok True
cross 284 [('A', 14), ('B', 4), ('A', 14)] -> 18 expected 18 ok True
cross 285 [('A', 14), ('B', 5), ('A', 14)] -> 19 expected 19 ok True
cross 286 [('A', 14), ('B', 6), ('A', 14)] -> 20 expected 20 ok True
cross 287 [('A', 14), ('B', 7), ('A', 14)] -> 21 expected 21 ok True
cross 288 [('A', 14), ('B', 8), ('A', 14)] -> 22 expected 22 ok True
cross 289 [('A', 14), ('B', 9), ('A', 14)] -> 23 expected 23 ok True
cross 290 [('A', 14), ('B', 10), ('A', 14)] -> 24 expected 24 ok True
cross 291 [('A', 14), ('B', 11), ('A', 14)] -> 25 expected 25 ok True
cross 292 [('A', 14), ('B', 12), ('A', 14)] -> 26 expected 26 ok True
cross 293 [('A', 14), ('B', 13), ('A', 14)] -> 27 expected 27 ok True
cross 294 [('A', 14), ('B', 14), ('A', 14)] -> 28 expected 28 ok True
cross 295 [('A', 14), ('B', 15), ('A', 14)] -> 29 expected 29 ok True
cross 296 [('A', 14), ('B', 16), ('A', 14)] -> 30 expected 30 ok True
cross 297 [('A', 14), ('B', 17), ('A', 14)] -> 31 expected 31 ok True
cross 298 [('A', 14), ('B', 18), ('A', 14)] -> 32 expected 32 ok True
cross 299 [('A', 14), ('B', 19), ('A', 14)] -> 33 expected 33 ok True
cross 300 [('A', 15), ('B', 0), ('A', 15)] -> 15 expected 15 ok True
cross 301 [('A', 15), ('B', 1), ('A', 15)] -> 16 expected 16 ok True
cross 302 [('A', 15), ('B', 2), ('A', 15)] -> 17 expected 17 ok True
cross 303 [('A', 15), ('B', 3), ('A', 15)] -> 18 expected 18 ok True
cross 304 [('A', 15), ('B', 4), ('A', 15)] -> 19 expected 19 ok True
cross 305 [('A', 15), ('B', 5), ('A', 15)] -> 20 expected 20 ok True
cross 306 [('A', 15), ('B', 6), ('A', 15)] -> 21 expected 21 ok True
cross 307 [('A', 15), ('B', 7), ('A', 15)] -> 22 expected 22 ok True
cross 308 [('A', 15), ('B', 8), ('A', 15)] -> 23 expected 23 ok True
cross 309 [('A', 15), ('B', 9), ('A', 15)] -> 24 expected 24 ok True
cross 310 [('A', 15), ('B', 10), ('A', 15)] -> 25 expected 25 ok True
cross 311 [('A', 15), ('B', 11), ('A', 15)] -> 26 expected 26 ok True
cross 312 [('A', 15), ('B', 12), ('A', 15)] -> 27 expected 27 ok True
cross 313 [('A', 15), ('B', 13), ('A', 15)] -> 28 expected 28 ok True
cross 314 [('A', 15), ('B', 14), ('A', 15)] -> 29 expected 29 ok True
cross 315 [('A', 15), ('B', 15), ('A', 15)] -> 30 expected 30 ok True
cross 316 [('A', 15), ('B', 16), ('A', 15)] -> 31 expected 31 ok True
cross 317 [('A', 15), ('B', 17), ('A', 15)] -> 32 expected 32 ok True
cross 318 [('A', 15), ('B', 18), ('A', 15)] -> 33 expected 33 ok True
cross 319 [('A', 15), ('B', 19), ('A', 15)] -> 34 expected 34 ok True
cross 320 [('A', 16), ('B', 0), ('A', 16)] -> 16 expected 16 ok True
cross 321 [('A', 16), ('B', 1), ('A', 16)] -> 17 expected 17 ok True
cross 322 [('A', 16), ('B', 2), ('A', 16)] -> 18 expected 18 ok True
cross 323 [('A', 16), ('B', 3), ('A', 16)] -> 19 expected 19 ok True
cross 324 [('A', 16), ('B', 4), ('A', 16)] -> 20 expected 20 ok True
cross 325 [('A', 16), ('B', 5), ('A', 16)] -> 21 expected 21 ok True
cross 326 [('A', 16), ('B', 6), ('A', 16)] -> 22 expected 22 ok True
cross 327 [('A', 16), ('B', 7), ('A', 16)] -> 23 expected 23 ok True
cross 328 [('A', 16), ('B', 8), ('A', 16)] -> 24 expected 24 ok True
cross 329 [('A', 16), ('B', 9), ('A', 16)] -> 25 expected 25 ok True
cross 330 [('A', 16), ('B', 10), ('A', 16)] -> 26 expected 26 ok True
cross 331 [('A', 16), ('B', 11), ('A', 16)] -> 27 expected 27 ok True
cross 332 [('A', 16), ('B', 12), ('A', 16)] -> 28 expected 28 ok True
cross 333 [('A', 16), ('B', 13), ('A', 16)] -> 29 expected 29 ok True
cross 334 [('A', 16), ('B', 14), ('A', 16)] -> 30 expected 30 ok True
cross 335 [('A', 16), ('B', 15), ('A', 16)] -> 31 expected 31 ok True
cross 336 [('A', 16), ('B', 16), ('A', 16)] -> 32 expected 32 ok True
cross 337 [('A', 16), ('B', 17), ('A', 16)] -> 33 expected 33 ok True
cross 338 [('A', 16), ('B', 18), ('A', 16)] -> 34 expected 34 ok True
cross 339 [('A', 16), ('B', 19), ('A', 16)] -> 35 expected 35 ok True
cross 340 [('A', 17), ('B', 0), ('A', 17)] -> 17 expected 17 ok True
cross 341 [('A', 17), ('B', 1), ('A', 17)] -> 18 expected 18 ok True
cross 342 [('A', 17), ('B', 2), ('A', 17)] -> 19 expected 19 ok True
cross 343 [('A', 17), ('B', 3), ('A', 17)] -> 20 expected 20 ok True
cross 344 [('A', 17), ('B', 4), ('A', 17)] -> 21 expected 21 ok True
cross 345 [('A', 17), ('B', 5), ('A', 17)] -> 22 expected 22 ok True
cross 346 [('A', 17), ('B', 6), ('A', 17)] -> 23 expected 23 ok True
cross 347 [('A', 17), ('B', 7), ('A', 17)] -> 24 expected 24 ok True
cross 348 [('A', 17), ('B', 8), ('A', 17)] -> 25 expected 25 ok True
cross 349 [('A', 17), ('B', 9), ('A', 17)] -> 26 expected 26 ok True
cross 350 [('A', 17), ('B', 10), ('A', 17)] -> 27 expected 27 ok True
cross 351 [('A', 17), ('B', 11), ('A', 17)] -> 28 expected 28 ok True
cross 352 [('A', 17), ('B', 12), ('A', 17)] -> 29 expected 29 ok True
cross 353 [('A', 17), ('B', 13), ('A', 17)] -> 30 expected 30 ok True
cross 354 [('A', 17), ('B', 14), ('A', 17)] -> 31 expected 31 ok True
cross 355 [('A', 17), ('B', 15), ('A', 17)] -> 32 expected 32 ok True
cross 356 [('A', 17), ('B', 16), ('A', 17)] -> 33 expected 33 ok True
cross 357 [('A', 17), ('B', 17), ('A', 17)] -> 34 expected 34 ok True
cross 358 [('A', 17), ('B', 18), ('A', 17)] -> 35 expected 35 ok True
cross 359 [('A', 17), ('B', 19), ('A', 17)] -> 36 expected 36 ok True
cross 360 [('A', 18), ('B', 0), ('A', 18)] -> 18 expected 18 ok True
cross 361 [('A', 18), ('B', 1), ('A', 18)] -> 19 expected 19 ok True
cross 362 [('A', 18), ('B', 2), ('A', 18)] -> 20 expected 20 ok True
cross 363 [('A', 18), ('B', 3), ('A', 18)] -> 21 expected 21 ok True
cross 364 [('A', 18), ('B', 4), ('A', 18)] -> 22 expected 22 ok True
cross 365 [('A', 18), ('B', 5), ('A', 18)] -> 23 expected 23 ok True
cross 366 [('A', 18), ('B', 6), ('A', 18)] -> 24 expected 24 ok True
cross 367 [('A', 18), ('B', 7), ('A', 18)] -> 25 expected 25 ok True
cross 368 [('A', 18), ('B', 8), ('A', 18)] -> 26 expected 26 ok True
cross 369 [('A', 18), ('B', 9), ('A', 18)] -> 27 expected 27 ok True
cross 370 [('A', 18), ('B', 10), ('A', 18)] -> 28 expected 28 ok True
cross 371 [('A', 18), ('B', 11), ('A', 18)] -> 29 expected 29 ok True
cross 372 [('A', 18), ('B', 12), ('A', 18)] -> 30 expected 30 ok True
cross 373 [('A', 18), ('B', 13), ('A', 18)] -> 31 expected 31 ok True
cross 374 [('A', 18), ('B', 14), ('A', 18)] -> 32 expected 32 ok True
cross 375 [('A', 18), ('B', 15), ('A', 18)] -> 33 expected 33 ok True
cross 376 [('A', 18), ('B', 16), ('A', 18)] -> 34 expected 34 ok True
cross 377 [('A', 18), ('B', 17), ('A', 18)] -> 35 expected 35 ok True
cross 378 [('A', 18), ('B', 18), ('A', 18)] -> 36 expected 36 ok True
cross 379 [('A', 18), ('B', 19), ('A', 18)] -> 37 expected 37 ok True
cross 380 [('A', 19), ('B', 0), ('A', 19)] -> 19 expected 19 ok True
cross 381 [('A', 19), ('B', 1), ('A', 19)] -> 20 expected 20 ok True
cross 382 [('A', 19), ('B', 2), ('A', 19)] -> 21 expected 21 ok True
cross 383 [('A', 19), ('B', 3), ('A', 19)] -> 22 expected 22 ok True
cross 384 [('A', 19), ('B', 4), ('A', 19)] -> 23 expected 23 ok True
cross 385 [('A', 19), ('B', 5), ('A', 19)] -> 24 expected 24 ok True
cross 386 [('A', 19), ('B', 6), ('A', 19)] -> 25 expected 25 ok True
cross 387 [('A', 19), ('B', 7), ('A', 19)] -> 26 expected 26 ok True
cross 388 [('A', 19), ('B', 8), ('A', 19)] -> 27 expected 27 ok True
cross 389 [('A', 19), ('B', 9), ('A', 19)] -> 28 expected 28 ok True
cross 390 [('A', 19), ('B', 10), ('A', 19)] -> 29 expected 29 ok True
cross 391 [('A', 19), ('B', 11), ('A', 19)] -> 30 expected 30 ok True
cross 392 [('A', 19), ('B', 12), ('A', 19)] -> 31 expected 31 ok True
cross 393 [('A', 19), ('B', 13), ('A', 19)] -> 32 expected 32 ok True
cross 394 [('A', 19), ('B', 14), ('A', 19)] -> 33 expected 33 ok True
cross 395 [('A', 19), ('B', 15), ('A', 19)] -> 34 expected 34 ok True
cross 396 [('A', 19), ('B', 16), ('A', 19)] -> 35 expected 35 ok True
cross 397 [('A', 19), ('B', 17), ('A', 19)] -> 36 expected 36 ok True
cross 398 [('A', 19), ('B', 18), ('A', 19)] -> 37 expected 37 ok True
cross 399 [('A', 19), ('B', 19), ('A', 19)] -> 38 expected 38 ok True
cross passed 400
```


## FAQ

**What counts as a pass?** The distance per batch test requires all three summaries, including all 41 boundary comparisons. A partial log cannot establish a complete run.

**Can I use a live export?** Keys must be stable within a device and session. Check the field definition before replacing even 1 sample.

## Further reading

[Screenless tracker guide](https://alloop.ai/guides/screenless-fitness-trackers) · [Screenless tracker comparisons](https://wearablesignallab.substack.com/p/best-screenless-fitness-trackers)
