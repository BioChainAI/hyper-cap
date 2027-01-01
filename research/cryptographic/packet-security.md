# Security wrapping of SHD-CCP frames

## Question

What does a complete security wrapping of a 1,024-bit frame look like, beyond the signature question in
[falcon-packet-wrapping.md](falcon-packet-wrapping.md)?

The verification work established what the current mechanisms do and do not do: the panmagic square and the parity checks catch accidental faults and locate single ones, but an adversary who knows the rules passes both (see
`research/open-questions/tamper-checks.md`). So the frame currently has fault tolerance and no security.

## The properties to decide on, one by one

| Property | Needed? | Candidate | Cost per frame |
|---|---|---|---|
| Integrity against an adversary | Yes | Truncated MAC (SipHash-64, AES-CMAC-64) under a session key | 8 bytes (6%) |
| Confidentiality | Mission-dependent | AES-GCM or ChaCha20-Poly1305 over the payload lanes | 0 extra if the MAC is the AEAD tag |
| Replay protection | Yes for planning state | Sequence number in the frame header, window at the receiver | 2–4 bytes |
| Non-repudiation | Per epoch, not per frame | FN-DSA over an epoch header | Amortized |
| Key establishment | Yes | ML-KEM (FIPS 203) at session setup, hybrid with X25519 during transition | Setup only |
| Forward secrecy | Desirable | Ratchet the session key per epoch | Negligible |
| Traffic analysis resistance | Probably out of scope | Fixed-size frames already help | — |

Fixed 128-byte frames are an advantage here: they give a natural AEAD record boundary and leak less about content
length than variable packets.

## Interactions to work out

1. **Order of operations.** Encrypt-then-MAC, then add erasure parity over the ciphertext; the receiver
   reconstructs, verifies, decrypts. Signing or MACing the plaintext before parity lets a receiver verify after
   reconstruction and is what the planner wants.
2. **The panmagic layout under encryption.** Ciphertext is uniform, so the integer invariants no longer hold over
   it. Either the layout applies to plaintext before encryption, or it is dropped for encrypted traffic. Decide
   which, and say so in the protocol spec.
3. **Degraded links.** Any mechanism that needs a complete frame fails at 30% packet loss. Measure the fraction of
   decisions lost for each design using the sharing experiment as the harness.
4. **Key management between planning cells** that are intermittently connected and may never meet again.

## What to produce

A short protocol specification: frame header fields, the exact byte layout, the order of operations, and the
security claim it makes, in the form "an adversary who can read, drop, reorder and inject frames cannot ..., under
the assumption that ...". Then a test vector set, in the style of SHD-CCP-core's contract vectors.

## First step

Write the frame header layout with sequence number and tag, and compute the payload bits remaining at k = 10 and
k = 12 data lanes.

The header is settled: it is default kernel layout 7, the Carrier. With one envelope per frame, the bits left for words are:

| Data lanes | Words | If an 8-byte tag also takes a lane |
|---|---|---|
| 10 | 512 bits | 448 bits |
| 12 | 640 bits | 576 bits |

The Carrier's 16-bit Sequence numbers the segments and wraps at 65,536, so replay protection still needs its own counter.
The tag takes the place of the envelope's XOR word, chosen on 2027-01-01 and added in [SHD-CCP PR 21](https://github.com/BioChainAI/SHD-CCP/pull/21). That keeps all
512 bits, and the replay counter is not sent. The tests are in [`../plan-and-seal/`](../plan-and-seal/).

## Status

Scaffold, 2026-12-29. No implementation.
