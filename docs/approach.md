# How the HDC and symbolic reasoning work will be accomplished

> The same material, traced stage by stage with live figures: <https://biochainai.github.io/hyper-cap/approach.html>

Pre-proposal draft for DARPA topic DPA27BZ02-DV001 (HYPER-CAP), *Hyperdimensional Neurosymbolic Cyber Course-of-Action
Planning and Replanning under Deception*. It covers the hyperdimensional computing (HDC) and symbolic representation
work that Hermes Toph would own. The cyber domain content, operator workflow and mission scenarios belong to the
prime team. Everything here uses general methods, public sources and synthetic data.

## 1. What the topic asks for, and the part this work answers

The topic wants planners and distributed reasoning cells to **generate, compare, explain and rapidly replan** cyber
courses of action (COAs) when observations are incomplete, delayed, deceptive or contradictory, and to share
**compact, decision-relevant state** over degraded links. It asks proposers to show why their representation is
better than rule tables, static graph models, retraining-heavy black boxes or exhaustive search.

This work supplies the representation layer underneath the prime team's planner:

| Topic need | Component in this package | Evidence today |
|---|---|---|
| Machine-reasonable structure of objectives, prerequisites, dependencies | Explicit mission graph, with Einstein tiles (kernel layout 1) and style links (layout 12) as its exchange form | Link encoding exists in SHD-CCP (REQUIRES, ENABLES and OPPOSES, each with a 0–100% amount; BEFORE is Kind 11, chosen and being added) |
| Retrieval of analogous situations and plan fragments under partial mismatch | Hypervector encoding of situations and plans, searched by Hamming distance | Benchmarks 1 and 2 |
| Compositional updates without retraining | Integer accumulators: add or subtract one piece of evidence exactly | Benchmark 1, experiments B and C |
| Replanning after deceptive evidence | Exact withdrawal of a flagged source, then re-ranking | Benchmark 1 C, Benchmark 2 B |
| Competing branches under ambiguity | One bundle per branch hypothesis, ranked side by side | Proposed (Phase II month 6) |
| Lightweight exchange between cells | 1,024-bit frames: SHD-CCP words with a header and erasure-code parity, or one hypervector slice | Benchmark 1 E; erasure check in `verification/` |
| Auditable, inspectable state | Ordered quaternionic delta log of updates, plus a SHA-256 hash chain | Delta-chain check in `verification/` |
| Comparison and ranking with explicit criteria | Done on the exact graph, not inside the vectors | Proposed (Phase II months 6–9) |

## 2. Architecture

The design is a hybrid, which the topic FAQ (Q17) accepts: hypervectors need not be the only reasoning method.

```
 evidence reports ──► symbol layer ──► hypervector layer ──► shortlist ──► exact plan graph ──► ranked COAs + rationale
 (any cell)          64-bit tiles      bind, bundle,           top-k           alignment, criteria,     (operator view)
                     seed vectors      accumulate, search                      branch bookkeeping
                                             │                                        │
                                             └──── exchange between cells ◄───────────┘
                                                   1,024-bit frames, erasure parity,
                                                   delta-chain summaries, hash chain
```

### 2.1 Mission graph (authoritative state)

Every plan is an explicit graph: objectives, sub-objectives, preconditions, actions, assets, evidence and assumptions
as nodes; *requires*, *enables*, *opposes*, *depends on* and *before* as typed edges. Each element carries
uncertainty, cost, time, reversibility and mission relevance, as the topic lists. Operators inspect and edit this
graph. The vectors below are derived from it and never replace it, so every recommendation can be traced to graph
elements.

