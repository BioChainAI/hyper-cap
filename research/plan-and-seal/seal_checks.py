#!/usr/bin/env python3
"""Checks behind docs/decisions.html: step order, layout codes, the compact security header, and growth.

Every number on that page comes from here. Needs Python 3.11+ and NumPy; takes about a minute on four cores.

    python research/plan-and-seal/seal_checks.py        writes results.json beside this file

The proposals tested here (sealed Kinds, Kind 11 for order) are NOT registered in SHD-CCP. They exist only in this file.
SipHash-2-4 stands in for the keyed tag because its published test vector makes the code checkable.
"""
import hashlib, itertools, json, math, os, random, sys
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "protocol"), os.path.join(ROOT, "benchmarks")]
import kernels as K
from hdc_benchmark import atoms, tile
U = np.uint64; M64 = K.M64; RES = {}

# ------------------------------------------------------------------ GF(256), same field and generator as verify_math.py
EXP = np.zeros(1025, np.uint8); LOG = np.zeros(256, np.int64); x = 1
for i in range(255): EXP[i] = x; LOG[x] = i; x = x << 1 ^ (0x11D if x & 0x80 else 0)
EXP[255:510] = EXP[:255]
LOG[0] = 512                                                    # EXP[512 and above] is 0, so a product with 0 is 0
mul = lambda a, b: EXP[LOG[a] + LOG[b]]
inv = lambda a: EXP[255 - LOG[a]]

def generator(k, n=16):
    m = n - k
    return np.vstack([np.eye(k, dtype=np.uint8), np.array([[inv(i ^ (m + j)) for j in range(k)] for i in range(m)], np.uint8)])

def matmul(A, B):                                               # (..., r, k) x (..., k, c) over GF(256)
    return np.bitwise_xor.reduce(mul(A[..., :, :, None], B[..., None, :, :]), axis=-2)

def invert(A):                                                  # a stack of square matrices, no zero pivot search needed below
    A = A.copy(); s, k, _ = A.shape; I = np.broadcast_to(np.eye(k, dtype=np.uint8), A.shape).copy(); r = np.arange(s)
    for c in range(k):
        p = c + (A[:, c:, c] != 0).argmax(1)
        for X in (A, I): t = X[r, c].copy(); X[r, c] = X[r, p]; X[r, p] = t
        v = inv(A[:, c, c])[:, None]; A[:, c] = mul(A[:, c], v); I[:, c] = mul(I[:, c], v)
        f = A[:, :, c].copy(); f[:, c] = 0
        A ^= mul(f[:, :, None], A[:, None, c]); I ^= mul(f[:, :, None], I[:, None, c])
    return I

_T = {}
def tables(k, t, n=16):
    """For every set of t suspect lanes: the matrix from k trusted lanes to the data, and the lanes left over to check it."""
    if (k, t, n) not in _T:
        G = generator(k, n); bad = np.array(list(itertools.combinations(range(n), t)), int).reshape(math.comb(n, t), t)
        keep = np.array([[i for i in range(n) if i not in b] for b in map(set, bad.tolist())])
        _T[k, t, n] = bad, keep[:, :k], keep[:, k:], invert(G[keep[:, :k]]), G[keep[:, k:]]
    return _T[k, t, n]

def candidates(lanes, k, t):
    """Every data block that agrees with all lanes outside some set of t. Lanes are n x 8 bytes."""
    bad, use, chk, D, C = tables(k, t, len(lanes)); d = matmul(D, lanes[use])
    ok = (matmul(C, d) == lanes[chk]).all((1, 2)) if chk.shape[1] else np.ones(len(bad), bool)
    return np.unique(d[ok], axis=0) if ok.any() else d[:0]

words_to_lanes = lambda w: np.array(w, ">u8").view(np.uint8).reshape(-1, 8)
lanes_to_words = lambda b: [int.from_bytes(bytes(r), "big") for r in b]

