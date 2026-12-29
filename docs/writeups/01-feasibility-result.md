# Hypervector feasibility result for the cyber COA proposal

Dec 29, 2026 · Hermes Toph

## Text for the proposal

> We built and measured a hypervector representation of cyber situations on one core of a standard server CPU. In a synthetic library of 500 situations, with half the reported facts missing and 20% of the rest false, it identified the correct situation 99.7% of the time. That equals the best achievable score for this noise. An exact-match rule failed whenever any reported fact was false.
>
> Ten new situations were added in 0.6 milliseconds with no retraining and no change to the existing library. Fine-tuning a small neural network for the same change took about 140 to 160 milliseconds. When a spoofing source was withdrawn, the system subtracted its reports exactly and selected a revised course of action in about 0.15 milliseconds. Correct selections rose from 91.3% to 100.0%.
>
> All code, data generation and results are supplied and reproduce from a clean install. The benchmark tests recognition and selection of stored courses of action. Generating and ranking multi-step plans is proposed work.

## Measured results

Hypervectors beat the exact rule and the neural network when reports are sparse or false, and tie the overlap table.

*Chart in the original write-up: with 75% of facts missing, hypervectors track the best possible score. The numbers are in experiment A of `benchmarks/results/hdc/results.md` and in the viewer.*

| Topic measure | Hypervector | Conventional method | Better |
| --- | --- | --- | --- |
| Correct COA while a spoofing source is still trusted | 91.3% | Neural net 79.5%, overlap table 91.9% | Tie with table |
| Correct COA after the source is withdrawn | 100.0% | Neural net 99.8%, overlap table 100.0% | Tie |
| Withdraw and reselect | 0.15 ms | Neural net 0.27 ms, overlap table 0.09 ms | Table |
| Add ten new situations | 0.6 ms | Neural net 139 to 163 ms, overlap table 0.06 ms | Table |
| Library size, 32 facts each | 500 KB | Neural net 1,025 KB, overlap table 16 KB | Table |
| Library size, 512 facts each, distinct situations | 125 KB at 100% accuracy | Exact index 1,000 KB at 100% accuracy | Hypervector |
| Same, situations differing in at most 8 facts | 44.6% at 125 KB, 77.7% at 500 KB | Exact index 99.2% at 1,000 KB | Exact index |
| Four nodes sharing 32 bytes each, 30% packet loss | 99.9% | MinHash 83.1%, facts as 2-byte codes 100.0% | Tie with codes |
| Same, situations differing in at most 8 facts | 44.6% | MinHash 28.2%, facts as 2-byte codes 73.5% | 2-byte codes |

The exact index uses 4-byte entries. Packing them into 2 bytes would halve its size. “Distinct” means similar situations differ in up to 25% of their facts.

## What the result supports, and what it does not

The result supports a feasibility claim about the representation: it tolerates missing and false facts, and it changes without retraining. It does not support a claim that hypervectors beat every conventional method.

- **A plain table matches it here.** When every fact fits a fixed list of roles and values, counting matches in a table is as accurate, smaller and faster. The topic asks why the representation is superior to rule tables, so the proposal needs an answer beyond this benchmark.
- **Near-identical large situations are hard.** Accuracy falls when hundreds of facts are packed into one vector and only a few of them distinguish two situations.
- **It selects a stored COA. It does not generate, rank or explain plans.** DARPA’s [topic FAQ](https://www.darpa.mil/sites/default/files/attachment/2026-12/faq-dpa27bz02-dv001.pdf) (Q66) counts replanning latency up to the display of revised, ranked COAs. The microsecond figures here cover only the reasoning step.
- **It does not detect deception.** Withdrawal is timed from the moment a source is flagged.
- **The data is synthetic.** Situations are random facts in families of similar variants, not real networks or threat reports.
- **The editable form is large.** The compact vectors are for searching. Exact withdrawal needs the integer accumulators, which take 16 times the space, or a re-encode from the source facts.
- **SHD-CCP’s role is naming symbols.** Each 64-bit tile names a role or value and seeds its hypervector. The tile is not the hypervector, and the hypervector code is new: no earlier BioChain repository contained any.

## Method and how to rerun it

The benchmark is one Python file that needs only NumPy and scikit-learn. It ran on one core of a 2.1 GHz Intel Xeon in about five minutes, with no GPU.

1. Clone this repository and install `benchmarks/requirements.txt`.
2. Run `python benchmarks/hdc_benchmark.py --out benchmarks/results/hdc-rerun`.
3. Compare the fingerprint it prints with the one in `benchmarks/results/hdc/results.md`. It covers every accuracy number except the neural network’s. Timings vary by machine.

**Encoding.** Each role and value gets a random-looking 8,192-bit vector generated from its 64-bit tile. A fact is role XOR value. A situation is the bitwise majority of its facts. Recognition is the nearest stored vector by Hamming distance.

**Test data.** There are 500 situations of 32 facts each, in 50 families whose members differ from a shared template in at most 8 facts. Each situation maps to one of 40 COAs. Results average five random seeds.

**Baselines.** The neural network has one hidden layer of 256 units and was trained on the same kinds of corruption it was tested on. In a check on one seed, more training or 1,024 units changed its accuracy by about one point or less. The overlap table counts matching facts, which is the best possible rule for this noise. MinHash is a standard fixed-size sketch, given the same number of bytes as the hypervector.

**Background.** [Kleyko et al., survey of hyperdimensional computing, Part II](https://arxiv.org/pdf/2112.15424).
