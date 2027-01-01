# Links: the design that survives the corrections

The 2025 draft proposed replacing the chain with a compressed phase portrait. The measurements say that cannot
hold a ledger. This is what the same ideas look like once each one is doing a job it can do.

## Four layers, each with a job it can actually do

```
 authorization   post-quantum signatures (SQIsign, or FN-DSA)        <- replaces what elliptic curves do today
 chain structure SHA-256 hash chain + accumulator over the state set <- unchanged from Bitcoin; it works
 wire format     64-bit SHD-CCP words in 128-byte frames      <- the draft's real contribution
 index           quaternionic delta chain + toroidal map             <- fast lookup and redundancy detection, lossy
```

The draft merged all four into the geometry. Separating them is what makes each defensible.

### Authorization: what "replacing elliptic curves" has to mean

Bitcoin's elliptic curves provide **signatures**: proof that the holder of a private key authorized a transfer.
They do not secure the chain structure; SHA-256 does that. So a quaternionic upgrade to ECDSA must be a signature
scheme resting on a hard problem.

Quaternion multiplication is not hard to invert, as `experiments/links_checks.py` shows. Quaternion **orders**,
through the Deuring correspondence, are another matter: they are the mathematics under **SQIsign**, whose paper is
subtitled *compact post-quantum signatures from quaternions and isogenies*.

| Scheme | Signature | Public key | Notes |
|---|---|---|---|
| ECDSA / Schnorr (secp256k1) | 64–72 B | 33 B | What Bitcoin uses; not post-quantum |
| SQIsign level I | 200 B | 83 B | Quaternions and isogenies; NIST additional-signature candidate, not a standard; signing roughly eight times verification cost |
| FN-DSA-512 (Falcon) | 666 B | 897 B | FIPS 206, forthcoming; fast verification, floating-point signing |
| ML-DSA-44 (Dilithium) | 2,420 B | 1,312 B | FIPS 204, published; the conservative default |

For a chain, signature size is the cost that recurs forever: every transaction stores one. SQIsign's 200 bytes is
within a factor of three of Schnorr, where FN-DSA is ten times and ML-DSA is thirty-five times. That, not the
quaternion vocabulary, is the reason to look at it.

**Honest statement of the research question:** *is a chain whose signatures are SQIsign, whose transactions are
SHD-CCP packets, and whose history carries a quaternionic index, better in measurable ways than the same chain with
Schnorr signatures?* The answer is a table of bytes, verification cycles and storage, not an argument about
geometry.

### Chain structure: keep the hash chain, add an accumulator

State bloat is real and already has tools built for it:

- **Accumulators** (Utreexo-style): nodes keep a short commitment instead of the whole UTXO set; each spend carries
  its own inclusion proof. This is the thing the draft wanted, and it is lossless.
- **Recursive proofs**: one succinct proof that the whole chain was validated, so a new node verifies in constant
  time rather than replaying history.

Both preserve every transaction. The toroidal projection does not, which is why it belongs in the index layer.

### Wire format: the draft's idea, in the default kernel layouts

The draft's 64-bit codex packet (32-bit quantised quaternion, Structural Form ID, Spin Class ID, FP16 scaler) is not one of
the twelve default kernel layouts, so it is not used as published. Layout 2, the Blackwell word, holds a 32-bit quaternion
and 16 bits of payload. Words travel in a 128-byte frame with a Carrier header and Reed-Solomon parity lanes. The security wrapping is the
same question as for planning traffic: see `../cryptographic/falcon-per-frame/` and
`../cryptographic/falcon-session-mac/`. A chain is a broadcast medium with unknown receivers and a long evidentiary
life, so it is Option A territory: sign every transaction, amortise nothing.

**Quantisation must be normative.** Make the quantised 32-bit value *the* state, applied at every step with a fixed
rounding rule. Then two nodes reach a bit-identical state (measured) and the chain is exact over a finite alphabet.
Say that, rather than claiming floating point has no drift.

### Index: what the toroid is genuinely for

A quaternionic delta chain and its toroidal map give, over an exact ledger underneath:

- **Ordered, invertible history** with multi-resolution summaries (720 → 72 → 10), telescoping exactly, so a node
  can serve a coarse summary and send detail on request. Verified in `verification/verify_math.py`.
- **Similarity lookup**: find states near a given one without scanning, which is what the planning benchmarks
  already measure hypervectors doing.
- **Redundancy detection**: the TQF fires exactly when three states are collinear, in integer arithmetic. Measure
  how often that happens on real chain data before claiming compression from it.

An index can be lossy, because the ledger under it is not. That is the whole shift.

## What to build first

1. **Measure the signature question.** Take 100,000 real Bitcoin transactions, re-encode them as SHD-CCP packets,
   and compute total bytes with Schnorr, SQIsign, FN-DSA and ML-DSA signatures. One table, no implementation.
2. **Make quantisation normative and show determinism.** Replay 10^6 steps on two independently written
   implementations and show bit-identical state. This is the single hardest requirement for any consensus system
   and the cheapest to test early.
3. **Index over an exact ledger.** Build the delta-chain index over a real UTXO snapshot and measure lookup time
   and index size against a plain hash index. If it does not win there, the geometry is decoration.
4. **Only then** consider consensus, incentives and network design, which this folder has not touched at all and
   which is where most chain projects actually fail.

## Sources

- [SQIsign specification and parameters](https://sqisign.org/)
- [NIST round 2 additional signatures](https://csrc.nist.gov/projects/pqc-dig-sig/round-2-additional-signatures)
- [FN-DSA in certificates (IETF draft)](https://datatracker.ietf.org/doc/html/draft-ietf-lamps-fn-dsa-certificates)
- Williams, *Simulating Time With Square-Root Space*, for the bound the draft cites
