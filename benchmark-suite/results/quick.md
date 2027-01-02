# Benchmark suite results

Profile: quick, 2 seeds. Fingerprint `98273021706ca25c`. Python 3.13.18, Intel(R) Xeon(R) Processor @ 2.10GHz.

Synthetic data. Times depend on the machine and are not part of the fingerprint.

| System | Guarantees met | Ahead of the alternative | No clear difference | Behind | Alternative |
|---|---|---|---|---|---|
| [Twelve kernel layouts](#layouts) | 4 of 4 | 0 | 0 | 0 | The same fields as compact JSON text |
| [Envelope with Carrier header](#envelope) | 8 of 8 | 0 | 5 | 1 | The same 8 words followed by a CRC-32 that can also repair one bit |
| [Step order links (Kind 11)](#order) | 4 of 4 | 0 | 1 | 0 | Pairs of 2-byte step numbers followed by a CRC-32 |
| [1,024-bit frame](#frame) | 5 of 5 | 5 | 3 | 0 | The same 8 words sent twice, which also fills 1,024 bits. The receiver keeps the first copy it has |
| [Sealed frame](#sealed) | 12 of 12 | 0 | 8 | 0 | The same frame with a keyed tag sent beside it |
| [Hypervector recognition](#recognise) | 2 of 2 | 0 | 4 | 0 | A table that counts matching facts |
| [Adding knowledge without retraining](#learn) | 3 of 3 | 0 | 2 | 0 | A table that counts matching facts, with ten rows added |
| [Withdrawing a spoofed source](#replan) | 2 of 2 | 0 | 3 | 0 | A table of votes, with the false votes removed |
| [Plan shortlist and exact check](#plans) | 2 of 2 | 0 | 2 | 0 | A table that counts steps, dependencies, order and shared assets |
| [Sharing over a weak link](#sharing) | 1 of 1 | 0 | 4 | 0 | Facts sent as 2-byte codes |
| [Quaternion update log](#delta) | 3 of 3 | 0 | 1 | 0 | A SHA-256 hash chain |
| [Integer integrity checks](#integrity) | 5 of 5 | 0 | 2 | 1 | A stored CRC-32, or stored row and column sums |
| [Markov pump](#pump) | 2 of 2 | 0 | 0 | 0 | The same ring with no suppression |

<a id="layouts"></a>
## Twelve kernel layouts

**Does every 64-bit word keep its exact meaning when written and read back?**

Packs random legal words in all twelve layouts, reads them back, then offers words that break one rule each: a field too large, a Form outside the layout's range, a reserved bit set, or odd parity. Four published words are checked bit for bit.

Alternative: The same fields as compact JSON text. Fingerprint `f57b9d8d9d2813a8`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Published words reproduced bit for bit | 4 of 4 | every time | pass |
| Random words read back unchanged | 960 of 960 | every time | pass |
| Values that do not fit are refused | 960 of 960 | every time | pass |
| Words that break a layout rule are refused | 1,040 of 1,040 | every time | pass |

| Cost | Method | Value |
|---|---|---|
| Bytes for 960 words | Kernel words | 7,680 bytes |
| Bytes for 960 words | JSON text | 84,887 bytes |
| Write one word | Kernel words | 5.6 µs |
| Write one word | JSON text | 4.3 µs |
| Read one word | Kernel words | 2.3 µs |
| Read one word | JSON text | 4.3 µs |

- Bare words that are legal in more than one layout, of 960: 960

Limits: A plain binary struct would also take 8 bytes. What the layouts add is one agreed meaning across programs, not extra compression.

<a id="envelope"></a>
## Envelope with Carrier header

**When bits flip in transit, is the data repaired, refused, or wrongly accepted?**

Seals 8 words, flips every single bit of them in turn, then flips random pairs of bits. Kinds 3 and 10 have a parity bit in each word. Kind 9 does not.

Alternative: The same 8 words followed by a CRC-32 that can also repair one bit. Fingerprint `2f42d6b01b0a2f15`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Kind 3: undamaged envelopes open | 2 of 2 | every time | pass |
| Kind 3: one flipped bit anywhere gives wrong data | 0 of 1,280 | never | pass |
| Kind 3: one flipped bit in the words is repaired | 1,024 of 1,024 | every time | pass |
| Kind 10: undamaged envelopes open | 2 of 2 | every time | pass |
| Kind 10: one flipped bit anywhere gives wrong data | 0 of 1,280 | never | pass |
| Kind 10: one flipped bit in the words is repaired | 1,024 of 1,024 | every time | pass |
| Kind 9: undamaged envelopes open | 2 of 2 | every time | pass |
| Kind 9: one flipped bit anywhere gives wrong data | 0 of 1,280 | never | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| Kind 3, one flipped bit: data recovered | Envelope | 100.0% (1,024 of 1,024) | 99.6 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (1,024 of 1,024) | 99.6 to 100.0 |  |
| Kind 3, two flipped bits: no wrong data accepted | Envelope | 100.0% (200 of 200) | 98.1 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (200 of 200) | 98.1 to 100.0 |  |
| Kind 10, one flipped bit: data recovered | Envelope | 100.0% (1,024 of 1,024) | 99.6 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (1,024 of 1,024) | 99.6 to 100.0 |  |
| Kind 10, two flipped bits: no wrong data accepted | Envelope | 100.0% (200 of 200) | 98.1 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (200 of 200) | 98.1 to 100.0 |  |
| Kind 9, one flipped bit: data recovered | Envelope | 0.0% (0 of 1,024) | 0.0 to 0.4 | behind |
|  | CRC-32 | 100.0% (1,024 of 1,024) | 99.6 to 100.0 |  |
| Kind 9, two flipped bits: no wrong data accepted | Envelope | 98.0% (196 of 200) | 95.0 to 99.2 | no clear difference |
|  | CRC-32 | 100.0% (200 of 200) | 98.1 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to send 8 words | Envelope | 80 bytes |
| Bytes to send 8 words | CRC-32 | 68 bytes |
| Check 8 words | Envelope | 28.0 µs |
| Check 8 words | CRC-32 | 0.4 µs |
| Repair one flipped bit | Envelope | 28.1 µs |
| Repair one flipped bit | CRC-32 | 1.3 µs |

Limits: Only accidental damage is tested. Anyone can recompute the parity, so this is not protection against an attacker.

<a id="order"></a>
## Step order links (Kind 11)

**Does the order of plan steps survive the trip, and are impossible orders refused?**

Sends random 16-step plans as 'this before that' links, rebuilds the order and compares it. Adds one link that closes a loop, then one with the wrong style, and expects a refusal. Flips every bit of the links.

Alternative: Pairs of 2-byte step numbers followed by a CRC-32. Fingerprint `64f8e1a04af2ac66`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Step order rebuilt exactly | 40 of 40 | every time | pass |
| Orders that loop are refused | 40 of 40 | every time | pass |
| Links with the wrong style are refused | 40 of 40 | every time | pass |
| One flipped bit in the links is repaired | 3,712 of 3,712 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| One flipped bit: order recovered | Order links | 100.0% (3,712 of 3,712) | 99.9 to 100.0 | no clear difference |
|  | Number pairs + CRC-32 | 100.0% (3,712 of 3,712) | 99.9 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes for 40 plans | Order links | 9,720 bytes |
| Bytes for 40 plans | Number pairs + CRC-32 | 4,700 bytes |
| Read the order of a 16-step plan | Order links | 215.0 µs |
| Read the order of a 16-step plan | Number pairs + CRC-32 | 15.2 µs |

Limits: Loops are found by an ordinary graph check that any format could use. The links take about twice the space of bare number pairs and add a confidence value and a registered meaning.

<a id="frame"></a>
## 1,024-bit frame

**How much of a frame can be lost or corrupted before the 8 words inside are gone?**

Removes lanes at random and in fixed patterns of six, and rebuilds them. Then corrupts one to four lanes without saying which.

Alternative: The same 8 words sent twice, which also fills 1,024 bits. The receiver keeps the first copy it has. Fingerprint `a74352767cca1deb`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Any 6 missing lanes rebuilt | 501 of 501 | every time | pass |
| 1 corrupted, unmarked lanes corrected | 10 of 10 | every time | pass |
| 2 corrupted, unmarked lanes corrected | 10 of 10 | every time | pass |
| 3 corrupted, unmarked lanes corrected | 10 of 10 | every time | pass |
| 4 corrupted, unmarked lanes give wrong data | 0 of 10 | never | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 10% of lanes lost: all 8 words delivered | Frame | 100.0% (200 of 200) | 98.1 to 100.0 | ahead |
|  | Sent twice | 94.5% (189 of 200) | 90.4 to 96.9 |  |
|  | Sent once | 45.5% (91 of 200) | 38.7 to 52.4 |  |
| 20% of lanes lost: all 8 words delivered | Frame | 97.0% (194 of 200) | 93.6 to 98.6 | ahead |
|  | Sent twice | 70.0% (140 of 200) | 63.3 to 75.9 |  |
|  | Sent once | 18.5% (37 of 200) | 13.7 to 24.5 |  |
| 30% of lanes lost: all 8 words delivered | Frame | 85.5% (171 of 200) | 80.0 to 89.7 | ahead |
|  | Sent twice | 43.0% (86 of 200) | 36.3 to 49.9 |  |
|  | Sent once | 2.5% (5 of 200) | 1.1 to 5.7 |  |
| 40% of lanes lost: all 8 words delivered | Frame | 48.5% (97 of 200) | 41.7 to 55.4 | ahead |
|  | Sent twice | 19.0% (38 of 200) | 14.2 to 25.0 |  |
|  | Sent once | 0.5% (1 of 200) | 0.1 to 2.8 |  |
| 1 corrupted, unmarked: words recovered | Frame | 100.0% (10 of 10) | 72.2 to 100.0 | no clear difference |
|  | Sent twice | 50.0% (5 of 10) | 23.7 to 76.3 |  |
| 2 corrupted, unmarked: words recovered | Frame | 100.0% (10 of 10) | 72.2 to 100.0 | ahead |
|  | Sent twice | 20.0% (2 of 10) | 5.7 to 51.0 |  |
| 3 corrupted, unmarked: words recovered | Frame | 100.0% (10 of 10) | 72.2 to 100.0 | no clear difference |
|  | Sent twice | 30.0% (3 of 10) | 10.8 to 60.3 |  |
| 4 corrupted, unmarked: words recovered | Frame | 0.0% (0 of 10) | 0.0 to 27.8 | no clear difference |
|  | Sent twice | 0.0% (0 of 10) | 0.0 to 27.8 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to send 8 words | Frame | 128 bytes |
| Bytes to send 8 words | Sent twice | 128 bytes |
| Bytes to send 8 words | Sent once | 64 bytes |
| Build one frame | Frame | 26.0 µs |
| Rebuild 6 missing lanes | Frame | 50.7 µs |
| Find and fix 3 corrupted lanes | Frame | 1.29 ms |

Limits: Lanes are assumed to fail independently. The repair is standard Reed-Solomon coding, not a new code.

<a id="sealed"></a>
## Sealed frame

**Can someone without the key forge, alter or replay a frame, and is repair still possible?**

Corrupts one to seven lanes. Then plays an attacker who knows the format but not the key: changes words and recomputes all repair lanes, replays old frames, and seals with a wrong key.

Alternative: The same frame with a keyed tag sent beside it. Fingerprint `af7593317a9582a6`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Published SipHash test value | 1 of 1 | every time | pass |
| Reference sealed frame reproduced bit for bit | 1 of 1 | every time | pass |
| 1 corrupted lanes repaired | 6 of 6 | every time | pass |
| 2 corrupted lanes repaired | 6 of 6 | every time | pass |
| 3 corrupted lanes repaired | 6 of 6 | every time | pass |
| 4 corrupted lanes repaired | 4 of 4 | every time | pass |
| 5 corrupted lanes repaired | 2 of 2 | every time | pass |
| 6 corrupted lanes repaired | 2 of 2 | every time | pass |
| 7 corrupted lanes give wrong data | 0 of 2 | never | pass |
| Altered frames are refused or restored | 40 of 40 | every time | pass |
| Replayed frames are refused | 40 of 40 | every time | pass |
| Frames sealed with another key are refused | 40 of 40 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 1 corrupted lanes: words recovered | Sealed frame | 100.0% (6 of 6) | 61.0 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (6 of 6) | 61.0 to 100.0 |  |
|  | Frame without a key | 100.0% (6 of 6) | 61.0 to 100.0 |  |
| 2 corrupted lanes: words recovered | Sealed frame | 100.0% (6 of 6) | 61.0 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (6 of 6) | 61.0 to 100.0 |  |
|  | Frame without a key | 100.0% (6 of 6) | 61.0 to 100.0 |  |
| 3 corrupted lanes: words recovered | Sealed frame | 100.0% (6 of 6) | 61.0 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (6 of 6) | 61.0 to 100.0 |  |
|  | Frame without a key | 100.0% (6 of 6) | 61.0 to 100.0 |  |
| 4 corrupted lanes: words recovered | Sealed frame | 100.0% (4 of 4) | 51.0 to 100.0 | no clear difference |
|  | Tag outside the frame | 0.0% (0 of 4) | 0.0 to 49.0 |  |
|  | Frame without a key | 0.0% (0 of 4) | 0.0 to 49.0 |  |
| 5 corrupted lanes: words recovered | Sealed frame | 100.0% (2 of 2) | 34.2 to 100.0 | no clear difference |
|  | Tag outside the frame | 0.0% (0 of 2) | 0.0 to 65.8 |  |
|  | Frame without a key | 0.0% (0 of 2) | 0.0 to 65.8 |  |
| 6 corrupted lanes: words recovered | Sealed frame | 100.0% (2 of 2) | 34.2 to 100.0 | no clear difference |
|  | Tag outside the frame | 0.0% (0 of 2) | 0.0 to 65.8 |  |
|  | Frame without a key | 0.0% (0 of 2) | 0.0 to 65.8 |  |
| Altered by an attacker: false data kept out | Sealed frame | 100.0% (40 of 40) | 91.2 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (40 of 40) | 91.2 to 100.0 |  |
|  | Frame without a key | 0.0% (0 of 40) | 0.0 to 8.8 |  |
| Replayed: repeat kept out | Sealed frame | 100.0% (40 of 40) | 91.2 to 100.0 | no clear difference |
|  | Tag outside the frame | 100.0% (40 of 40) | 91.2 to 100.0 |  |
|  | Frame without a key | 0.0% (0 of 40) | 0.0 to 8.8 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to send 8 words | Sealed frame | 128 bytes |
| Bytes to send 8 words | Tag outside the frame | 140 bytes |
| Bytes to send 8 words | Frame without a key | 128 bytes |
| Build one frame | Sealed frame | 56.4 µs |
| Build one frame | Frame without a key | 27.5 µs |
| Open an undamaged frame | Sealed frame | 59.2 µs |
| Open an undamaged frame | Frame without a key | 28.5 µs |
| Repair 3 corrupted lanes | Sealed frame | 575.1 µs |
| Give up on an unrepairable frame | Sealed frame | 323.01 ms |

Limits: The extra repair comes from searching for a block whose tag fits, which a tag outside the frame could also be used for. No outside security review. These are simple attacks, and passing them does not show the design is secure. Do not protect live traffic with it yet.

<a id="recognise"></a>
## Hypervector recognition

**Can the right situation be found when facts are missing and some of the rest are false?**

Stores 500 situations of 32 facts, many of them near copies. Hides and falsifies facts, then asks for the closest match. Every method sees the same reports.

Alternative: A table that counts matching facts. Fingerprint `d790ce15af271c41`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Right 95% of the time with half missing and 20% of the rest false | 100 of 100 | at least 95% | pass |
| Right 90% of the time in the same case with 1,024 bits | 100 of 100 | at least 90% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 0% missing, 0% of the rest false | Hypervector, 8,192 bits | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | Fact table | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Hypervector, 1,024 bits | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Exact-match rule | 100.0% (100 of 100) | 96.3 to 100.0 |  |
| 50% missing, 0% of the rest false | Hypervector, 8,192 bits | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | Fact table | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Hypervector, 1,024 bits | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Exact-match rule | 100.0% (100 of 100) | 96.3 to 100.0 |  |
| 50% missing, 20% of the rest false | Hypervector, 8,192 bits | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | Fact table | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Hypervector, 1,024 bits | 100.0% (100 of 100) | 96.3 to 100.0 |  |
|  | Exact-match rule | 0.0% (0 of 100) | 0.0 to 3.7 |  |
| 75% missing, 20% of the rest false | Hypervector, 8,192 bits | 88.0% (88 of 100) | 80.2 to 93.0 | no clear difference |
|  | Fact table | 88.0% (88 of 100) | 80.2 to 93.0 |  |
|  | Hypervector, 1,024 bits | 85.0% (85 of 100) | 76.7 to 90.7 |  |
|  | Exact-match rule | 0.0% (0 of 100) | 0.0 to 3.7 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to store 500 situations | Hypervector, 8,192 bits | 512,000 bytes |
| Bytes to store 500 situations | Fact table | 16,000 bytes |
| Bytes to store 500 situations | Hypervector, 1,024 bits | 64,000 bytes |
| Recognise one report | Hypervector, 8,192 bits | 268.0 µs |
| Recognise one report | Fact table | 34.1 µs |
| Recognise one report | Hypervector, 1,024 bits | 111.1 µs |

Limits: Random data. The neural network comparison is in benchmarks/hdc_benchmark.py, because it needs outside libraries.

<a id="learn"></a>
## Adding knowledge without retraining

**Can new situations be used at once, without disturbing the old ones?**

Adds ten situations to a library of 500. Checks that no stored vector changed, then tests recognition of new and old situations with 25% of facts missing and 10% of the rest false.

Alternative: A table that counts matching facts, with ten rows added. Fingerprint `34fea72638c36d1f`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Stored vectors unchanged by the additions | 1,000 of 1,000 | every time | pass |
| New situations recognised 95% of the time | 60 of 60 | at least 95% | pass |
| Old situations still recognised 95% of the time | 60 of 60 | at least 95% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| New situations recognised | Hypervector | 100.0% (60 of 60) | 94.0 to 100.0 | no clear difference |
|  | Fact table | 100.0% (60 of 60) | 94.0 to 100.0 |  |
| Old situations recognised | Hypervector | 100.0% (60 of 60) | 94.0 to 100.0 | no clear difference |
|  | Fact table | 100.0% (60 of 60) | 94.0 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Add one situation | Hypervector | 92.4 µs |
| Add one situation | Fact table | 5.9 µs |
| Rebuild the whole library | Hypervector | 54.46 ms |

Limits: A table needs no retraining either. The advantage is over neural networks, not over tables.

<a id="replan"></a>
## Withdrawing a spoofed source

**After a source is flagged as false, does the plan recover completely?**

Three honest sources report 6 facts each and a false one reports 16 facts of a different situation. A course of action is picked, the false source is subtracted, and it is picked again. A second case makes the evidence fit two situations equally well.

Alternative: A table of votes, with the false votes removed. Fingerprint `1c31d4e0eec6b09b`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Withdrawal leaves no trace of the false source | 60 of 60 | every time | pass |
| Right course of action 99% of the time after withdrawal | 60 of 60 | at least 99% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| False source still trusted | Hypervector | 91.7% (55 of 60) | 81.9 to 96.4 | no clear difference |
|  | Fact table | 93.3% (56 of 60) | 84.1 to 97.4 |  |
| False source withdrawn | Hypervector | 100.0% (60 of 60) | 94.0 to 100.0 | no clear difference |
|  | Fact table | 100.0% (60 of 60) | 94.0 to 100.0 |  |
| Evidence fits two situations equally | Hypervector | 61.7% (37 of 60) | 49.0 to 72.9 | no clear difference |
|  | Fact table | 58.3% (35 of 60) | 45.7 to 69.9 |  |

| Cost | Method | Value |
|---|---|---|
| Withdraw the source and pick again | Hypervector | 394.9 µs |
| Withdraw the source and pick again | Fact table | 46.2 µs |

Limits: Nothing here detects spoofing. The test starts from the moment a source is flagged.

<a id="plans"></a>
## Plan shortlist and exact check

**Can a stored multi-step plan be recognised from a partial report with different asset names?**

Stores 300 plans of 16 steps, in families that share the same steps and differ only in structure. Hides steps and falsifies actions and dependencies. Hypervectors pick 15 candidates and a graph check makes the final choice.

Alternative: A table that counts steps, dependencies, order and shared assets. Fingerprint `28ad9a26cdf77393`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Complete, true reports find their plan | 10 of 10 | every time | pass |
| The right plan is in the shortlist of 15 95% of the time | 42 of 42 | at least 95% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 25% of steps missing, 10% false | Shortlist + graph check | 100.0% (16 of 16) | 80.6 to 100.0 | no clear difference |
|  | Structured table | 100.0% (16 of 16) | 80.6 to 100.0 |  |
|  | Hypervector alone | 100.0% (16 of 16) | 80.6 to 100.0 |  |
|  | Steps-only table | 43.8% (7 of 16) | 23.1 to 66.8 |  |
|  | Table shortlist + graph check | 100.0% (16 of 16) | 80.6 to 100.0 |  |
| 50% of steps missing, 10% false | Shortlist + graph check | 81.2% (13 of 16) | 57.0 to 93.4 | no clear difference |
|  | Structured table | 81.2% (13 of 16) | 57.0 to 93.4 |  |
|  | Hypervector alone | 87.5% (14 of 16) | 64.0 to 96.5 |  |
|  | Steps-only table | 18.8% (3 of 16) | 6.6 to 43.0 |  |
|  | Table shortlist + graph check | 81.2% (13 of 16) | 57.0 to 93.4 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes to store 300 plans | Hypervector alone | 307,200 bytes |
| Bytes to store 300 plans | Structured table | 375,875 bytes |
| Find one plan | Shortlist + graph check | 5.75 ms |
| Find one plan | Structured table | 250.9 µs |
| Find one plan | Hypervector alone | 218.3 µs |

Limits: It retrieves stored plans. It does not write new ones or rank them by mission criteria.

<a id="sharing"></a>
## Sharing over a weak link

**Can four cells agree on a situation with only a few bytes each and 30% packet loss?**

Four cells each see half of a 256-fact situation with 20% of it false. Each sends 32 or 128 bytes in 8-byte packets, and 30% of the packets are lost.

Alternative: Facts sent as 2-byte codes. Fingerprint `3d12d5cdc61d1c98`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| 32 bytes per cell is enough 95% of the time when situations differ clearly | 30 of 30 | at least 95% | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| 32 bytes per cell, near copies differ in 64 facts | Hypervector slice | 100.0% (30 of 30) | 88.6 to 100.0 | no clear difference |
|  | 2-byte fact codes | 100.0% (30 of 30) | 88.6 to 100.0 |  |
|  | 8-byte tiles | 96.7% (29 of 30) | 83.3 to 99.4 |  |
| 128 bytes per cell, near copies differ in 64 facts | Hypervector slice | 100.0% (30 of 30) | 88.6 to 100.0 | no clear difference |
|  | 2-byte fact codes | 100.0% (30 of 30) | 88.6 to 100.0 |  |
|  | 8-byte tiles | 100.0% (30 of 30) | 88.6 to 100.0 |  |
| 32 bytes per cell, near copies differ in 8 facts | Hypervector slice | 50.0% (15 of 30) | 33.2 to 66.8 | no clear difference |
|  | 2-byte fact codes | 76.7% (23 of 30) | 59.1 to 88.2 |  |
|  | 8-byte tiles | 40.0% (12 of 30) | 24.6 to 57.7 |  |
| 128 bytes per cell, near copies differ in 8 facts | Hypervector slice | 90.0% (27 of 30) | 74.4 to 96.5 | no clear difference |
|  | 2-byte fact codes | 100.0% (30 of 30) | 88.6 to 100.0 |  |
|  | 8-byte tiles | 66.7% (20 of 30) | 48.8 to 80.8 |  |

Limits: The 2-byte codes need a closed vocabulary agreed in advance. Hypervector slices and 8-byte tiles do not.

<a id="delta"></a>
## Quaternion update log

**Can one update be removed from the middle of a history, and do separate copies stay identical?**

Builds chains of 120 exact updates, summarises them in blocks of ten, and withdraws one from the middle without replaying the rest. Runs a 32-bit version for 720 steps on two copies. Then edits history so that the end state does not change.

Alternative: A SHA-256 hash chain. Fingerprint `9e3b82051e74ab37`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Blocks of ten updates summarise exactly | 72 of 72 | every time | pass |
| One update removed from the middle exactly | 6 of 6 | every time | pass |
| A copy that joins halfway ends in the same 32-bit state | 6 of 6 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| History edited to keep the end state: edit noticed | Quaternion log | 0.0% (0 of 6) | 0.0 to 39.0 | no clear difference |
|  | SHA-256 hash chain | 100.0% (6 of 6) | 61.0 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Bytes for the current state, 32-bit version | Quaternion log | 4 bytes |
| Bytes for the current state, 32-bit version | SHA-256 hash chain | 32 bytes |
| Remove one update from the middle of 120 | Quaternion log | 8.5 µs |
| Remove one update from the middle of 120 | Replaying the rest | 298.6 µs |
| Remove one update from the middle of 120 | SHA-256 hash chain | 96.5 µs |

- Random neighbouring updates whose order changes the result, of 6: 6
- Chains where rounding only at the end gives a different state, of 6: 6
- Largest number in an exact state after 120 updates, in bits: 163
- Fingerprint of all 32-bit end states: `436c7a2cbb8f8f67`

Limits: Removal from the middle needs the exact version and the stored state at that point. Exact numbers grow with every update. The log is not tamper evidence, so use a hash chain or keyed tag beside it.

<a id="integrity"></a>
## Integer integrity checks

**Do the 12 x 12 magic square and the Triple Quad Formula catch faults?**

Alters one cell at a time and asks the square which one it was. Alters random pairs, then makes edits designed to keep every sum. Tests the formula on points on and off a line.

Alternative: A stored CRC-32, or stored row and column sums. Fingerprint `6c1119a65cdf6346`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| All 48 lines add up to 870, using 1 to 144 once | 1 of 1 | every time | pass |
| One altered cell is located exactly | 288 of 288 | every time | pass |
| Two altered cells are noticed | 100 of 100 | every time | pass |
| Formula gives zero for points on a line | 100 of 100 | every time | pass |
| Formula is nonzero for points off a line | 100 of 100 | every time | pass |

| Comparison | Method | Correct | 95% interval | Verdict |
|---|---|---|---|---|
| One altered cell: pinpointed | Magic square | 100.0% (288 of 288) | 98.7 to 100.0 | no clear difference |
|  | Stored row and column sums | 100.0% (288 of 288) | 98.7 to 100.0 |  |
| Two altered cells: noticed | Magic square | 100.0% (100 of 100) | 96.3 to 100.0 | no clear difference |
|  | CRC-32 | 100.0% (100 of 100) | 96.3 to 100.0 |  |
| Edit designed to keep every sum: noticed | Magic square | 0.0% (0 of 100) | 0.0 to 3.7 | behind |
|  | CRC-32 | 100.0% (100 of 100) | 96.3 to 100.0 |  |

| Cost | Method | Value |
|---|---|---|
| Check 144 numbers | Magic square | 29.0 µs |
| Check 144 numbers | CRC-32 | 1.8 µs |

- Points moved along the line that the formula notices, of 100: 0

Limits: The square is a fixed pattern, so it carries no data of its own. Both checks find accidents. An edit designed around them passes every time.

<a id="pump"></a>
## Markov pump

**When moves backward are suppressed, does the process always drift forward?**

Builds random 12-state processes, solves for their long-run behaviour and measures the net flow around the ring. The theorem promises forward flow whenever its condition holds.

Alternative: The same ring with no suppression. Fingerprint `658798a68b30ce5b`.

| Guarantee | Result | Bar | |
|---|---|---|---|
| Condition held but flow was not forward | 0 of 15 | never | pass |
| No suppression gives no net flow | 200 of 200 | every time | pass |

| Cost | Method | Value |
|---|---|---|
| Solve one process | Markov pump | 43.8 µs |

- Processes that met the theorem's condition, of 200: 15
- Processes with forward flow, of 200: 200

Limits: This checks the mathematics only. No cyber plan has been mapped onto the 12 states.
