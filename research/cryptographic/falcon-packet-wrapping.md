# Wrapping SHD-CCP frames with FN-DSA (Falcon)

## Question

How should Falcon-512 and Falcon-1024 signatures wrap SHD-CCP packets, given that one signature is several times
the size of the frame it signs?

## The size problem, stated plainly

| Item | Falcon-512 / FN-DSA-512 | Falcon-1024 / FN-DSA-1024 |
|---|---|---|
| Public key | 897 bytes | 1,793 bytes |
| Signature (padded form) | 666 bytes | 1,280 bytes |
| SHD-CCP frame being signed | 128 bytes | 128 bytes |
| Overhead if each frame is signed | **5.2×** | **10×** |

Public key sizes are from the IETF LAMPS draft for FN-DSA in certificates; FIPS 206 was still forthcoming when that
draft was written, so treat the parameters as stable but the standard as not yet final. Confirm against FIPS 206
before any design is fixed.

Signing every frame is therefore not an option for the degraded links the topic describes. The design question is
what to sign instead.

## Candidate designs to compare

1. **Batch signature.** Sign a Merkle root over N frames; each frame carries its authentication path
   (log₂N × 32 bytes). At N = 256 that is 8 hashes = 256 bytes per frame, worse than a MAC and better than a
   signature. Overhead per frame falls as N rises, but so does the granularity of verification.
2. **Session key plus MAC.** One Falcon signature authenticates a session key at setup; every frame then carries a
   64 or 128-bit MAC (8 or 16 bytes, 6–12% overhead). This is the standard answer and almost certainly the right
   default for intra-session traffic.
3. **Signed epoch headers.** Sign one header per epoch that commits to the epoch's key, the panmagic shift, and the
   frame count. Frames carry MACs. Costs one signature per epoch and gives non-repudiation at epoch granularity.
4. **Signature spread across frames.** A 666-byte signature split across 11 frames' parity lanes, reassembled by
   the receiver. Interacts directly with the erasure code: losing lanes now costs signature bytes as well as
   payload. Probably a bad idea; worth measuring once to be able to say so.
5. **Aggregate or one-time schemes.** Falcon does not aggregate. If per-frame non-repudiation is genuinely needed,
   look at hash-based one-time signatures with a short public key, accepting their state-management burden.

## What to measure

- Bytes on the wire per decision, for each design, at the packet-loss rates already in `benchmarks` experiment E
  (30% loss, 32–512 bytes per cell).
- Verification cost: Falcon verification is fast (tens of microseconds), signing is slower and uses floating point,
  which matters on constrained hardware and for bit-exact reproducibility. Measure both on the target class.
- Failure behaviour: what a receiver does with a frame whose signature has not arrived yet. For planning traffic,
  "use it provisionally and mark it unverified" may be acceptable; for key material it is not.
- Interaction with erasure coding: sign before or after adding parity? Signing the payload (before) lets a receiver
  verify after reconstruction, which is the behaviour the planner wants.

## Open design decisions

- Where the trust anchor lives, and how cells get each other's public keys over a link that loses 30% of packets.
- Whether the Carrier header, whose Kind says how to read every other lane, needs separate protection from the words.
  The briefing proposes this for its quaternion pointer and Form ID.
- Whether classical (Ed25519) and post-quantum signatures run in a hybrid during transition.

## First step

Write the size and overhead table for designs 1–3 against real frame counts from the sharing benchmark, with no
implementation. The numbers alone will probably decide it.

## Status

Scaffold, 2026-12-29. No implementation. Parameters quoted from public drafts; verify against FIPS 206 when
published.

## Sources

- [FN-DSA in X.509 certificates, IETF LAMPS draft](https://datatracker.ietf.org/doc/html/draft-ietf-lamps-fn-dsa-certificates)
- [FN-DSA for JOSE and COSE, IETF draft](https://datatracker.ietf.org/doc/html/draft-ietf-cose-falcon)
- [NIST presentation on FIPS 206 (FN-DSA)](https://csrc.nist.gov/Presentations/2025/fips-206-fn-dsa-(falcon))
