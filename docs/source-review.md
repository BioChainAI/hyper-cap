# Review of the source material

> Each claim with an interactive figure that recomputes it: <https://biochainai.github.io/hyper-cap/math.html>

`source-material/` holds the four files the package started from, unchanged: the initial proposal text, the
interactive 1,024-bit SHD-CCP briefing, and two slide decks (*Deterministic Self-Healing Architecture* and
*Deterministic Edge Cyber Resilience*). This page checks each technical claim in them against the verification
script and the benchmarks, and suggests wording a reviewer can accept.

## Framing

The source material is written around **self-healing of neural-network weights and packets at the tactical edge**,
and names three programs (I2O security-by-design, HYPER-CAP and AMCOM-DI). The HYPER-CAP topic asks for something
different: generating, comparing and replanning **cyber courses of action** under deception, with compact state shared
between planning cells. This package keeps the transport and integrity ideas and places them under a COA planner
(see `approach.md`). Material aimed at the other programs is out of scope here.

## Claims

| Claim in the source material | Finding | Suggested wording |
|---|---|---|
| 1,024 bits is "a native 128-byte L1 cache line" | Common Intel and AMD CPUs use 64-byte lines; this test machine reports 64. Some Arm and GPU designs use 128. | "1,024 bits: two 64-byte cache lines on x86, one 128-byte line on some Arm and GPU targets." |
| 1,024-bit SHD-CCP frame is an alternative to 10,000-bit hypervectors | A 1,024-bit **hypervector** is enough for small situations: 98.6% correct with half the facts missing and 20% of the rest false. | "The same 1,024-bit frame can carry an envelope of exact SHD-CCP words or one 1,024-bit hypervector." |
| O(1) codex lookup versus O(N) Hamming search | Exact lookup scored 0% on the same noisy reports, because one false fact changes the key. They answer different questions. | "Exact lookup for exact keys; Hamming search for noisy evidence." |
| Exact tamper localisation by coordinate and kernel ID | The panmagic square locates any **single** altered cell (144 of 144). Edits that keep all 48 sums form a 100-dimensional space, so a deliberate multi-cell edit passes. | "Locates a single accidental fault exactly; adversarial integrity comes from a keyed MAC." |
| Panmagic rotation is a moving-target defence that invalidates an attacker's layout | The square stays panmagic under all 144 shifts, as claimed. 144 public shifts are about 7 bits and recomputable by anyone. | "A cheap, invariant-preserving remap; not a secret." |
| The square's syndrome rows show 870 | The simulator in the briefing writes "870" as fixed text in the clean state; its tamper sums are computed. The square itself is correct. | Compute the clean sums too. |
| LFC recovers up to 25–37.5% of corrupted sub-packets, guaranteed | Holds for **lost** lanes when 4–6 of 16 lanes are parity: every pattern of 4 or 6 lost lanes was rebuilt. That parity costs 25–37.5% of the frame. For **undetected wrong** lanes the limit is half: 6 parity lanes correct 3, not 6. | "k payload lanes plus 16 − k Reed–Solomon parity lanes: rebuilds 16 − k missing lanes, or corrects (16 − k)/2 wrong ones." |
| "Linear Fractional Coding" | Not a standard name for an erasure code; reviewers will look for a definition. The stated behaviour matches Reed–Solomon. | Define it, or call it Reed–Solomon. |
| A lane is 32-bit quaternion pointer, 16-bit scaler, 8-bit spin class and 8-bit Form ID, and Form ID 0xFF quarantines it | Not one of the twelve default kernel layouts. The Form ID is 4 bits in all of them and every value is in use, so 0xFF cannot be written. Layout 2, the Blackwell word, carries a 32-bit quaternion and 16 bits of payload. | "Each lane is a word in a default SHD-CCP kernel layout, named by the Kind in the frame's header. The receiver marks a bad lane as lost." |
| Chiral parity check drops spoofed sub-packets | No default layout has an 8-bit chiral parity field. Layouts 2, 11 and 12 have one even-parity bit, which catches any single flip but passes about half of random damage. Either check always passes a forger who knows the rule. | "Rejects accidental corruption; spoofing is rejected by a keyed MAC." |
| TQF residual ≠ 0 flags any unauthorised perturbation | The residual is 16 × (area)², so it is zero exactly when the three points are collinear. Moving a point along its line passes. | "Exact integer test that three states remain collinear." |
| Implied fourth: Q3 = Q1 + Q2 ± 2√(Q1Q2) regenerates the exact state | The formula is right and the briefing's four presets are right, but every case has **two** roots, and Q3 is one squared distance, not a full state. | "Recovers a squared distance up to a two-way choice; a full state needs more constraints." |
| Sub-microsecond self-healing | Not measured anywhere in the material. | Remove, or measure it. |
| No transcendental functions anywhere | True of TQF. The Memory-Offload Pump's fine-detail reconstruction uses fractional powers (SLERP), which are transcendental. | "Integer checks; fractional lifts confined to a declared boundary." |
| 720 iterations return the product to identity (Linear Ledgers §7) | False for arbitrary deltas; true only for cycles built to close. | "Cycles designed to close return to identity; drift is renormalised." |
| 12 kernels on a rhombic dodecahedron | An architecture choice, not something to verify. | Present as a design choice. |

## Where each of these is being worked

Five of these claims have a page of their own in [`research/open-questions/`](../research/open-questions/), with the
experiment that would settle each one: [cache lines](../research/open-questions/cache-lines.md),
[guaranteed recovery](../research/open-questions/guaranteed-recovery.md),
[healing latency](../research/open-questions/healing-latency.md),
[the self-healing mathematics](../research/open-questions/self-healing-math.md) and
[tamper checks](../research/open-questions/tamper-checks.md).

## What holds up well

- The 12 × 12 square in the briefing is a genuine pandiagonal magic square with S = 870.
- Quaternionic deltas reconstruct exactly, telescope exactly, and record order.
- The TTMPT lemma and theorem are correct as stated.
- Erasure recovery at the stated rates is achievable with standard codes, once the parity cost is stated.
