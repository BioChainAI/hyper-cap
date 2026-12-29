# Elliptic-curve discrete logarithms

## Question

*The Hyperbolic Oracle: Collapsing ECDLP via SHD-CCP Quadrance Lattice Reduction and Prime Triplet Indexing*
describes a framework claimed to reduce elliptic-curve discrete logarithms to a lookup. ECDLP on a well-chosen curve
of order n takes about √n group operations with the best known general method, and nothing published has beaten
that asymptotically in thirty years. So the prior is strongly against, and the burden is a measurement.

Note that the repository's own review of the Fifteen Lemmas records Lemma 9 as proving an **ECDLP obstruction**,
which points the other way from the Oracle paper. Reconciling the two is part of this work.

## Scaffold

1. **Restate the method** as an algorithm: input (curve E over F_p, points P and Q = kP), output k, with its
   running time and memory as functions of log p.
2. **Where the work goes.** If a lookup table is involved, give its size. A table indexed by anything proportional
   to n is not a reduction; it is the same √n cost moved into memory.
3. **Reconcile with Lemma 9.** Does the obstruction apply to the curves the Oracle paper targets?
4. **Baseline.** Implement Pollard's rho with distinguished points for ECDLP on small curves (40 to 80 bits) and
   record group operations to solution, median over 50 instances.
5. **Head to head.** Run the proposed method on the same instances. Plot operations against log p for both. The
   claim lives or dies on the slope.

## What would count as evidence

- Solving a published ECDLP challenge instance that is out of reach of √n methods at the same cost, with the
  solution verifiable by anyone.
- Failing that, a slope measurably below 1/2 on a log-log plot across 40, 50, 60, 70 and 80-bit curves.

## What would disprove it

- The slope matches √n, meaning the geometry is a reparameterization of the same search.
- The index structure needs precomputation proportional to n.
- The method only works on curves with special structure (small embedding degree, anomalous curves), which are
  already excluded from use and already broken by known attacks.

## Disclosure

If anything here did work on standard curves, it would not go in a repository or a proposal. It would go to the
affected standards bodies and implementers under coordinated disclosure first. Write the disclosure plan **before**
running the experiments, not after.

## Status

Scaffold, 2026-12-29. No work done. Deliberately excluded from the HYPER-CAP submission.
