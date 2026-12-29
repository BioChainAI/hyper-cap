# Results

Seeds: 5. Values are percent, mean ± standard deviation over seeds. Accuracy fingerprint: `1e2acd55b1e8a0d3`

Machine: Intel(R) Xeon(R) Processor @ 2.10GHz, 1 thread, 1 job(s), Python 3.13.18, NumPy 2.6.0, scikit-learn 1.10.0

## A. Correct situation recognised (1 of 500)

| Facts missing | Rest that is false | Hypervector | Overlap table | Neural net | Exact rule |
|---|---|---|---|---|---|
| 0% | 0% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 |
| 0% | 10% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| 0% | 20% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| 0% | 30% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.1 | 0.0 ± 0.0 |
| 0% | 40% | 100.0 ± 0.0 | 100.0 ± 0.1 | 99.7 ± 0.2 | 0.0 ± 0.0 |
| 25% | 0% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 |
| 25% | 10% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| 25% | 20% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.1 | 0.0 ± 0.0 |
| 25% | 30% | 99.9 ± 0.1 | 100.0 ± 0.0 | 99.8 ± 0.1 | 0.0 ± 0.0 |
| 25% | 40% | 99.3 ± 0.4 | 99.5 ± 0.4 | 97.9 ± 0.6 | 0.0 ± 0.0 |
| 50% | 0% | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 |
| 50% | 10% | 99.9 ± 0.1 | 99.9 ± 0.1 | 99.8 ± 0.1 | 0.0 ± 0.0 |
| 50% | 20% | 99.7 ± 0.1 | 99.7 ± 0.1 | 99.1 ± 0.4 | 0.0 ± 0.0 |
| 50% | 30% | 98.4 ± 0.3 | 98.5 ± 0.2 | 96.2 ± 0.6 | 0.0 ± 0.0 |
| 50% | 40% | 97.3 ± 0.3 | 97.2 ± 0.2 | 93.4 ± 0.9 | 0.0 ± 0.0 |
| 75% | 0% | 96.2 ± 0.5 | 96.5 ± 0.5 | 95.5 ± 0.7 | 94.1 ± 0.4 |
| 75% | 10% | 93.0 ± 1.3 | 93.3 ± 0.4 | 91.2 ± 1.3 | 0.0 ± 0.0 |
| 75% | 20% | 87.1 ± 0.8 | 87.2 ± 0.8 | 82.9 ± 1.0 | 0.0 ± 0.0 |
| 75% | 30% | 87.3 ± 0.8 | 88.2 ± 1.3 | 83.5 ± 0.5 | 0.0 ± 0.0 |
| 75% | 40% | 76.7 ± 1.0 | 77.6 ± 1.3 | 69.7 ± 1.7 | 0.0 ± 0.0 |

| | Hypervector | Overlap table | Neural net |
|---|---|---|---|
| Stored size | 500 KB search, 8,000 KB editable | 16 KB | 1,025 KB |
| One decision | 119 µs | 28 µs | 187 µs |
| Build or train | 25.40 ms | none | 8.61 s |

## A2. Hypervector width (50% missing, 20% of the rest false)

| Bits | Situation recognised | Missing value read back by unbinding |
|---|---|---|
| 512 | 95.7 ± 0.3 | 89.4 ± 0.5 |
| 1024 | 98.6 ± 0.4 | 99.1 ± 0.1 |
| 2048 | 99.3 ± 0.4 | 100.0 ± 0.0 |
| 4096 | 99.7 ± 0.2 | 100.0 ± 0.0 |
| 8192 | 99.7 ± 0.1 | 100.0 ± 0.0 |
| 16384 | 99.7 ± 0.2 | 100.0 ± 0.0 |
| overlap | 99.7 ± 0.2 | 100.0 ± 0.0 |

## B. Ten new situations added after deployment (25% missing, 10% of the rest false)

| Method | New situations | Original 500 | Update time |
|---|---|---|---|
| Hypervector | 100.0 ± 0.0 | 100.0 ± 0.0 | 643 µs |
| Overlap table | 100.0 ± 0.0 | 100.0 ± 0.0 | 58 µs |
| Neural net, tuned on new only | 100.0 ± 0.0 | 100.0 ± 0.0 | 138.80 ms |
| Neural net, tuned with replay | 99.3 ± 0.7 | 100.0 ± 0.0 | 163.13 ms |

Neural net on the original 500 before the update: 100.0 ± 0.0.

## C. Correct COA while a spoofing source is trusted, and after it is withdrawn

| Method | Before | After | Withdraw and replan |
|---|---|---|---|
| Hypervector | 91.3 ± 0.3 | 100.0 ± 0.0 | 153 µs |
| Overlap table | 91.9 ± 0.4 | 100.0 ± 0.0 | 92 µs |
| Neural net | 79.5 ± 0.9 | 99.8 ± 0.0 | 265 µs |

