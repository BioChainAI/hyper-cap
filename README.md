# hyper-cap

Pre-proposal package for DARPA topic **DPA27BZ02-DV001 (HYPER-CAP)**, *Hyperdimensional Neurosymbolic Cyber
Course-of-Action Planning and Replanning under Deception*. It covers the hyperdimensional computing (HDC) and symbolic
reasoning work, for review by the prime team before anything moves into their controlled system.

**Site:** <https://biochainai.github.io/hyper-cap/> — served from `docs/` on `main`. Ten pages, including interactive
explainers that recompute the protocol's mathematics in the browser.

## Contents

| Path | What it is |
|---|---|
| [`docs/`](docs/) | The public site: overview, approach tracer, 64-bit seed and 1,024-bit frame visualizers, hypervector and mathematics explainers, benchmarks, research, papers, scope |
| [`docs/approach.md`](docs/approach.md) | How the work will be accomplished: architecture, evidence, Phase II plan, risks |
| [`docs/scope.md`](docs/scope.md) | Deliverable 1: scope paragraph and monthly hours (20 a month for 24 months) |
| [`docs/writeups/`](docs/writeups/) | Deliverable 2 write-ups: the feasibility result and the multi-step plan test |
| [`protocol/`](protocol/) | The twelve default 64-bit kernel layouts every word uses, their codec and its checks |
| [`benchmarks/`](benchmarks/) | Two standalone CPU benchmarks and their supplied results |
| [`benchmark-suite/`](benchmark-suite/) | All thirteen systems in one standalone HTML page and one standalone Python file, judged by the same rules |
| [`verification/`](verification/) | Executable checks of the mathematics the proposal relies on |
| [`docs/papers.md`](docs/papers.md) | Which published papers ground which part, and which to leave out |
| [`docs/source-review.md`](docs/source-review.md) | Claim-by-claim review of the source material |
| [`source-material/`](source-material/) | The original proposal text, briefing and slide decks, unchanged |
| [`research/open-questions/`](research/open-questions/) | The claims the checks qualified: cache lines, recovery rate, healing latency, the self-healing mathematics, tamper checks |
| [`research/cryptographic/`](research/cryptographic/) | Not part of the submission: complexity claims, elliptic curve, Pollard's rho, packet security, and two costed options for signing frames |
| [`research/links/`](research/links/) | Not part of the submission: a quaternionic block-tensor chain, corrected against what has since been measured |

## Reproduce everything

Python 3.11 or later, an ordinary CPU, no GPU.

```sh
python -m venv env
env/bin/pip install -r benchmarks/requirements.txt          # Windows: env\Scripts\pip

env/bin/python protocol/test_kernels.py                      # a second; the twelve kernel layouts
env/bin/python verification/verify_math.py                   # about 1.5 minutes
env/bin/python benchmarks/hdc_benchmark.py --out benchmarks/results/hdc-rerun    # about 5 minutes on one core
env/bin/python benchmarks/plan_benchmark.py --out benchmarks/results/plan-rerun  # about 5 minutes on one core
```

Add `--jobs 4` to either benchmark to run seeds in parallel: accuracy is identical, timings are noisier.
Each run prints a fingerprint. Compare it with the supplied one:

| Run | Fingerprint |
|---|---|
| `verification/verify_math.py` | `97eb0a81c1252c42` |
| `benchmarks/hdc_benchmark.py` | `1e2acd55b1e8a0d3` (covers every accuracy number except the neural network's) |
| `benchmarks/plan_benchmark.py` | `7927bf984156f557` |

Both benchmark fingerprints were reproduced from a clean install on 2026-12-29. Timings depend on the machine and are
never part of a fingerprint.

`python tools/build_site.py` regenerates `docs/assets/js/data.js`, the only generated file in the site. Every page
reads its numbers from it, so a rerun of the benchmarks updates the site without editing any page.

## Status in one paragraph

Hypervectors recognised the right cyber situation 99.7% of the time with half the facts missing and 20% of the rest
false, updated without retraining in under a millisecond, and replanned exactly after a spoofed source was withdrawn.
A well-built table matched them on flat situations and beat them on multi-step plans, so the proposed design uses
hypervectors as a compact shortlist and exchange layer in front of an exact plan graph. Of the six mathematical checks,
one holds as stated and five hold under conditions the proposal must state; see `verification/results.md`.

## Handling

- The topic is export controlled. This repository holds only general methods, public sources and synthetic data. It
  holds no real network, vulnerability, threat or mission data, and nothing non-public from the prime team.
- The repository is public, by the owner's decision, so that the Pages site can be served without a paid plan.
  Everything committed here is therefore visible: keep it to general methods, public sources and synthetic data,
  and put nothing from the prime team in it. If the team takes the work forward, the repository can be transferred
  or made private then.
- No license is granted. All rights reserved until terms are agreed. The code does not copy GPL-3.0 code from
  SHD-CCP-core or Polycentric-Orchestrator.
