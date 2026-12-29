# Cache lines and the 1,024-bit frame

## Claim as written

> "**16-Lane Cubic Super-Packet Layout:** Each 1024-bit frame encapsulates 16 synchronized 64-bit SHD-CCP atoms …
> aligning natively to a 128-byte L1 cache line."
> — `source-material/Initial_Proposal.txt`, and the briefing's header figure ("Native 128-Byte L1 Frame")

The claimed consequences: zero cache-line split penalties, one GPU/FPGA bus transaction, fixed-latency execution.

## What has been checked

- The benchmark machine (Intel Xeon, 2.1 GHz) reports a 64-byte line: `getconf LEVEL1_DCACHE_LINESIZE` → 64, and
  `/sys/devices/system/cpu/cpu0/cache/index0/coherency_line_size` → 64.
- Current x86 parts from Intel and AMD use 64-byte lines. Apple silicon uses 128-byte lines; several Arm server
  parts use 64 with a 128-byte prefetch pair; GPUs move 128-byte sectors.
- Nothing about alignment itself has been measured here: not the split penalty, not the throughput difference.

## Wording to use now

> A 1,024-bit frame is 128 bytes: two cache lines on x86, one line on targets with 128-byte lines such as Apple
> silicon, and one 128-byte sector on current GPUs. Aligned to its size, it never straddles a line boundary on
> either, so a frame is read with a fixed, small number of memory transactions.

That is the defensible claim: **no splits**, rather than **one line**.

## What would settle it

1. Microbenchmark in `research/open-questions/experiments/` : read and decode 10^7 frames at 128-byte alignment,
   at 64-byte alignment, and deliberately straddling, on one core with the prefetcher left alone. Report ns per
   frame and cache-miss counts from `perf`.
2. Repeat at 512, 1,024 and 2,048 bits per frame to find where the fixed cost stops mattering.
3. Compare with the hypervector path: an 8,192-bit hypervector is 1 KB, 8 or 16 lines, and the benchmark already
   measures its decision latency at 119 µs for a 500-item library.
4. If the aligned frame wins by less than about 10%, drop the alignment argument from the proposal and keep the
   size argument, which the plan benchmark already supports (75 KB against 1,730 KB at 64 steps).

## Open items

- 2026-12-29: no measurement yet. The claim is corrected in `docs/source-review.md` but not replaced by a number.