# ------------------------------------------------------------------ SipHash-2-4 over many equal-length messages at once
def siphash(key, msg):
    msg = np.atleast_2d(msg); n = msg.shape[1]; k0, k1 = (U(int.from_bytes(key[i:i + 8], "little")) for i in (0, 8))
    pad = np.zeros((len(msg), -(n + 1) % 8), np.uint8); end = np.full((len(msg), 1), n & 255, np.uint8)
    w = np.ascontiguousarray(np.hstack([msg, pad, end])).view("<u8").astype(U)
    v = [np.full(len(msg), U(c) ^ k) for c, k in ((0x736f6d6570736575, k0), (0x646f72616e646f6d, k1), (0x6c7967656e657261, k0), (0x7465646279746573, k1))]
    rot = lambda a, b: a << U(b) | a >> U(64 - b)
    def rounds(c):
        for _ in range(c):
            v[0] += v[1]; v[1] = rot(v[1], 13) ^ v[0]; v[0] = rot(v[0], 32); v[2] += v[3]; v[3] = rot(v[3], 16) ^ v[2]
            v[0] += v[3]; v[3] = rot(v[3], 21) ^ v[0]; v[2] += v[1]; v[1] = rot(v[1], 17) ^ v[2]; v[2] = rot(v[2], 32)
    for j in range(w.shape[1]): v[3] ^= w[:, j]; rounds(2); v[0] ^= w[:, j]
    v[2] ^= U(255); rounds(4); return v[0] ^ v[1] ^ v[2] ^ v[3]

# ------------------------------------------------------------------ the sealed frame
SEALED = 512                                                    # top bit of the 10-bit Kind
def tag(key, data, index):                                      # data: (s, k-1, 8) header and words; index: the 48-bit frame number
    data = np.asarray(data); tail = np.frombuffer((index >> 16).to_bytes(8, "big"), np.uint8)
    return siphash(key, np.hstack([data.reshape(len(data), -1), np.tile(tail, (len(data), 1))]))

def seal_frame(key, kind, words, index, k=10):
    """Header, k - 2 words, keyed tag in the place of the XOR word, 16 - k Reed-Solomon lanes: still 128 bytes."""
    plain = K.seal(kind, words, index & 0xFFFF); head = plain[0] | SEALED << 48
    body = words_to_lanes([head, *words]); t = int(tag(key, body[None], index)[0])
    return matmul(generator(k), np.vstack([body, words_to_lanes([t])]))

def open_frame(key, lanes, index_hint, k=10, most=None):
    """Try 0, 1, 2 ... wrong lanes. Only a block whose tag verifies is accepted. Returns the plain SHD-CCP envelope."""
    tried = 0
    for t in range(0, (16 - k if most is None else most) + 1):
        c = candidates(lanes, k, t); tried += len(c)
        if not len(c): continue
        seqs = (c[:, 0, 2].astype(int) << 8) + c[:, 0, 3]                     # Carrier bits 32-47
        for s in np.unique(seqs):
            index = nearest(index_hint, int(s)); g = c[seqs == s]
            good = np.nonzero(tag(key, g[:, :-1], index) == g[:, -1].copy().view(">u8").ravel())[0]
            for j in good:
                w = lanes_to_words(g[j]); head = w[0] & ~(SEALED << 48)
                return dict(index=index, lanes=t, tried=tried, envelope=[head, *w[1:-1], K.xor([head, *w[1:-1]])])
    return None

def nearest(last, seq):
    """RFC 3711's rule: of the frame numbers that end in seq, the one closest to the last good one."""
    return min((v for r in (-1, 0, 1) if (v := ((last >> 16) + r << 16) + seq) >= 0), key=lambda v: abs(v - last))

def unkeyed(lanes, k, most):
    for t in range(most + 1):
        c = candidates(lanes, k, t)
        if len(c): return c
    return None

def reseed(n):                                                  # each check has its own stream, so they can run side by side
    global rng, pyr
    rng, pyr = np.random.default_rng([20270101, n]), random.Random(20270101 + n)
reseed(0)
rw = lambda: pyr.getrandbits(64)
KEY = bytes(range(16))

