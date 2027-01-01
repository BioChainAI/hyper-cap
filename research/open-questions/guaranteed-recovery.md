# Guaranteed recovery of 25–37.5% of a frame

## Claim as written

> "**Bounded Corruption Envelope:** Under typical random or burst corruption up to the LFC erasure threshold
> (e.g., 25–37.5% of sub-packets per 1024-bit frame, depending on code rate), TQF + LFC achieves deterministic
> recovery."
> — `source-material/Initial_Proposal.txt`; the briefing's slider shows the same band.

## What has been checked

`verification/verify_math.py`, check `erasure`, builds a systematic Reed–Solomon code over GF(256) (Cauchy parity)
across the 16 lanes and runs every erasure pattern:

| Parity lanes | Payload lanes | Lost lanes rebuilt | Patterns tested | Rebuilt exactly |
|---|---|---|---|---|
| 4 | 12 | any 4 (25%) | 1,820 | 1,820 |
| 6 | 10 | any 6 (37.5%) | 8,008 | 8,008 |
| 6 | 10 | 7 | — | impossible: rank 9 for 10 unknowns |

When lanes are **wrong** rather than **missing**, and nothing marks which, 6 parity lanes correct at most 3:
3 wrong lanes were corrected in 30 of 30 trials; 4 wrong lanes were detected but never corrected. That limit is for a decoder
without a key. [`../plan-and-seal/`](../plan-and-seal/) tests a keyed tag inside the frame, which raises it to 6.

So the recovery rate is real, and it costs exactly that share of the frame: 768 or 640 of the 1,024 bits carry
payload. "Linear Fractional Coding" is not a standard name and needs a definition or a different one.

## Wording to use now

> Each 1,024-bit frame carries k payload lanes and 16 − k Reed–Solomon parity lanes over GF(256). Any 16 − k
> missing lanes are reconstructed exactly, and up to (16 − k)/2 wrong lanes are corrected when nothing marks them.
> At k = 10 that is 640 data bits per frame, any 6 lanes lost, or 3 corrupted. The header and parity word of the SHD-CCP
> envelope take two of the ten lanes, which leaves 8 words, or 512 bits.

## What would settle it

1. **Which k.** Measure end-to-end planning accuracy against bytes sent per decision at k = 10, 12 and 14, using
   the sharing experiment in `benchmarks/hdc_benchmark.py` (experiment E) as the harness.
2. **Marking lanes.** A 32-bit CRC per lane turns most errors into erasures and doubles the correction rate. Measure
   the cost in payload bits against the gain.
3. **Burst behaviour.** The current test drops lanes uniformly. Add a burst model (consecutive lanes, consecutive
   frames) and the panmagic interleave, and show whether the interleave actually converts bursts into single-lane
   losses at the frame level.
4. **Header priority.** The briefing proposes double parity on the Form ID and quaternion pointer. In the default layouts
   the lane that matters most is the Carrier header, because its Kind says how to read the rest. Measure what
   unequal protection buys against uniform parity at the same total overhead.

## Open items

- 2026-12-29: define "Linear Fractional Coding" or rename it. The checked behaviour is plain Reed–Solomon.
