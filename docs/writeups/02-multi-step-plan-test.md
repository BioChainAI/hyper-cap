# Multi-step plan test: hypervectors against structured baselines

Dec 29, 2026 · Hermes Toph

## Outcome

Hypervectors handled plan structure far better than a steps-only table or a standard graph kernel. A table that also counts dependencies, order and shared assets was more accurate overall, and about four times faster.

Correct plan ranked first out of 300, with 16-step plans and 30 possible actions:

| Method | 25% missing, 10% false | 50% missing, 10% false | 50% missing, 20% false | Time to rank |
| --- | --- | --- | --- | --- |
| Hypervector | 96.4% | 76.7% | 66.5% | 0.67 ms |
| Structured table | 98.4% | 84.2% | 66.0% | 0.17 ms |
| Hypervector shortlist + alignment | 98.1% | 83.6% | 70.4% | 1.8 ms |
| Table shortlist + alignment | 98.1% | 83.7% | 70.3% | 1.0 ms |
| Graph alignment | 98.0% | 82.8% | 65.8% | 12.3 ms |
| Graph kernel | 48.2% | 23.9% | 21.5% | 0.21 ms |
| Steps-only table | 18.7% | 20.2% | 20.5% | 0.08 ms |

- **After a false source is withdrawn:** the hypervector ranked the right plan first 76.0% of the time and in its top three 96.8% of the time, in 0.7 ms. The structured table scored 84.9% and 98.9% in 0.16 ms.
- **Carrying a plan to a new network:** the hypervector mapped 95.7% of assets correctly with 50% missing and 10% false. The structured table mapped 98.8%.
- **Long plans:** at 64 steps, a 2,048-bit hypervector library takes 75 KB and the structured table 1,730 KB. The hypervector was right 69.6% of the time and the table 100.0%.
- **Few action types and many errors:** with only 5 possible actions and 20% false, the hypervector and the structured table were within about three points of each other.

## What this means for the proposal

Propose a hybrid, and do not claim that hypervectors are more accurate than structured tables. DARPA’s [topic FAQ](https://www.darpa.mil/sites/default/files/attachment/2026-12/faq-dpa27bz02-dv001.pdf) (Q17) says a hybrid architecture is responsive and hypervectors need not be the only reasoning method.

- **Explicit plan graph:** holds the authoritative steps, dependencies and evidence, so operators can inspect it.
- **Hypervectors:** give a fixed-size summary of each plan for fuzzy recall, sized to fit constrained memory.
- **Graph alignment:** checks the shortlist and maps the plan’s assets. This brought the hypervector route level with the table route.

The defensible claim is narrow: a fixed-size plan summary that tolerates renamed assets, missing steps and false reports, and that can shortlist plans for an exact check. The trade is less memory for lower accuracy when used alone. The topic’s question of why the representation is superior to rule tables is still not answered by accuracy or speed.

## Method, limits and how to rerun it

The library holds 300 plans in 60 families of five. Plans in a family have the same steps and differ only in their dependencies, so a list of steps cannot tell them apart. Each report renames every asset, drops steps, and makes some actions and dependencies false.

- **Steps-only table:** counts matching actions and asset types, like the table in the first benchmark.
- **Structured table:** also counts dependency, order and shared-asset facts, with rarer facts weighted more.
- **Graph kernel:** Weisfeiler-Lehman, a standard graph-matching method that compares step neighborhoods.
- **Graph alignment:** searches for the best step-to-step match with every stored plan. It ran on fewer trials than the others because it is slow.
- **Shortlist + alignment:** a fast method picks 15 plans and alignment re-scores them.
- **Hypervector:** each step, dependency, order pair and shared-asset pair is bound into one 8,192-bit vector.

Settings for the hypervector, structured table, graph kernel and alignment were chosen on separate development seeds, not on the five test seeds. The table’s rarity weighting had no counterpart in the hypervector, and adding one might narrow the gap.

**Limits.** The plans are random, not real cyber plans. The test retrieves and maps stored plans. It does not generate plans or rank them by mission value, exposure or cost.

To rerun, install `benchmarks/requirements.txt` and run `python benchmarks/plan_benchmark.py --out benchmarks/results/plan-rerun`. Compare the fingerprint it prints with the one in `benchmarks/results/plan/results.md`.
