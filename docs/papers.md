# Papers the plan depends on

> As a page, with each check's status: <https://biochainai.github.io/hyper-cap/papers.html>

Only the papers below are cited in this package. Each carries a specific part of the design, named in the
"Used for" column. They are the proposer's own (Owl Academy / BioChain AI) and are listed at
<https://independent.academia.edu/GHoard>.

"Checked" means the statement named was executed by `verification/verify_math.py` and confirmed, not that the whole
paper was audited.

| Paper | Used for | Checked |
|---|---|---|
| [Formal Proof: The Torsional Trefoil Markov Pump Theorem (TTMPT)](https://www.academia.edu/168904328/Formal_Proof_The_Torsional_Trefoil_Markov_Pump_Theorem_TTMPT_Owl_Academy) | Lemma 2.1 and Theorem 4.1 give the design condition for a one-way replanning ratchet: belief moves forward through plan phases and does not drift back to branches already ruled out (`approach.md` §2.5). | **Holds.** Confirmed on a 12-state ring and 2,000 random kernels. The condition on π is sufficient, not necessary, and must be checked for each kernel used. |
| [The Torsional Markov Memory-Offload Pump](https://www.academia.edu/169060820/The_Torsional_Markov_Memory_Offload_Pump_A_Three_Scale_Quaternionic_Delta_Chain_with_Inverse_Compensation_and_Non_Equilibrium_Circulation_Owl_Academy) | Proposition 2 (block telescoping) and the 720 → 72 → 10 chain: coarse plan-state summaries a cell can share, with detail sent on request (`approach.md` §2.6). | **Holds** in exact rational arithmetic over 720 frames. One middle update can be withdrawn exactly in constant time from a stored prefix state. |
| [Quaternionic Delta Encoding on Golden Strassen-Clifford Toroids](https://www.academia.edu/165176526/Quaternionic_Delta_Encoding_on_Golden_Strassen_Clifford_Toroids_Wave_Collision_and_Sub_Cubic_Matrix_Optimization_in_the_SHD_CCP_64_bit_Protocol_BioChain_AI_SHD_CCP_Architecture_Research) | The delta representation q(n+1) = Δq(n) · q(n): an ordered, invertible log of plan-state updates (`approach.md` §2.6). | **Holds** for delta reconstruction and order sensitivity. Cited for the delta encoding only; the toroidal projection, prime and speed claims are not used. |
| [From Linear Ledgers to Toroidal Matrices](https://www.academia.edu/165259984/From_Linear_Ledgers_to_Toroidal_Matrices_Applying_Topological_Data_Compression_to_Bitcoin_State_Transitions_SHD_CCP_Architecture_Research) | The 64-bit codex packet layout (32-bit quaternion, form and amplitude ID, spin class, FP16 scaler) that the exchange format builds on (`approach.md` §2.2, §2.6). | The paper's field widths are not used; words follow the twelve default kernel layouts ([`protocol/`](../protocol/)). §7's claim that 720 iterations always return the product to identity **fails** for arbitrary deltas; it holds only for cycles built to close, so that claim is not cited. |
| [The Geometric Engine of Time: The Fifteen Lemmas](https://www.academia.edu/179239437/The_Geometric_Engine_of_Time_The_Fifteen_Lemmas_of_the_Geometric_Engine) | Lemma 12 (holonomy telescoping and the 8,7,7,7,7,8,7,7,7,7 partition) and Lemma 13 (denominator growth), which is why the implementation uses fixed point rather than exact rationals (`approach.md` §5). | **Both hold.** Lemma 12's partition reproduced exactly; Lemma 13's 5^n growth confirmed to n = 40. |
| [Extending the Framework: Triple-Quad Function on a 3-Folded Packet](https://www.academia.edu/168902998/Extending_the_Framework_Triple_Quad_Function_on_a_3_Folded_Packet) | Folded packets and overlapping quadratic windows, and the distinction between this Triple-Quad **Function** and the rational-trigonometry Triple Quad **Formula** used for integrity checks (`approach.md` §2.7). | The Triple Quad Formula is **qualified**: the residual is 16 × (area)², so it is zero exactly for collinear points; it has two roots, and it recovers one squared distance, not a full state. |

## Related work, not cited

The Hyperbolic Sparsemax Pump is a candidate for the transition kernel K in the TTMPT condition, but the plan does
not depend on it: any kernel meeting the condition works. It becomes a citation if Phase II adopts it, after a
bit-reproducibility test.

The rest of the collection (the orbital calculator, cubit standardization, symmetry folding, 4D coordinate geometry,
the prime sieve and its companion, and the cryptographic papers) is background for the SHD-CCP framework, not a
dependency of this plan. The cryptographic line of work is scaffolded separately in
[`research/cryptographic/`](../research/cryptographic/) and is deliberately kept out of this submission.

The repository's own catalog of the whole collection, with per-paper review notes, is in
`BioChainAI/Geometric-Labs/Research_IDE/official/CATALOG.md`.
