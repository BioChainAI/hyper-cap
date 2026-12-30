# Cryptographic research

Scaffolded investigations, kept apart from the DARPA package. Nothing here is cited in the HYPER-CAP submission and
nothing here is claimed as a result. Each page says what the question is, what exists today, what would count as
evidence, and the first experiment to run.

| Page | Question | State |
|---|---|---|
| [complexity-claims.md](complexity-claims.md) | What exactly is the conditional P = NP equivalence, and what would have to be proved? | Scaffold |
| [elliptic-curve.md](elliptic-curve.md) | Does quadrance lattice reduction with prime-triplet indexing do anything to ECDLP? | Scaffold |
| [pollard-rho.md](pollard-rho.md) | Can geometric guidance give a measurable constant-factor speedup to Pollard's rho? | Scaffold |
| [falcon-packet-wrapping.md](falcon-packet-wrapping.md) | How should FN-DSA (Falcon) signatures wrap SHD-CCP frames when a signature is five to ten times a frame? | Scaffold |
| [packet-security.md](packet-security.md) | What is the full security wrapping of a frame: confidentiality, integrity, replay, key management? | Scaffold |
| [falcon-per-frame/](falcon-per-frame/) | Option A: every 128-byte frame carries its own signature. | Costed |
| [falcon-session-mac/](falcon-session-mac/) | Option B: one signature per session, an 8-byte MAC on every frame. | Costed |
| [experiments/overhead_table.py](experiments/overhead_table.py) | Byte accounting behind both options. Output: [overhead.md](experiments/overhead.md) | Run |

## Ground rules

1. **Extraordinary claims need ordinary evidence first.** The order is: a precise statement, a reference
   implementation, a measurement against the standard baseline, then a claim. A speedup is a measured ratio against
   a named implementation on named instances, not an argument about structure.
2. **Falsify your own claim before publishing it.** Each page lists what would disprove it. Run that first.
3. **Negative results are results.** A page that ends "this does not help, and here is the measurement" is finished
   work, and more useful than one left open.
4. **Defensive framing only.** The cryptanalysis pages exist to understand the security margin of what the
   protocol relies on, and to decide which post-quantum primitives to adopt. Any finding that bears on deployed
   systems goes through coordinated disclosure before publication, not into a repository or a proposal.
5. **Nothing here touches the submission** unless it is moved into `docs/` with a check behind it and added to
   `docs/papers.md`.

## Why they are separated

The HYPER-CAP topic asks for interpretable planning under deception. A proposal that also claims to break elliptic
curve cryptography or resolve P versus NP invites reviewers to judge the whole package by the strongest claim in it.
Keeping these questions open, and separate, protects the measured planning results.
