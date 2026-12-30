# Links: a quaternionic block-tensor chain

**Links** is the idea of a Bitcoin-like chain whose state transitions are quaternionic rather than scalar, with
SHD-CCP packets in place of transaction scripts and, in the original framing, quaternion algebra in place of
elliptic curves. The starting material is the 2025 paper *From Linear Ledgers to Toroidal Matrices* and the
developer tutorial *Bitcoin Quaternionic Upgrade*, both in `source-material/`.

This folder updates that work against what has since been measured.

| Page | What it covers |
|---|---|
| [corrections.md](corrections.md) | What the 2025 draft claims, what running it shows, and how to say it now |
| [architecture.md](architecture.md) | The design that survives the corrections, and what it is actually good for |
| [experiments/links_checks.py](experiments/links_checks.py) | The script; results in [`experiments/results.md`](experiments/results.md) |

## The short version

Three of the draft's load-bearing claims do not hold, and one holds only under a condition:

- **Quaternion deltas are not a cryptographic trapdoor.** Recovering the delta between two states takes about six
  microseconds. Order dependence is a data-structure property, not a security one. The chain needs real signatures.
- **Iteration 720 does not force a return to the identity.** 720 arbitrary updates end 155 degrees away from it.
  Cycles return to the identity when they are built to close, and drift is removed by exact arithmetic, not by the
  cycle length.
- **An M x P toroidal matrix cannot hold the ledger it replaces.** A 256 x 256 grid fills completely at a million
  states: 256 KB of capacity, whatever the history length. Compression here is lossy by construction.
- **32-bit quantisation keeps nodes in consensus only if it is normative at every step.** Quantising each step and
  quantising once at the end diverge by 9 degrees after 500 steps. Make the quantised value the state and the
  chain becomes exact over a finite alphabet, which is what consensus needs.

What survives is worth building: an exact ledger with a quaternionic index over it, SHD-CCP packets as the wire
format, and post-quantum signatures doing the work elliptic curves do today. The genuine quaternion content in
cryptography turns out to be in **SQIsign**, whose own paper is subtitled *compact post-quantum signatures from
quaternions and isogenies*: 200-byte signatures and 83-byte public keys, which is the only scheme small enough to
consider signing a 128-byte frame individually.

## Status

Research, 2026-12-30. Not part of the HYPER-CAP submission and not cited in it. The planning work and the ledger
work share the SHD-CCP packet format and nothing else.
