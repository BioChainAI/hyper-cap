# Research

Work that is not part of the pre-proposal package, kept beside it so it can grow without changing what reviewers see.

| Folder | What it is | Status |
|---|---|---|
| [`open-questions/`](open-questions/) | The claims in the earlier material that the checks qualified or contradicted. Each page holds the claim as written, what running it showed, the wording to use now, and the experiment that would settle it. | Open; feeds the proposal |
| [`cryptographic/`](cryptographic/) | Scaffolded investigations: complexity claims, elliptic-curve work, Pollard's rho, and post-quantum wrapping of SHD-CCP packets. | Scaffolds only; **not cited in the HYPER-CAP submission** |

## Rules for both folders

- **Separate from the submission.** Nothing here is cited in the DARPA package unless it is moved into `docs/` with
  a check behind it. `docs/papers.md` lists what the plan depends on.
- **Claims carry their evidence.** Every page states what has been run, what has only been argued, and what would
  falsify it. A number without a script behind it is marked as an estimate.
- **Reproducible.** Experiments land in `research/<folder>/experiments/` as standalone scripts with a fingerprint,
  in the style of `verification/verify_math.py`.
- **Export control.** General methods, public sources and synthetic data only, as in the rest of the repository.
