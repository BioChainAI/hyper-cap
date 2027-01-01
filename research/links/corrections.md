# What changed since the 2025 draft

Each row takes a claim from *From Linear Ledgers to Toroidal Matrices* or the *Bitcoin Quaternionic Upgrade*
tutorial, both in `source-material/`, and gives the result of running it. The script is
[`experiments/links_checks.py`](experiments/links_checks.py); its output is
[`experiments/results.md`](experiments/results.md).

| Claim in the 2025 draft | Status | What running it shows |
|---|---|---|
| "The non-commutative nature of quaternions serves as a natural, order-dependent cryptographic trapdoor, mirroring the chronological security of standard hashing." | **Fails** | Given two consecutive states, the delta between them is recovered by one conjugate and one multiplication: 200,000 of 200,000 recovered, about 6 µs each. Non-commutativity is real (2,000 of 2,000 random pairs differ when swapped), but that makes the chain order-dependent, not hard to invert. |
| "At exactly iteration 720, the product of all quaternion deltas ... guarantees a return to the Identity Matrix", purging drift network-wide | **Fails** | 720 arbitrary unit-quaternion updates end 155.5 degrees from the identity. A cycle built to close (720 equal steps of 4π/720) returns exactly, because its steps sum to 4π, not because 720 has a property. 720,000 multiplications in double precision leave a small but nonzero component error that the cycle does not erase. |
| "Because M × P ≪ N, we have achieved massive geometric compression" of chain history | **Fails** | A 64 × 64 grid is completely full at 100,000 states; a 256 × 256 grid at a million. Capacity is M × P × 32 bits, whatever N is. N independent transactions carry about N × (bits per transaction) of entropy and cannot be recovered from a fixed-size structure. |
| S(t) = O(√(t log t)) justifies storing history in bounded space | **Misapplied** | That is Williams' result on simulating a t-step computation in less space. It is about recomputing, not about storing data that cannot be recomputed. A ledger's contents are inputs, not the output of a short program. |
| "E4M3 FP8 quantization ... achieving flawless integer synchronization among validating nodes" | **Holds with a condition** | Round-trip error of the 32-bit "smallest three" encoding: median 0.34°, worst 0.87°. Quantising every step and quantising once at the end diverge by 8.9° after 500 steps. Two nodes that both quantise every step reach a bit-identical state. So quantisation must be normative and applied at every step, with a fixed rounding rule. |
| TQF prunes redundant intermediate blocks | **Holds with a condition** | The identity is exactly collinearity. On unstructured data it never fires: 0 of 200,000 random integer triples. It fires on states constructed to be collinear, which a run-length encoding would already collapse. A collinear middle state is not necessarily redundant in a ledger. |
| Quaternionic delta encoding gives exact, ordered, invertible state transitions | **Holds** | Confirmed in `verification/verify_math.py`: 719 deltas rebuild every state exactly in rational arithmetic, blocks telescope exactly, and one update can be withdrawn in constant time from a stored prefix. |
| The 64-bit codex packet layout | **Replaced** | Words use the twelve default kernel layouts instead ([`protocol/`](../../protocol/)). Layout 2 is the nearest with a registered Kind. |

## The one that matters most

The trapdoor claim is load-bearing: without it, the chain has no authorization mechanism and no tamper evidence,
because anyone can compute any delta. Bitcoin's elliptic curves do not secure the *chain structure* (SHA-256 does
that); they provide **signatures**, which prove that the holder of a private key authorized a transfer. Replacing
elliptic curves therefore means replacing the signature scheme, and that needs a hard problem.

Quaternion multiplication is not one. But quaternion *orders*, through the Deuring correspondence, are the
mathematics underneath **SQIsign** — "compact post-quantum signatures from quaternions and isogenies". If the goal
is a genuinely quaternionic replacement for ECDSA, that is where the research actually is, and it is already a
NIST additional-signature candidate with the smallest signatures of any of them. See
[architecture.md](architecture.md) and `../cryptographic/falcon-per-frame/`.

## Note on the repository's own catalog

`BioChainAI/Geometric-Labs/Research_IDE` records RP-0014 (this paper) at stage `intake`, with release blockers
noted. These corrections are consistent with that record: it already flags that a general unit quaternion has three
degrees of freedom while a fixed-radius Clifford torus has two, so two angles cannot encode every quaternion
injectively. That is the same information-loss point as the grid-capacity result above, reached from the geometry
rather than from counting.
