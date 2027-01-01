# Benchmarks

Two standalone Python benchmarks on synthetic data. Neither needs a GPU or anything outside `requirements.txt`.

| Script | Question | Results |
|---|---|---|
| `hdc_benchmark.py` | Can hypervectors recognise a cyber situation and pick its COA when facts are missing, false, withdrawn or new? Compared with a neural network, an exact-match rule, an overlap table, an exact index and MinHash. | `results/hdc/` |
| `plan_benchmark.py` | Can stored multi-step plans be recognised and carried over to a new network when asset names differ, steps are missing and some actions and dependencies are false? Compared with a steps-only table, a structured table, a graph kernel and graph alignment. | `results/plan/` |

`plan_benchmark.py` imports its hypervector functions from `hdc_benchmark.py`, unchanged, so keep them together.

## Encoding

1. Each role and value is a symbol named by one 64-bit SHD-CCP tile (default kernel layout 1, `SHDCCP-EINSTEIN-2`, Form 15). The packer is
   checked against the SHD-CCP-core golden vector `0x169A542304112233`.
2. The tile seeds SplitMix64, which produces the symbol's hypervector. Any machine rebuilds it from the 8 bytes.
3. A fact is role XOR value. A situation is the bitwise majority of its facts, 8,192 bits by default.
4. Recognition is the nearest stored situation by Hamming distance.
5. Facts are added or withdrawn in an integer accumulator, so withdrawal is exact. The script asserts this.

## Limits

They select or retrieve stored COAs and plans. They do not generate new plans, rank them by mission criteria, or
detect spoofing; withdrawal starts once a source is flagged. All data is random, not real networks or threat reports.
