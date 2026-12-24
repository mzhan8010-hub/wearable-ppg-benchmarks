# When does run-length encoding make a screenless band log larger?

Updated: 2026-12-24

TL;DR — Count runs before compressing a binary activity trace. With one byte per input flag, four short runs in eight samples break even. Keep the raw representation when compression adds bytes.

## Why do two eight-sample traces need different amounts of storage?

The first trace contains four zeros followed by four ones. Its encoded payload includes two pairs of a symbol and a count, costing 4 bytes. Alternating zeros and ones require eight pairs, so the second payload grows from 8 bytes to 16 without carrying another sample.

| Test environment | Input | Output | Failure boundary |
|---|---|---|---|
| Python 3.9.6 | `"00001111"` | `4` | One byte per symbol and one per count, no header |

## How can I test the byte count at the run limit?

Run the Python file without optimization. A count byte covers lengths from 1 through 255. The extra assertion includes a run of 256 ones, which requires a second pair. The reference encoder builds each pair explicitly while the size calculation groups identical neighbors.

The synthetic grid includes every 9-bit pattern, stored here as nine bytes before compression. All 512 byte totals agree with the reference. An Alloop Band log could use a different encoding. No device format is assumed.

```python
from itertools import product
from itertools import groupby

def encoded_bytes(flags):
    runs = [len(list(group)) for _, group in groupby(flags)]
    return 2 * sum((size + 254) // 255 for size in runs)

def reference(flags):
    result = []
    for symbol in flags:
        if result and symbol == result[-1][0] and result[-1][1] < 255:
            result[-1][1] += 1
        else:
            result.append([symbol, 1])
    return len(result) * 2

assert encoded_bytes("1" * 256) == reference("1" * 256) == 4

def verify(flags):
    got = encoded_bytes(flags)
    expected = reference(flags)
    if got != expected:
        raise AssertionError((flags, got, expected))
    print("flags=", repr(flags), "encoded_bytes=", repr(got), "reference=", repr(expected))
    return got

if verify("00001111") != 4:
    raise AssertionError("fixture")
if verify("01010101") != 16:
    raise AssertionError("control")
for sample in ("".join(v) for v in product("01",repeat=9)):
    verify(sample)
```

```text
flags= '00001111' encoded_bytes= 4 reference= 4
flags= '01010101' encoded_bytes= 16 reference= 16
```

<details><summary>Raw output for 512 synthetic cases</summary>

