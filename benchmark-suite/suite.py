#!/usr/bin/env python3
"""HYPER-CAP benchmark suite: thirteen systems, each with guarantees to meet and a conventional alternative.

One file, Python 3.11+ standard library only, nothing to install, no network, synthetic data.
suite.html is the same suite in a browser. Both draw the same trials, so every count must agree exactly.

    python suite.py                 all systems, full size (about a minute on one core)
    python suite.py --quick         a small smoke test (about 15 seconds)
    python suite.py --jobs 4        tests side by side: the same counts sooner, less steady times
    python suite.py --only frame,sealed
    python suite.py --list          what each test asks, and the rule it is judged by

Writes results/<profile>.json and results/<profile>.md. Counts are covered by a SHA-256 fingerprint.
Times depend on the machine and are not. The layout table is from BioChainAI/SHD-CCP (MIT, (c) 2026 Schism-Labs-AI).
"""
import argparse, concurrent.futures, hashlib, json, math, os, platform, statistics, struct, sys, time, zlib

VERSION = 1
SEEDS = {"quick": 2, "full": 5}
# ------------------------------------------------------------------ what is tested, and how it is judged
SPEC = [
 dict(id="layouts", name="Twelve kernel layouts", group="Data format",
      question="Does every 64-bit word keep its exact meaning when written and read back?",
      method="Packs random legal words in all twelve layouts, reads them back, then offers words that break one rule each: a field too large, a Form outside the layout's range, a reserved bit set, or odd parity. Four published words are checked bit for bit.",
      baseline="The same fields as compact JSON text",
      limits="A plain binary struct would also take 8 bytes. What the layouts add is one agreed meaning across programs, not extra compression."),
 dict(id="envelope", name="Envelope with Carrier header", group="Data format",
      question="When bits flip in transit, is the data repaired, refused, or wrongly accepted?",
      method="Seals 8 words, flips every single bit of them in turn, then flips random pairs of bits. Kinds 3 and 10 have a parity bit in each word. Kind 9 does not.",
      baseline="The same 8 words followed by a CRC-32 that can also repair one bit",
      limits="Only accidental damage is tested. Anyone can recompute the parity, so this is not protection against an attacker."),
 dict(id="order", name="Step order links (Kind 11)", group="Data format",
      question="Does the order of plan steps survive the trip, and are impossible orders refused?",
      method="Sends random 16-step plans as 'this before that' links, rebuilds the order and compares it. Adds one link that closes a loop, then one with the wrong style, and expects a refusal. Flips every bit of the links.",
      baseline="Pairs of 2-byte step numbers followed by a CRC-32",
      limits="Loops are found by an ordinary graph check that any format could use. The links take about twice the space of bare number pairs and add a confidence value and a registered meaning."),
 dict(id="frame", name="1,024-bit frame", group="Transport",
      question="How much of a frame can be lost or corrupted before the 8 words inside are gone?",
      method="Removes lanes at random and in fixed patterns of six, and rebuilds them. Then corrupts one to four lanes without saying which.",
      baseline="The same 8 words sent twice, which also fills 1,024 bits. The receiver keeps the first copy it has",
      limits="Lanes are assumed to fail independently. The repair is standard Reed-Solomon coding, not a new code."),
 dict(id="sealed", name="Sealed frame", group="Transport",
      question="Can someone without the key forge, alter or replay a frame, and is repair still possible?",
      method="Corrupts one to seven lanes. Then plays an attacker who knows the format but not the key: changes words and recomputes all repair lanes, replays old frames, and seals with a wrong key.",
      baseline="The same frame with a keyed tag sent beside it",
      limits="The extra repair comes from searching for a block whose tag fits, which a tag outside the frame could also be used for. No outside security review. These are simple attacks, and passing them does not show the design is secure. Do not protect live traffic with it yet."),
 dict(id="recognise", name="Hypervector recognition", group="Reasoning",
      question="Can the right situation be found when facts are missing and some of the rest are false?",
      method="Stores 500 situations of 32 facts, many of them near copies. Hides and falsifies facts, then asks for the closest match. Every method sees the same reports.",
      baseline="A table that counts matching facts",
      limits="Random data. The neural network comparison is in benchmarks/hdc_benchmark.py, because it needs outside libraries."),
 dict(id="learn", name="Adding knowledge without retraining", group="Reasoning",
      question="Can new situations be used at once, without disturbing the old ones?",
      method="Adds ten situations to a library of 500. Checks that no stored vector changed, then tests recognition of new and old situations with 25% of facts missing and 10% of the rest false.",
      baseline="A table that counts matching facts, with ten rows added",
      limits="A table needs no retraining either. The advantage is over neural networks, not over tables."),
 dict(id="replan", name="Withdrawing a spoofed source", group="Reasoning",
      question="After a source is flagged as false, does the plan recover completely?",
      method="Three honest sources report 6 facts each and a false one reports 16 facts of a different situation. A course of action is picked, the false source is subtracted, and it is picked again. A second case makes the evidence fit two situations equally well.",
      baseline="A table of votes, with the false votes removed",
      limits="Nothing here detects spoofing. The test starts from the moment a source is flagged."),
 dict(id="plans", name="Plan shortlist and exact check", group="Reasoning",
      question="Can a stored multi-step plan be recognised from a partial report with different asset names?",
      method="Stores 300 plans of 16 steps, in families that share the same steps and differ only in structure. Hides steps and falsifies actions and dependencies. Hypervectors pick 15 candidates and a graph check makes the final choice.",
      baseline="A table that counts steps, dependencies, order and shared assets",
      limits="It retrieves stored plans. It does not write new ones or rank them by mission criteria."),
 dict(id="sharing", name="Sharing over a weak link", group="Reasoning",
      question="Can four cells agree on a situation with only a few bytes each and 30% packet loss?",
      method="Four cells each see half of a 256-fact situation with 20% of it false. Each sends 32 or 128 bytes in 8-byte packets, and 30% of the packets are lost.",
      baseline="Facts sent as 2-byte codes",
      limits="The 2-byte codes need a closed vocabulary agreed in advance. Hypervector slices and 8-byte tiles do not."),
 dict(id="delta", name="Quaternion update log", group="Integrity and control",
      question="Can one update be removed from the middle of a history, and do separate copies stay identical?",
      method="Builds chains of 120 exact updates, summarises them in blocks of ten, and withdraws one from the middle without replaying the rest. Runs a 32-bit version for 720 steps on two copies. Then edits history so that the end state does not change.",
      baseline="A SHA-256 hash chain",
      limits="Removal from the middle needs the exact version and the stored state at that point. Exact numbers grow with every update. The log is not tamper evidence, so use a hash chain or keyed tag beside it."),
 dict(id="integrity", name="Integer integrity checks", group="Integrity and control",
      question="Do the 12 x 12 magic square and the Triple Quad Formula catch faults?",
      method="Alters one cell at a time and asks the square which one it was. Alters random pairs, then makes edits designed to keep every sum. Tests the formula on points on and off a line.",
      baseline="A stored CRC-32, or stored row and column sums",
      limits="The square is a fixed pattern, so it carries no data of its own. Both checks find accidents. An edit designed around them passes every time."),
 dict(id="pump", name="Markov pump", group="Integrity and control",
      question="When moves backward are suppressed, does the process always drift forward?",
      method="Builds random 12-state processes, solves for their long-run behaviour and measures the net flow around the ring. The theorem promises forward flow whenever its condition holds.",
      baseline="The same ring with no suppression",
      limits="This checks the mathematics only. No cyber plan has been mapped onto the 12 states."),
]
HOW = [
 "Same trials everywhere. A fixed integer generator draws every trial, so Python and the browser test identical cases and their counts must match exactly.",
 "Guarantees are pass or fail. Each has a bar written in the code. An exact guarantee must hold in every trial.",
 "Comparisons are paired. The system and its alternative face the same case, and only the cases where one is right and the other wrong decide the verdict.",
 "A winner needs evidence. Ahead or behind means an exact sign test gives p below 0.01. Anything else is reported as no clear difference.",
 "Uncertainty is shown. Percentages carry 95% Wilson intervals over all trials.",
 "Speed is reported separately. Times are medians of five batches, depend on the machine, and never decide a verdict.",
]
# The twelve default layouts, most significant field first: name:width, s = signed, z = must be zero.
LAYOUT_TEXT = {
 "einstein-tile": (1, "0-15", "9", "", "form_id:4 cycle_step:3 wheel_unit:3 structure:2 gate:8 step_index:4 stream_slot:4 scale:4 core:32"),
 "blackwell-word": (2, "0-15", "2,3", "even", "form_id:4 parity:1 spin:3 quat32:32 payload16:16 freq:5 amp:3"),
 "signal": (3, "0-3", "1", "", "form_id:4 a_w:15s b_i:15s c_j:15s d_k:15s"),
 "address": (4, "4-7", "1", "", "form_id:4 level:6 z:18 y:18 x:18"),
 "meaning": (5, "8-11", "1", "", "form_id:4 ecc:12 q3:16 q2:16 q1:16"),
 "memory": (6, "12-14", "1", "", "form_id:4 face12:5 face11:5 face10:5 face9:5 face8:5 face7:5 face6:5 face5:5 face4:5 face3:5 face2:5 face1:5"),
 "carrier": (7, "15-15", "1", "", "form_id:4 frame:2 kind:10 sequence:16 payload:32"),
 "rfc01-tile": (8, "0-15", "", "", "form_id:4 halo:8 payload:52"),
 "verse-tile": (9, "5-5", "12", "", "form_id:4 r1:4z gate:8 r2:4z scheme:4 witness:4 scale:4z r3:2z rx:10 ry:10 rz:10"),
 "owl-codex-packet": (10, "0-15", "13", "", "form_id:4 scaler:16 freq:5 spin:3 amp:3 parity:1 w:8 x:8 y:8 z:8"),
 "style-word": (11, "0-14", "10", "even", "form_id:4 parity:1 spin:3 core:32 style:5 on:1 amount:10 freq:5 amp:3"),
 "style-link": (12, "15-15", "10,11", "even", "form_id:4 parity:1 reserved:3z from:16 to:16 style:5 on:1 amount:10 back:8"),
}
ROW_PARITY = {1: False, 3: True, 9: False, 10: True, 11: True, 12: False, 13: False}      # Kinds whose body is words
GOLDEN = [   # published elsewhere, not produced here
 ["einstein-tile", "169A542304112233", {"form_id": 1, "cycle_step": 3, "wheel_unit": 2, "structure": 1, "gate": 165, "step_index": 4, "stream_slot": 2, "scale": 3, "core": 68231731}],
 ["blackwell-word", "9841D88D8B003CEA", {"form_id": 9, "payload16": 60}],
 ["style-word", "9889CE71261658AA", {"form_id": 9, "style": 2, "on": 1, "amount": 600}],
 ["style-link", "F000000001165801", {"from": 0, "to": 1, "style": 2, "on": 1, "amount": 600, "back": 1}],
]
GOLDEN_FRAME = ("F609117100000040F00000000000FFFFF00000000001FFFFF00000000002FFFFF00000000003FFFFF00000000004FFFFF00000000005FFFF"
                "F00000000006FFFFF00000000007FFFF7AD5C4176DE0AB76075E59C969B3AC505DF1C39D575F68E90C6DB3583006C4C5D5D8E1AA34BECCA5"
                "757B9A2C553E7114D133B757D3A26831")

