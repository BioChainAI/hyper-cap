# Sub-microsecond self-healing

## Claim as written

> "This enables **sub-microsecond local self-healing**: the damaged neural pathway snaps back to its valid geometric
> manifold without backpropagation, gradient descent, or global model reconfiguration."
> — `source-material/Initial_Proposal.txt`, §3

The briefing repeats it ("Implied Fourth Regeneration Enables Sub-Microsecond Healing").

## What has been checked

Nothing. No timing for this path exists in the source material, and nothing in this repository measures it. The
number appears to be an estimate.

The adjacent numbers that **are** measured, on one core of a 2.1 GHz Xeon:

| Operation | Measured |
|---|---|
| Withdraw a spoofed source and reselect a COA (hypervector, 500-item library) | 153 µs |
| Same, overlap table | 92 µs |
| Add ten new situations to the library | 643 µs |
| Encode and rank a 16-step plan against 300 stored plans | 666 µs |

These are three orders of magnitude above a microsecond, because they include encoding the report and searching a
library. A single lane repair is a much smaller operation and could plausibly be sub-microsecond, but that has not
been shown.

## Wording to use now

Remove the claim, or replace it with the measured replanning figures above, which are what the topic's evaluation
measures ask for. Note that the topic FAQ (Q66) counts replanning latency up to the display of revised, ranked COAs,
which is larger still.

## What would settle it

1. Time one lane repair: detect, locate, solve the Reed–Solomon system for one lane, write back. Report ns per
   repair at k = 10 and k = 12, median and 99th percentile, on one core, with the code in
   `research/open-questions/experiments/`.
2. Time the panmagic syndrome: 48 integer sums over 144 cells, and the narrowing to (i, j).
3. Time the TQF residual: three integer multiply-accumulates and a comparison.
4. Report the three separately, then the end-to-end path from fault injection to a valid frame. Only the last one
   can be called "healing latency".

## Open items

- 2026-12-29: the claim is unsupported and should not go to the prime team as written.
