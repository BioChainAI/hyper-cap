# Step order, layout codes and the sealed frame

> As a page, with a flowchart and a live repair demo: <https://biochainai.github.io/hyper-cap/decisions.html>

Three gaps in the SHD-CCP wire format, each with a solution and a test. Hermes chose all of them on
2027-01-01, and [SHD-CCP pull request 21](https://github.com/BioChainAI/SHD-CCP/pull/21) added them to the standard with its own reference code.

| Gap | Solution | What was checked |
|---|---|---|
| No way to say one step comes before another | Kind 11, `ORDER_LINKS`: layout 12 style links, `from` before `to`, style LINKS (10), no loops | The existing packer and envelope accept it; 512 of 512 flipped bits repaired |
| Layouts 8, 9 and 10 have no Kind | 9 becomes Kind 12, `BIBLE_VERSE_ADDRESS`. 10 becomes Kind 13, `OWL_CODEX_PACKETS`. Both with row parity off. 8 waits until its 52 open bits are settled | No Form is free in Kinds 1, 3, 9 or 10. Layout 10's parity bit leaves 31 bits unchecked |
| A frame has no protection from forgery | The top bit of the Kind (512) means sealed: a 64-bit keyed tag takes the place of the envelope's XOR word | See below |

## The sealed frame

```
lane   0        1 .. 8     9      10 .. 15
       header   8 words    tag    Reed-Solomon over lanes 0-9
```

- **Header:** layout 7 with Kind + 512. Sequence is the low 16 bits of a 48-bit frame number. The receiver works out the rest by
  the rule in [RFC 3711](https://www.rfc-editor.org/rfc/rfc3711#section-3.3.1) and refuses numbers it has already accepted.
- **Tag:** a keyed 64-bit MAC over the header, the words and the high bits of the frame number. SipHash-2-4 here, for its
  published test vector. The receiver rebuilds the XOR word afterwards, so what it hands on is a standard envelope.
- **Repair:** try 0, 1, 2 ... 6 suspect lanes and accept only a block whose tag matches.

| Words | Repair lanes | Wrong lanes repaired today | All columns together, no key | Sealed | Best forgery odds per frame |
|---|---|---|---|---|---|
| 8 | 6 | 3 | 5 | 6 | 1 in 2^50 |
| 10 | 4 | 2 | 3 | 4 | 1 in 2^52 |
| 12 | 2 | 1 | 1 | 2 | 1 in 2^56 |

Reading the columns together is collaborative decoding of an interleaved code
([Schmidt, Sidorenko and Bossert](https://arxiv.org/abs/cs/0610074)). It fails on some patterns: one flipped bit in each of 5 lanes, in
one byte column, was never repaired. It can also be steered: a forger without the key made it accept false data in 40 of 40 tries.
The sealed frame recovered the true data in all of them. Using a cryptographic check to go past half the distance is due to
[Micali, Peikert, Sudan and Wilson](https://web.eecs.umich.edu/~cpeikert/pubs/mpsw.pdf).

**Why 8 words.** 8 words are 512 bits, an 8 x 8 x 8 cube of eight 4 x 4 x 4 words. The other eight lanes are a second cube. Eight frames
make a 16-cube, and so on.

**Growth.** Repair per frame does not depend on size, but the chance that some frame fails does. With 5% of lanes corrupted
independently, 2 repair frames for every 8 data frames keep the chance of any loss under one in a million up to 134 million frames.

## Limits

- No outside security review, no timing on target hardware, no encryption built.
- A tag shows that a key holder sent the frame, not which one.
- A frame that cannot be repaired costs 14,893 attempts. Limit the search per sender.
- After more than about 32,767 lost frames in a row, the counters must be resynchronised.
- Independent lane failures are an assumption. Bursts need frames of a group to be spread out.

## Run it

```sh
python research/plan-and-seal/seal_checks.py     # about a minute on four cores; writes results.json
python tools/build_site.py                       # puts the results on the page
```

Fingerprint `7ac627827f32aa70`.
