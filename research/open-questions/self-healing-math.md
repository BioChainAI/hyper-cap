# The mathematics of closed-form self-healing

## Claim as written

> "Once LFC + panmagic checks isolate a corrupted node (Q₃) between two verified anchor states (Q₁, Q₂), solving the
> quadratic TQF identity recovers the exact valid geometric state Q₃ in closed form: Q₃ = Q₁ + Q₂ ± 2√(Q₁Q₂)."
> — `source-material/Initial_Proposal.txt`, §3

With the detection claim beside it: "any unauthorized perturbation produces a non-zero residual Δ_TQF ≠ 0".

## What has been checked

`verification/verify_math.py`, check `tqf`:

- The residual (Q₁+Q₂+Q₃)² − 2(Q₁²+Q₂²+Q₃²) equals 16 × (area)² exactly, in 20,000 of 20,000 random integer
  triangles. So it is zero **exactly when the three points are collinear**, and nothing else.
- Collinear triples give zero in 20,000 of 20,000 cases.
- The briefing's four presets give the stated root pairs. **Every** case has two roots, so the formula alone cannot
  say which is correct.
- Q₃ is one squared distance. It does not recover the point's three coordinates, or any 64-bit atom.
- Moving the third point to any of 41 other lattice points on the same line passes the check.

The arithmetic is exact and cheap, with no transcendental functions. The gap is what it proves.

## Wording to use now

> The Triple Quad Formula is an exact integer consistency test for three states that are constructed to lie on a
> line: the residual is zero exactly when they are collinear, computed with integer multiply-accumulates and no
> floating point. It detects a state that has left that line. It is not a general tamper test, and recovering the
> lost state needs a stated tie-break between the formula's two roots plus a way back from a squared distance to a
> full state.

## What would settle it

1. **Make the collinearity real.** Define which triples of atoms are meant to be collinear, and why. Without a
   construction that forces collinearity, the test has nothing to check. Candidates: three successive states of one
   delta chain under a constant rotation; three lanes carrying a linear code word.
2. **Tie-break.** Specify how the correct root is chosen: a stored low bit, a direction of travel, or a third
   anchor. Then measure how often the choice is right under realistic corruption.
3. **From quadrance to state.** Write down the extra constraints that turn one squared distance back into a 64-bit
   atom, and check whether Reed–Solomon recovery (which does rebuild the full atom) makes this path unnecessary.
4. **Compare.** Against the erasure code already checked, measure what TQF adds: detection latency, bits of
   overhead, and cases caught that parity misses.

## Open items

- 2026-12-29: the honest role for TQF is a cheap exact consistency check beside the erasure code, not the
  regeneration mechanism.
