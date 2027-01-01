# The twelve default kernel layouts

Every 64-bit SHD-CCP word in this repository uses one of the twelve default layouts shared by all BioChain repositories.
They are shown on the [Kernel Layout page](https://biochainai.github.io/Ebayednoob/Pages/Kernel%20Layout/) and decided in
SHD-CCP's [`default_layouts.md`](https://github.com/BioChainAI/SHD-CCP/blob/main/SHD-CCP_Kernel_Ontology/00_Ontology_Core/default_layouts.md).
The set is closed: new data gets a new Carrier Kind, not a new layout.

| File | What it is |
|---|---|
| `default_layouts.json`, `carrier_kinds.json` | Unchanged copies from BioChainAI/SHD-CCP (MIT, (c) 2026 Schism-Labs-AI), at commit `2b0fb36`. Do not edit them here |
| `kernels.py` | Packs and unpacks words, and seals and opens envelopes. It reads every field from the files above |
| `test_kernels.py` | Golden words from the other repositories, round trips, the envelope, and the benchmark's packer |

```sh
python protocol/test_kernels.py
python protocol/test_kernels.py --upstream ../SHD-CCP    # also compares with SHD-CCP's files and reference codec
```

After updating the two JSON files, run `python tools/build_site.py`. The site takes its layouts from them.

## Rules

1. **The Form ID is 4 bits, at bits 60–63, in all twelve.** The briefing's 8-bit Form ID and its 0xFF quarantine value
   cannot be written. A receiver marks a bad lane as lost outside the word.
2. **A word does not say which layout it uses.** The layouts share Forms. Words therefore travel in an envelope, whose
   header (layout 7) carries a Kind that names the layout.
3. **A frame holds one envelope.** The k data lanes of a 1,024-bit frame are the header, k − 2 words and the XOR of the
   lanes before it. The other 16 − k lanes are Reed–Solomon parity. One envelope per frame is this project's choice; the
   envelope itself is SHD-CCP's, where `stream_interop.md` still calls it a proposal.
4. **Layouts 8, 9 and 10 have no Kind in these copies**, so this code cannot send them in an envelope. [SHD-CCP PR 21](https://github.com/BioChainAI/SHD-CCP/pull/21)
   registers layout 9 as Kind 12 and layout 10 as Kind 13. Update the copies when it is merged. Layout 8 stays without one.

## Where this repository uses them

| Use | Layout | Kind |
|---|---|---|
| Names of roles, values, actions and relations, which seed the hypervectors | 1, Einstein tile, Form 15 | 9 |
| Edges of a plan graph: REQUIRES, ENABLES, OPPOSES | 12, style link | 10 |
| A quaternion with 16 bits of payload | 2, Blackwell word | 3 |
| The header of every frame | 7, Carrier | |

None of the 24 styles means *before*, so the order of two plan steps needs a Kind of its own:
Kind 11, `ORDER_LINKS`, also in PR 21. [`research/plan-and-seal/`](../research/plan-and-seal/) has the tests behind it and the sealed header.