# ------------------------------------------------------------------ shared generator, timing and records
M32, M64 = (1 << 32) - 1, (1 << 64) - 1


class Rng:
    """mulberry32, seeded by name. Integers only, so every language draws the same trials."""
    def __init__(r, *name):
        h = 0x811C9DC5
        for c in "/".join(map(str, name)).encode(): h = (h ^ c) * 0x01000193 & M32
        r.a = h
    def u32(r):
        r.a = a = r.a + 0x6D2B79F5 & M32
        t = (a ^ a >> 15) * (1 | a) & M32
        t ^= t + (t ^ t >> 7) * (61 | t) & M32
        return t ^ t >> 14
    def below(r, n): return r.u32() * n >> 32
    def word(r): hi = r.u32(); return hi << 32 | r.u32()
    def unit(r): return r.u32() / 4294967296
    def sample(r, n, k):
        a = list(range(n))
        for i in range(k): j = i + r.below(n - i); a[i], a[j] = a[j], a[i]
        return a[:k]


def clock(fn):
    """Seconds for one call: the median of five batches, each at least 10 ms long."""
    n = 1
    while True:
        t = time.perf_counter()
        for _ in range(n): fn()
        d = time.perf_counter() - t
        if d >= .01: break
        n = max(n * 2, int(n * .012 / max(d, 1e-7)))
    runs = [d / n]
    for _ in range(4):
        t = time.perf_counter()
        for _ in range(n): fn()
        runs.append((time.perf_counter() - t) / n)
    return statistics.median(runs)


class Record:
    def __init__(s): s.data = dict(checks=[], compare=[], sizes=[], info=[]); s.time = []
    def check(s, name, got, of, need=100):
        """need: the least percentage that passes. 100 means every trial, 0 means it must never happen."""
        s.data["checks"].append([name, got, of, need])
    def compare(s, label, rows):
        """rows: {method: [0/1 per trial]}. The first is the system, the second the alternative."""
        k = list(rows); a = rows[k[0]]
        s.data["compare"].append([label, len(a), [[m, sum(v), sum(x > y for x, y in zip(a, v)), sum(x < y for x, y in zip(a, v))] for m, v in rows.items()]])
    def size(s, label, rows): s.data["sizes"].append([label, [[k, v] for k, v in rows.items()]])
    def note(s, label, value): s.data["info"].append([label, value])
    def speed(s, label, rows): s.time.append([label, [[k, clock(f)] for k, f in rows.items()]])


def refused(f, *a):
    try: f(*a)
    except ValueError: return True
    return False


# ------------------------------------------------------------------ kernel layouts and the envelope
LAYOUTS = {}
for _id, (_n, _forms, _kinds, _even, _fields) in LAYOUT_TEXT.items():
    at, fl = 64, []
    for f in _fields.split():
        name, w = f.split(":"); width = int(w.rstrip("sz")); at -= width
        fl.append((name, at, width, w.endswith("s"), w.endswith("z")))
    LAYOUTS[_id] = dict(number=_n, forms=tuple(map(int, _forms.split("-"))), kinds=[int(k) for k in _kinds.split(",") if k], even=bool(_even), fields=fl)
even = lambda w: w.bit_count() % 2 == 0


def pack(layout, values):
    L = LAYOUTS[layout]; word = 0
    for name, lsb, width, signed, _ in L["fields"]:
        v = values.get(name, L["forms"][0] if name == "form_id" and L["forms"][0] == L["forms"][1] else 0)
        size = 1 << width; low = -(size >> 1) if signed else 0
        if not low <= v < low + size: raise ValueError("does not fit")
        word |= v % size << lsb
    if L["even"] and not even(word): word ^= 1 << 59
    unpack(layout, word); return word


def unpack(layout, word):
    L, out = LAYOUTS[layout], {}
    for name, lsb, width, signed, zero in L["fields"]:
        v = word >> lsb & (1 << width) - 1
        if signed and v >> width - 1: v -= 1 << width
        if zero and v: raise ValueError("reserved bits set")
        out[name] = v
    if not L["forms"][0] <= out["form_id"] <= L["forms"][1]: raise ValueError("Form not used by this layout")
    if L["even"] and not even(word): raise ValueError("odd parity")
    return out


def layout_of(kind, word):
    for name, L in LAYOUTS.items():
        if kind in L["kinds"] and L["forms"][0] <= word >> 60 <= L["forms"][1]: return name
    raise ValueError("no layout for this Kind and Form")


def xor_all(words):
    x = 0
    for w in words: x ^= w
    return x


def seal(kind, words, sequence=0):
    for w in words: unpack(layout_of(kind, w), w)
    head = pack("carrier", dict(frame=1, kind=kind, sequence=sequence & 0xFFFF, payload=8 * len(words)))
    return [head, *words, xor_all(words) ^ head]


def open_envelope(words):
    """One envelope. Returns (kind, words) after any one-bit repair, or refuses."""
    h = unpack("carrier", words[0]); kind = h["kind"]
    if h["frame"] != 1 or kind not in ROW_PARITY or h["payload"] != 8 * (len(words) - 2): raise ValueError("bad header")
    body = list(words[1:-1]); syn = xor_all(words)
    odd = [i for i, w in enumerate(body) if not even(w)] if ROW_PARITY[kind] else []
    if len(odd) == 1 and syn.bit_count() == 1: body[odd[0]] ^= syn
    elif syn or odd: raise ValueError("damaged")
    for w in body: unpack(layout_of(kind, w), w)
    return kind, body


def random_word(rng, name):
    L, v = LAYOUTS[name], {}
    for f, lsb, width, signed, zero in L["fields"]:
        if f == "form_id": v[f] = L["forms"][0] + rng.below(L["forms"][1] - L["forms"][0] + 1); continue
        x = rng.word() & (1 << width) - 1
        v[f] = 0 if zero else x - (1 << width - 1) if signed else x
    return pack(name, v), v


def opens_as(words, want):
    """'right', 'refused' or 'wrong': what a receiver ends up with."""
    try: return "right" if open_envelope(words)[1] == want else "wrong"
    except ValueError: return "refused"


def crc_body(words): return struct.pack(">%dQ" % len(words), *words)


_crc = {}
def crc_open(raw, c):
    """The strongest ordinary use of a CRC-32: accept, repair one flipped bit from a lookup table, or refuse (None)."""
    syn = zlib.crc32(raw) ^ c
    if not syn or syn.bit_count() == 1: return raw                            # clean, or the flipped bit was in the CRC itself
    n = len(raw)
    if n not in _crc: z = zlib.crc32(bytes(n)); _crc[n] = {zlib.crc32((1 << i).to_bytes(n, "big")) ^ z: i for i in range(8 * n)}
    i = _crc[n].get(syn); return None if i is None else (int.from_bytes(raw, "big") ^ 1 << i).to_bytes(n, "big")


def test_layouts(R, full, seeds):
    ok = 0
    for name, hx, fields in GOLDEN:
        w = int(hx, 16); got = unpack(name, w); ok += all(got[k] == v for k, v in fields.items()) and pack(name, got) == w
    R.check("Published words reproduced bit for bit", ok, len(GOLDEN))
    n = 400 if full else 40; trip = tot = big = bigs = bad = bads = multi = 0; js = bins = 0
    for s in range(seeds):
        rng = Rng("layouts", s)
        for name, L in LAYOUTS.items():
            for _ in range(n):
                w, v = random_word(rng, name); got = unpack(name, w); tot += 1
                trip += all(got[k] == x for k, x in v.items() if k != "parity" or not L["even"]) and pack(name, got) == w
                multi += sum(not refused(unpack, other, w) for other in LAYOUTS) > 1
                js += len(json.dumps(got, separators=(",", ":"))); bins += 8
                f = L["fields"][rng.below(len(L["fields"]))]; bigs += 1; big += refused(pack, name, v | {f[0]: 1 << f[2]})
                broken = []                                       # words that break exactly one rule of this layout
                forms = [x for x in range(16) if not L["forms"][0] <= x <= L["forms"][1]]
                if forms: broken.append(w & (1 << 60) - 1 | forms[rng.below(len(forms))] << 60)
                zero = [f for f in L["fields"] if f[4]]
                if zero: z = zero[rng.below(len(zero))]; broken.append(w ^ 1 << z[1] + rng.below(z[2]))
                if L["even"]: broken.append(w ^ 1 << rng.below(59))
                bads += len(broken); bad += sum(refused(unpack, name, b) for b in broken)
    R.check("Random words read back unchanged", trip, tot); R.check("Values that do not fit are refused", big, bigs)
    R.check("Words that break a layout rule are refused", bad, bads)
    R.size("Bytes for %d words" % tot, {"Kernel words": bins, "JSON text": js})
    R.note("Bare words that are legal in more than one layout, of %d" % tot, multi)
    w, v = random_word(Rng("layouts", "time"), "einstein-tile"); t = json.dumps(v)
    R.speed("Write one word", {"Kernel words": lambda: pack("einstein-tile", v), "JSON text": lambda: json.dumps(v)})
    R.speed("Read one word", {"Kernel words": lambda: unpack("einstein-tile", w), "JSON text": lambda: json.loads(t)})