## D. Larger states (50% missing, 20% of the rest false)

Each cell: accuracy, library size, time per decision.

**Similar situations differ in up to 25% of their facts**

| Facts per situation | Exact index | Hypervector 2048 | MinHash, same size | Hypervector 8192 | MinHash, same size |
|---|---|---|---|---|---|
| 32 | 99.6, 62 KB, 15 µs | 99.6, 125 KB, 46 µs | 95.2, 125 KB, 48 µs | 99.6, 500 KB, 124 µs | 99.2, 500 KB, 116 µs |
| 64 | 100.0, 125 KB, 23 µs | 100.0, 125 KB, 55 µs | 98.3, 125 KB, 53 µs | 100.0, 500 KB, 174 µs | 100.0, 500 KB, 143 µs |
| 128 | 100.0, 250 KB, 42 µs | 100.0, 125 KB, 75 µs | 98.6, 125 KB, 62 µs | 100.0, 500 KB, 284 µs | 100.0, 500 KB, 176 µs |
| 256 | 100.0, 500 KB, 81 µs | 100.0, 125 KB, 114 µs | 99.1, 125 KB, 77 µs | 100.0, 500 KB, 470 µs | 100.0, 500 KB, 259 µs |
| 512 | 100.0, 1,000 KB, 165 µs | 100.0, 125 KB, 212 µs | 99.4, 125 KB, 110 µs | 100.0, 500 KB, 834 µs | 100.0, 500 KB, 386 µs |

**Similar situations differ in at most 8 facts (hard case)**

| Facts per situation | Exact index | Hypervector 2048 | MinHash, same size | Hypervector 8192 | MinHash, same size |
|---|---|---|---|---|---|
| 32 | 99.6, 62 KB, 18 µs | 99.6, 125 KB, 53 µs | 95.2, 125 KB, 52 µs | 99.6, 500 KB, 141 µs | 99.2, 500 KB, 126 µs |
| 64 | 99.7, 125 KB, 25 µs | 97.5, 125 KB, 60 µs | 84.2, 125 KB, 56 µs | 99.5, 500 KB, 194 µs | 97.7, 500 KB, 142 µs |
| 128 | 99.5, 250 KB, 42 µs | 89.8, 125 KB, 80 µs | 65.6, 125 KB, 66 µs | 98.5, 500 KB, 291 µs | 92.0, 500 KB, 183 µs |
| 256 | 99.1, 500 KB, 82 µs | 69.5, 125 KB, 114 µs | 46.2, 125 KB, 81 µs | 93.0, 500 KB, 500 µs | 81.0, 500 KB, 261 µs |
| 512 | 99.2, 1,000 KB, 171 µs | 44.6, 125 KB, 246 µs | 35.6, 125 KB, 126 µs | 77.7, 500 KB, 947 µs | 63.5, 500 KB, 362 µs |

## E. Sharing between four nodes over a lossy link (256-fact situations, 30% packet loss)

**Similar situations differ in up to 25% of their facts**

| Bytes sent per node | Hypervector slice | MinHash slice | Facts as 2-byte codes | Facts as 8-byte tiles |
|---|---|---|---|---|
| 32 | 99.9 ± 0.1 | 83.1 ± 2.6 | 100.0 ± 0.0 | 93.4 ± 0.8 |
| 64 | 100.0 ± 0.0 | 96.2 ± 0.8 | 100.0 ± 0.0 | 99.8 ± 0.3 |
| 128 | 100.0 ± 0.0 | 99.8 ± 0.3 | 100.0 ± 0.0 | 100.0 ± 0.0 |
| 256 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 |
| 512 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 |

**Similar situations differ in at most 8 facts (hard case)**

| Bytes sent per node | Hypervector slice | MinHash slice | Facts as 2-byte codes | Facts as 8-byte tiles |
|---|---|---|---|---|
| 32 | 44.6 ± 2.1 | 28.2 ± 3.7 | 73.5 ± 1.6 | 31.2 ± 2.2 |
| 64 | 62.2 ± 2.2 | 39.9 ± 1.8 | 94.1 ± 0.8 | 49.1 ± 1.1 |
| 128 | 83.2 ± 1.2 | 58.6 ± 3.6 | 99.8 ± 0.3 | 71.2 ± 1.0 |
| 256 | 96.4 ± 0.7 | 78.2 ± 2.8 | 100.0 ± 0.0 | 93.5 ± 1.9 |
| 512 | 99.5 ± 0.2 | 92.7 ± 1.5 | 100.0 ± 0.0 | 99.9 ± 0.1 |