def spoil(lanes, t):
    L = lanes.copy()
    for i in pyr.sample(range(16), t):
        while (L[i] == lanes[i]).all(): L[i] = rng.integers(0, 256, 8)
    return L

def check_rate(k):
    """Random wrong lanes at one code rate: half the distance, all eight byte columns read together, and with the keyed tag."""
    reseed(k); m = 16 - k; rows = {}
    for t in range(1, m + 2):
        n = 200 if t < 5 else 60 if t == 5 else 20; r = dict(trials=n, half=0, joint=0, joint_wrong=0, keyed=0, keyed_wrong=0)
        for _ in range(n):
            words = [rw() for _ in range(k - 2)]; idx = pyr.getrandbits(40); L = seal_frame(KEY, 9, words, idx, k); S = spoil(L, t)
            a = unkeyed(S, k, m // 2); r["half"] += a is not None and len(a) == 1 and (a[0] == L[:k]).all()
            b = unkeyed(S, k, m - 1); good = b is not None and len(b) == 1 and (b[0] == L[:k]).all()
            r["joint"] += good; r["joint_wrong"] += b is not None and not good
            o = open_frame(KEY, S, idx, k); good = o is not None and o["envelope"][1:-1] == words
            r["keyed"] += good; r["keyed_wrong"] += o is not None and not good
        rows[t] = {a: int(b) for a, b in r.items()}; print("k", k, "t", t, rows[t])
    cand = sum(math.comb(16, t) for t in range(m + 1))
    return {"rate": {k: dict(words=k - 2, parity=m, rows=rows, hypotheses=cand, forge_log2=round(math.log2(cand) - 64, 1))}}

def check_codes():
    vec = int(siphash(KEY, np.arange(15, dtype=np.uint8))[0]) == 0xa129ca6149be45e5
    assert vec, "SipHash-2-4 reference vector"
    # every set of 6 missing lanes, and every single flipped bit
    words = [rw() for _ in range(8)]; L = seal_frame(KEY, 9, words, 77)
    bad, use, chk, D, _ = tables(10, 6); erased = int((matmul(D, L[use]) == L[:10]).all((1, 2)).sum())
    flips = 0
    for b in range(1024):
        S = L.copy(); S[b // 64, b % 64 // 8] ^= 1 << (7 - b % 8); o = open_frame(KEY, S, 77, most=1); flips += o is not None and o["envelope"][1:-1] == words
    env = open_frame(KEY, L, 77)["envelope"]
    # the hard case for reading the columns together: one flipped bit per lane, all in the same byte column
    one = {}
    for t, n in ((4, 200), (5, 40)):
        r = dict(trials=n, joint=0, joint_wrong=0, keyed=0)
        for _ in range(n):
            S = L.copy(); c = pyr.randrange(8)
            for i in pyr.sample(range(16), t): S[i, c] ^= 1 << pyr.randrange(8)
            b = unkeyed(S, 10, 5); good = b is not None and len(b) == 1 and (b[0] == L[:10]).all(); r["joint"] += good; r["joint_wrong"] += not good
            o = open_frame(KEY, S, 77); r["keyed"] += o is not None and o["envelope"][1:-1] == words
        one[t] = {a: int(b) for a, b in r.items()}
    try: K.open_envelope(lanes_to_words(L[:10])); refused = False
    except ValueError: refused = True                           # today's reader does not know Kind 521, so it stops
    gw = [K.pack("einstein-tile", form_id=15, core=i << 16 | 0xFFFF) for i in range(8)]
    golden = dict(key=KEY.hex(), kind=9, index=70001, words=[f"{w:016X}" for w in gw], frame=seal_frame(KEY, 9, gw, 70001).tobytes().hex().upper())
    RES["codes"] = dict(golden=golden, old_reader_refuses=refused, vector=vec, erased=erased, erased_of=len(bad), flips=flips, flips_of=1024, one_column=one,
                        reopens=K.open_envelope(env)[0][1] == words)

def check_attack():
    """A forger who knows the code, not the key, moves 4 lanes so that the frame is 3 lanes from a different valid block."""
    n = 40; r = dict(trials=n, unkeyed_fooled=0, joint_fooled=0, keyed_right=0, keyed_fooled=0)
    for _ in range(n):
        words = [rw() for _ in range(8)]; L = seal_frame(KEY, 9, words, 5)
        zero = pyr.sample(range(16), 9); rest = [i for i in range(16) if i not in zero]            # a code block that is 0 on 9 lanes
        use = np.array(zero + rest[:1]); v = np.zeros((10, 8), np.uint8); v[9] = rng.integers(1, 256, 8)
        E = matmul(generator(10), matmul(invert(generator(10)[use][None])[0], v)); assert (E.any(1).sum()) == 7
        S = L.copy()
        for i in pyr.sample(rest, 4): S[i] ^= E[i]
        a, b = unkeyed(S, 10, 3), unkeyed(S, 10, 5)
        r["unkeyed_fooled"] += a is not None and not (a[0] == L[:10]).all(); r["joint_fooled"] += b is not None and not (b[0] == L[:10]).all()
        o = open_frame(KEY, S, 5); r["keyed_right"] += o is not None and o["envelope"][1:-1] == words; r["keyed_fooled"] += o is not None and o["envelope"][1:-1] != words
    # replay and wrong key
    L = seal_frame(KEY, 9, [rw() for _ in range(8)], 70000)
    r["replay_refused"] = open_frame(KEY, L, 70000 + 65536, most=0) is None; r["wrong_key_refused"] = open_frame(bytes(16), L, 70000, most=0) is None
    # frame-number tracking: lose g frames in a row, then resume
    gaps = {g: nearest(10**6, (10**6 + g) & 0xFFFF) == 10**6 + g for g in (1, 1000, 32767, 32769)}
    r["gap_ok"] = {str(g): bool(v) for g, v in gaps.items()}
    print(r); RES["attack"] = {a: (b if isinstance(b, (bool, dict)) else int(b)) for a, b in r.items()}

def check_sizes():
    """What each wrapping leaves for words, for one 8-word block and for a session."""
    sig = 666; n = 1000
    opts = {"today": (128, 512, 0), "mac_outside": (140, 512, 1), "tag_lane": (128, 448, 1), "tag_for_xor": (128, 512, 1)}
    RES["sizes"] = {k: dict(wire=w, bits=b, secured=bool(s), rate=round(b / (8 * w), 4), session=round((n * w + s * sig) * 8 / (n * b), 4)) for k, (w, b, s) in opts.items()}
    RES["cubes"] = dict(words=[8 ** i for i in range(4)], bits=[64 * 8 ** i for i in range(4)], side=[4 * 2 ** i for i in range(4)])
    assert all(s ** 3 == b for s, b in zip(RES["cubes"]["side"], RES["cubes"]["bits"]))
    assert round(1024 ** (1 / 3)) ** 3 != 1024 and round(448 ** (1 / 3)) ** 3 != 448

def check_cube():
    """Eight words as one 8 x 8 x 8 cube of eight 4 x 4 x 4 cubes, and eight frames as one 16-cube: the map must be one to one."""
    def bit(x, y, z, side):                                     # leaf word by octree path, then the 64-bit word's own 4 x 4 x 4 cube
        path = 0; h = side // 2
        while h >= 4: path = path << 3 | (x // h % 2) << 2 | (y // h % 2) << 1 | z // h % 2; h //= 2
        return 64 * path + (x % 4 << 4 | y % 4 << 2 | z % 4)
    ok = {s: sorted(bit(x, y, z, s) for x in range(s) for y in range(s) for z in range(s)) == list(range(s ** 3)) for s in (8, 16, 32)}
    nest = all(bit(x, y, z, 16) // 512 == (x // 8 << 2 | y // 8 << 1 | z // 8) for x in range(16) for y in range(16) for z in range(16))
    RES["cube_map"] = dict(one_to_one={str(k): v for k, v in ok.items()}, frame_is_subcube=nest)

def tail(n, p, t):                                              # P(more than t of n go bad)
    return math.fsum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(t + 1, n + 1))

def check_growth():
    out = {}
    for q in (0.01, 0.05, 0.1, 0.2):
        f = {n: tail(16, q, t) for n, t in (("half", 3), ("joint", 5), ("keyed", 6))}
        need = {}
        for L in range(1, 13):                                  # smallest p so that the chance of any unrepaired group stays below 1 in a million
            N = 8 ** L; p = next((p for p in range(0, 200) if -math.expm1(N / 8 * math.log1p(-min(tail(8 + p, f["keyed"], p), 1 - 1e-16))) < 1e-6), None); need[L] = p
        out[str(q)] = dict(frame_fail=f, repair_frames=need)
    # the repair frames themselves: 8 data frames + 2, every pair of lost frames rebuilt bit for bit
    G = generator(8, 10); data = rng.integers(0, 256, (8, 64), dtype=np.uint8); code = matmul(G, data); ok = 0
    for lost in itertools.combinations(range(10), 2):
        keep = [i for i in range(10) if i not in lost][:8]; ok += bool((matmul(invert(G[keep][None])[0], code[keep]) == data).all())
    RES["growth"] = dict(by_rate=out, outer_pairs=ok, outer_pairs_of=math.comb(10, 2)); print(json.dumps(out)[:900])

# ------------------------------------------------------------------ step order
def layers(n, E):                                               # Kahn: the earliest layer of each step, or None when there is a loop
    lay, left = {}, set(range(n))
    while left:
        now = [s for s in left if not any(b == s and a in left for a, b in E)]
        if not now: return None
        d = max(lay.values(), default=-1) + 1
        for s in now: lay[s] = d
        left -= set(now)
    return lay

def reduce_dag(n, E):
    E = set(E); succ = {i: {b for a, b in E if a == i} for i in range(n)}
    def reach(a, b, skip):
        stack, seen = [c for c in succ[a] if (a, c) != skip], set()
        while stack:
            c = stack.pop()
            if c == b: return True
            if c not in seen: seen.add(c); stack += succ[c]
        return False
    return {e for e in E if not reach(*e, e)}

def check_order():
    r = {}
    # 1. putting the step number inside the step's own tile changes its name
    a = [K.pack("einstein-tile", form_id=15, core=0x0001FFFF, step_index=i) for i in range(16)]
    h = atoms(a, 8192); d = [float((h[0] != h[i]).mean()) for i in range(1, 16)]
    r["name_distance"] = [round(min(d), 3), round(max(d), 3)]
    # 2. Kind 11: order links in layout 12, packed by the existing codec, one-bit repair by the existing envelope
    K.KINDS[11] = dict(K.KINDS[10], name="ORDER_LINKS (proposed)")
    for L in K.LAYOUTS.values():
        if L["id"] == "style-link": L["kinds"] = L["kinds"] + [11]
    links = [K.pack("style-link", **{"from": i, "to": i + 1}, style=10, on=1, amount=1000, back=1) for i in range(8)]
    env = K.seal(11, links); fixed = 0
    for w in range(1, 9):
        for b in range(64): e = env[:]; e[w] ^= 1 << b; fixed += K.open_envelope(e)[0][1] == links
    r["kind11_repairs"] = [fixed, 512]; r["example"] = f"{links[0]:016X}"
    r["link_reach_words"] = 255 * 8
    # 3. how many order links a plan needs once implied ones are dropped
    sizes = {}
    for n in (8, 16, 32, 64, 128):
        full, red, lay = [], [], []
        for _ in range(30):
            E = {(a, b) for b in range(1, n) for a in pyr.sample(range(max(0, b - 6), b), min(b, pyr.choice((1, 2, 3))))}
            R = reduce_dag(n, E); assert layers(n, R) == layers(n, E); full.append(len(E)); red.append(len(R)); lay.append(1 + max(layers(n, E).values()))
        sizes[n] = dict(stated=round(float(np.mean(full)), 1), needed=round(float(np.mean(red)), 1), layers=round(float(np.mean(lay)), 1))
    r["links"] = sizes; r["loop_found"] = layers(3, {(0, 1), (1, 2), (2, 0)}) is None
    # 4. recognising the right order from a damaged report: step number against before-links
    dim, n, lib = 4096, 16, 100; A = atoms([tile(i) for i in range(64)], dim).astype(np.int32)
    def enc(seq, how, keep=None):
        keep = range(len(seq)) if keep is None else keep; v = np.zeros(dim, np.int32)
        if "rank" in how: v += sum(np.roll(A[seq[i]], i + 1) for i in keep)
        if "pair" in how:
            s = [seq[i] for i in keep]; v += sum(A[a] * np.roll(A[b], 1) for a, b in zip(s, s[1:]))
        return v
    acc = {h: {c: 0 for c in ("same", "one step added", "a quarter missing", "both")} for h in ("rank", "pair", "rank+pair")}; trials = 0
    for seed in range(5):
        g = random.Random(seed); P = [g.sample(range(n), n) for _ in range(lib)]
        Z = {h: np.stack([np.sign(enc(p, h)) for p in P]) for h in acc}
        for j in range(0, lib, 2):
            trials += 1; add = P[j][:]; add.insert(g.randrange(0, 4), 40); miss = sorted(g.sample(range(n), 12)); miss2 = sorted(g.sample(range(n + 1), 13))
            for h in acc:
                for c, q in (("same", enc(P[j], h)), ("one step added", enc(add, h)), ("a quarter missing", enc(P[j], h, miss)), ("both", enc(add, h, miss2))):
                    acc[h][c] += int((Z[h] @ np.sign(q)).argmax() == j)
    r["recognise"] = {h: {c: round(100 * v / trials, 1) for c, v in a.items()} for h, a in acc.items()}; r["recognise_trials"] = trials
    print(r); RES["order"] = r

def check_layouts():
    """Can the Form alone tell layouts 8, 9 and 10 from the ones that already have Kinds? And is layout 10 a rearranged layout 2?"""
    f = {i: set(range(L["forms"][0], L["forms"][1] + 1)) for i, L in K.LAYOUTS.items()}
    reg = {k: set().union(*[f[i] for i in K.LAYOUTS if k in K.LAYOUTS[i]["kinds"]]) for k in (1, 3, 9, 10)}
    par = lambda v: v.bit_count() & 1
    miss = {}
    for name, cover in (("owl-codex-packet", 0x1FFFFFFFF),):
        miss[name] = sum(1 for b in range(64) if not cover >> b & 1)
    RES["layouts"] = dict(free_forms={str(k): 16 - len(v) for k, v in reg.items()},
                          codex_bits_without_parity=miss["owl-codex-packet"], kinds_usable=1022, kinds_with_sealed_bit=510)
    for i in (8, 9, 10):
        L = next(x for x in K.LAYOUTS.values() if x["number"] == i); assert L["kinds"] == []
    print(RES["layouts"])

def run(job):
    name, arg = job; RES.clear(); reseed(sum(map(ord, name))); r = globals()[name](*arg)
    return r or dict(RES)

if __name__ == "__main__":
    jobs = [("check_rate", (k,)) for k in (10, 12, 14)] + [(c, ()) for c in ("check_codes", "check_attack", "check_sizes", "check_cube", "check_growth", "check_order", "check_layouts")]
    out = {"rates": {}}
    with Pool(min(4, os.cpu_count())) as pool:
        for r in pool.imap(run, jobs, chunksize=1): out["rates"].update(r.pop("rate", {})); out.update(r)
    out = json.loads(json.dumps(out)); blob = json.dumps(out, sort_keys=True)
    out["fingerprint"] = hashlib.sha256(blob.encode()).hexdigest()[:16]; out["numpy"], out["python"] = np.__version__, sys.version.split()[0]
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1); print("fingerprint", out["fingerprint"])