def envelope_words(rng, kind):
    if kind == 9: return [random_word(rng, "einstein-tile")[0] for _ in range(8)]
    if kind == 3: return [random_word(rng, "blackwell-word")[0] for _ in range(8)]
    return [random_word(rng, "style-link" if rng.below(2) else "style-word")[0] for _ in range(8)]


def test_envelope(R, full, seeds):
    n = 2000 if full else 100
    for kind in (3, 10, 9):
        one, crc1, edge, edges, two, crc2 = [], [], 0, 0, [], []; clean = 0
        for s in range(seeds):
            rng = Rng("envelope", kind, s); words = envelope_words(rng, kind); env = seal(kind, words, s); raw = crc_body(words); c = zlib.crc32(raw)
            clean += opens_as(env, words) == "right"
            for i in range(10):
                for b in range(64):
                    e = env[:]; e[i] ^= 1 << b; r = opens_as(e, words)
                    if 1 <= i <= 8: one.append(int(r == "right")); crc1.append(int(crc_open(crc_body(e[1:-1]), c) == raw))
                    edges += 1; edge += r == "wrong"
            for _ in range(n):
                a, b = rng.sample(512, 2); e = env[:]
                for p in (a, b): e[1 + p // 64] ^= 1 << p % 64
                two.append(int(opens_as(e, words) != "wrong")); crc2.append(int(crc_open(crc_body(e[1:-1]), c) in (None, raw)))
        R.check("Kind %d: undamaged envelopes open" % kind, clean, seeds)
        R.check("Kind %d: one flipped bit anywhere gives wrong data" % kind, edge, edges, 0)
        if ROW_PARITY[kind]: R.check("Kind %d: one flipped bit in the words is repaired" % kind, sum(one), len(one))
        R.compare("Kind %d, one flipped bit: data recovered" % kind, {"Envelope": one, "CRC-32": crc1})
        R.compare("Kind %d, two flipped bits: no wrong data accepted" % kind, {"Envelope": two, "CRC-32": crc2})
    R.size("Bytes to send 8 words", {"Envelope": 80, "CRC-32": 68})
    rng = Rng("envelope", "time"); words = envelope_words(rng, 3); env = seal(3, words); hurt = env[:]; hurt[4] ^= 1 << 20; raw = crc_body(words); c = zlib.crc32(raw); bent = crc_body(hurt[1:-1])
    R.speed("Check 8 words", {"Envelope": lambda: open_envelope(env), "CRC-32": lambda: crc_open(raw, c)})
    R.speed("Repair one flipped bit", {"Envelope": lambda: open_envelope(hurt), "CRC-32": lambda: crc_open(bent, c)})


# ------------------------------------------------------------------ step order, Kind 11
LINKS = 10
def link(a, b, style=LINKS, amount=1000): return pack("style-link", {"from": a, "to": b, "style": style, "on": 1, "amount": amount, "back": 1})


def layers(n, edges):
    """The earliest layer each step can run in. Refuses a loop."""
    need, after, out = [0] * n, [[] for _ in range(n)], [0] * n
    for a, b in edges: need[b] += 1; after[a].append(b)
    now = [i for i in range(n) if not need[i]]; done = 0
    while now:
        nxt = []
        for a in now:
            done += 1
            for b in after[a]:
                out[b] = max(out[b], out[a] + 1); need[b] -= 1
                if not need[b]: nxt.append(b)
        now = nxt
    if done < n: raise ValueError("the links form a loop")
    return out


def read_order(env, n):
    kind, body = open_envelope(env)
    if kind != 11: raise ValueError("not order links")
    e = []
    for w in body:
        f = unpack("style-link", w)
        if f["style"] != LINKS: raise ValueError("an order link must use style LINKS")
        if f["from"] >= n or f["to"] >= n: raise ValueError("no such step")
        e.append((f["from"], f["to"]))
    return layers(n, e)


def random_plan_order(rng, n):
    name = rng.sample(n, n); e = []
    for b in range(1, n):
        lo = max(0, b - 6)
        for a in rng.sample(b - lo, min(b, 1 + rng.below(3))): e.append((name[lo + a], name[b]))
    return e, name


def order_pairs(e): return struct.pack(">%dH" % (2 * len(e)), *[x for p in e for x in p])


def test_order(R, full, seeds):
    n, plans = 16, 200 if full else 20; same = loops = styles = 0; fixed, crc = [], []; sz = [0, 0]
    for s in range(seeds):
        rng = Rng("order", s)
        for t in range(plans):
            e, name = random_plan_order(rng, n); want = layers(n, e); words = [link(a, b, LINKS, rng.below(1001)) for a, b in e]; env = seal(11, words)
            same += read_order(env, n) == want; sz[0] += 8 * len(env); sz[1] += 4 * len(e) + 4
            a, b = e[rng.below(len(e))]; loops += refused(read_order, seal(11, words + [link(b, a)]), n)
            styles += refused(read_order, seal(11, words[:-1] + [link(*e[-1], 2)]), n)
            if t == 0:
                raw = order_pairs(e); c = zlib.crc32(raw); m = len(raw)
                for i in range(len(words)):
                    for bit in range(64):
                        d = env[:]; d[1 + i] ^= 1 << bit; fixed.append(int(opens_as(d, words) == "right")); crc.append(int(crc_open((int.from_bytes(raw, "big") ^ 1 << (64 * i + bit) // 2).to_bytes(m, "big"), c) == raw))
    N = seeds * plans
    R.check("Step order rebuilt exactly", same, N); R.check("Orders that loop are refused", loops, N); R.check("Links with the wrong style are refused", styles, N)
    R.check("One flipped bit in the links is repaired", sum(fixed), len(fixed))
    R.compare("One flipped bit: order recovered", {"Order links": fixed, "Number pairs + CRC-32": crc})
    R.size("Bytes for %d plans" % N, {"Order links": sz[0], "Number pairs + CRC-32": sz[1]})
    e, _ = random_plan_order(Rng("order", "time"), n); env = seal(11, [link(a, b) for a, b in e]); raw = order_pairs(e)
    def plain(): zlib.crc32(raw); v = struct.unpack(">%dH" % (len(raw) // 2), raw); return layers(n, list(zip(v[::2], v[1::2])))
    R.speed("Read the order of a 16-step plan", {"Order links": lambda: read_order(env, n), "Number pairs + CRC-32": plain})


# ------------------------------------------------------------------ 1,024-bit frame: Reed-Solomon over 16 lanes, GF(256) with 0x11D
EXP, LOG = [0] * 510, [0] * 256
_x = 1
for _i in range(255): EXP[_i] = EXP[_i + 255] = _x; LOG[_x] = _i; _x = _x << 1 ^ (0x11D if _x & 0x80 else 0)
gmul = lambda a, b: EXP[LOG[a] + LOG[b]] if a and b else 0
ginv = lambda a: EXP[255 - LOG[a]]
MUL = [bytes(gmul(c, v) for v in range(256)) for c in range(256)]          # MUL[c] multiplies a whole lane by c
K_DATA, PARITY = 10, 6
CAUCHY = [[ginv(i ^ PARITY + j) for j in range(K_DATA)] for i in range(PARITY)]
lane = lambda w: w.to_bytes(8, "big")
word_of = lambda b: int.from_bytes(b, "big")


def combine(coefs, lanes):
    x = 0
    for c, l in zip(coefs, lanes):
        if c: x ^= int.from_bytes(l.translate(MUL[c]), "big")
    return x


def rs_encode(data): return list(data) + [lane(combine(row, data)) for row in CAUCHY]
def syndrome(lanes): return [lane(combine(row, lanes) ^ word_of(lanes[K_DATA + r])) for r, row in enumerate(CAUCHY)]


_solve = {}
def solver(blame):
    """For one set of suspect lanes: rows that turn the syndrome into each lane's error, then rows that must give zero."""
    if blame not in _solve:
        t = len(blame); A = [[CAUCHY[r][c] if c < K_DATA else int(c - K_DATA == r) for c in blame] + [int(i == r) for i in range(PARITY)] for r in range(PARITY)]
        for c in range(t):
            p = next(r for r in range(c, PARITY) if A[r][c]); A[c], A[p] = A[p], A[c]
            iv = ginv(A[c][c]); A[c] = [gmul(iv, v) for v in A[c]]
            for r in range(PARITY):
                f = A[r][c]
                if r != c and f: A[r] = [v ^ gmul(f, w) for v, w in zip(A[r], A[c])]
        _solve[blame] = [row[t:] for row in A]
    return _solve[blame]


def repair(lanes, syn, blame):
    """The frame with the errors in `blame` removed, or None when those lanes cannot explain the damage."""
    rows = solver(blame); t = len(blame)
    for row in rows[t:]:
        if combine(row, syn): return None
    out = list(lanes)
    for c, row in zip(blame, rows): out[c] = lane(word_of(out[c]) ^ combine(row, syn))
    return out


def subsets(n, t):
    s = list(range(t))
    while True:
        yield tuple(s)
        i = t - 1
        while i >= 0 and s[i] == n - t + i: i -= 1
        if i < 0: return
        s[i] += 1
        for j in range(i + 1, t): s[j] = s[j - 1] + 1


def rs_fill(lanes, lost):
    """Rebuild lanes known to be missing."""
    if len(lost) > PARITY: return None
    L = [bytes(8) if i in lost else l for i, l in enumerate(lanes)]; return repair(L, syndrome(L), tuple(sorted(lost)))


def rs_correct(lanes, most=PARITY // 2):
    """Find and fix lanes that are wrong without being marked."""
    syn = syndrome(lanes)
    if not any(map(any, syn)): return list(lanes)
    for t in range(1, most + 1):
        for b in subsets(16, t):
            r = repair(lanes, syn, b)
            if r: return r
    return None


def random_frame(rng):
    words = [random_word(rng, "einstein-tile")[0] for _ in range(8)]
    return words, rs_encode([lane(w) for w in seal(9, words, rng.below(65536))])


def spoil(rng, lanes, t):
    L = list(lanes)
    for i in rng.sample(len(L), t):
        x = 0
        while not x: x = rng.word()
        L[i] = lane(word_of(L[i]) ^ x)
    return L


def frame_words(lanes):
    """What the receiver hands on, or None."""
    try: return open_envelope([word_of(l) for l in lanes[:K_DATA]])[1] if lanes else None
    except ValueError: return None


def test_frame(R, full, seeds):
    rng = Rng("frame", "patterns"); words, F = random_frame(rng); ok = tot = 0
    for i, lost in enumerate(subsets(16, 6)):
        if full or i % 16 == 0: tot += 1; ok += frame_words(rs_fill(F, lost)) == words
    R.check("Any 6 missing lanes rebuilt", ok, tot)
    n = 1000 if full else 100
    for pct in (10, 20, 30, 40):
        a, b, c = [], [], []
        for s in range(seeds):
            rng = Rng("frame", pct, s); words, F = random_frame(rng)
            for _ in range(n):
                lost = [i for i in range(16) if rng.below(100) < pct]
                a.append(int(frame_words(rs_fill(F, lost)) == words)); b.append(int(all(not (i in lost and i + 8 in lost) for i in range(8)))); c.append(int(not any(i < 8 for i in lost)))
        R.compare("%d%% of lanes lost: all 8 words delivered" % pct, {"Frame": a, "Sent twice": b, "Sent once": c})
    n = 40 if full else 5
    for t in (1, 2, 3, 4):
        good, twice, wrong = [], [], 0
        for s in range(seeds):
            rng = Rng("frame", "wrong", t, s)
            for _ in range(n):
                words, F = random_frame(rng); mark = rng.a; got = frame_words(rs_correct(spoil(rng, F, t))); good.append(int(got == words)); rng.a = mark
                copies = list(map(lane, words)) * 2; twice.append(int(spoil(rng, copies, t)[:8] == copies[:8])); wrong += got is not None and got != words
        if t < 4: R.check("%d corrupted, unmarked lanes corrected" % t, sum(good), len(good))
        else: R.check("4 corrupted, unmarked lanes give wrong data", wrong, len(good), 0)
        R.compare("%d corrupted, unmarked: words recovered" % t, {"Frame": good, "Sent twice": twice})
    R.size("Bytes to send 8 words", {"Frame": 128, "Sent twice": 128, "Sent once": 64})
    words, F = random_frame(Rng("frame", "time")); env = [lane(w) for w in seal(9, words)]; gone = [0, 2, 5, 7, 9, 12]; bad = spoil(Rng("frame", "time2"), F, 3)
    R.speed("Build one frame", {"Frame": lambda: rs_encode(env)})
    R.speed("Rebuild 6 missing lanes", {"Frame": lambda: rs_fill(F, gone)})
    R.speed("Find and fix 3 corrupted lanes", {"Frame": lambda: rs_correct(bad)})


# ------------------------------------------------------------------ sealed frame: a keyed tag takes the place of the XOR word
SEALED = 512 << 48
def siphash(key, msg):
    k0, k1 = struct.unpack("<2Q", key); n = len(msg)
    v0, v1, v2, v3 = k0 ^ 0x736F6D6570736575, k1 ^ 0x646F72616E646F6D, k0 ^ 0x6C7967656E657261, k1 ^ 0x7465646279746573
    msg += bytes(-(n + 1) % 8) + bytes([n & 255])
    for m in (*struct.unpack("<%dQ" % (len(msg) // 8), msg), None):
        if m is None: v2 ^= 255
        else: v3 ^= m
        for _ in range(4 if m is None else 2):
            v0 = v0 + v1 & M64; v1 = (v1 << 13 & M64 | v1 >> 51) ^ v0; v0 = v0 << 32 & M64 | v0 >> 32
            v2 = v2 + v3 & M64; v3 = (v3 << 16 & M64 | v3 >> 48) ^ v2
            v0 = v0 + v3 & M64; v3 = (v3 << 21 & M64 | v3 >> 43) ^ v0
            v2 = v2 + v1 & M64; v1 = (v1 << 17 & M64 | v1 >> 47) ^ v2; v2 = v2 << 32 & M64 | v2 >> 32
        if m is not None: v0 ^= m
    return v0 ^ v1 ^ v2 ^ v3


def frame_tag(key, nine, index): return siphash(key, b"".join(nine) + (index >> 16).to_bytes(8, "big"))


def seal_frame(key, kind, words, index):
    body = [lane(w) for w in [seal(kind, words, index)[0] | SEALED, *words]]
    return rs_encode(body + [lane(frame_tag(key, body, index))])


def nearest(last, seq):
    """RFC 3711: of the frame numbers that end in seq, the one closest to the last good one."""
    best = None
    for r in (-1, 0, 1):
        v = ((last >> 16) + r) * 65536 + seq
        if v >= 0 and (best is None or abs(v - last) < abs(best - last)): best = v
    return best


class Receiver:
    def __init__(r, key, last=0): r.key, r.last, r.seen = key, last, set()
    def _try(r, L):
        idx = nearest(r.last, L[0][2] << 8 | L[0][3]); return idx if lane(frame_tag(r.key, L[:9], idx)) == L[9] else None
    def open(r, lanes):
        """(words, lanes repaired), or None when no repair carries a valid tag or the frame was seen before."""
        syn = syndrome(lanes); idx = r._try(lanes) if not any(map(any, syn)) else None; L, t = lanes, 0
        if idx is None:
            if not any(map(any, syn)): return None             # a consistent frame with a bad tag: nothing to repair
            for t in range(1, PARITY + 1):
                for b in subsets(16, t):
                    L = repair(lanes, syn, b)
                    if L and (idx := r._try(L)) is not None: break
                if idx is not None: break
            else: return None
        if idx in r.seen: return None
        r.seen.add(idx); r.last = idx; head = word_of(L[0]) ^ SEALED; words = [word_of(l) for l in L[1:9]]
        try: return open_envelope([head, *words, xor_all(words) ^ head])[1], t
        except ValueError: return None


class OutsideTag:
    """The ordinary way: an unsealed frame with an 8-byte tag and a 4-byte frame number sent beside it, 140 bytes in all."""
    def __init__(r, key): r.key, r.seen = key, set()
    def tag(r, words, index): return siphash(r.key, crc_body([index, *words]))
    def open(r, lanes, index, tag):
        words = frame_words(rs_correct(lanes))
        if words is None or r.tag(words, index) != tag or index in r.seen: return None
        r.seen.add(index); return words


def test_sealed(R, full, seeds):
    key = bytes(range(16))
    R.check("Published SipHash test value", int(siphash(key, bytes(range(15))) == 0xA129CA6149BE45E5), 1)
    gw = [pack("einstein-tile", dict(form_id=15, core=i << 16 | 0xFFFF)) for i in range(8)]
    R.check("Reference sealed frame reproduced bit for bit", int(b"".join(seal_frame(key, 9, gw, 70001)).hex().upper() == GOLDEN_FRAME), 1)
    for t in range(1, 8):
        n = ((20, 20, 20, 10, 5, 3, 1) if full else (3, 3, 3, 2, 1, 1, 1))[t - 1]; a, b, c, wrong = [], [], [], 0
        for s in range(seeds):
            rng = Rng("sealed", t, s)
            for i in range(n):
                words = [random_word(rng, "einstein-tile")[0] for _ in range(8)]; idx = rng.u32(); hit = rng.a
                got = Receiver(key, idx).open(spoil(rng, seal_frame(key, 9, words, idx), t)); a.append(int(got is not None and got[0] == words)); wrong += got is not None and got[0] != words
                rng.a = hit; plain = spoil(rng, rs_encode([lane(w) for w in seal(9, words, idx)]), t); c.append(int(frame_words(rs_correct(plain)) == words))
                o = OutsideTag(key); b.append(int(o.open(plain, idx, o.tag(words, idx)) == words))       # its tag and number arrive undamaged
        if t < 7: R.check("%d corrupted lanes repaired" % t, sum(a), len(a)); R.compare("%d corrupted lanes: words recovered" % t, {"Sealed frame": a, "Tag outside the frame": b, "Frame without a key": c})
        else: R.check("7 corrupted lanes give wrong data", wrong, len(a), 0)
    n = 200 if full else 20; forged, oforged, plain, again, oagain, pagain, other = [], [], [], [], [], [], 0
    for s in range(seeds):
        rng = Rng("sealed", "attack", s)
        for _ in range(n):
            words = [random_word(rng, "einstein-tile")[0] for _ in range(8)]; idx = rng.u32(); F = seal_frame(key, 9, words, idx)
            fake = words[:]
            for i in rng.sample(8, 1 + rng.below(3)): fake[i] = random_word(rng, "einstein-tile")[0]
            got = Receiver(key, idx).open(rs_encode([F[0], *map(lane, fake), F[9]])); forged.append(int(got is None or got[0] == words))
            false = rs_encode([lane(w) for w in seal(9, fake, idx)]); plain.append(int(frame_words(rs_correct(false)) != fake))
            o = OutsideTag(key); true = rs_encode([lane(w) for w in seal(9, words, idx)]); g = o.tag(words, idx); oforged.append(int(o.open(false, idx, g) is None)); o.open(true, idx, g); oagain.append(int(o.open(true, idx, g) is None))
            r = Receiver(key, idx); r.open(F); again.append(int(r.open(F) is None)); pagain.append(0)     # nothing in a plain frame marks it as a repeat
            other += Receiver(key, idx).open(seal_frame(bytes(rng.below(256) for _ in range(16)), 9, words, idx)) is None
    N = len(forged)
    R.check("Altered frames are refused or restored", sum(forged), N); R.check("Replayed frames are refused", sum(again), N); R.check("Frames sealed with another key are refused", other, N)
    R.compare("Altered by an attacker: false data kept out", {"Sealed frame": forged, "Tag outside the frame": oforged, "Frame without a key": plain})
    R.compare("Replayed: repeat kept out", {"Sealed frame": again, "Tag outside the frame": oagain, "Frame without a key": pagain})
    R.size("Bytes to send 8 words", {"Sealed frame": 128, "Tag outside the frame": 140, "Frame without a key": 128})
    rng = Rng("sealed", "time"); words = [random_word(rng, "einstein-tile")[0] for _ in range(8)]; F = seal_frame(key, 9, words, 5); b3 = spoil(rng, F, 3); b7 = spoil(rng, F, 7); E = rs_encode([lane(w) for w in seal(9, words, 5)])
    R.speed("Build one frame", {"Sealed frame": lambda: seal_frame(key, 9, words, 5), "Frame without a key": lambda: rs_encode([lane(w) for w in seal(9, words, 5)])})
    R.speed("Open an undamaged frame", {"Sealed frame": lambda: Receiver(key, 5).open(F), "Frame without a key": lambda: frame_words(rs_correct(E))})
    R.speed("Repair 3 corrupted lanes", {"Sealed frame": lambda: Receiver(key, 5).open(b3)})
    R.speed("Give up on an unrepairable frame", {"Sealed frame": lambda: Receiver(key, 5).open(b7)})


# ------------------------------------------------------------------ hypervectors: same bits as benchmarks/hdc_benchmark.py
GOLD = 0x9E3779B97F4A7C15
def mix(x):
    x = (x ^ x >> 30) * 0xBF58476D1CE4E5B9 & M64; x = (x ^ x >> 27) * 0x94D049BB133111EB & M64; return x ^ x >> 31


_atoms = {}
def atom(tile, dim):
    """The hypervector a 64-bit tile names. Any machine rebuilds it from the 8 bytes."""
    k = (tile, dim)
    if k not in _atoms:
        s = mix(tile); _atoms[k] = int.from_bytes(b"".join(mix(s + j * GOLD & M64).to_bytes(8, "little") for j in range(1, dim // 64 + 1)), "little")
    return _atoms[k]


symbol = lambda core: pack("einstein-tile", dict(form_id=15, core=core))
role_tile = lambda r: symbol(r << 16 | 0xFFFF)
value_tile = lambda v: symbol(0xFFFF << 16 | v)
TIE = 0                                                                     # the all-zero tile settles exact ties


class Tally:
    """One counter per bit position, kept as bit planes. Adding then removing a vector leaves no trace."""
    def __init__(s, dim): s.dim, s.p, s.n = dim, [], 0
    def add(s, v, shift=0):
        p, i = s.p, shift
        while v:
            while i >= len(p): p.append(0)
            q = p[i]; p[i] = q ^ v; v &= q; i += 1
        s.n += 1 << shift
    def remove(s, v):
        p, i = s.p, 0
        while v: q = p[i]; p[i] = q ^ v; v &= ~q; i += 1
        s.n -= 1
    def majority(s):
        half, gt, eq = s.n >> 1, 0, (1 << s.dim) - 1
        for i in range(max(len(s.p), half.bit_length()) - 1, -1, -1):
            q = s.p[i] if i < len(s.p) else 0
            if half >> i & 1: eq &= q
            else: gt |= eq & q; eq &= ~q
        return gt if s.n & 1 else gt | eq & atom(TIE, s.dim)
    def same(s, o):
        n = max(len(s.p), len(o.p)); z = lambda p: p + [0] * (n - len(p)); return s.n == o.n and z(s.p) == z(o.p)


class Facts:
    """Role-value facts as hypervectors."""
    def __init__(h, dim): h.dim, h.mask, h.b = dim, (1 << dim) - 1, {}
    def fact(h, r, v):
        k = r * 16 + v
        if k not in h.b: h.b[k] = atom(role_tile(r), h.dim) ^ atom(value_tile(v), h.dim) ^ h.mask
        return h.b[k]
    def tally(h, facts, t=None):
        t = t or Tally(h.dim)
        for r, v in facts: t.add(h.fact(r, v))
        return t
    def encode(h, facts): return h.tally(facts).majority()


def closest(lib, q):
    best = k = -1
    for i, p in enumerate(lib):
        d = (p ^ q).bit_count()
        if k < 0 or d < best: best, k = d, i
    return k


class Votes:
    """The conventional table: for each fact, the situations that contain it."""
    def __init__(t): t.n, t.at = 0, {}
    def add(t, facts):
        for r, v in facts: t.at.setdefault(r * 16 + v, []).append(t.n)
        t.n += 1
    def score(t, facts):
        s = [0] * t.n
        for r, v in facts:
            for k in t.at.get(r * 16 + v, ()): s[k] += 1
        return s


def first_max(s): return s.index(max(s))


FIELDS, FAMILIES, VARIANTS = 32, 50, 10
def make_world(rng, families, fields, changed):
    """Families of ten near copies: each differs from a shared pattern in at most `changed` facts."""
    out = []
    for _ in range(families):
        base = [rng.below(16) for _ in range(fields)]
        for _ in range(VARIANTS):
            v = base[:]
            for i in rng.sample(fields, changed): v[i] = rng.below(16)
            out.append(v)
    return out


def report(rng, v, drop, false):
    """Hide drop% of the facts, then replace false% of the rest with wrong values. Nothing marks which are false."""
    n = len(v); gone = (n * drop + 50) // 100; bad = ((n - gone) * false + 50) // 100; order = rng.sample(n, n); out = []
    for k in range(gone, n):
        i = order[k]; out.append((i, (v[i] + 1 + rng.below(15)) % 16 if k < gone + bad else v[i]))
    return out


all_facts = lambda v: list(enumerate(v))


def library(seed, tag, extra=0):
    rng = Rng(tag, seed); W = make_world(rng, FAMILIES + extra, FIELDS, 8); return rng, W


def test_recognise(R, full, seeds):
    n = 400 if full else 50; rows = {c: dict(hv=[], table=[], small=[], rule=[]) for c in ((0, 0), (50, 0), (50, 20), (75, 20))}; H, h = Facts(8192), Facts(1024)
    for s in range(seeds):
        rng, W = library(s, "recognise"); P = [H.encode(all_facts(v)) for v in W]; p = [h.encode(all_facts(v)) for v in W]; T = Votes()
        for v in W: T.add(all_facts(v))
        for (drop, false), r in rows.items():
            for _ in range(n):
                y = rng.below(len(W)); q = report(rng, W[y], drop, false); v = T.score(q)
                r["hv"].append(int(closest(P, H.encode(q)) == y)); r["small"].append(int(closest(p, h.encode(q)) == y)); r["table"].append(int(first_max(v) == y))
                r["rule"].append(int(v[y] == len(q) and v.count(len(q)) == 1))
    r = rows[50, 20]; N = len(r["hv"])
    R.check("Right 95% of the time with half missing and 20% of the rest false", sum(r["hv"]), N, 95)
    R.check("Right 90% of the time in the same case with 1,024 bits", sum(r["small"]), N, 90)
    for (drop, false), r in rows.items():
        R.compare("%d%% missing, %d%% of the rest false" % (drop, false), {"Hypervector, 8,192 bits": r["hv"], "Fact table": r["table"], "Hypervector, 1,024 bits": r["small"], "Exact-match rule": r["rule"]})
    R.size("Bytes to store 500 situations", {"Hypervector, 8,192 bits": 512000, "Fact table": 16000, "Hypervector, 1,024 bits": 64000})
    q = report(Rng("recognise", "time"), W[7], 50, 20)
    R.speed("Recognise one report", {"Hypervector, 8,192 bits": lambda: closest(P, H.encode(q)), "Fact table": lambda: first_max(T.score(q)), "Hypervector, 1,024 bits": lambda: closest(p, h.encode(q))})


def test_learn(R, full, seeds):
    n = 200 if full else 30; H = Facts(8192); kept = tot = 0; new, old = dict(hv=[], t=[]), dict(hv=[], t=[])
    for s in range(seeds):
        rng, W = library(s, "learn", 1); K = FAMILIES * VARIANTS; P = [H.encode(all_facts(v)) for v in W[:K]]; before = P[:]; T = Votes()
        for v in W[:K]: T.add(all_facts(v))
        for v in W[K:]: P.append(H.encode(all_facts(v))); T.add(all_facts(v))
        kept += sum(a == b for a, b in zip(before, P)); tot += K
        for out, lo, span in ((new, K, 10), (old, 0, K)):
            for _ in range(n):
                y = lo + rng.below(span); q = report(rng, W[y], 25, 10); out["hv"].append(int(closest(P, H.encode(q)) == y)); out["t"].append(int(first_max(T.score(q)) == y))
    R.check("Stored vectors unchanged by the additions", kept, tot)
    R.check("New situations recognised 95% of the time", sum(new["hv"]), len(new["hv"]), 95); R.check("Old situations still recognised 95% of the time", sum(old["hv"]), len(old["hv"]), 95)
    R.compare("New situations recognised", {"Hypervector": new["hv"], "Fact table": new["t"]}); R.compare("Old situations recognised", {"Hypervector": old["hv"], "Fact table": old["t"]})
    f = all_facts(W[3])
    R.speed("Add one situation", {"Hypervector": lambda: H.encode(f), "Fact table": lambda: Votes().add(f)})
    R.speed("Rebuild the whole library", {"Hypervector": lambda: [H.encode(all_facts(v)) for v in W]})


def test_replan(R, full, seeds):
    n = 200 if full else 30; H = Facts(8192); clean = 0; before, after, tie = (dict(hv=[], t=[]) for _ in range(3))
    for s in range(seeds):
        rng, W = library(s, "replan"); K = len(W); P = [H.encode(all_facts(v)) for v in W]; T = Votes(); coa = [rng.below(40) for _ in W]
        for v in W: T.add(all_facts(v))
        for _ in range(n):
            y, z = rng.sample(K, 2); good = [(r, W[y][r]) for _ in range(3) for r in rng.sample(FIELDS, 6)]; bad = [(r, W[z][r]) for r in rng.sample(FIELDS, 16)]
            t = H.tally(good + bad); before["hv"].append(int(coa[closest(P, t.majority())] == coa[y])); before["t"].append(int(coa[first_max(T.score(good + bad))] == coa[y]))
            for f in bad: t.remove(H.fact(*f))
            clean += t.same(H.tally(good)); after["hv"].append(int(coa[closest(P, t.majority())] == coa[y])); after["t"].append(int(coa[first_max(T.score(good))] == coa[y]))
            z = y // VARIANTS * VARIANTS + rng.below(VARIANTS); z = z if z != y else z ^ 1                    # a near copy of the true situation
            q = all_facts(W[y]) + [(r, v) for r, v in enumerate(W[z]) if v != W[y][r]]
            if W[y] != W[z]: tie["hv"].append(int(closest(P, H.encode(q)) == y)); tie["t"].append(int(first_max(T.score(q)) == y))
    N = seeds * n
    R.check("Withdrawal leaves no trace of the false source", clean, N); R.check("Right course of action 99% of the time after withdrawal", sum(after["hv"]), N, 99)
    for label, r in (("False source still trusted", before), ("False source withdrawn", after), ("Evidence fits two situations equally", tie)): R.compare(label, {"Hypervector": r["hv"], "Fact table": r["t"]})
    t = H.tally(good + bad)
    def undo():
        for f in bad: t.remove(H.fact(*f))
        k = closest(P, t.majority())
        for f in bad: t.add(H.fact(*f))
        return k
    R.speed("Withdraw the source and pick again", {"Hypervector": undo, "Fact table": lambda: first_max(T.score(good))})


# ------------------------------------------------------------------ multi-step plans: same encoding as benchmarks/plan_benchmark.py
ACTIONS, TYPES, STEPS, PLAN_DIM = 30, 6, 16, 8192
class Plan:
    """a: action per step, s: asset per step, t: type per asset, E: depends-on, B: comes-before, S: same asset"""
    def __init__(p, a, s, t, E, B=None):
        n = len(a); p.a, p.s, p.t, p.n = a, s, t, n; p.ty = [t[x] for x in s]
        if B is None:
            B = [r[:] for r in E]
            for k in range(n):
                for i in range(n):
                    if B[i][k]:
                        for j in range(n): B[i][j] |= B[k][j]
        S = [[int(i != j and s[i] == s[j]) for j in range(n)] for i in range(n)]; p.M = (E, B, S)
        p.out = [[[j for j in range(n) if M[i][j]] for i in range(n)] for M in p.M]; p.inn = [[[i for i in range(n) if M[i][j]] for j in range(n)] for M in p.M]


def random_step_deps(rng, E, j):
    for i in range(len(E)): E[i][j] = 0
    for i in rng.sample(j, min(j, 1 + rng.below(2))): E[i][j] = 1


def plan_library(rng):
    lib = []
    for _ in range(60):
        n = STEPS; m = n // 3; a = [rng.below(ACTIONS) for _ in range(n)]; t = [rng.below(TYPES) for _ in range(m)]; s = [rng.below(m) for _ in range(n)]; base = [[0] * n for _ in range(n)]
        for j in range(1, n): random_step_deps(rng, base, j)
        for _ in range(5):
            E = [r[:] for r in base]
            for j in rng.sample(n - 1, 5): random_step_deps(rng, E, j + 1)
            lib.append(Plan(a, s, t, E))
    return lib


def observe(rng, p, drop, false):
    """Shuffle steps, rename assets, lose steps, then falsify actions and dependencies."""
    m = p.n - (p.n * drop + 50) // 100; keep = rng.sample(p.n, m); a = [p.a[i] for i in keep]; E, B = ([[M[i][j] for j in keep] for i in keep] for M in p.M[:2])
    bad = (m * false + 50) // 100
    for i in rng.sample(m, bad): a[i] = (a[i] + 1 + rng.below(ACTIONS - 1)) % ACTIONS
    e = [(i, j) for i in range(m) for j in range(m) if E[i][j]]
    for k in rng.sample(len(e), (len(e) * false + 50) // 100):
        i, j = e[k]; E[i][j] = B[i][j] = 0; x, y = rng.below(m), rng.below(m)
        if x != y: E[x][y] = B[x][y] = 1
    used = sorted({p.s[i] for i in keep}); names = rng.sample(len(used), len(used))
    t = [0] * len(used)
    for u, k in zip(used, names): t[k] = p.t[u]
    return Plan(a, [names[used.index(p.s[i])] for i in keep], t, E, B)


def plan_vector(p):
    """One vector per plan: each step, plus bound pairs for dependency (x4), order (x2) and shared asset (x1)."""
    D = PLAN_DIM; mask = (1 << D) - 1; A = lambda g, i: atom(symbol(g << 16 | i), D); T = Tally(D); X = []
    for a, t in zip(p.a, p.ty):
        x, y = A(1, a), A(2, t); z = x ^ y ^ mask; X.append(x & y | y & z | x & z)      # a wrong action still leaves partial similarity
    roll = [(x << 1 | x >> D - 1) & mask for x in X]
    for i, x in enumerate(X): T.add(x)
    for m, shift in ((0, 2), (1, 1), (2, 0)):
        r = A(3, m)
        for i in range(p.n):
            for j in p.out[m][i]: T.add(r ^ X[i] ^ roll[j], shift)
    return T.majority()


class PlanTable:
    """Weighted fact counts compared by cosine. flat=True counts steps only."""
    def __init__(h, flat): h.flat = flat
    def feats(h, p):
        L = ACTIONS * TYPES; f = {}; lab = [a * TYPES + t for a, t in zip(p.a, p.ty)]
        def add(i, w): f[i] = f.get(i, 0) + w
        for i in range(p.n): add(lab[i], 1); add(L + p.a[i], 1); add(L + ACTIONS + p.ty[i], 1)
        if not h.flat:
            b = 1000
            for m, w in enumerate((3, 2, 1)):
                for i in range(p.n):
                    for j in p.out[m][i]: add(b + lab[i] * L + lab[j], w); add(b + L * L + p.a[i] * ACTIONS + p.a[j], w)
                b += L * L + ACTIONS * ACTIONS
        n = 0
        for w in f.values(): n += w * w
        return f, math.sqrt(n)
    def fit(h, lib):
        h.K, h.at, h.cells = len(lib), {}, 0
        for k, p in enumerate(lib):
            f, n = h.feats(p); h.cells += len(f)
            for i, w in f.items(): h.at.setdefault(i, []).append((k, w / n))
        h.idf = {i: math.floor(math.log((h.K + 1) / len(v)) * 1e6 + .5) / 1e6 for i, v in h.at.items()}       # rarer facts count for more
        return h
    def score(h, q):
        f, n = h.feats(q); s = [0.0] * h.K
        for i, w in f.items():
            if i in h.at:
                c = w / n * h.idf[i]
                for k, v in h.at[i]: s[k] += v * c
        return [math.floor(x * 1e9 + .5) for x in s]


def assign(cost):
    """Hungarian algorithm: the column for each row that minimises the total. Rows must not outnumber columns."""
    n, m = len(cost), len(cost[0]); u, v, p, way = [0.0] * (n + 1), [0.0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i; j0 = 0; low = [1e18] * (m + 1); used = [False] * (m + 1)
        while True:
            used[j0] = True; i0 = p[j0]; d = 1e18; j1 = 0; row = cost[i0 - 1]
            for j in range(1, m + 1):
                if not used[j]:
                    c = row[j - 1] - u[i0] - v[j]
                    if c < low[j]: low[j] = c; way[j] = j0
                    if low[j] < d: d = low[j]; j1 = j
            for j in range(m + 1):
                if used[j]: u[p[j]] += d; v[j] -= d
                else: low[j] -= d
            j0 = j1
            if not p[j0]: break
        while j0: p[j0] = p[way[j0]]; j0 = way[j0]
    out = [0] * n
    for j in range(1, m + 1):
        if p[j]: out[p[j] - 1] = j - 1
    return out


def align(q, p):
    """Exact graph check: match steps by label and by what surrounds them, then count what really lines up."""
    n, m = q.n, p.n; s0 = [[(1.0 if q.a[i] == p.a[j] else 0.0) + (.5 if q.ty[i] == p.ty[j] else 0.0) for j in range(m)] for i in range(n)]; s = s0
    for _ in range(2):
        u = [[0.0] * m for _ in range(n)]
        for k in range(3):
            for Q, L in ((q.out[k], p.out[k]), (q.inn[k], p.inn[k])):
                for i in range(n):
                    if not Q[i]: continue
                    ms = [0.0] * m
                    for x in Q[i]:
                        r = s[x]
                        for j in range(m): ms[j] += r[j]
                    ui = u[i]; d = len(Q[i])
                    for j in range(m):
                        if L[j]:
                            c = 0.0
                            for y in L[j]: c += ms[y]
                            ui[j] += c / d / len(L[j]) * 2
        s = [[s0[i][j] + .5 * u[i][j] for j in range(m)] for i in range(n)]
    c = assign([[-x for x in r] for r in s]); tot = 0.0
    for i in range(n): tot += s0[i][c[i]]
    for k, w in enumerate((2, .5, .5)):
        for i in range(n):
            for j in q.out[k][i]: tot += w * p.M[k][c[i]][c[j]]
    return tot


def shortlist(scores, q, lib, cache):
    best = k = None
    for i in sorted(sorted(range(len(lib)), key=lambda i: -scores[i])[:15]):
        if i not in cache: cache[i] = align(q, lib[i])
        if best is None or cache[i] > best: best, k = cache[i], i
    return k


def test_plans(R, full, seeds):
    n = 100 if full else 8; names = ("Shortlist + graph check", "Structured table", "Hypervector alone", "Steps-only table", "Table shortlist + graph check"); rows = {c: {m: [] for m in names} for c in ((0, 0), (25, 10), (50, 10))}
    top = tot = 0
    for s in range(seeds):
        rng = Rng("plans", s); lib = plan_library(rng); P = [plan_vector(p) for p in lib]; T = PlanTable(False).fit(lib); F = PlanTable(True).fit(lib)
        for (drop, false), r in rows.items():
            for _ in range(n if drop else 5):
                y = rng.below(len(lib)); q = observe(rng, lib[y], drop, false); v = plan_vector(q); hv = [-(v ^ p).bit_count() for p in P]; t = T.score(q); cache = {}
                tot += 1; top += y in sorted(range(len(lib)), key=lambda i: -hv[i])[:15]
                for m, k in zip(names, (shortlist(hv, q, lib, cache), first_max(t), first_max(hv), first_max(F.score(q)), shortlist(t, q, lib, cache))): r[m].append(int(k == y))
    R.check("Complete, true reports find their plan", sum(rows[0, 0][names[0]]), len(rows[0, 0][names[0]]))
    R.check("The right plan is in the shortlist of 15 95% of the time", top, tot, 95)
    for (drop, false), r in rows.items():
        if drop: R.compare("%d%% of steps missing, %d%% false" % (drop, false), r)
    R.size("Bytes to store 300 plans", {"Hypervector alone": 300 * PLAN_DIM // 8, "Structured table": T.cells * 5})
    R.speed("Find one plan", {"Shortlist + graph check": lambda: shortlist([-(x ^ p).bit_count() for x in [plan_vector(q)] for p in P], q, lib, {}), "Structured table": lambda: first_max(T.score(q)), "Hypervector alone": lambda: closest(P, plan_vector(q))})


# ------------------------------------------------------------------ sharing between four cells
def test_sharing(R, full, seeds):
    n, F, ROLES, D = 100 if full else 15, 256, 4096, 16384; H = Facts(D); names = ("Hypervector slice", "2-byte fact codes", "8-byte tiles")
    for near in (False, True):
        rows = {B: {m: [] for m in names} for B in (32, 128)}
        for s in range(seeds):
            rng = Rng("sharing", int(near), s); R_ = [rng.sample(ROLES, F) for _ in range(FAMILIES)]; W = make_world(rng, FAMILIES, F, 8 if near else 64)
            lib = [[(R_[k // VARIANTS][i], v) for i, v in enumerate(w)] for k, w in enumerate(W)]; P = [H.encode(f) for f in lib]; T = Votes(); H.b = {}
            for f in lib: T.add(f)
            for B, r in rows.items():
                for _ in range(n):
                    y = rng.below(len(W)); two, eight, far = [], [], [0] * len(W); roles = R_[y // VARIANTS]
                    for c in range(4):
                        q = [(roles[i], v) for i, v in report(rng, W[y], 50, 20)]; got = [rng.below(10) >= 3 for _ in range(B // 8)]; q = [q[i] for i in rng.sample(len(q), len(q))]
                        two += [f for i, f in enumerate(q[:B // 2]) if got[i // 4]]; eight += [f for i, f in enumerate(q[:B // 8]) if got[i]]
                        mask = 0
                        for i, g in enumerate(got):
                            if g: mask |= M64 << 64 * (c * B // 8 + i)
                        sent = H.encode(q) & mask
                        for k, p in enumerate(P): far[k] -= ((p ^ sent) & mask).bit_count()
                    for m, v in zip(names, (far, T.score(two), T.score(eight))): r[m].append(int(first_max(v) == y))
        kind = "near copies differ in 8 facts" if near else "near copies differ in 64 facts"
        if not near: R.check("32 bytes per cell is enough 95% of the time when situations differ clearly", sum(rows[32][names[0]]), len(rows[32][names[0]]), 95)
        for B, r in rows.items(): R.compare("%d bytes per cell, %s" % (B, kind), r)


# ------------------------------------------------------------------ quaternion update log
def qmul(a, b):
    return (a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
            a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0])


def lowest(q):
    """An exact rotation as four whole numbers in lowest terms, with the first nonzero one positive."""
    g = math.gcd(*q); g = -g if next(x for x in q if x) < 0 else g; return tuple(x // g for x in q)


step = lambda d, q: lowest(qmul(d, q))
back = lambda q: (q[0], -q[1], -q[2], -q[3])


def random_turn(rng):
    while True:
        q = tuple(rng.below(7) - 3 for _ in range(4))
        if any(q[1:]): return lowest(q)


def quantise(q):
    """32 bits: which part is largest, then the other three at 10 bits each. Only + - * / and square root, so every machine agrees."""
    n = math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]); v = [x / n for x in q]; big = 0
    for i in (1, 2, 3):
        if abs(v[i]) > abs(v[big]): big = i
    if v[big] < 0: v = [-x for x in v]
    code = big
    for i in range(4):
        if i != big: code = code << 10 | max(0, min(1023, math.floor((v[i] * 1.4142135623730951 + 1) / 2 * 1023 + .5)))
    return code


def restore(code):
    big = code >> 30; v = [0.0] * 4; s = 0.0; k = 20
    for i in range(4):
        if i != big: x = ((code >> k & 1023) / 1023 * 2 - 1) / 1.4142135623730951; v[i] = x; s += x * x; k -= 10
    v[big] = math.sqrt(max(0.0, 1 - s)); return v


def hash_log(log):
    h = b""
    for d in log: h = hashlib.sha256(h + ",".join(map(str, d)).encode()).digest()
    return h


def test_delta(R, full, seeds):
    chains, N = 20 if full else 3, 120; blocks = btot = gone = agree = swaps = drift = 0; ends = []; seen, hashed = [], []; bits = 0
    for s in range(seeds):
        rng = Rng("delta", s)
        for _ in range(chains):
            log = [random_turn(rng) for _ in range(N)]; st = [(1, 0, 0, 0)]
            for d in log: st.append(step(d, st[-1]))
            bits = max(bits, max(abs(x).bit_length() for x in st[-1]))
            for b in range(0, N, 10):
                x = (1, 0, 0, 0)
                for d in log[b:b + 10]: x = step(d, x)
                btot += 1; blocks += x == step(st[b + 10], back(st[b]))
            j = rng.below(N - 2) + 1; x = (1, 0, 0, 0)
            for i, d in enumerate(log):
                if i != j: x = step(d, x)
            p = st[j]; gone += x == step(step(step(st[N], back(p)), back(log[j])), p)
            a, b = log[j], log[j + 1]; swaps += step(b, a) != step(a, b)
            e = random_turn(rng); edit = log[:]; edit[j] = step(e, a); edit[j + 1] = step(b, back(e)); x = (1, 0, 0, 0)        # changes two updates, same end state
            for d in edit: x = step(d, x)
            if edit != log: seen.append(int(x != st[N])); hashed.append(int(hash_log(edit) != hash_log(log)))
            turns = [quantise(random_turn(rng)) for _ in range(720)]; c = quantise((1, 0, 0, 0)); mid = None; loose = (1.0, 0.0, 0.0, 0.0)
            for i, t in enumerate(turns):
                if i == 360: mid = c
                c = quantise(qmul(restore(t), restore(c))); loose = qmul(restore(t), loose); z = math.sqrt(loose[0] * loose[0] + loose[1] * loose[1] + loose[2] * loose[2] + loose[3] * loose[3]); loose = tuple(x / z for x in loose)
            for t in turns[360:]: mid = quantise(qmul(restore(t), restore(mid)))
            agree += mid == c; drift += quantise(loose) != c; ends.append("%08X" % c)
    M = seeds * chains
    R.check("Blocks of ten updates summarise exactly", blocks, btot); R.check("One update removed from the middle exactly", gone, M)
    R.check("A copy that joins halfway ends in the same 32-bit state", agree, M)
    R.compare("History edited to keep the end state: edit noticed", {"Quaternion log": seen, "SHA-256 hash chain": hashed})
    R.note("Random neighbouring updates whose order changes the result, of %d" % M, swaps)
    R.note("Chains where rounding only at the end gives a different state, of %d" % M, drift)
    R.note("Largest number in an exact state after %d updates, in bits" % N, bits); R.note("Fingerprint of all 32-bit end states", hashlib.sha256("".join(ends).encode()).hexdigest()[:16])
    R.size("Bytes for the current state, 32-bit version", {"Quaternion log": 4, "SHA-256 hash chain": 32})
    def replay():
        x = (1, 0, 0, 0)
        for i, d in enumerate(log):
            if i != j: x = step(d, x)
    R.speed("Remove one update from the middle of %d" % N, {"Quaternion log": lambda: step(step(step(st[N], back(p)), back(log[j])), p), "Replaying the rest": replay, "SHA-256 hash chain": lambda: hash_log(log[:j] + log[j + 1:])})


# ------------------------------------------------------------------ magic square and Triple Quad Formula
def magic_square():
    A, B = (11, 1, 4, 9, 3, 5), (5, 11, 3, 1, 9, 4)
    return [1 + 12 * (A[r % 6] if c < 6 else 11 - A[r % 6]) + (B[c % 6] if r < 6 else 11 - B[c % 6]) for r in range(12) for c in range(12)]


def bad_lines(g):
    """Which rows, columns and broken diagonals no longer add up to 870."""
    s = [0] * 48
    for r in range(12):
        for c in range(12): v = g[r * 12 + c]; s[r] += v; s[12 + c] += v; s[24 + (c - r) % 12] += v; s[36 + (c + r) % 12] += v
    return [i for i, v in enumerate(s) if v != 870]


def row_col_sums(g): return [sum(g[r * 12:r * 12 + 12]) for r in range(12)] + [sum(g[c::12]) for c in range(12)]


def locate(g):
    b = bad_lines(g)
    if len(b) != 4 or not (b[0] < 12 <= b[1] < 24 <= b[2] < 36 <= b[3]): return -1
    r, c = b[0], b[1] - 12; return r * 12 + c if b[2] == 24 + (c - r) % 12 and b[3] == 36 + (c + r) % 12 else -1


quad = lambda p, q: sum((a - b) ** 2 for a, b in zip(p, q))
def tqf(p, q, r): a, b, c = quad(q, r), quad(p, r), quad(p, q); return (a + b + c) ** 2 - 2 * (a * a + b * b + c * c)


def test_integrity(R, full, seeds):
    G = magic_square(); crc = lambda g: zlib.crc32(struct.pack(">144h", *g)); c0 = crc(G); rc = row_col_sums(G)
    R.check("All 48 lines add up to 870, using 1 to 144 once", int(not bad_lines(G) and sorted(G) == list(range(1, 145))), 1)
    n = 500 if full else 50; one, sums, two, crc2, hid, crc3 = [], [], [], [], [], []; line = off = slide = tot = offs = 0
    for s in range(seeds):
        rng = Rng("integrity", s)
        for cell in range(144): g = G[:]; g[cell] += 1 + rng.below(1000); one.append(int(locate(g) == cell)); d = [i for i, (x, y) in enumerate(zip(row_col_sums(g), rc)) if x != y]; sums.append(int(len(d) == 2 and d[0] * 12 + d[1] - 12 == cell))
        for _ in range(n):
            g = G[:]
            for cell in rng.sample(144, 2): g[cell] += 1 + rng.below(1000)
            two.append(int(bool(bad_lines(g)))); crc2.append(int(crc(g) != c0))
            k = 1 + rng.below(50); a, b = rng.below(2), rng.below(4); g = [v + k * (1 - 2 * ((i // 12 + a) % 2)) * (1 - 2 * ((i % 12 + b) // 2 % 2)) for i, v in enumerate(G)]
            hid.append(int(bool(bad_lines(g)))); crc3.append(int(crc(g) != c0))
            p, q, r = ([rng.below(101) - 50 for _ in range(3)] for _ in range(3)); t = 2 + rng.below(4); on = lambda t: [x + t * (y - x) for x, y in zip(p, q)]; tot += 1
            line += tqf(p, q, on(t)) == 0; slide += tqf(p, q, on(t + 1)) != 0; u, v = ([b - a for a, b in zip(p, x)] for x in (q, r))
            if u[1] * v[2] != u[2] * v[1] or u[2] * v[0] != u[0] * v[2] or u[0] * v[1] != u[1] * v[0]: offs += 1; off += tqf(p, q, r) != 0
    R.check("One altered cell is located exactly", sum(one), len(one)); R.check("Two altered cells are noticed", sum(two), len(two))
    R.check("Formula gives zero for points on a line", line, tot); R.check("Formula is nonzero for points off a line", off, offs)
    R.compare("One altered cell: pinpointed", {"Magic square": one, "Stored row and column sums": sums}); R.compare("Two altered cells: noticed", {"Magic square": two, "CRC-32": crc2})
    R.compare("Edit designed to keep every sum: noticed", {"Magic square": hid, "CRC-32": crc3})
    R.note("Points moved along the line that the formula notices, of %d" % tot, slide)
    R.speed("Check 144 numbers", {"Magic square": lambda: bad_lines(G), "CRC-32": lambda: crc(G)})


# ------------------------------------------------------------------ Markov pump
def long_run(K):
    """Stationary distribution by state reduction (GTH), which never subtracts and so stays accurate."""
    n = len(K); A = [r[:] for r in K]
    for k in range(n - 1, 0, -1):
        s = 0.0
        for j in range(k): s += A[k][j]
        for i in range(k): A[i][k] /= s
        for i in range(k):
            for j in range(k): A[i][j] += A[i][k] * A[k][j]
    p = [1.0] + [0.0] * (n - 1); tot = 1.0
    for k in range(1, n):
        for i in range(k): p[k] += p[i] * A[i][k]
        tot += p[k]
    return [x / tot for x in p]


def random_process(rng, pumped, side=30):
    n = 12; K = [[0.0] * n for _ in range(n)]; keep = []
    for i in range(n):
        for j in range(n):
            x, y = rng.unit(), rng.unit()
            if y < side / 100 and i != j and pumped: K[i][j] = x
    for i in range(n):
        j = (i + 1) % n; f = .05 + .25 * rng.unit(); r = .135 + .77 * rng.unit() if pumped else 1.0; K[i][j] = f; K[j][i] = f * r; keep.append(r)
    for i in range(n):
        s = 0.0
        for j in range(n): s += K[i][j]
        if s > .95:
            for j in range(n): K[i][j] *= .95 / s
    return K, keep


def flow(K, p):
    f = 0.0
    for i in range(12): j = (i + 1) % 12; f += p[i] * K[i][j] - p[j] * K[j][i]
    return f


def test_pump(R, full, seeds):
    n = 800 if full else 100; held = broke = fwd = still = 0
    for s in range(seeds):
        rng = Rng("pump", s)
        for t in range(n):
            K, r = random_process(rng, True, 30 if t % 2 else 5); p = long_run(K); f = flow(K, p); c = all(p[i] > p[(i + 1) % 12] * r[i] for i in range(12)); held += c; broke += c and not f > 0; fwd += f > 0
            K, _ = random_process(rng, False); still += abs(flow(K, long_run(K))) < 1e-12
    R.check("Condition held but flow was not forward", broke, held, 0); R.check("No suppression gives no net flow", still, seeds * n)
    R.note("Processes that met the theorem's condition, of %d" % (seeds * n), held); R.note("Processes with forward flow, of %d" % (seeds * n), fwd)
    K, _ = random_process(Rng("pump", "time"), True); R.speed("Solve one process", {"Markov pump": lambda: flow(K, long_run(K))})


# ------------------------------------------------------------------ verdicts and reports
def sign_test(a, b):
    """Exact two-sided sign test on the trials where exactly one method was right."""
    n, k = a + b, min(a, b)
    if not n: return 1.0
    t = -n * math.log(2); s = 0.0
    for i in range(k + 1): s += math.exp(t); t += math.log((n - i) / (i + 1))
    return min(1.0, 2 * s)


def verdict(row):
    """The system against the alternative: ahead, behind, or no clear difference."""
    _, _, only, other = row[2][1]; return "no clear difference" if sign_test(only, other) >= .01 else "ahead" if only > other else "behind"


def passed(c): _, got, of, need = c; return of > 0 and (got == 0 if need == 0 else got * 100 >= need * of)


def interval(k, n):
    z = 1.959964; p = k / n; d = 1 + z * z / n; m = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return 100 * max(0, m - h), 100 * min(1, m + h)


digest = lambda d: hashlib.sha256(json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()[:16]
def seconds(s): return "%.2f s" % s if s >= 1 else "%.2f ms" % (s * 1e3) if s >= 1e-3 else "%.1f µs" % (s * 1e6)


def run_one(id, profile):
    R = Record(); t = time.perf_counter(); globals()["test_" + id](R, profile == "full", SEEDS[profile])
    return dict(id=id, fingerprint=digest(R.data), **R.data, time=R.time, took=round(time.perf_counter() - t, 2))


def run(profile, only=None, say=lambda *_: None, jobs=1):
    specs, out = [s for s in SPEC if not only or s["id"] in only], []
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        work = [pool.submit(run_one, s["id"], profile) for s in specs] if jobs > 1 else []
        for i, s in enumerate(specs): r = work[i].result() if work else run_one(s["id"], profile); out.append(r); say(s, r)
    return dict(suite="hyper-cap benchmark suite", version=VERSION, profile=profile, engine="Python %s" % platform.python_version(),
                machine=cpu_name(), fingerprint=digest([[r["id"], r["fingerprint"]] for r in out]), results=out)


def cpu_name():
    try: return next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    except (OSError, StopIteration): return platform.processor() or platform.machine()


def tallies(r):
    v = [verdict(c) for c in r["compare"]]; return sum(map(passed, r["checks"])), len(r["checks"]), v.count("ahead"), v.count("no clear difference"), v.count("behind")


def markdown(D):
    S = {s["id"]: s for s in SPEC}; cell = lambda s: s.replace("|", "/")
    L = ["# Benchmark suite results", "", f"Profile: {D['profile']}, {SEEDS[D['profile']]} seeds. Fingerprint `{D['fingerprint']}`. {D['engine']}, {D['machine']}.", "",
         "Synthetic data. Times depend on the machine and are not part of the fingerprint.", "", "| System | Guarantees met | Ahead of the alternative | No clear difference | Behind | Alternative |", "|---|---|---|---|---|---|"]
    for r in D["results"]: p, n, a, e, b = tallies(r); L.append(f"| [{S[r['id']]['name']}](#{r['id']}) | {p} of {n} | {a} | {e} | {b} | {S[r['id']]['baseline']} |")
    for r in D["results"]:
        s = S[r["id"]]; L += ["", f"<a id=\"{r['id']}\"></a>", f"## {s['name']}", "", f"**{s['question']}**", "", s["method"], "", f"Alternative: {s['baseline']}. Fingerprint `{r['fingerprint']}`.", "", "| Guarantee | Result | Bar | |", "|---|---|---|---|"]
        for c in r["checks"]: L.append(f"| {cell(c[0])} | {c[1]:,} of {c[2]:,} | {'never' if c[3] == 0 else 'every time' if c[3] == 100 else 'at least %d%%' % c[3]} | {'pass' if passed(c) else 'FAIL'} |")
        for c in r["compare"]:
            if c is r["compare"][0]: L += ["", "| Comparison | Method | Correct | 95% interval | Verdict |", "|---|---|---|---|---|"]
            for i, (m, k, _, _) in enumerate(c[2]): lo, hi = interval(k, c[1]); L.append(f"| {cell(c[0]) if not i else ''} | {m} | {100 * k / c[1]:.1f}% ({k:,} of {c[1]:,}) | {lo:.1f} to {hi:.1f} | {verdict(c) if not i else ''} |")
        if r["sizes"] or r["time"]: L += ["", "| Cost | " + "Method | Value |", "|---|---|---|"]
        for label, rows in r["sizes"]: L += [f"| {label} | {m} | {v:,} bytes |" for m, v in rows]
        for label, rows in r["time"]: L += [f"| {label} | {m} | {seconds(v)} |" for m, v in rows]
        if r["info"]: L += [""] + [f"- {k}: {v:,}" if isinstance(v, int) else f"- {k}: `{v}`" for k, v in r["info"]]
        L += ["", "Limits: " + s["limits"]]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Tests each HYPER-CAP system against a conventional alternative."); ap.add_argument("--quick", action="store_true", help="a small smoke test")
    ap.add_argument("--only", help="comma-separated test ids"); ap.add_argument("--jobs", type=int, default=1, help="tests run side by side; 1 gives the steadiest times")
    ap.add_argument("--list", action="store_true"); ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")); a = ap.parse_args()
    if a.list:
        for s in SPEC: print(f"{s['id']:10} {s['name']}\n           {s['question']}\n           Against: {s['baseline']}\n")
        print("How results are judged"); [print("-", h) for h in HOW]; return
    only = a.only.split(",") if a.only else None; bad = set(only or ()) - {s["id"] for s in SPEC}
    if bad: ap.error("unknown test: " + ", ".join(sorted(bad)))
    def say(s, r):
        p, n, w, e, b = tallies(r); print(f"{'ok  ' if p == n else 'FAIL'} {s['name']:38} guarantees {p:>2} of {n:<2}  ahead {w}, no clear difference {e}, behind {b}   {r['took']:6.1f} s", flush=True)
        for c in r["checks"]:
            if not passed(c): print("       failed:", c[0], f"{c[1]} of {c[2]}")
    D = run("quick" if a.quick else "full", only, say, a.jobs); os.makedirs(a.out, exist_ok=True); name = os.path.join(a.out, D["profile"] + ("-partial" if only else ""))
    json.dump(D, open(name + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); open(name + ".md", "w", encoding="utf-8").write(markdown(D))
    print(f"\nFingerprint {D['fingerprint']}. Full report: {name}.md"); sys.exit(any(not passed(c) for r in D["results"] for c in r["checks"]))


if __name__ == "__main__": main()
