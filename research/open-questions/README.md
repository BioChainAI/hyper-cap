# Open questions from the earlier material

Each page takes one claim from the 1,024-bit SHD-CCP briefing, the initial proposal or the slide decks, and tracks it
to a conclusion. `docs/source-review.md` is the summary; these pages are where the work happens.

| Page | Claim | Status now |
|---|---|---|
| [cache-lines.md](cache-lines.md) | 1,024 bits is a native 128-byte L1 cache line | Wrong on x86; measure the real win |
| [guaranteed-recovery.md](guaranteed-recovery.md) | 25–37.5% of sub-packets recovered, guaranteed | Holds for lost lanes, at that cost in parity; half that for unmarked errors |
| [healing-latency.md](healing-latency.md) | Sub-microsecond self-healing | Never measured |
| [self-healing-math.md](self-healing-math.md) | TQF regenerates the exact state in closed form | Two roots, and a quadrance is not a state |
| [tamper-checks.md](tamper-checks.md) | Panmagic and chiral parity localize tampering exactly | Finds accidental faults; an adversary passes both |

## Shape of each page

1. **Claim as written**, quoted, with its source.
2. **What has been checked**, with the script and what it showed.
3. **Wording to use now**, ready to paste into the proposal.
4. **What would settle it**: the experiment, the measurement and the result that would change the wording.
5. **Open items**, dated.
