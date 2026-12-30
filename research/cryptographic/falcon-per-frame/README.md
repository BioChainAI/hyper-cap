# Option A: sign every 128-byte frame

Every SHD-CCP frame carries its own FN-DSA (Falcon) signature. Any frame that arrives can be verified on its own,
by anyone holding the sender's public key, with no session state at all.

## Wire format

```
frame        128 bytes   16 lanes x 8 bytes, k payload lanes + (16 - k) Reed-Solomon parity lanes
sequence       4 bytes   monotonic per sender, for replay rejection
signature    666 bytes   FN-DSA-512 over (sender id || sequence || frame), padded form
-----------------------
on the wire  798 bytes   to deliver 128 bytes of frame
```

FN-DSA-1024 makes the signature 1,280 bytes and the total 1,412.

## What it costs

From `../experiments/overhead_table.py`:

| Scheme | Added per frame | Overhead |
|---|---|---|
| FN-DSA-512 | 670 B | 523% |
| FN-DSA-1024 | 1,284 B | 1,003% |
| SQIsign level I | 204 B | 159% |

The cost does not fall with session length, because nothing is amortised. Public keys (897 B for FN-DSA-512,
83 B for SQIsign) are distributed separately, once.

## What it buys

- **No session.** A cell that has never spoken to the sender, and that missed everything before this frame, can
  still verify it. That matters for broadcast to cells with intermittent connectivity.
- **Non-repudiation per frame.** Each frame is individually attributable, which is what an after-action audit
  wants.
- **No key agreement, no state to lose.** Nothing to re-establish after a cell goes dark and comes back.
- **Survives reordering and loss.** Frames are independent, so a lost frame costs one frame.

## When it is the right choice

- Low-rate, high-value traffic: epoch headers, key announcements, mission changes, a cell's final plan state.
- Broadcast where the receiving set is unknown or changes.
- Any traffic that must be admissible evidence later.

Rough test: if the link carries fewer than a few frames per second per sender, the bytes do not matter and this
option is simpler and stronger than Option B.

## Open questions

1. **Signing cost.** FN-DSA signing uses floating-point Gaussian sampling, is far slower than verification, and is
   the usual source of side-channel concern. Measure signatures per second on the target class, and check whether a
   constant-time integer implementation is available.
2. **SQIsign instead.** At 200 bytes its signature is only 1.6 frames, and its public key is 83 bytes. It is a NIST
   additional-signature candidate, not a standard, and its signing is about eight times its verification cost.
   Measure both before relying on it, and keep FN-DSA as the fallback.
3. **Parity interaction.** Sign the payload before parity is added, so a receiver verifies after reconstruction.
   Confirm there is no case where a reconstructed frame verifies but was reconstructed wrongly (there should not be:
   the signature covers the payload).
4. **Batching as a middle option.** A Merkle batch of 256 frames costs 260 bytes per frame, worse than this option
   with SQIsign. Only worth it if FN-DSA is mandatory and sessions are short.

## First experiment

Take the sharing benchmark (`benchmarks/hdc_benchmark.py`, experiment E: four cells, 30% packet loss) and run it
with each frame expanded to 798 bytes. Report decisions per kilobyte sent, against Option B at the same loss rate.
That one number decides which option each traffic class uses.