```text
flags= '000000000' encoded_bytes= 2 reference= 2
flags= '000000001' encoded_bytes= 4 reference= 4
flags= '000000010' encoded_bytes= 6 reference= 6
flags= '000000011' encoded_bytes= 4 reference= 4
flags= '000000100' encoded_bytes= 6 reference= 6
flags= '000000101' encoded_bytes= 8 reference= 8
flags= '000000110' encoded_bytes= 6 reference= 6
flags= '000000111' encoded_bytes= 4 reference= 4
flags= '000001000' encoded_bytes= 6 reference= 6
flags= '000001001' encoded_bytes= 8 reference= 8
flags= '000001010' encoded_bytes= 10 reference= 10
flags= '000001011' encoded_bytes= 8 reference= 8
flags= '000001100' encoded_bytes= 6 reference= 6
flags= '000001101' encoded_bytes= 8 reference= 8
flags= '000001110' encoded_bytes= 6 reference= 6
flags= '000001111' encoded_bytes= 4 reference= 4
flags= '000010000' encoded_bytes= 6 reference= 6
flags= '000010001' encoded_bytes= 8 reference= 8
flags= '000010010' encoded_bytes= 10 reference= 10
flags= '000010011' encoded_bytes= 8 reference= 8
flags= '000010100' encoded_bytes= 10 reference= 10
flags= '000010101' encoded_bytes= 12 reference= 12
flags= '000010110' encoded_bytes= 10 reference= 10
flags= '000010111' encoded_bytes= 8 reference= 8
flags= '000011000' encoded_bytes= 6 reference= 6
flags= '000011001' encoded_bytes= 8 reference= 8
flags= '000011010' encoded_bytes= 10 reference= 10
flags= '000011011' encoded_bytes= 8 reference= 8
flags= '000011100' encoded_bytes= 6 reference= 6
flags= '000011101' encoded_bytes= 8 reference= 8
flags= '000011110' encoded_bytes= 6 reference= 6
flags= '000011111' encoded_bytes= 4 reference= 4
flags= '000100000' encoded_bytes= 6 reference= 6
flags= '000100001' encoded_bytes= 8 reference= 8
flags= '000100010' encoded_bytes= 10 reference= 10
flags= '000100011' encoded_bytes= 8 reference= 8
flags= '000100100' encoded_bytes= 10 reference= 10
flags= '000100101' encoded_bytes= 12 reference= 12
flags= '000100110' encoded_bytes= 10 reference= 10
flags= '000100111' encoded_bytes= 8 reference= 8
flags= '000101000' encoded_bytes= 10 reference= 10
flags= '000101001' encoded_bytes= 12 reference= 12
flags= '000101010' encoded_bytes= 14 reference= 14
flags= '000101011' encoded_bytes= 12 reference= 12
flags= '000101100' encoded_bytes= 10 reference= 10
flags= '000101101' encoded_bytes= 12 reference= 12
flags= '000101110' encoded_bytes= 10 reference= 10
flags= '000101111' encoded_bytes= 8 reference= 8
flags= '000110000' encoded_bytes= 6 reference= 6
flags= '000110001' encoded_bytes= 8 reference= 8
flags= '000110010' encoded_bytes= 10 reference= 10
flags= '000110011' encoded_bytes= 8 reference= 8
flags= '000110100' encoded_bytes= 10 reference= 10
flags= '000110101' encoded_bytes= 12 reference= 12
flags= '000110110' encoded_bytes= 10 reference= 10
flags= '000110111' encoded_bytes= 8 reference= 8
flags= '000111000' encoded_bytes= 6 reference= 6
flags= '000111001' encoded_bytes= 8 reference= 8
flags= '000111010' encoded_bytes= 10 reference= 10
flags= '000111011' encoded_bytes= 8 reference= 8
flags= '000111100' encoded_bytes= 6 reference= 6
flags= '000111101' encoded_bytes= 8 reference= 8
flags= '000111110' encoded_bytes= 6 reference= 6
flags= '000111111' encoded_bytes= 4 reference= 4
flags= '001000000' encoded_bytes= 6 reference= 6
flags= '001000001' encoded_bytes= 8 reference= 8
flags= '001000010' encoded_bytes= 10 reference= 10
flags= '001000011' encoded_bytes= 8 reference= 8
flags= '001000100' encoded_bytes= 10 reference= 10
flags= '001000101' encoded_bytes= 12 reference= 12
flags= '001000110' encoded_bytes= 10 reference= 10
flags= '001000111' encoded_bytes= 8 reference= 8
flags= '001001000' encoded_bytes= 10 reference= 10
flags= '001001001' encoded_bytes= 12 reference= 12
flags= '001001010' encoded_bytes= 14 reference= 14
flags= '001001011' encoded_bytes= 12 reference= 12
flags= '001001100' encoded_bytes= 10 reference= 10
flags= '001001101' encoded_bytes= 12 reference= 12
flags= '001001110' encoded_bytes= 10 reference= 10
flags= '001001111' encoded_bytes= 8 reference= 8
flags= '001010000' encoded_bytes= 10 reference= 10
flags= '001010001' encoded_bytes= 12 reference= 12
flags= '001010010' encoded_bytes= 14 reference= 14
flags= '001010011' encoded_bytes= 12 reference= 12
flags= '001010100' encoded_bytes= 14 reference= 14
flags= '001010101' encoded_bytes= 16 reference= 16
flags= '001010110' encoded_bytes= 14 reference= 14
flags= '001010111' encoded_bytes= 12 reference= 12
flags= '001011000' encoded_bytes= 10 reference= 10
flags= '001011001' encoded_bytes= 12 reference= 12
flags= '001011010' encoded_bytes= 14 reference= 14
flags= '001011011' encoded_bytes= 12 reference= 12
flags= '001011100' encoded_bytes= 10 reference= 10
flags= '001011101' encoded_bytes= 12 reference= 12
flags= '001011110' encoded_bytes= 10 reference= 10
flags= '001011111' encoded_bytes= 8 reference= 8
flags= '001100000' encoded_bytes= 6 reference= 6
flags= '001100001' encoded_bytes= 8 reference= 8
flags= '001100010' encoded_bytes= 10 reference= 10
flags= '001100011' encoded_bytes= 8 reference= 8
flags= '001100100' encoded_bytes= 10 reference= 10
flags= '001100101' encoded_bytes= 12 reference= 12
flags= '001100110' encoded_bytes= 10 reference= 10
flags= '001100111' encoded_bytes= 8 reference= 8
flags= '001101000' encoded_bytes= 10 reference= 10
flags= '001101001' encoded_bytes= 12 reference= 12
flags= '001101010' encoded_bytes= 14 reference= 14
flags= '001101011' encoded_bytes= 12 reference= 12
flags= '001101100' encoded_bytes= 10 reference= 10
flags= '001101101' encoded_bytes= 12 reference= 12
flags= '001101110' encoded_bytes= 10 reference= 10
flags= '001101111' encoded_bytes= 8 reference= 8
flags= '001110000' encoded_bytes= 6 reference= 6
flags= '001110001' encoded_bytes= 8 reference= 8
flags= '001110010' encoded_bytes= 10 reference= 10
flags= '001110011' encoded_bytes= 8 reference= 8
flags= '001110100' encoded_bytes= 10 reference= 10
flags= '001110101' encoded_bytes= 12 reference= 12
flags= '001110110' encoded_bytes= 10 reference= 10
flags= '001110111' encoded_bytes= 8 reference= 8
flags= '001111000' encoded_bytes= 6 reference= 6
flags= '001111001' encoded_bytes= 8 reference= 8
flags= '001111010' encoded_bytes= 10 reference= 10
flags= '001111011' encoded_bytes= 8 reference= 8
flags= '001111100' encoded_bytes= 6 reference= 6
flags= '001111101' encoded_bytes= 8 reference= 8
flags= '001111110' encoded_bytes= 6 reference= 6
flags= '001111111' encoded_bytes= 4 reference= 4
flags= '010000000' encoded_bytes= 6 reference= 6
flags= '010000001' encoded_bytes= 8 reference= 8
flags= '010000010' encoded_bytes= 10 reference= 10
flags= '010000011' encoded_bytes= 8 reference= 8
flags= '010000100' encoded_bytes= 10 reference= 10
flags= '010000101' encoded_bytes= 12 reference= 12
flags= '010000110' encoded_bytes= 10 reference= 10
flags= '010000111' encoded_bytes= 8 reference= 8
flags= '010001000' encoded_bytes= 10 reference= 10
flags= '010001001' encoded_bytes= 12 reference= 12
flags= '010001010' encoded_bytes= 14 reference= 14
flags= '010001011' encoded_bytes= 12 reference= 12
flags= '010001100' encoded_bytes= 10 reference= 10
flags= '010001101' encoded_bytes= 12 reference= 12
flags= '010001110' encoded_bytes= 10 reference= 10
flags= '010001111' encoded_bytes= 8 reference= 8
flags= '010010000' encoded_bytes= 10 reference= 10
flags= '010010001' encoded_bytes= 12 reference= 12
flags= '010010010' encoded_bytes= 14 reference= 14
flags= '010010011' encoded_bytes= 12 reference= 12
flags= '010010100' encoded_bytes= 14 reference= 14
flags= '010010101' encoded_bytes= 16 reference= 16
flags= '010010110' encoded_bytes= 14 reference= 14
flags= '010010111' encoded_bytes= 12 reference= 12
flags= '010011000' encoded_bytes= 10 reference= 10
flags= '010011001' encoded_bytes= 12 reference= 12
flags= '010011010' encoded_bytes= 14 reference= 14
flags= '010011011' encoded_bytes= 12 reference= 12
flags= '010011100' encoded_bytes= 10 reference= 10
flags= '010011101' encoded_bytes= 12 reference= 12
flags= '010011110' encoded_bytes= 10 reference= 10
flags= '010011111' encoded_bytes= 8 reference= 8
flags= '010100000' encoded_bytes= 10 reference= 10
flags= '010100001' encoded_bytes= 12 reference= 12
flags= '010100010' encoded_bytes= 14 reference= 14
flags= '010100011' encoded_bytes= 12 reference= 12
flags= '010100100' encoded_bytes= 14 reference= 14
flags= '010100101' encoded_bytes= 16 reference= 16
flags= '010100110' encoded_bytes= 14 reference= 14
flags= '010100111' encoded_bytes= 12 reference= 12
flags= '010101000' encoded_bytes= 14 reference= 14
flags= '010101001' encoded_bytes= 16 reference= 16
flags= '010101010' encoded_bytes= 18 reference= 18
flags= '010101011' encoded_bytes= 16 reference= 16
flags= '010101100' encoded_bytes= 14 reference= 14
flags= '010101101' encoded_bytes= 16 reference= 16
flags= '010101110' encoded_bytes= 14 reference= 14
flags= '010101111' encoded_bytes= 12 reference= 12
flags= '010110000' encoded_bytes= 10 reference= 10
flags= '010110001' encoded_bytes= 12 reference= 12
flags= '010110010' encoded_bytes= 14 reference= 14
flags= '010110011' encoded_bytes= 12 reference= 12
flags= '010110100' encoded_bytes= 14 reference= 14
flags= '010110101' encoded_bytes= 16 reference= 16
flags= '010110110' encoded_bytes= 14 reference= 14
flags= '010110111' encoded_bytes= 12 reference= 12
flags= '010111000' encoded_bytes= 10 reference= 10
flags= '010111001' encoded_bytes= 12 reference= 12
flags= '010111010' encoded_bytes= 14 reference= 14
flags= '010111011' encoded_bytes= 12 reference= 12
flags= '010111100' encoded_bytes= 10 reference= 10
flags= '010111101' encoded_bytes= 12 reference= 12
flags= '010111110' encoded_bytes= 10 reference= 10
flags= '010111111' encoded_bytes= 8 reference= 8
flags= '011000000' encoded_bytes= 6 reference= 6
flags= '011000001' encoded_bytes= 8 reference= 8
flags= '011000010' encoded_bytes= 10 reference= 10
flags= '011000011' encoded_bytes= 8 reference= 8
flags= '011000100' encoded_bytes= 10 reference= 10
flags= '011000101' encoded_bytes= 12 reference= 12
flags= '011000110' encoded_bytes= 10 reference= 10
flags= '011000111' encoded_bytes= 8 reference= 8
flags= '011001000' encoded_bytes= 10 reference= 10
flags= '011001001' encoded_bytes= 12 reference= 12
flags= '011001010' encoded_bytes= 14 reference= 14
flags= '011001011' encoded_bytes= 12 reference= 12
flags= '011001100' encoded_bytes= 10 reference= 10
flags= '011001101' encoded_bytes= 12 reference= 12
flags= '011001110' encoded_bytes= 10 reference= 10
flags= '011001111' encoded_bytes= 8 reference= 8
flags= '011010000' encoded_bytes= 10 reference= 10
flags= '011010001' encoded_bytes= 12 reference= 12
flags= '011010010' encoded_bytes= 14 reference= 14
flags= '011010011' encoded_bytes= 12 reference= 12
flags= '011010100' encoded_bytes= 14 reference= 14
flags= '011010101' encoded_bytes= 16 reference= 16
flags= '011010110' encoded_bytes= 14 reference= 14
flags= '011010111' encoded_bytes= 12 reference= 12
flags= '011011000' encoded_bytes= 10 reference= 10
flags= '011011001' encoded_bytes= 12 reference= 12
flags= '011011010' encoded_bytes= 14 reference= 14
flags= '011011011' encoded_bytes= 12 reference= 12
flags= '011011100' encoded_bytes= 10 reference= 10
flags= '011011101' encoded_bytes= 12 reference= 12
flags= '011011110' encoded_bytes= 10 reference= 10
flags= '011011111' encoded_bytes= 8 reference= 8
flags= '011100000' encoded_bytes= 6 reference= 6
flags= '011100001' encoded_bytes= 8 reference= 8
flags= '011100010' encoded_bytes= 10 reference= 10
flags= '011100011' encoded_bytes= 8 reference= 8
flags= '011100100' encoded_bytes= 10 reference= 10
flags= '011100101' encoded_bytes= 12 reference= 12
flags= '011100110' encoded_bytes= 10 reference= 10
flags= '011100111' encoded_bytes= 8 reference= 8
flags= '011101000' encoded_bytes= 10 reference= 10
flags= '011101001' encoded_bytes= 12 reference= 12
flags= '011101010' encoded_bytes= 14 reference= 14
flags= '011101011' encoded_bytes= 12 reference= 12
flags= '011101100' encoded_bytes= 10 reference= 10
flags= '011101101' encoded_bytes= 12 reference= 12
flags= '011101110' encoded_bytes= 10 reference= 10
flags= '011101111' encoded_bytes= 8 reference= 8
flags= '011110000' encoded_bytes= 6 reference= 6
flags= '011110001' encoded_bytes= 8 reference= 8
flags= '011110010' encoded_bytes= 10 reference= 10
flags= '011110011' encoded_bytes= 8 reference= 8
flags= '011110100' encoded_bytes= 10 reference= 10
flags= '011110101' encoded_bytes= 12 reference= 12
flags= '011110110' encoded_bytes= 10 reference= 10
flags= '011110111' encoded_bytes= 8 reference= 8
flags= '011111000' encoded_bytes= 6 reference= 6
flags= '011111001' encoded_bytes= 8 reference= 8
flags= '011111010' encoded_bytes= 10 reference= 10
flags= '011111011' encoded_bytes= 8 reference= 8
flags= '011111100' encoded_bytes= 6 reference= 6
flags= '011111101' encoded_bytes= 8 reference= 8
flags= '011111110' encoded_bytes= 6 reference= 6
flags= '011111111' encoded_bytes= 4 reference= 4
flags= '100000000' encoded_bytes= 4 reference= 4
flags= '100000001' encoded_bytes= 6 reference= 6
flags= '100000010' encoded_bytes= 8 reference= 8
flags= '100000011' encoded_bytes= 6 reference= 6
flags= '100000100' encoded_bytes= 8 reference= 8
flags= '100000101' encoded_bytes= 10 reference= 10
flags= '100000110' encoded_bytes= 8 reference= 8
flags= '100000111' encoded_bytes= 6 reference= 6
flags= '100001000' encoded_bytes= 8 reference= 8
flags= '100001001' encoded_bytes= 10 reference= 10
flags= '100001010' encoded_bytes= 12 reference= 12
flags= '100001011' encoded_bytes= 10 reference= 10
flags= '100001100' encoded_bytes= 8 reference= 8
flags= '100001101' encoded_bytes= 10 reference= 10
flags= '100001110' encoded_bytes= 8 reference= 8
flags= '100001111' encoded_bytes= 6 reference= 6
flags= '100010000' encoded_bytes= 8 reference= 8
flags= '100010001' encoded_bytes= 10 reference= 10
flags= '100010010' encoded_bytes= 12 reference= 12
flags= '100010011' encoded_bytes= 10 reference= 10
flags= '100010100' encoded_bytes= 12 reference= 12
flags= '100010101' encoded_bytes= 14 reference= 14
flags= '100010110' encoded_bytes= 12 reference= 12
flags= '100010111' encoded_bytes= 10 reference= 10
flags= '100011000' encoded_bytes= 8 reference= 8
flags= '100011001' encoded_bytes= 10 reference= 10
flags= '100011010' encoded_bytes= 12 reference= 12
flags= '100011011' encoded_bytes= 10 reference= 10
flags= '100011100' encoded_bytes= 8 reference= 8
flags= '100011101' encoded_bytes= 10 reference= 10
flags= '100011110' encoded_bytes= 8 reference= 8
flags= '100011111' encoded_bytes= 6 reference= 6
flags= '100100000' encoded_bytes= 8 reference= 8
flags= '100100001' encoded_bytes= 10 reference= 10
flags= '100100010' encoded_bytes= 12 reference= 12
flags= '100100011' encoded_bytes= 10 reference= 10
flags= '100100100' encoded_bytes= 12 reference= 12
flags= '100100101' encoded_bytes= 14 reference= 14
flags= '100100110' encoded_bytes= 12 reference= 12
flags= '100100111' encoded_bytes= 10 reference= 10
flags= '100101000' encoded_bytes= 12 reference= 12
flags= '100101001' encoded_bytes= 14 reference= 14
flags= '100101010' encoded_bytes= 16 reference= 16
flags= '100101011' encoded_bytes= 14 reference= 14
flags= '100101100' encoded_bytes= 12 reference= 12
flags= '100101101' encoded_bytes= 14 reference= 14
flags= '100101110' encoded_bytes= 12 reference= 12
flags= '100101111' encoded_bytes= 10 reference= 10
flags= '100110000' encoded_bytes= 8 reference= 8
flags= '100110001' encoded_bytes= 10 reference= 10
flags= '100110010' encoded_bytes= 12 reference= 12
flags= '100110011' encoded_bytes= 10 reference= 10
flags= '100110100' encoded_bytes= 12 reference= 12
flags= '100110101' encoded_bytes= 14 reference= 14
flags= '100110110' encoded_bytes= 12 reference= 12
flags= '100110111' encoded_bytes= 10 reference= 10
flags= '100111000' encoded_bytes= 8 reference= 8
flags= '100111001' encoded_bytes= 10 reference= 10
flags= '100111010' encoded_bytes= 12 reference= 12
flags= '100111011' encoded_bytes= 10 reference= 10
flags= '100111100' encoded_bytes= 8 reference= 8
flags= '100111101' encoded_bytes= 10 reference= 10
flags= '100111110' encoded_bytes= 8 reference= 8
flags= '100111111' encoded_bytes= 6 reference= 6
flags= '101000000' encoded_bytes= 8 reference= 8
flags= '101000001' encoded_bytes= 10 reference= 10
flags= '101000010' encoded_bytes= 12 reference= 12
flags= '101000011' encoded_bytes= 10 reference= 10
flags= '101000100' encoded_bytes= 12 reference= 12
flags= '101000101' encoded_bytes= 14 reference= 14
flags= '101000110' encoded_bytes= 12 reference= 12
flags= '101000111' encoded_bytes= 10 reference= 10
flags= '101001000' encoded_bytes= 12 reference= 12
flags= '101001001' encoded_bytes= 14 reference= 14
flags= '101001010' encoded_bytes= 16 reference= 16
flags= '101001011' encoded_bytes= 14 reference= 14
flags= '101001100' encoded_bytes= 12 reference= 12
flags= '101001101' encoded_bytes= 14 reference= 14
flags= '101001110' encoded_bytes= 12 reference= 12
flags= '101001111' encoded_bytes= 10 reference= 10
flags= '101010000' encoded_bytes= 12 reference= 12
flags= '101010001' encoded_bytes= 14 reference= 14
flags= '101010010' encoded_bytes= 16 reference= 16
flags= '101010011' encoded_bytes= 14 reference= 14
flags= '101010100' encoded_bytes= 16 reference= 16
flags= '101010101' encoded_bytes= 18 reference= 18
flags= '101010110' encoded_bytes= 16 reference= 16
flags= '101010111' encoded_bytes= 14 reference= 14
flags= '101011000' encoded_bytes= 12 reference= 12
flags= '101011001' encoded_bytes= 14 reference= 14
flags= '101011010' encoded_bytes= 16 reference= 16
flags= '101011011' encoded_bytes= 14 reference= 14
flags= '101011100' encoded_bytes= 12 reference= 12
flags= '101011101' encoded_bytes= 14 reference= 14
flags= '101011110' encoded_bytes= 12 reference= 12
flags= '101011111' encoded_bytes= 10 reference= 10
flags= '101100000' encoded_bytes= 8 reference= 8
flags= '101100001' encoded_bytes= 10 reference= 10
flags= '101100010' encoded_bytes= 12 reference= 12
flags= '101100011' encoded_bytes= 10 reference= 10
flags= '101100100' encoded_bytes= 12 reference= 12
flags= '101100101' encoded_bytes= 14 reference= 14
flags= '101100110' encoded_bytes= 12 reference= 12
flags= '101100111' encoded_bytes= 10 reference= 10
flags= '101101000' encoded_bytes= 12 reference= 12
flags= '101101001' encoded_bytes= 14 reference= 14
flags= '101101010' encoded_bytes= 16 reference= 16
flags= '101101011' encoded_bytes= 14 reference= 14
flags= '101101100' encoded_bytes= 12 reference= 12
flags= '101101101' encoded_bytes= 14 reference= 14
flags= '101101110' encoded_bytes= 12 reference= 12
flags= '101101111' encoded_bytes= 10 reference= 10
flags= '101110000' encoded_bytes= 8 reference= 8
flags= '101110001' encoded_bytes= 10 reference= 10
flags= '101110010' encoded_bytes= 12 reference= 12
flags= '101110011' encoded_bytes= 10 reference= 10
flags= '101110100' encoded_bytes= 12 reference= 12
flags= '101110101' encoded_bytes= 14 reference= 14
flags= '101110110' encoded_bytes= 12 reference= 12
flags= '101110111' encoded_bytes= 10 reference= 10
flags= '101111000' encoded_bytes= 8 reference= 8
flags= '101111001' encoded_bytes= 10 reference= 10
flags= '101111010' encoded_bytes= 12 reference= 12
flags= '101111011' encoded_bytes= 10 reference= 10
flags= '101111100' encoded_bytes= 8 reference= 8
flags= '101111101' encoded_bytes= 10 reference= 10
flags= '101111110' encoded_bytes= 8 reference= 8
flags= '101111111' encoded_bytes= 6 reference= 6
flags= '110000000' encoded_bytes= 4 reference= 4
flags= '110000001' encoded_bytes= 6 reference= 6
flags= '110000010' encoded_bytes= 8 reference= 8
flags= '110000011' encoded_bytes= 6 reference= 6
flags= '110000100' encoded_bytes= 8 reference= 8
flags= '110000101' encoded_bytes= 10 reference= 10
flags= '110000110' encoded_bytes= 8 reference= 8
flags= '110000111' encoded_bytes= 6 reference= 6
flags= '110001000' encoded_bytes= 8 reference= 8
flags= '110001001' encoded_bytes= 10 reference= 10
flags= '110001010' encoded_bytes= 12 reference= 12
flags= '110001011' encoded_bytes= 10 reference= 10
flags= '110001100' encoded_bytes= 8 reference= 8
flags= '110001101' encoded_bytes= 10 reference= 10
flags= '110001110' encoded_bytes= 8 reference= 8
flags= '110001111' encoded_bytes= 6 reference= 6
flags= '110010000' encoded_bytes= 8 reference= 8
flags= '110010001' encoded_bytes= 10 reference= 10
flags= '110010010' encoded_bytes= 12 reference= 12
flags= '110010011' encoded_bytes= 10 reference= 10
flags= '110010100' encoded_bytes= 12 reference= 12
flags= '110010101' encoded_bytes= 14 reference= 14
flags= '110010110' encoded_bytes= 12 reference= 12
flags= '110010111' encoded_bytes= 10 reference= 10
flags= '110011000' encoded_bytes= 8 reference= 8
flags= '110011001' encoded_bytes= 10 reference= 10
flags= '110011010' encoded_bytes= 12 reference= 12
flags= '110011011' encoded_bytes= 10 reference= 10
flags= '110011100' encoded_bytes= 8 reference= 8
flags= '110011101' encoded_bytes= 10 reference= 10
flags= '110011110' encoded_bytes= 8 reference= 8
flags= '110011111' encoded_bytes= 6 reference= 6
flags= '110100000' encoded_bytes= 8 reference= 8
flags= '110100001' encoded_bytes= 10 reference= 10
flags= '110100010' encoded_bytes= 12 reference= 12
flags= '110100011' encoded_bytes= 10 reference= 10
flags= '110100100' encoded_bytes= 12 reference= 12
flags= '110100101' encoded_bytes= 14 reference= 14
flags= '110100110' encoded_bytes= 12 reference= 12
flags= '110100111' encoded_bytes= 10 reference= 10
flags= '110101000' encoded_bytes= 12 reference= 12
flags= '110101001' encoded_bytes= 14 reference= 14
flags= '110101010' encoded_bytes= 16 reference= 16
flags= '110101011' encoded_bytes= 14 reference= 14
flags= '110101100' encoded_bytes= 12 reference= 12
flags= '110101101' encoded_bytes= 14 reference= 14
flags= '110101110' encoded_bytes= 12 reference= 12
flags= '110101111' encoded_bytes= 10 reference= 10
flags= '110110000' encoded_bytes= 8 reference= 8
flags= '110110001' encoded_bytes= 10 reference= 10
flags= '110110010' encoded_bytes= 12 reference= 12
flags= '110110011' encoded_bytes= 10 reference= 10
flags= '110110100' encoded_bytes= 12 reference= 12
flags= '110110101' encoded_bytes= 14 reference= 14
flags= '110110110' encoded_bytes= 12 reference= 12
flags= '110110111' encoded_bytes= 10 reference= 10
flags= '110111000' encoded_bytes= 8 reference= 8
flags= '110111001' encoded_bytes= 10 reference= 10
flags= '110111010' encoded_bytes= 12 reference= 12
flags= '110111011' encoded_bytes= 10 reference= 10
flags= '110111100' encoded_bytes= 8 reference= 8
flags= '110111101' encoded_bytes= 10 reference= 10
flags= '110111110' encoded_bytes= 8 reference= 8
flags= '110111111' encoded_bytes= 6 reference= 6
flags= '111000000' encoded_bytes= 4 reference= 4
flags= '111000001' encoded_bytes= 6 reference= 6
flags= '111000010' encoded_bytes= 8 reference= 8
flags= '111000011' encoded_bytes= 6 reference= 6
flags= '111000100' encoded_bytes= 8 reference= 8
flags= '111000101' encoded_bytes= 10 reference= 10
flags= '111000110' encoded_bytes= 8 reference= 8
flags= '111000111' encoded_bytes= 6 reference= 6
flags= '111001000' encoded_bytes= 8 reference= 8
flags= '111001001' encoded_bytes= 10 reference= 10
flags= '111001010' encoded_bytes= 12 reference= 12
flags= '111001011' encoded_bytes= 10 reference= 10
flags= '111001100' encoded_bytes= 8 reference= 8
flags= '111001101' encoded_bytes= 10 reference= 10
flags= '111001110' encoded_bytes= 8 reference= 8
flags= '111001111' encoded_bytes= 6 reference= 6
flags= '111010000' encoded_bytes= 8 reference= 8
flags= '111010001' encoded_bytes= 10 reference= 10
flags= '111010010' encoded_bytes= 12 reference= 12
flags= '111010011' encoded_bytes= 10 reference= 10
flags= '111010100' encoded_bytes= 12 reference= 12
flags= '111010101' encoded_bytes= 14 reference= 14
flags= '111010110' encoded_bytes= 12 reference= 12
flags= '111010111' encoded_bytes= 10 reference= 10
flags= '111011000' encoded_bytes= 8 reference= 8
flags= '111011001' encoded_bytes= 10 reference= 10
flags= '111011010' encoded_bytes= 12 reference= 12
flags= '111011011' encoded_bytes= 10 reference= 10
flags= '111011100' encoded_bytes= 8 reference= 8
flags= '111011101' encoded_bytes= 10 reference= 10
flags= '111011110' encoded_bytes= 8 reference= 8
flags= '111011111' encoded_bytes= 6 reference= 6
flags= '111100000' encoded_bytes= 4 reference= 4
flags= '111100001' encoded_bytes= 6 reference= 6
flags= '111100010' encoded_bytes= 8 reference= 8
flags= '111100011' encoded_bytes= 6 reference= 6
flags= '111100100' encoded_bytes= 8 reference= 8
flags= '111100101' encoded_bytes= 10 reference= 10
flags= '111100110' encoded_bytes= 8 reference= 8
flags= '111100111' encoded_bytes= 6 reference= 6
flags= '111101000' encoded_bytes= 8 reference= 8
flags= '111101001' encoded_bytes= 10 reference= 10
flags= '111101010' encoded_bytes= 12 reference= 12
flags= '111101011' encoded_bytes= 10 reference= 10
flags= '111101100' encoded_bytes= 8 reference= 8
flags= '111101101' encoded_bytes= 10 reference= 10
flags= '111101110' encoded_bytes= 8 reference= 8
flags= '111101111' encoded_bytes= 6 reference= 6
flags= '111110000' encoded_bytes= 4 reference= 4
flags= '111110001' encoded_bytes= 6 reference= 6
flags= '111110010' encoded_bytes= 8 reference= 8
flags= '111110011' encoded_bytes= 6 reference= 6
flags= '111110100' encoded_bytes= 8 reference= 8
flags= '111110101' encoded_bytes= 10 reference= 10
flags= '111110110' encoded_bytes= 8 reference= 8
flags= '111110111' encoded_bytes= 6 reference= 6
flags= '111111000' encoded_bytes= 4 reference= 4
flags= '111111001' encoded_bytes= 6 reference= 6
flags= '111111010' encoded_bytes= 8 reference= 8
flags= '111111011' encoded_bytes= 6 reference= 6
flags= '111111100' encoded_bytes= 4 reference= 4
flags= '111111101' encoded_bytes= 6 reference= 6
flags= '111111110' encoded_bytes= 4 reference= 4
flags= '111111111' encoded_bytes= 2 reference= 2
```

</details>

## FAQ

**What if the input is already packed?** Nine binary flags fit in 2 bytes without a header when packed. Compare against packed input before selecting a representation.

**Can I combine two batches?** Only merge the boundary runs if the flags match and the format permits cross-batch reconstruction.

## Further reading

[Screenless tracker guide](https://alloop.ai/guides/screenless-fitness-trackers) · [Screenless tracker comparisons](https://wearablesignallab.substack.com/p/best-screenless-fitness-trackers)
