# Mathematical grounding from published papers

All papers below are the proposer's own (Owl Academy / BioChain AI) and are listed at
<https://independent.academia.edu/GHoard>. The table says what each contributes to this proposal, which part was
checked by running `verification/verify_math.py`, and whether to cite it in the HYPER-CAP submission.

"Checked" means the specific statement named was executed and confirmed, not that the whole paper was audited.

## Core grounding (cite)

| Paper | What it contributes here | Checked | Cite? |
|---|---|---|---|
| [Formal Proof: The Torsional Trefoil Markov Pump Theorem (TTMPT)](https://www.academia.edu/168904328/Formal_Proof_The_Torsional_Trefoil_Markov_Pump_Theorem_TTMPT_Owl_Academy) | Lemma 2.1 and Theorem 4.1: suppressing reverse moves by e^(−λA), with π_i > π_j e^(−λA), gives a strictly positive forward current. Used as the design condition for a one-way replanning ratchet (approach §2.5). | **Holds.** Confirmed on a 12-state ring and 2,000 random kernels; the condition on π is sufficient, not necessary, and must be checked per kernel. | Yes |
| [The Torsional Markov Memory-Offload Pump: A Three-Scale Quaternionic Delta-Chain](https://www.academia.edu/169060820/The_Torsional_Markov_Memory_Offload_Pump_A_Three_Scale_Quaternionic_Delta_Chain_with_Inverse_Compensation_and_Non_Equilibrium_Circulation_Owl_Academy) | Proposition 2, block telescoping, and the 720 → 72 → 10 multi-resolution chain. Used for coarse plan-state summaries shared between cells (approach §2.6). | **Holds** with exact rational quaternions over 720 frames; one middle update can be withdrawn exactly in constant time from a stored prefix. | Yes |
| [Mathematical Model for the Torsional Markov Memory-Offload Pump](https://www.academia.edu/168903035/Mathematical_Model_for_the_Torsional_Markov_Memory_Offload_Pump_Theoretical_Physics_and_Topological_Computation_Board) | Short form of the same model. | Covered by the check above. | Optional; cite the full paper |
| [Quaternionic Delta Encoding on Golden Strassen-Clifford Toroids](https://www.academia.edu/165176526/Quaternionic_Delta_Encoding_on_Golden_Strassen_Clifford_Toroids_Wave_Collision_and_Sub_Cubic_Matrix_Optimization_in_the_SHD_CCP_64_bit_Protocol_BioChain_AI_SHD_CCP_Architecture_Research) | Delta representation q_{n+1} = Δq_n · q_n for ordered, invertible state updates. | Delta reconstruction and order sensitivity hold. The toroidal projection, prime and speed claims were not used or checked. | Yes, for the delta encoding only |
| [From Linear Ledgers to Toroidal Matrices](https://www.academia.edu/165259984/From_Linear_Ledgers_to_Toroidal_Matrices_Applying_Topological_Data_Compression_to_Bitcoin_State_Transitions_SHD_CCP_Architecture_Research) | The quaternionic block-chain idea and the 64-bit codex packet layout (32-bit quaternion, form and amplitude ID, spin class, FP16 scaler). | §7's claim that 720 iterations always return to identity **fails** for arbitrary deltas; it holds only for cycles built to close. | Yes, for the packet layout; drop the §7 claim |
| [The Geometric Engine of Time: The Fifteen Lemmas](https://www.academia.edu/179239437/The_Geometric_Engine_of_Time_The_Fifteen_Lemmas_of_the_Geometric_Engine) | Lemma 12 (holonomy telescoping and the (8,7,7,7,7,8,7,7,7,7) partition); Lemma 13 (unbounded denominator growth for exact rational unit quaternions); Theorem 7.2 (3:1 interleave and the implied fourth). | Lemma 12's partition and Lemma 13's 5^n growth **hold**. Lemma 13 is why the implementation uses fixed point rather than exact rationals. | Yes, Lemmas 12 and 13 |
| [The Geometric Engine of Time: 6-Channel, 5-Tier Toroidal Orbital Calculator](https://www.academia.edu/171106117/The_Geometric_Engine_of_Time_Mathematical_Architecture_of_the_6_Channel_5_Tier_Toroidal_Orbital_Calculator) | Background on the clock and phase-closure model behind the 720-frame cycle. | Not checked here. | Background only |
| [Extending the Framework: Triple-Quad Function on a 3-Folded Packet](https://www.academia.edu/168902998/Extending_the_Framework_Triple_Quad_Function_on_a_3_Folded_Packet) | Folded packets and overlapping quadratic windows. Note: this Triple-Quad *Function* differs from the rational-trigonometry Triple Quad *Formula* used in the briefing. | The Triple Quad Formula is **qualified**: zero exactly for collinear points, two roots, and it recovers one squared distance, not a full state. | Yes, with the distinction stated |
| [The Hyperbolic Sparsemax Pump](https://www.academia.edu/169059586/The_Hyperbolic_Sparsemax_Pump_A_Rational_Parity_Safe_Executable_Kernel_for_the_SHD_CCP_Lattice_Owl_Academy) | A rational, deterministic sparse transition kernel: a concrete candidate for the kernel K in the TTMPT condition. | Not checked here. Bit-reproducibility would be a good Phase II test. | Yes, as the proposed kernel |
| [Monoid Collapse and Mass-Node Traversal in Relational Space](https://www.academia.edu/171475615/Monoid_Collapse_and_Mass_Node_Traversal_in_Relational_Space_A_Hybrid_Coarse_Grained_Search_Framework) | Coarse-grained search over a sparse graph of high-mass nodes: a candidate for the hierarchical encoding that mitigates the large-state risk. | Not checked here. | Optional |
| [Topological Symmetry Folding and Hyperbolic Projection: A 720:1 Quaternionic Cyclic System](https://www.academia.edu/165167160/Topological_Symmetry_Folding_and_Hyperbolic_Projection_in_the_SHD_CCP_Framework_A_720_1_Quaternionic_Cyclic_System) | Background for the 720-frame spinor cycle. | Not checked here. | Background only |
| [SHD-CCP 3-Nested Decoding Framework](https://www.academia.edu/164583202/SHD_CCP_3_Nested_Decoding_Framework_BioChain_AI_Schism_Labs_REVIEW) | Background on the 64-bit tile. | The tile layout is checked against the SHD-CCP-core golden vector in the benchmark. | Background only |

## Recommend not citing in this submission

These are outside the cyber-planning topic, and several make claims that reviewers would expect to see independently
verified (breaking elliptic-curve cryptography, a P = NP equivalence, faster factoring). Citing them could draw
attention away from the measured results.

- The Hyperbolic Oracle: Collapsing ECDLP via SHD-CCP Quadrance Lattice Reduction and Prime Triplet Indexing
- The Geometric Engine of Time: The Zero-Point Eight-Step Cycle … and a Conditional P = NP Equivalence
- A Unified Dual-Helix Framework for Geometrically-Guided Pollard's Rho
- The Fokker-Planck Prime Sieve in Quaternionic Lattices, and its Companion
- A Proposal for a Standardization of the Cubit
- Introduction to 4D Coordinate Geometry for the Golden Strassen; The Strassen-Golden Protocol REVIEW

The repository's own catalog of these papers, with per-paper review notes, is in
`BioChainAI/Geometric-Labs/Research_IDE/official/CATALOG.md`.
