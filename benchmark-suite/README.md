# Benchmark suite

Thirteen systems from this repository, tested by one method in two standalone programs.

| File | What it is |
|---|---|
| `suite.html` | Open it in a browser and press **Run all tests**. One file, no network, nothing to install |
| `suite.py` | The same suite in Python 3.11 or later, standard library only |
| `results/` | The supplied runs, full and quick, as JSON and as readable reports. Start with [`results/full.md`](results/full.md) |
| `test_suite.py` | Checks that both programs agree with each other and with `protocol/`. Needs Node.js |

```sh
python suite.py                  # everything, about a minute
python suite.py --quick          # a smoke test, about 15 seconds
python suite.py --only frame     # one system; --list names them
python test_suite.py --full      # both programs give the same counts
```

## Method

1. **Same trials everywhere.** A fixed integer generator draws every trial. Python and the browser face identical cases, so
   their counts must match exactly. Each result has a SHA-256 fingerprint. Full: `cf71858729950c2f`.
2. **Guarantees are pass or fail.** A system either meets its bar or does not. Most must hold in every trial. The percentage
   bars (90, 95 and 99%) were set with the earlier published results in view, so they guard against regressions.
   They are not independent predictions.
3. **Comparisons are paired.** The system and a conventional alternative face the same case. Only cases where exactly one
   is right decide the verdict, by an exact two-sided sign test at p < 0.01. Otherwise the verdict is *no clear difference*.
   There are 42 comparisons and no correction for that number.
4. **The alternative gets its best ordinary form.** The CRC-32 also repairs a flipped bit. The keyed tag outside the frame also stops
   forgeries and replays.
5. **Speed and size never decide a verdict.** They are reported beside it. Times are medians of five batches.

## Systems and results (full size)

| System | Alternative | Guarantees | Ahead | Level | Behind |
|---|---|---|---|---|---|
| Twelve kernel layouts | JSON text (size and speed only) | 4 of 4 | | | |
| Envelope with Carrier header | CRC-32 | 8 of 8 | 0 | 4 | 2 |
| Step order links (Kind 11) | Number pairs and CRC-32 | 4 of 4 | 0 | 1 | 0 |
| 1,024-bit frame | The words sent twice | 5 of 5 | 7 | 0 | 1 |
| Sealed frame | A keyed tag outside the frame | 12 of 12 | 3 | 5 | 0 |
| Hypervector recognition | Fact table | 2 of 2 | 0 | 4 | 0 |
| Adding knowledge without retraining | Fact table | 3 of 3 | 0 | 2 | 0 |
| Withdrawing a spoofed source | Vote table | 2 of 2 | 0 | 3 | 0 |
| Plan shortlist and exact check | Structured table | 2 of 2 | 0 | 2 | 0 |
| Sharing over a weak link | 2-byte fact codes | 1 of 1 | 0 | 2 | 2 |
| Quaternion update log | SHA-256 hash chain | 3 of 3 | 0 | 0 | 1 |
| Integer integrity checks | CRC-32, or stored sums | 5 of 5 | 0 | 2 | 1 |
| Markov pump | None: a check of the mathematics | 2 of 2 | | | |

The clear gains are in transport: the frame survives losses that defeat sending twice, and the sealed frame repairs four to six
corrupted lanes where an ordinary tag repairs three. Hypervectors match a well-built table and do not beat it.

## Limits

- All data is random. No real network, threat or mission data is used.
- Passing the attack tests does not show that the sealed frame is secure. It has had no outside review.
- When evidence fits two situations equally well, both methods pick the true one about half the time, which is chance.
- The neural network comparison stays in [`../benchmarks/`](../benchmarks/), because it needs outside libraries. Signing
  frames with Falcon is not tested, because it exists only as a costed option.

After changing `suite.py`, make the same change in `suite.html`, rerun both sizes and run `python test_suite.py --write`.
The layout table is from BioChainAI/SHD-CCP (MIT, © 2026 Schism-Labs-AI).
