# Option B: one signature per session, a short MAC on every frame

A session begins with one FN-DSA-signed header that binds the sender, the session key and the parameters. Every
frame after that carries a truncated MAC under the session key. This is what TLS-style protocols do, and it is the
default for anything with a steady frame rate.

## Wire format

```
session header (once)
  sender id        32 bytes   key identifier
  epoch, params    16 bytes   session id, cipher suite, panmagic shift, k payload lanes
  KEM ciphertext   see below  ML-KEM-768 encapsulation to the receiver, for the session key
  signature       666 bytes   FN-DSA-512 over all of the above
  public key      897 bytes   or a certificate reference, if the receiver already has it

every frame
  frame           128 bytes   as before
  sequence          4 bytes   monotonic, replay window at the receiver
  MAC               8 bytes   truncated SipHash-64 or AES-CMAC-64 over (session id || sequence || frame)
-----------------------
on the wire       140 bytes   to deliver 128 bytes of frame
```

## What it costs

From `../experiments/overhead_table.py`, bytes added per frame including the amortised header:

| Session length | FN-DSA-512 | FN-DSA-1024 | SQIsign level I |
|---|---|---|---|
| 100 frames | 27.6 B (22%) | 42.7 B (33%) | 14.8 B (12%) |
| 1,000 frames | 13.6 B (11%) | 15.1 B (12%) | 12.3 B (10%) |
| 10,000 frames | 12.2 B (9%) | 12.3 B (10%) | 12.0 B (9%) |

Past a few hundred frames the signature scheme stops mattering: the cost is the 8-byte MAC and the 4-byte sequence
number, about 9% of the frame. That is the floor for any authenticated frame, and it is 40 to 100 times cheaper
than Option A.

## What it buys

- **Bandwidth.** On a link that loses 30% of packets and gives each cell tens of bytes per decision, Option A's
  798-byte frames are not affordable and these are.
- **Confidentiality comes free.** Use an AEAD (AES-GCM or ChaCha20-Poly1305) and the authentication tag *is* the
  MAC, so encrypting costs no extra bytes.
- **Forward secrecy.** Ratchet the session key each epoch; a key recovered later does not open earlier traffic.
- **Fast verification.** A MAC check is nanoseconds, against tens of microseconds for a signature.

## What it gives up

- **Non-repudiation per frame.** A MAC proves the frame came from someone holding the session key, which both ends
  hold. Either party could have produced it, so a MACed frame is not evidence against the sender. Where that
  matters, sign the epoch header (Option A) and MAC the frames inside it.
- **A session to establish.** A cell that has missed the header cannot verify anything until it gets one. Repeat
  the header periodically so a late or returning cell can join without a round trip.
- **Group traffic.** A shared session key among N cells means any of them can forge to the others. For one-to-many
  planning traffic either sign (Option A), or give each receiver its own session.

## When it is the right choice

Steady inter-cell traffic: plan-state updates, hypervector slices, shortlists, coarse delta-chain summaries. In
other words, almost all of the exchange described in `docs/approach.md` §2.6.

## Open questions

1. **MAC width.** 64 bits gives a forgery chance of 2^-64 per attempt, which is ample when forgeries are detected
   and rate-limited. Confirm against the mission's own requirement before fixing it.
2. **Replay window.** Choose the window size from the measured loss and reordering of the target link, not from a
   default.
3. **Key establishment.** ML-KEM-768 (FIPS 203) with a hybrid X25519 during transition. Size the ciphertext into
   the header budget.
4. **Rekeying when a cell goes dark.** Decide the epoch length and what a returning cell does with frames it cannot
   yet verify: hold them, or use them provisionally and mark them unverified. For planning state the second is
   probably right, and it needs to be an explicit protocol decision, not an implementation accident.
5. **Order with parity.** Encrypt-then-MAC the payload, then add Reed-Solomon parity over the result; the receiver
   reconstructs, verifies, decrypts.

## First experiment

Same harness as Option A: the four-cell sharing experiment at 30% loss, with frames at 140 bytes. Report decisions
per kilobyte against Option A. Then repeat with the panmagic interleave switched on and off, to see whether the
interleave still earns its place once an AEAD is doing the integrity work.