On the wire an edge is a style link, kernel layout 12: *requires* and *depends on* are REQUIRES (style 4), *enables* is
ENABLES (16) and *opposes* is OPPOSES (12). None of the 24 styles means *before*, so order gets
a Kind of its own: Kind 11, `ORDER_LINKS`, added in [SHD-CCP PR 21](https://github.com/BioChainAI/SHD-CCP/pull/21).
The reasons are on the [Decisions page](https://biochainai.github.io/hyper-cap/decisions.html).

### 2.2 Symbol layer: SHD-CCP tiles name every symbol

Every 64-bit word in this plan uses one of the twelve default SHD-CCP kernel layouts, listed in
[`protocol/`](../protocol/). All twelve keep a 4-bit Form ID at bits 60–63. The set is closed, so every BioChain system
reads the same fields.

Each role, entity type, action and value is named by one Einstein tile (layout 1, `SHDCCP-EINSTEIN-2`, Form 15, the external-codex escape). The tile seeds a fixed generator (SplitMix64) that produces the symbol's hypervector, so any
cell can rebuild the whole codebook from 8-byte names and the codebook is never sent. The packer in the benchmark is
checked against the SHD-CCP-core golden vector `0x169A542304112233`.

A 64-bit tile is a **name**, not a hypervector. Bundling even seven facts into 64 bits recovered only 42% of them in
an earlier check; 1,024 bits recovered all of them.

### 2.3 Hypervector layer: encode, update, retrieve

- **Facts.** A fact is role XOR value. Order is encoded by a cyclic shift, and a dependency by binding the two
  steps' vectors with a relation vector.
- **Situations and plans.** A situation or plan is the bitwise majority of its facts, 1,024 to 8,192 bits wide.
- **Updates.** Each stored item keeps an integer accumulator beside its packed bits. Adding or withdrawing a fact is
  one vector addition or subtraction, so withdrawal is exact. The benchmark asserts this in every episode.
- **Retrieval.** The nearest stored items by Hamming distance form a shortlist of about 15, which goes to the exact
  graph check.

### 2.4 Exact check, ranking and explanation

Graph alignment re-scores the shortlist, maps the new situation's assets onto the stored plan's, and produces the
candidate COAs. Ranking uses the topic's explicit criteria (mission value, exposure, time to effect, reversibility,
resource burden, uncertainty) as a Pareto front with operator-set weights. The rationale lists the graph elements,
evidence and assumptions behind each candidate, and which missing observation would most change the ranking.

### 2.5 Replanning under deception

When a source is flagged as spoofed, its contributions are subtracted from every accumulator it touched and the
shortlist is re-ranked. Competing hypotheses about what is true are kept as separate bundles so that branches stay
alive until evidence separates them.

The Torsional Trefoil Markov Pump Theorem (TTMPT) gives a checkable design condition for this loop: if moves back to
a rejected branch are suppressed by a factor e^(−λA) and the stationary distribution satisfies π_i > π_j e^(−λA),
belief has a strictly positive forward current through plan phases. The verification script confirms the theorem;
the condition must be checked for each kernel actually used.

### 2.6 Exchange between planning cells

- **Exact plan elements** travel as 1,024-bit frames of 16 lanes. The data lanes hold an SHD-CCP envelope: a Carrier
  header (layout 7) whose Kind names the layout, the words, and a parity word. The rest carry Reed–Solomon parity:
  with 6 of 16 lanes as parity, 8 words (512 bits) fit, any 6 lost lanes are rebuilt exactly, and up to 3 wrong lanes are corrected when
  nothing marks them. The existing SHD-CCP envelope already repairs single-bit errors in style links and Blackwell words.
- **Fuzzy state** travels as slices of a hypervector. In Benchmark 1 E, four nodes sending 32 bytes each over a
  link losing 30% of packets identified the right situation 99.9% of the time.
- **Coarse summaries** use the quaternionic delta chain of the Memory-Offload Pump papers: fine updates telescope
  exactly into coarse blocks (720 → 72 → 10), so a cell can share a coarse summary and send detail on request.
- **Tamper evidence** comes from a SHA-256 hash chain over the update log. The delta chain records order but is
  not a security mechanism by itself.

### 2.7 Integrity checks

The 12 × 12 panmagic square and the Triple Quad Formula are exact integer checks for accidental faults. The
panmagic square locates any single altered cell; TQF detects a state that has left a line it should lie on. Neither
resists an adversary who knows the rule, so both sit under a keyed MAC.

## 3. Evidence already in this repository

| Result | Hypervector | Best conventional | Source |
|---|---|---|---|
| Correct situation, 50% facts missing, 20% of rest false (1 of 500) | 99.7% | Overlap table 99.7%, neural net 99.1%, exact rule 0% | Benchmark 1 A |
| Add ten new situations without retraining | 0.6 ms | Overlap table 0.06 ms; neural-net fine-tune 139–163 ms | Benchmark 1 B |
| Correct COA after a spoofing source is withdrawn | 100.0% in 0.15 ms | Overlap table 100.0% in 0.09 ms | Benchmark 1 C |
| Multi-step plan ranked first, 50% steps missing, 10% false (1 of 300) | 76.7% | Structured table 84.2%; hypervector shortlist + alignment 83.6% | Benchmark 2 A |
| Library size at 64 steps per plan | 75 KB (2,048 bits) | Structured table 1,730 KB | Benchmark 2 C |
| Four cells, 32 bytes each, 30% packet loss | 99.9% | 2-byte fact codes 100.0% | Benchmark 1 E |

The honest reading: **hypervectors are not more accurate than a well-built table.** They match it on flat
situations, lose to it on multi-step plans when used alone, and tie it when they shortlist for an exact check. Their
measured advantages are a fixed, small size per plan, exact compositional updates, and one format that works for
storage, search and transport. Answering the topic's "why better than rule tables" question in an operational
setting is the first Phase II task, not a settled claim.

## 4. Work plan against the Phase II schedule

| Month | Topic milestone | HDC and symbolic work |
|---|---|---|
| 1 | Requirements review, baseline plan | Fix the encoding spec and the baselines: structured table, graph kernel, graph alignment, neural planner without symbolic structure |
| 3 | Steel thread: mission graph to one COA | Graph-to-vector encoder for the prime team's data model; tile codebook; shortlist API |
| 6 | Multiple COAs with HDC internals | Branch bundles; top-k retrieval feeding ranking; first metrics on memory and latency |
| 9 | Replanning under deception, baseline comparison | Exact withdrawal at scale; replanning latency to revised ranked COAs, as the FAQ (Q66) defines it |
| 12 | Distributed coordination, communications burden | 1,024-bit frames with parity; hypervector slices; bytes per decision against a centralised baseline |
| 15 | Operator-in-the-loop revision | Rationale traces from vectors back to graph elements |
| 18 | Final report | Reproducible benchmark suite, limits, transition notes |
| 21–24 (option) | Larger graphs, stronger red team | Scaling past 512 facts per situation, where the benchmark shows fixed-width vectors degrade |

## 5. Main technical risks

| Risk | What the benchmarks show | Mitigation |
|---|---|---|
| Tables match or beat hypervectors on accuracy | True on all synthetic tests so far | Position HDC as compact shortlist and exchange layer; keep exact graph check |
| Near-identical large situations | At 512 facts differing in 8, 8,192 bits scored 77.7% against 99.2% for an exact index | Hierarchical encoding: bundle per subgraph, not per whole network |
| Deception detection | Withdrawal is timed from the moment a source is flagged | Detection belongs to the prime team's analytics; HDC supplies fast consistency scores |
| Synthetic data only | No real network or threat data used | Prime team supplies representative scenarios inside its controlled environment |
| Exact rational arithmetic grows without bound | 719 exact quaternion steps reached 1,549-bit denominators | Fixed-point with periodic renormalisation, as Lemma 13 implies |

## 6. Licensing and handling

- The benchmark and verification code is new and does not copy GPL-3.0 code from SHD-CCP-core or
  Polycentric-Orchestrator; it reimplements the published layouts and checks them against golden vectors. The layout
  list in `protocol/` is copied from SHD-CCP, which is MIT.
- No license is granted yet; all rights are reserved until the team agrees terms.
- The topic is export controlled. This repository holds only general methods, public sources and synthetic data.
  Team-specific material belongs in the prime team's controlled system.
