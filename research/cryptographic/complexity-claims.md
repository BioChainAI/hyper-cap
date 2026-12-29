# Conditional complexity claims

## Question

The paper *The Geometric Engine of Time: The Zero-Point Eight-Step Cycle, Euler's Formula in Hyperbolic Space, and a
Conditional P = NP Equivalence* states an equivalence conditional on something. The first job is to write down, in
standard terms, exactly what is being claimed.

## Scaffold

1. **Statement.** Fill in, with no geometric vocabulary:
   - Problem: ................ (name, input encoding, size parameter n)
   - Claimed algorithm: ................ (running time as a function of n, model of computation)
   - The condition: ................ (a hypothesis H, stated as a mathematical sentence)
   - The claim: if H then ................
2. **Where H comes from.** Is H known, open, or known false? If it is a statement about the geometric construction,
   restate it as a statement about the problem.
3. **Reduction check.** If the claim is an equivalence, both directions need a reduction. Write each one as a map
   from instances to instances, with the resources it uses.
4. **Smallest refutation.** Implement the claimed algorithm on small instances of the named NP-complete problem and
   compare with a SAT solver on the same instances. If the running time does not behave as claimed on n = 20…40,
   the claim fails before any proof is needed.

## What would count as evidence

- A statement a complexity theorist would accept as well formed.
- A reference implementation whose measured running time matches the claimed bound on random and structured
  instances, across at least two decades of n.
- An explicit account of where the construction avoids the known barriers (relativization, natural proofs,
  algebrization), or an acknowledgement that it does not address them.

## What would disprove it

- The condition H turns out to be false, or to be equivalent to the conclusion.
- The algorithm's measured time grows exponentially on the instances it is supposed to handle.
- The reduction loses information (a projection that is not injective, a quadratic measurement that does not
  distinguish x from −x — the same problem already noted in the repository's review of RP-0003).

## First step

Write the statement block in §1. Nothing else is worth doing until it is filled in.

## Status

Scaffold, 2026-12-29. No work done. Not cited anywhere in the proposal.
