# Benchmark suite results

Profile: full, 5 seeds. Fingerprint `cf71858729950c2f`. Python 3.13.18, Intel(R) Xeon(R) Processor @ 2.10GHz.

Synthetic data. Times depend on the machine and are not part of the fingerprint.

| System | Guarantees met | Ahead of the alternative | No clear difference | Behind | Alternative |
|---|---|---|---|---|---|
| [Twelve kernel layouts](#layouts) | 4 of 4 | 0 | 0 | 0 | The same fields as compact JSON text |
| [Envelope with Carrier header](#envelope) | 8 of 8 | 0 | 4 | 2 | The same 8 words followed by a CRC-32 that can also repair one bit |
| [Step order links (Kind 11)](#order) | 4 of 4 | 0 | 1 | 0 | Pairs of 2-byte step numbers followed by a CRC-32 |
| [1,024-bit frame](#frame) | 5 of 5 | 7 | 0 | 1 | The same 8 words sent twice, which also fills 1,024 bits. The receiver keeps the first copy it has |
| [Sealed frame](#sealed) | 12 of 12 | 3 | 5 | 0 | The same frame with a keyed tag sent beside it |
| [Hypervector recognition](#recognise) | 2 of 2 | 0 | 4 | 0 | A table that counts matching facts |
| [Adding knowledge without retraining](#learn) | 3 of 3 | 0 | 2 | 0 | A table that counts matching facts, with ten rows added |
| [Withdrawing a spoofed source](#replan) | 2 of 2 | 0 | 3 | 0 | A table of votes, with the false votes removed |
| [Plan shortlist and exact check](#plans) | 2 of 2 | 0 | 2 | 0 | A table that counts steps, dependencies, order and shared assets |
| [Sharing over a weak link](#sharing) | 1 of 1 | 0 | 2 | 2 | Facts sent as 2-byte codes |
| [Quaternion update log](#delta) | 3 of 3 | 0 | 0 | 1 | A SHA-256 hash chain |
| [Integer integrity checks](#integrity) | 5 of 5 | 0 | 2 | 1 | A stored CRC-32, or stored row and column sums |
| [Markov pump](#pump) | 2 of 2 | 0 | 0 | 0 | The same ring with no suppression |

<a id="layouts"></a>
## Twelve kernel layouts

**Does every 64-bit word keep its exact meaning when written and read back?**

Packs random legal words in all twelve layouts, reads them back, then offers words that break one rule each: a field too large, a Form outside the layout's range, a reserved bit set, or odd parity. Four published words are checked bit for bit.

Alternative: The same fields as compact JSON text. Fingerprint `bd870fcba13f90da`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Published words reproduced bit for bit | 4 of 4 | every time | pass |
| Random words read back unchanged | 24,000 of 24,000 | every time | pass |
| Values that do not fit are refused | 24,000 of 24,000 | every time | pass |
| Words that break a layout rule are refused | 26,000 of 26,000 | every time | pass |

| Cost | Method | Value |
|---|---|---|
| Bytes for 24000 words | Kernel words | 192,000 bytes |
| Bytes for 24000 words | JSON text | 2,121,791 bytes |
| Write one word | Kernel words | 2.8 µs |
| Write one word | JSON text | 2.1 µs |
| Read one word | Kernel words | 1.1 µs |
| Read one word | JSON text | 2.0 µs |

- Bare words that are legal in more than one layout, of 24000: 24,000

Limits: A plain binary struct would also take 8 bytes. What the layouts add is one agreed meaning across programs, not extra compression.

<a id="envelope"></a>
## Envelope with Carrier header

**When bits flip in transit, is the data repaired, refused, or wrongly accepted?**

Seals 8 words, flips every single bit of them in turn, then flips random pairs of bits. Kinds 3 and 10 have a parity bit in each word. Kind 9 does not.

Alternative: The same 8 words followed by a CRC-32 that can also repair one bit. Fingerprint `c180916769173127`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Kind 3: undamaged envelopes open | 5 of 5 | every time | pass |
| Kind 3: one flipped bit anywhere gives wrong data | 0 of 3,200 | never | pass |
| Kind 3: one flipped bit in the words is repaired | 2,560 of 2,560 | every time | pass |
| Kind 10: undamaged envelopes open | 5 of 5 | every time | pass |
| Kind 10: one flipped bit anywhere gives wrong data | 0 of 3,200 | never | pass |
| Kind 10: one flipped bit in the words is repaired | 2,560 of 2,560 | every time | pass |
| Kind 9: undamaged envelopes open | 5 of 5 | every time | pass |
| Kind 9: one flipped bit anywhere gives wrong data | 0 of 3,200 | never | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| Kind 3, one flipped bit: data recovered | Envelope | 100.0% (2,560 of 2,560) | 99.9 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (2,560 of 2,560) | 99.9 to 100.0 |  |
| Kind 3, two flipped bits: no wrong data accepted | Envelope | 100.0% (10,000 of 10,000) | 100.0 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (10,000 of 10,000) | 100.0 to 100.0 |  |
| Kind 10, one flipped bit: data recovered | Envelope | 100.0% (2,560 of 2,560) | 99.9 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (2,560 of 2,560) | 99.9 to 100.0 |  |
| Kind 10, two flipped bits: no wrong data accepted | Envelope | 100.0% (10,000 of 10,000) | 100.0 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (10,000 of 10,000) | 100.0 to 100.0 |  |
| Kind 9, one flipped bit: data recovered | Envelope | 0.0% (0 of 2,560) | 0.0 to 0.1 | behind |
|  | CRC-32 | 100.0% (2,560 of 2,560) | 99.9 to 100.0 |  |
| Kind 9, two flipped bits: no wrong data accepted | Envelope | 98.8% (9,876 of 10,000) | 98.5 to 99.0 | behind |
|  | CRC-32 | 100.0% (10,000 of 10,000) | 100.0 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to send 8 words | Envelope | 80 bytes |
| Bytes to send 8 words | CRC-32 | 68 bytes |
| Check 8 words | Envelope | 13.6 µs |
| Check 8 words | CRC-32 | 0.3 µs |
| Repair one flipped bit | Envelope | 13.6 µs |
| Repair one flipped bit | CRC-32 | 0.7 µs |

Limits: Only accidental damage is tested. Anyone can recompute the parity, so this is not protection against an attacker.

<a id="order"></a>
## Step order links (Kind 11)

**Does the order of plan steps survive the trip, and are impossible orders refused?**

Sends random 16-step plans as 'this before that' links, rebuilds the order and compares it. Adds one link that closes a loop, then one with the wrong style, and expects a refusal. Flips every bit of the links.

Alternative: Pairs of 2-byte step numbers followed by a CRC-32. Fingerprint `b7efa8752dc5d7ad`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Step order rebuilt exactly | 1,000 of 1,000 | every time | pass |
| Orders that loop are refused | 1,000 of 1,000 | every time | pass |
| Links with the wrong style are refused | 1,000 of 1,000 | every time | pass |
| One flipped bit in the links is repaired | 9,344 of 9,344 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| One flipped bit: order recovered | Order links | 100.0% (9,344 of 9,344) | 100.0 to 100.0 | no clear difference |
|  | Number pairs + CRC-32 | 100.0% (9,344 of 9,344) | 100.0 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes for 1000 plans | Order links | 244,992 bytes |
| Bytes for 1000 plans | Number pairs + CRC-32 | 118,496 bytes |
| Read the order of a 16-step plan | Order links | 109.8 µs |
| Read the order of a 16-step plan | Number pairs + CRC-32 | 8.3 µs |

Limits: Loops are found by an ordinary graph check that any format could use. The links take about twice the space of bare number pairs and add a confidence value and a registered meaning.

<a id="frame"></a>
## 1,024-bit frame

**How much of a frame can be lost or corrupted before the 8 words inside are gone?**

Removes lanes at random and in fixed patterns of six, and rebuilds them. Then corrupts one to four lanes without saying which.

Alternative: The same 8 words sent twice, which also fills 1,024 bits. The receiver keeps the first copy it has. Fingerprint `c15d7134e4871faf`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Any 6 missing lanes rebuilt | 8,008 of 8,008 | every time | pass |
| 1 corrupted, unmarked lanes corrected | 200 of 200 | every time | pass |
| 2 corrupted, unmarked lanes corrected | 200 of 200 | every time | pass |
| 3 corrupted, unmarked lanes corrected | 200 of 200 | every time | pass |
| 4 corrupted, unmarked lanes give wrong data | 0 of 200 | never | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 10% of lanes lost: all 8 words delivered | Frame | 99.9% (4,995 of 5,000) | 99.8 to 100.0 | ahead |
|  | Sent twice | 92.3% (4,614 of 5,000) | 91.5 to 93.0 |  |
|  | Sent once | 43.2% (2,158 of 5,000) | 41.8 to 44.5 |  |
| 20% of lanes lost: all 8 words delivered | Frame | 96.8% (4,840 of 5,000) | 96.3 to 97.3 | ahead |
|  | Sent twice | 71.3% (3,564 of 5,000) | 70.0 to 72.5 |  |
|  | Sent once | 16.3% (816 of 5,000) | 15.3 to 17.4 |  |
| 30% of lanes lost: all 8 words delivered | Frame | 82.2% (4,112 of 5,000) | 81.2 to 83.3 | ahead |
|  | Sent twice | 47.4% (2,369 of 5,000) | 46.0 to 48.8 |  |
|  | Sent once | 5.9% (294 of 5,000) | 5.3 to 6.6 |  |
| 40% of lanes lost: all 8 words delivered | Frame | 50.5% (2,525 of 5,000) | 49.1 to 51.9 | ahead |
|  | Sent twice | 23.4% (1,170 of 5,000) | 22.2 to 24.6 |  |
|  | Sent once | 1.7% (83 of 5,000) | 1.3 to 2.1 |  |
| 1 corrupted, unmarked: words recovered | Frame | 100.0% (200 of 200) | 98.1 to 100.0 | ahead |
|  | Sent twice | 51.5% (103 of 200) | 44.6 to 58.3 |  |
| 2 corrupted, unmarked: words recovered | Frame | 100.0% (200 of 200) | 98.1 to 100.0 | ahead |
|  | Sent twice | 21.5% (43 of 200) | 16.4 to 27.7 |  |
| 3 corrupted, unmarked: words recovered | Frame | 100.0% (200 of 200) | 98.1 to 100.0 | ahead |
|  | Sent twice | 12.0% (24 of 200) | 8.2 to 17.2 |  |
| 4 corrupted, unmarked: words recovered | Frame | 0.0% (0 of 200) | 0.0 to 1.9 | behind |
|  | Sent twice | 6.0% (12 of 200) | 3.5 to 10.2 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to send 8 words | Frame | 128 bytes |
| Bytes to send 8 words | Sent twice | 128 bytes |
| Bytes to send 8 words | Sent once | 64 bytes |
| Build one frame | Frame | 11.2 µs |
| Rebuild 6 missing lanes | Frame | 23.1 µs |
| Find and fix 3 corrupted lanes | Frame | 645.4 µs |

Limits: Lanes are assumed to fail independently. The repair is standard Reed-Solomon coding, not a new code.

<a id="sealed"></a>
## Sealed frame

**Can someone without the key forge, alter or replay a frame, and is repair still possible?**

Corrupts one to seven lanes. Then plays an attacker who knows the format but not the key: changes words and recomputes all repair lanes, replays old frames, and seals with a wrong key.

Alternative: The same frame with a keyed tag sent beside it. Fingerprint `08a1a365370e071c`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Published SipHash test value | 1 of 1 | every time | pass |
| Reference sealed frame reproduced bit for bit | 1 of 1 | every time | pass |
| 1 corrupted lanes repaired | 100 of 100 | every time | pass |
| 2 corrupted lanes repaired | 100 of 100 | every time | pass |
| 3 corrupted lanes repaired | 100 of 100 | every time | pass |
| 4 corrupted lanes repaired | 50 of 50 | every time | pass |
| 5 corrupted lanes repaired | 25 of 25 | every time | pass |
| 6 corrupted lanes repaired | 15 of 15 | every time | pass |
| 7 corrupted lanes give wrong data | 0 of 5 | never | pass |
| Altered frames are refused or restored | 1,000 of 1,000 | every time | pass |
| Replayed frames are refused | 1,000 of 1,000 | every time | pass |
| Frames sealed with another key are refused | 1,000 of 1,000 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 1 corrupted lanes: words recovered | Sealed frame | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Frame without a key | 100.0% (100 of 100) | 96.3 to 100.0 |  |
| 2 corrupted lanes: words recovered | Sealed frame | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Frame without a key | 100.0% (100 of 100) | 96.3 to 100.0 |  |
| 3 corrupted lanes: words recovered | Sealed frame | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Frame without a key | 100.0% (100 of 100) | 96.3 to 100.0 |  |
| 4 corrupted lanes: words recovered | Sealed frame | 100.0% (50 of 50) | 92.9 to 100.0 | ahead |
|  | Tag outside the frame | 0.0% (0 of 50) | 0.0 to 7.1 |  |
|  | Frame without a key | 0.0% (0 of 50) | 0.0 to 7.1 |  |
| 5 corrupted lanes: words recovered | Sealed frame | 100.0% (25 of 25) | 86.7 to 100.0 | ahead |
|  | Tag outside the frame | 0.0% (0 of 25) | 0.0 to 13.3 |  |
|  | Frame without a key | 0.0% (0 of 25) | 0.0 to 13.3 |  |
| 6 corrupted lanes: words recovered | Sealed frame | 100.0% (15 of 15) | 79.6 to 100.0 | ahead |
|  | Tag outside the frame | 0.0% (0 of 15) | 0.0 to 20.4 |  |
|  | Frame without a key | 0.0% (0 of 15) | 0.0 to 20.4 |  |
| Altered by an attacker: false data kept out | Sealed frame | 100.0% (1,000 of 1,000) | 99.6 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (1,000 of 1,000) | 99.6 to 100.0 |  |
|  | Frame without a key | 0.0% (0 of 1,000) | 0.0 to 0.4 |  |
| Replayed: repeat kept out | Sealed frame | 100.0% (1,000 of 1,000) | 99.6 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (1,000 of 1,000) | 99.6 to 100.0 |  |
|  | Frame without a key | 0.0% (0 of 1,000) | 0.0 to 0.4 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to send 8 words | Sealed frame | 128 bytes |
| Bytes to send 8 words | Tag outside the frame | 140 bytes |
| Bytes to send 8 words | Frame without a key | 128 bytes |
| Build one frame | Sealed frame | 58.1 µs |
| Build one frame | Frame without a key | 27.9 µs |
| Open an undamaged frame | Sealed frame | 60.9 µs |
| Open an undamaged frame | Frame without a key | 29.4 µs |
| Repair 3 corrupted lanes | Sealed frame | 596.2 µs |
| Give up on an unrepairable frame | Sealed frame | 317.07 ms |

Limits: The extra repair comes from searching for a block whose tag fits, which a tag outside the frame could also be used for. No outside security review. These are simple attacks, and passing them does not show the design is secure. Do not protect live traffic with it yet.

<a id="recognise"></a>
## Hypervector recognition

**Can the right situation be found when facts are missing and some of the rest are false?**

Stores 500 situations of 32 facts, many of them near copies. Hides and falsifies facts, then asks for the closest match. Every method sees the same reports.

Alternative: A table that counts matching facts. Fingerprint `775c8f3e852c7011`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Right 95% of the time with half missing and 20% of the rest false | 1,996 of 2,000 | at least 95% | pass |
| Right 90% of the time in the same case with 1,024 bits | 1,971 of 2,000 | at least 90% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 0% missing, 0% of the rest false | Hypervector, 8,192 bits | 100.0% (2,000 of 2,000) | 99.8 to 100.0 | no clear difference |
|  | Fact table | 100.0% (2,000 of 2,000) | 99.8 to 100.0 |  |
|  | Hypervector, 1,024 bits | 100.0% (2,000 of 2,000) | 99.8 to 100.0 |  |
|  | Exact-match rule | 100.0% (2,000 of 2,000) | 99.8 to 100.0 |  |
| 50% missing, 0% of the rest false | Hypervector, 8,192 bits | 100.0% (2,000 of 2,000) | 99.8 to 100.0 | no clear difference |
|  | Fact table | 100.0% (2,000 of 2,000) | 99.8 to 100.0 |  |
|  | Hypervector, 1,024 bits | 100.0% (2,000 of 2,000) | 99.8 to 100.0 |  |
|  | Exact-match rule | 100.0% (2,000 of 2,000) | 99.8 to 100.0 |  |
| 50% missing, 20% of the rest false | Hypervector, 8,192 bits | 99.8% (1,996 of 2,000) | 99.5 to 99.9 | no clear difference |
|  | Fact table | 99.7% (1,993 of 2,000) | 99.3 to 99.8 |  |
|  | Hypervector, 1,024 bits | 98.5% (1,971 of 2,000) | 97.9 to 99.0 |  |
|  | Exact-match rule | 0.0% (0 of 2,000) | 0.0 to 0.2 |  |
| 75% missing, 20% of the rest false | Hypervector, 8,192 bits | 88.5% (1,771 of 2,000) | 87.1 to 89.9 | no clear difference |
|  | Fact table | 88.7% (1,773 of 2,000) | 87.2 to 90.0 |  |
|  | Hypervector, 1,024 bits | 78.2% (1,564 of 2,000) | 76.3 to 80.0 |  |
|  | Exact-match rule | 0.0% (0 of 2,000) | 0.0 to 0.2 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to store 500 situations | Hypervector, 8,192 bits | 512,000 bytes |
| Bytes to store 500 situations | Fact table | 16,000 bytes |
| Bytes to store 500 situations | Hypervector, 1,024 bits | 64,000 bytes |
| Recognise one report | Hypervector, 8,192 bits | 141.2 µs |
| Recognise one report | Fact table | 19.8 µs |
| Recognise one report | Hypervector, 1,024 bits | 60.2 µs |

Limits: Random data. The neural network comparison is in benchmarks/hdc_benchmark.py, because it needs outside libraries.

<a id="learn"></a>
## Adding knowledge without retraining

**Can new situations be used at once, without disturbing the old ones?**

Adds ten situations to a library of 500. Checks that no stored vector changed, then tests recognition of new and old situations with 25% of facts missing and 10% of the rest false.

Alternative: A table that counts matching facts, with ten rows added. Fingerprint `8bcfe90c7a9f3607`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Stored vectors unchanged by the additions | 2,500 of 2,500 | every time | pass |
| New situations recognised 95% of the time | 1,000 of 1,000 | at least 95% | pass |
| Old situations still recognised 95% of the time | 1,000 of 1,000 | at least 95% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| New situations recognised | Hypervector | 100.0% (1,000 of 1,000) | 99.6 to 100.0 | no clear difference |
|  | Fact table | 100.0% (1,000 of 1,000) | 99.6 to 100.0 |  |
| Old situations recognised | Hypervector | 100.0% (1,000 of 1,000) | 99.6 to 100.0 | no clear difference |
|  | Fact table | 100.0% (1,000 of 1,000) | 99.6 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Add one situation | Hypervector | 46.9 µs |
| Add one situation | Fact table | 3.1 µs |
| Rebuild the whole library | Hypervector | 29.31 ms |

Limits: A table needs no retraining either. The advantage is over neural networks, not over tables.

<a id="replan"></a>
## Withdrawing a spoofed source

**After a source is flagged as false, does the plan recover completely?**

Three honest sources report 6 facts each and a false one reports 16 facts of a different situation. A course of action is picked, the false source is subtracted, and it is picked again. A second case makes the evidence fit two situations equally well.

Alternative: A table of votes, with the false votes removed. Fingerprint `a4f5b4695d96875a`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Withdrawal leaves no trace of the false source | 1,000 of 1,000 | every time | pass |
| Right course of action 99% of the time after withdrawal | 999 of 1,000 | at least 99% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| False source still trusted | Hypervector | 91.6% (916 of 1,000) | 89.7 to 93.2 | no clear difference |
|  | Fact table | 92.0% (920 of 1,000) | 90.2 to 93.5 |  |
| False source withdrawn | Hypervector | 99.9% (999 of 1,000) | 99.4 to 100.0 | no clear difference |
|  | Fact table | 99.9% (999 of 1,000) | 99.4 to 100.0 |  |
| Evidence fits two situations equally | Hypervector | 51.1% (511 of 1,000) | 48.0 to 54.2 | no clear difference |
|  | Fact table | 50.0% (500 of 1,000) | 46.9 to 53.1 |  |

| Cost | Method | Value |
|---|---|---|
| Withdraw the source and pick again | Hypervector | 210.8 µs |
| Withdraw the source and pick again | Fact table | 26.7 µs |

Limits: Nothing here detects spoofing. The test starts from the moment a source is flagged.

<a id="plans"></a>
## Plan shortlist and exact check

**Can a stored multi-step plan be recognised from a partial report with different asset names?**

Stores 300 plans of 16 steps, in families that share the same steps and differ only in structure. Hides steps and falsifies actions and dependencies. Hypervectors pick 15 candidates and a graph check makes the final choice.

Alternative: A table that counts steps, dependencies, order and shared assets. Fingerprint `23668843c075ecce`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Complete, true reports find their plan | 25 of 25 | every time | pass |
| The right plan is in the shortlist of 15 95% of the time | 1,025 of 1,025 | at least 95% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 25% of steps missing, 10% false | Shortlist + graph check | 98.4% (492 of 500) | 96.9 to 99.2 | no clear difference |
|  | Structured table | 98.2% (491 of 500) | 96.6 to 99.1 |  |
|  | Hypervector alone | 96.0% (480 of 500) | 93.9 to 97.4 |  |
|  | Steps-only table | 19.6% (98 of 500) | 16.4 to 23.3 |  |
|  | Table shortlist + graph check | 98.4% (492 of 500) | 96.9 to 99.2 |  |
| 50% of steps missing, 10% false | Shortlist + graph check | 79.8% (399 of 500) | 76.1 to 83.1 | no clear difference |
|  | Structured table | 80.8% (404 of 500) | 77.1 to 84.0 |  |
|  | Hypervector alone | 70.2% (351 of 500) | 66.0 to 74.0 |  |
|  | Steps-only table | 17.6% (88 of 500) | 14.5 to 21.2 |  |
|  | Table shortlist + graph check | 79.8% (399 of 500) | 76.1 to 83.1 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to store 300 plans | Hypervector alone | 307,200 bytes |
| Bytes to store 300 plans | Structured table | 377,215 bytes |
| Find one plan | Shortlist + graph check | 5.69 ms |
| Find one plan | Structured table | 139.2 µs |
| Find one plan | Hypervector alone | 226.0 µs |

Limits: It retrieves stored plans. It does not write new ones or rank them by mission criteria.

<a id="sharing"></a>
## Sharing over a weak link

**Can four cells agree on a situation with only a few bytes each and 30% packet loss?**

Four cells each see half of a 256-fact situation with 20% of it false. Each sends 32 or 128 bytes in 8-byte packets, and 30% of the packets are lost.

Alternative: Facts sent as 2-byte codes. Fingerprint `ba7a3876166a1db3`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| 32 bytes per cell is enough 95% of the time when situations differ clearly | 499 of 500 | at least 95% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 32 bytes per cell, near copies differ in 64 facts | Hypervector slice | 99.8% (499 of 500) | 98.9 to 100.0 | no clear difference |
|  | 2-byte fact codes | 100.0% (500 of 500) | 99.2 to 100.0 |  |
|  | 8-byte tiles | 94.4% (472 of 500) | 92.0 to 96.1 |  |
| 128 bytes per cell, near copies differ in 64 facts | Hypervector slice | 100.0% (500 of 500) | 99.2 to 100.0 | no clear difference |
|  | 2-byte fact codes | 100.0% (500 of 500) | 99.2 to 100.0 |  |
|  | 8-byte tiles | 100.0% (500 of 500) | 99.2 to 100.0 |  |
| 32 bytes per cell, near copies differ in 8 facts | Hypervector slice | 46.8% (234 of 500) | 42.5 to 51.2 | behind |
|  | 2-byte fact codes | 77.4% (387 of 500) | 73.5 to 80.8 |  |
|  | 8-byte tiles | 33.2% (166 of 500) | 29.2 to 37.4 |  |
| 128 bytes per cell, near copies differ in 8 facts | Hypervector slice | 83.8% (419 of 500) | 80.3 to 86.8 | behind |
|  | 2-byte fact codes | 99.8% (499 of 500) | 98.9 to 100.0 |  |
|  | 8-byte tiles | 72.2% (361 of 500) | 68.1 to 75.9 |  |

Limits: The 2-byte codes need a closed vocabulary agreed in advance. Hypervector slices and 8-byte tiles do not.

<a id="delta"></a>
## Quaternion update log

**Can one update be removed from the middle of a history, and do separate copies stay identical?**

Builds chains of 120 exact updates, summarises them in blocks of ten, and withdraws one from the middle without replaying the rest. Runs a 32-bit version for 720 steps on two copies. Then edits history so that the end state does not change.

Alternative: A SHA-256 hash chain. Fingerprint `e462abc19b41a0cc`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Blocks of ten updates summarise exactly | 1,200 of 1,200 | every time | pass |
| One update removed from the middle exactly | 100 of 100 | every time | pass |
| A copy that joins halfway ends in the same 32-bit state | 100 of 100 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| History edited to keep the end state: edit noticed | Quaternion log | 0.0% (0 of 100) | 0.0 to 3.7 | behind |
|  | SHA-256 hash chain | 100.0% (100 of 100) | 96.3 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes for the current state, 32-bit version | Quaternion log | 4 bytes |
| Bytes for the current state, 32-bit version | SHA-256 hash chain | 32 bytes |
| Remove one update from the middle of 120 | Quaternion log | 8.2 µs |
| Remove one update from the middle of 120 | Replaying the rest | 275.1 µs |
| Remove one update from the middle of 120 | SHA-256 hash chain | 95.6 µs |

- Random neighbouring updates whose order changes the result, of 100: 98
- Chains where rounding only at the end gives a different state, of 100: 100
- Largest number in an exact state after 120 updates, in bits: 172
- Fingerprint of all 32-bit end states: `ae4c065366be9ba4`

Limits: Removal from the middle needs the exact version and the stored state at that point. Exact numbers grow with every update. The log is not tamper evidence, so use a hash chain or keyed tag beside it.

<a id="integrity"></a>
## Integer integrity checks

**Do the 12 x 12 magic square and the Triple Quad Formula catch faults?**

Alters one cell at a time and asks the square which one it was. Alters random pairs, then makes edits designed to keep every sum. Tests the formula on points on and off a line.

Alternative: A stored CRC-32, or stored row and column sums. Fingerprint `d3ec8bb005d85ee8`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| All 48 lines add up to 870, using 1 to 144 once | 1 of 1 | every time | pass |
| One altered cell is located exactly | 720 of 720 | every time | pass |
| Two altered cells are noticed | 2,500 of 2,500 | every time | pass |
| Formula gives zero for points on a line | 2,500 of 2,500 | every time | pass |
| Formula is nonzero for points off a line | 2,500 of 2,500 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| One altered cell: pinpointed | Magic square | 100.0% (720 of 720) | 99.5 to 100.0 | no clear difference |
|  | Stored row and column sums | 100.0% (720 of 720) | 99.5 to 100.0 |  |
| Two altered cells: noticed | Magic square | 100.0% (2,500 of 2,500) | 99.8 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (2,500 of 2,500) | 99.8 to 100.0 |  |
| Edit designed to keep every sum: noticed | Magic square | 0.0% (0 of 2,500) | 0.0 to 0.2 | behind |
|  | CRC-32 | 100.0% (2,500 of 2,500) | 99.8 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Check 144 numbers | Magic square | 30.3 µs |
| Check 144 numbers | CRC-32 | 3.4 µs |

- Points moved along the line that the formula notices, of 2500: 0

Limits: The square is a fixed pattern, so it carries no data of its own. Both checks find accidents. An edit designed around them passes every time.

<a id="pump"></a>
## Markov pump

**When moves backward are suppressed, does the process always drift forward?**

Builds random 12-state processes, solves for their long-run behaviour and measures the net flow around the ring. The theorem promises forward flow whenever its condition holds.

Alternative: The same ring with no suppression. Fingerprint `f8f82e2ecceacf53`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Condition held but flow was not forward | 0 of 269 | never | pass |
| No suppression gives no net flow | 4,000 of 4,000 | every time | pass |

| Cost | Method | Value |
|---|---|---|
| Solve one process | Markov pump | 44.2 µs |

- Processes that met the theorem's condition, of 4000: 269
- Processes with forward flow, of 4000: 3,995

Limits: This checks the mathematics only. No cyber plan has been mapped onto the 12 states.
