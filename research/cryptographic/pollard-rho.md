# Pollard's rho optimizations

## Question

*A Unified Dual-Helix Framework for Geometrically-Guided Pollard's Rho* proposes guiding the rho walk. This is the
most tractable of the cryptographic questions, because a constant-factor improvement is a legitimate, measurable
result that needs no extraordinary claim: the literature's own improvements are of this kind (the negation map
gives √2, tag tracing and better partitions give a few percent each).

## Scaffold

1. **Baselines, in the same code.** Classic Floyd; Brent; r-adding walk with r = 16, 20, 32; distinguished points;
   the negation map with its cycle-collision fix.
2. **The proposed walk.** Implement the dual-helix guidance as a step function, with its parameters exposed.
3. **Measure the right thing.** Group operations to collision, not wall-clock time, median and interquartile range
   over at least 100 random instances per size. Wall-clock as a secondary number, same machine, same compiler.
4. **Sizes.** Factoring: semiprimes with 30, 40, 50-bit factors. ECDLP: curves of 40 to 70 bits.
5. **Report the ratio.** Proposed over best baseline, with error bars. Anything under about 1.1 is noise.

## What would count as evidence

- A ratio below 1 that holds across sizes, with the baseline being a competent implementation of the negation-map
  variant, not a textbook Floyd loop.
- An explanation of where the saving comes from: fewer steps to collision, cheaper steps, or better parallel
  speedup.

## What would disprove it

- The guidance biases the walk away from uniformity, which **raises** the expected steps to collision: rho's √(πn/2)
  depends on the walk looking random. Any structure imposed on it must be shown not to cost more than it saves.
- The gain disappears once the baseline includes the negation map.

## First step

Write the harness with the baselines only, and publish those numbers. A credible baseline is worth more than an
unmeasured improvement, and it is reusable for `elliptic-curve.md`.

## Status

Scaffold, 2026-12-29. No work done.
