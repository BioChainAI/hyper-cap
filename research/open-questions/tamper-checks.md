# Tamper localization: panmagic squares and chiral parity

## Claims as written

> "**$O(1)$ Cross-Check Syndrome:** Because every row, column, and diagonal must sum to the same modular constant, a
> single tampered cell violates four intersecting sum invariants simultaneously, pinpointing the exact $(i, j)$
> coordinate of corruption in integer arithmetic."
>
> "**Zero-Cost Address Rotation:** … the controller issues a single quaternion phase shift to rotate the entire
> toroidal address map—invalidating the attacker's spatial layout."
>
> "If an attacker spoofs a payload scaler without matching the quaternion's chiral parity signature, the receiving
> kernel drops the tampered sub-packet immediately."
> — `source-material/Initial_Proposal.txt`, §§2–3

## What has been checked

`verification/verify_math.py`, check `panmagic`, rebuilds the square from the briefing's own constants:

- It is a genuine pandiagonal magic square: each of 1…144 once, all 48 line sums equal 870, and it stays panmagic
  under all 144 cyclic shifts. The construction is correct.
- A single altered cell is located exactly, in 144 of 144 positions, by the four broken sums through it.
- Edits that leave all 48 sums unchanged form a **100-dimensional space** out of 144. One example that passes:
  add ±1 across the whole grid in the pattern (−1)^row × (1, 1, −1, −1, …)^column.
- The 144 shifts are about 7.2 bits and are computable by anyone who knows the square.
- The briefing's simulator writes "870" into its clean status rows as fixed text; only its post-tamper sums are
  computed. Cosmetic, but a reviewer who reads the source will notice.

No default kernel layout has an 8-bit chiral parity field. Layouts 2, 11 and 12 have one even-parity bit (bit 59), which
catches any single flip and about half of random damage.

The briefing's chiral parity has not been scripted. An unkeyed 8-bit check passes a random forgery about 1 time in 256, and always
passes a forger who knows the rule.

## Wording to use now

> The panmagic layout gives an exact integer checksum that locates a single accidental fault at its coordinate, and
> an invariant-preserving remap that costs no data movement. Adversarial integrity comes from a keyed MAC over the
> frame; the panmagic and parity checks sit under it and catch faults cheaply.

## What would settle it

1. **Pair it with a MAC.** Specify the keyed construction (candidates: a 64-bit truncated SipHash or AES-CMAC per
   frame, or the Falcon wrapping scaffolded in `research/cryptographic/falcon-packet-wrapping.md` for signed
   inter-cell traffic). Measure bits of overhead and ns per frame.
2. **Quantify the fault model it does cover.** Simulate bit flips, burst errors and bus faults, and report the
   fraction located exactly versus detected-only versus missed, against a plain CRC-32 of the same width.
3. **Burst diffusion.** Test the claim that the toroidal swizzle disperses a contiguous burst into separated single
   faults: inject 3×3 and 1×9 bursts and measure the distance between the resulting faults.
4. **Fix the simulator** so the clean sums are computed, not printed.

## Open items

- 2026-12-29: the square and its single-fault localization hold. The security framing does not, and should be
  rewritten before the material goes to the prime team.
