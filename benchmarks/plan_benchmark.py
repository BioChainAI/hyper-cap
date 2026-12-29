#!/usr/bin/env python3
"""Multi-step plan retrieval and transfer benchmark (synthetic data, CPU only).

A library holds multi-step plans: steps (action + asset type), dependencies, order, and which steps
share an asset. A new situation arrives with DIFFERENT asset names, steps missing, and some actions
and dependencies false. Find the stored plan it matches, then map its assets onto the plan's.
Sibling plans contain the same steps and differ only in structure, so a list of steps is not enough.

  hdc     one binary hypervector per plan: steps + bound pairs (dependency, order, shared asset)
  steps   table that counts matching steps only (the flat table of the first benchmark)
  facts   table that also counts dependency, order and shared-asset facts, exact and by action only
  wl      Weisfeiler-Lehman graph kernel, a standard graph-matching method
  hdc_align, facts_align   the same alignment applied only to the 15 plans a fast method shortlists
  align   graph alignment: finds the best step-to-step mapping for every stored plan, then scores it

Settings of every method were chosen on development seeds 100-101 (--tune), never on test seeds 0-4.
Run:  python plan_benchmark.py [--jobs 4] [--quick] [--tune]
"""
import argparse, hashlib, json, os, platform, time
from concurrent.futures import ProcessPoolExecutor
from hdc_benchmark import atoms, tile, pack_sign, hamming, splitmix, timed, agg, cpu_name, U64
import numpy as np, scipy, scipy.sparse as sp
from scipy.optimize import linear_sum_assignment

FAMILIES, VARIANTS, TYPES = 60, 5, 6
K = FAMILIES * VARIANTS
SET = dict(hdc=(1, 4, 2, 1), facts=(1, 3, 2, 1, 0, 1), wl=1, align=(2, .5))       # chosen by --tune


# ---------------------------------------------------------------- plans
class Plan:
    """a: action per step, s: asset per step, t: type per asset, E: E[i,j]=1 if j depends on i, B: i before j"""
    def __init__(p, a, s, t, E, B=None):
        p.a, p.s, p.t, p.E = a, s, t, E
        p.B = closure(E) if B is None else B
        p.S = (s[:, None] == s[None]) & ~np.eye(len(a), dtype=bool)
        p.ty = t[s]


def closure(E):
    B = E.copy()
    for _ in range(int(np.ceil(np.log2(len(E)))) + 1): B |= (B.astype(np.int32) @ B.astype(np.int32)) > 0
    return B


def random_deps(rng, n):
    E = np.zeros((n, n), bool)
    for j in range(1, n):
        for i in rng.permutation(j)[:rng.randint(1, 3)]: E[max(i, 0), j] = True
    return E


def make_library(rng, n, actions):
    lib = []
    for _ in range(FAMILIES):
        m = max(3, n // 3); a = rng.randint(0, actions, n); t = rng.randint(0, TYPES, m); s = rng.randint(0, m, n)
        base = random_deps(rng, n)
        for _ in range(VARIANTS):
            E = base.copy()                                    # same steps; about 30% of steps get new dependencies
            for j in rng.permutation(np.arange(1, n))[:max(2, round(.3 * n))]:
                E[:, j] = False; E[rng.permutation(j)[:rng.randint(1, 3)], j] = True
            lib.append(Plan(a, s, t, E))
    return lib


def observe(rng, p, drop, false, actions):
    """Shuffle steps, rename assets, lose steps, then falsify actions and dependencies."""
    n = len(p.a); keep = rng.permutation(n)[:max(3, int(round(n * (1 - drop))))]
    a, E, B = p.a[keep].copy(), p.E[np.ix_(keep, keep)].copy(), p.B[np.ix_(keep, keep)].copy(); m = len(keep)
    for i in rng.permutation(m)[:int(round(false * m))]: a[i] = (a[i] + rng.randint(1, actions)) % actions
    e = np.argwhere(E)
    for k in rng.permutation(len(e))[:int(round(false * len(e)))]:
        i, j = e[k]; E[i, j] = B[i, j] = False
        x, y = rng.randint(0, m, 2)
        if x != y: E[x, y] = B[x, y] = True
    used, s = np.unique(p.s[keep], return_inverse=True)
    names = rng.permutation(len(used))                         # new asset names carry no information
    truth = np.empty(len(used), int); truth[names] = used
    t = p.t[truth]
    return Plan(a, names[s], t, E, B), truth


# ---------------------------------------------------------------- methods: enc(plan), search(query) -> scores
class HDC:
    def __init__(h, dim, actions, w=None):
        h.w = w or SET["hdc"]; h.dim = dim
        h.A = atoms([tile(1 << 16 | i) for i in range(actions)], dim); h.T = atoms([tile(2 << 16 | i) for i in range(TYPES)], dim)
        h.R = atoms([tile(3 << 16 | i) for i in range(3)], dim); h.tie = atoms([tile(0, form_id=0)], dim)[0]
    def step(h, p):
        x, y = h.A[p.a], h.T[p.ty]                             # majority of action, type and their binding:
        return np.where(x + y + x * y > 0, 1, -1).astype(np.float32)   # a wrong action still leaves partial similarity
    def nodes(h, p):
        """Per-step vectors whose sum over steps is the plan. Pairs are ordered by a cyclic shift."""
        x = h.step(p); r = np.roll(x, 1, axis=1); w = h.w; out = w[0] * x
        for M, rel, c in zip((p.E, p.B, p.S), h.R, w[1:]):
            if c: out = out + c * rel * x * (M.astype(np.float32) @ r)
        return out
    def enc(h, p): return pack_sign(h.nodes(p).sum(0), h.tie)
    def fit(h, lib): h.P = np.stack([h.enc(p) for p in lib]); h.bytes = h.P.nbytes
    def scores(h, q): return -hamming(h.P, h.enc(q))
    def sig(h, p):
        x = h.nodes(p); return np.stack([pack_sign(x[p.s == k].sum(0), h.tie) for k in range(len(p.t))])
    def map(h, q, p): return linear_sum_assignment(np.bitwise_count(h.sig(q)[:, None] ^ h.sig(p)[None]).sum(2, dtype=np.int32))


class Table:
    """Weighted fact counts compared by cosine through a sparse index."""
    def __init__(h, actions, flat=False, w=None): h.n, h.flat, h.w = actions, flat, w or SET["facts"]
    def feats(h, p, rows=None):
        """(id, weight, owner step) for exact labels and, as a fallback, for action or type alone."""
        L = h.n * TYPES; lab = p.a * TYPES + p.ty; n = len(p.a); ids, ws, ow = [], [], []
        def add(base, i, w, o):
            if w: ids.append(base + i); ws.append(np.full(len(i), w, float)); ow.append(o)
        o = np.arange(n); w = h.w; b = 0
        add(b, lab, w[0], o); b += L; add(b, p.a, w[0], o); b += h.n; add(b, p.ty, w[0], o); b += TYPES
        if not h.flat:
            for M, c in zip((p.E, p.B, p.S), w[1:]):
                i, j = np.nonzero(M); add(b, lab[i] * L + lab[j], c, i); b += L * L
                add(b, p.a[i] * h.n + p.a[j], c, i); b += h.n * h.n
                add(b, p.ty[i] * TYPES + p.ty[j], c * w[4], i); b += TYPES * TYPES
        return np.concatenate(ids), np.concatenate(ws), np.concatenate(ow)
    @staticmethod
    def matrix(items):
        """Rows of normalised counts over the fact ids that occur, and those ids."""
        ids, col = np.unique(np.concatenate([f[0] for f in items]), return_inverse=True)
        r = np.repeat(np.arange(len(items)), [len(f[0]) for f in items])
        M = sp.csr_matrix((np.concatenate([f[1] for f in items]), (r, col)), shape=(len(items), len(ids)), dtype=np.float64)
        M.sum_duplicates(); norm = np.sqrt(np.bincount(np.repeat(np.arange(len(items)), np.diff(M.indptr)), M.data ** 2, minlength=len(items)))
        M.data /= np.repeat(np.maximum(norm, 1e-9), np.diff(M.indptr)); return M, ids
    def fit(h, lib):
        M, h.ids = h.matrix([h.feats(p) for p in lib]); h.I = M.tocsc()
        h.idf = np.log((K + 1) / np.diff(h.I.indptr)) ** h.w[5]                        # rarer facts count for more
        h.bytes = M.nnz * 5   # 4-byte fact id, 1-byte count
    def scores(h, q):
        i, w, _ = h.feats(q); u, inv = np.unique(i, return_inverse=True); w = np.bincount(inv, w); w /= np.sqrt((w * w).sum())
        k = np.minimum(np.searchsorted(h.ids, u), len(h.ids) - 1); ok = h.ids[k] == u; u, w = k[ok], w[ok] * h.idf[k[ok]]
        I = h.I; a, e = I.indptr[u], I.indptr[u + 1]; c = e - a
        pos = np.repeat(a - np.concatenate([[0], c.cumsum()[:-1]]), c) + np.arange(c.sum())
        return np.round(np.bincount(I.indices[pos], I.data[pos] * np.repeat(w, c), minlength=K), 9)
    def map(h, q, p):
        items = []
        for x in (q, p):
            i, w, o = h.feats(x); k = x.s[o]; items += [(i[k == j], w[k == j]) for j in range(len(x.t))]
        M, _ = h.matrix(items); n = len(q.t); return linear_sum_assignment(-np.round((M[:n] @ M[n:].T).toarray(), 9))


class WL(Table):
    w = (0, 0, 0, 0, 0, 0)
    def __init__(h, depth=None): h.depth = SET["wl"] if depth is None else depth
    def feats(h, p):
        """Repeatedly relabel each step by its own label and its neighbours' labels, per relation."""
        x = splitmix((p.a * TYPES + p.ty + 1).astype(U64)); ids = [x]
        for _ in range(h.depth):
            y = splitmix(x)
            for k, M in enumerate((p.E, p.E.T, p.S)):
                y = splitmix(y ^ splitmix((M * splitmix(x + U64(k + 1))[None]).sum(1, dtype=U64) + U64(k)))
            x = y; ids.append(x)
        n = len(p.a); return (np.concatenate(ids) >> U64(34)).astype(np.int64), np.ones(n * len(ids)), np.tile(np.arange(n), len(ids))


class Align:
    def __init__(h, w=None): h.it, h.c = w or SET["align"]
    def fit(h, lib):
        h.lib = lib; h.a = np.stack([p.a for p in lib]); h.t = np.stack([p.ty for p in lib])
        h.M = [np.stack([getattr(p, m) for p in lib]).astype(np.float32) for m in "EBS"]
        n = h.a.shape[1]; h.bytes = K * (3 * n + 2 * int(np.mean([p.E.sum() for p in lib])))      # labels, assets, edges
    def sims(h, q, a, t, M):
        s0 = (q.a[None, :, None] == a[:, None]) * 1. + (q.ty[None, :, None] == t[:, None]) * .5; s0 = s0.astype(np.float32); s = s0
        for _ in range(int(h.it)):
            u = 0
            for m, L in zip((q.E, q.B, q.S), M):
                m = m.astype(np.float32); d = np.maximum(m.sum(1), 1)[None, :, None]; d2 = np.maximum(m.sum(0), 1)[None, :, None]
                u = u + (m @ s @ L.transpose(0, 2, 1)) / d / np.maximum(L.sum(2), 1)[:, None] * 2 + (m.T @ s @ L) / d2 / np.maximum(L.sum(1), 1)[:, None] * 2
            s = s0 + h.c * u
        return s0, s
    def scores(h, q, pick=slice(None)):
        L3 = [x[pick] for x in h.M]; s0, s = h.sims(q, h.a[pick], h.t[pick], L3); out = np.empty(len(s))
        for k in range(len(s)):
            r, c = linear_sum_assignment(-s[k]); g = np.ix_(c, c)
            out[k] = s0[k][r, c].sum() + sum(w * (m & (L[k][g] > 0)).sum() for w, m, L in zip((2, .5, .5), (q.E, q.B, q.S), L3))
        return out
    def map(h, q, p):
        s = h.sims(q, p.a[None], p.ty[None], [x[None].astype(np.float32) for x in (p.E, p.B, p.S)])[1][0]
        r, c = linear_sum_assignment(-s); v = np.zeros((len(q.t), len(p.t))); np.add.at(v, (q.s[r], p.s[c]), 1)
        v += .1 * (q.t[:, None] == p.t[None]); return linear_sum_assignment(-v)


class Shortlist:
    """A fast method picks 15 candidates; graph alignment re-scores only those."""
    def __init__(h, fast, align): h.fast, h.align = fast, align
    def fit(h, lib): h.bytes = h.fast.bytes + h.align.bytes                                 # parts are already fitted
    def scores(h, q):
        s = h.fast.scores(q); k = np.sort(np.argsort(-s, kind="stable")[:15]); out = np.full(K, -1e9); out[k] = h.align.scores(q, k); return out


def methods(actions, dim=8192):
    m = dict(hdc=HDC(dim, actions), steps=Table(actions, flat=True), facts=Table(actions), wl=WL(), align=Align())
    return m | dict(hdc_align=Shortlist(m["hdc"], m["align"]), facts_align=Shortlist(m["facts"], m["align"]))


# ---------------------------------------------------------------- experiments
def evaluate(rng, lib, ms, drop, false, actions, n, slow_n):
    out, tim = {}, {}; Q = []
    for _ in range(n): y = rng.randint(K); Q.append((y, *observe(rng, lib[y], drop, false, actions)))
    for name, m in ms.items():
        sub = Q[:slow_n] if name == "align" else Q; top1 = top3 = right = 0; tot = 0; t = []
        for y, q, truth in sub:
            dt, sc = timed(lambda: m.scores(q)); t.append(dt)
            o = np.argsort(-sc, kind="stable")[:3]; top1 += int(o[0] == y); top3 += int(y in o)
            if hasattr(m, "map"): r, c = m.map(q, lib[y]); right += int((truth[r] == c).sum()); tot += len(truth)
        out[name] = dict(top1=top1 / len(sub), top3=top3 / len(sub)) | (dict(assets=right / tot) if tot else {}); tim[name] = float(np.median(t))
    return out, tim


CONDITIONS = [(0, 0), (.25, 0), (.25, .1), (.25, .2), (.5, 0), (.5, .1), (.5, .2)]


def run_seed(seed, cfg):
    acc, tim, size = dict(noise={}, length={}, decoy={}), dict(noise={}, length={}, decoy={}), {}
    for actions in (5, 30):
        rng = np.random.RandomState(1000 + seed * 10 + actions); lib = make_library(rng, 16, actions); ms = methods(actions)
        for m in ms.values(): m.fit(lib)
        for d, f in CONDITIONS:
            acc["noise"][f"{actions}/{d}/{f}"], tim["noise"][f"{actions}/{d}/{f}"] = evaluate(rng, lib, ms, d, f, actions, cfg["n"], cfg["slow"])
    # B. deception: a false source reports 5 steps of another plan, joined to the real report; then it is withdrawn
    hit = {m: [0, 0, 0] for m in ms}; lat = {m: [] for m in ms}
    for e in range(cfg["n"]):
        y, z = rng.choice(K, 2, replace=False); q, _ = observe(rng, lib[y], .5, .1, 30); d, _ = observe(rng, lib[z], .7, 0, 30)
        n, k = len(q.a), len(d.a); j = lambda A, B: np.block([[A, np.zeros((n, k), bool)], [np.zeros((k, n), bool), B]])
        both = Plan(np.r_[q.a, d.a], np.r_[q.s, d.s + len(q.t)], np.r_[q.t, d.t], j(q.E, d.E), j(q.B, d.B))
        for name, m in ms.items():
            if name == "align" and e >= cfg["slow"]: continue
            before = np.argsort(-m.scores(both), kind="stable")[:3]
            def redo(): return np.argsort(-m.scores(Plan(q.a, q.s, q.t, q.E, q.B)), kind="stable")[:3]
            dt, after = timed(redo); lat[name].append(dt)
            hit[name][0] += int(before[0] == y); hit[name][1] += int(after[0] == y); hit[name][2] += int(y in after)
    acc["decoy"] = {m: dict(before=h[0] / len(lat[m]), after=h[1] / len(lat[m]), after_top3=h[2] / len(lat[m])) for m, h in hit.items()}
    tim["decoy"] = {m: float(np.median(t)) for m, t in lat.items()}
    # C. longer plans: accuracy against library size
    for n in (8, 16, 32, 64):
        rng = np.random.RandomState(3000 + seed * 10 + n); lib = make_library(rng, n, 30)
        ms = dict(hdc2048=HDC(2048, 30), hdc8192=HDC(8192, 30), facts=Table(30), wl=WL(), align=Align())
        for m in ms.values(): m.fit(lib)
        if n > 32: ms.pop("align")
        a, tim["length"][str(n)] = evaluate(rng, lib, ms, .5, .1, 30, cfg["n"] // 2, cfg["slow"] // 2)
        acc["length"][str(n)] = a; size[str(n)] = {k: int(m.bytes) for k, m in ms.items()}
    return acc, tim, size


def tune(cfg):
    """Pick each method's settings on development seeds only."""
    grids = dict(hdc=[(1, 2, 1, 1), (1, 1, 1, 1), (1, 3, 1, 1), (2, 2, 1, 1), (1, 2, 0, 1), (1, 3, 2, 1), (1, 4, 1, 1), (1, 4, 2, 1), (1, 4, 2, 2)],
                 facts=[w + b for w in [(1, 2, 1, 1), (1, 3, 1, 1), (1, 3, 2, 1), (.5, 3, 1, 1)] for b in [(0, 0), (1, 0), (1, 1), (0, 1), (1, .5)]],
                 wl=[1, 2, 3], align=[(0, 0), (1, .5), (2, .5), (2, 1), (3, .5), (4, .5), (4, .25)])
    res = {}
    for s in (100, 101):
        for actions in (5, 30):
            rng = np.random.RandomState(s * 100 + actions); lib = make_library(rng, 16, actions); ms = {}
            for w in grids["hdc"]: ms["hdc", w] = HDC(8192, actions, w)
            for w in grids["facts"]: ms["facts", w] = Table(actions, w=w)
            for w in grids["wl"]: ms["wl", w] = WL(w)
            for w in grids["align"]: ms["align", w] = Align(w)
            for m in ms.values(): m.fit(lib)
            for i in range(cfg["slow"]):
                y = rng.randint(K); q, _ = observe(rng, lib[y], .5 if i % 2 else .25, .1, actions)
                for k, m in ms.items(): res[k] = res.get(k, 0) + int(m.scores(q).argmax() == y)
    for k, v in sorted(res.items(), key=lambda x: (x[0][0], -x[1])): print(k, round(100 * v / 4 / cfg["slow"], 1))


NAMES = dict(hdc="Hypervector", steps="Steps-only table", facts="Structured table", wl="Graph kernel", align="Graph alignment",
             hdc_align="Hypervector shortlist + alignment", facts_align="Table shortlist + alignment")


def report(R):
    A, T, S = agg(R["accuracy"]), agg(R["timing"]), R["sizes"]
    p = lambda c: f"{100 * c['mean']:.1f} ± {100 * c['sd']:.1f}"
    def t(c): s = c["mean"]; return f"{s * 1e3:.1f} ms" if s >= 1e-3 else f"{s * 1e6:.0f} µs"
    kb = lambda b: f"{b / 1024:,.0f} KB"; M = list(NAMES)
    L = ["# Multi-step plan results", "", f"Seeds: {R['config']['seeds']}. Percent, mean ± standard deviation. Fingerprint `{R['fingerprint'][:16]}`", "", f"Machine: {R['machine']}"]
    for key, title in dict(top1="A. Correct plan ranked first (1 of 300, 16 steps)", top3="A2. Correct plan in the top three",
                           assets="A3. Assets mapped correctly onto the right plan").items():
        M = [m for m in NAMES if key in A["noise"]["5/0/0"][m]]
        L += ["", "## " + title, "", "| Actions | Steps missing | False | " + " | ".join(NAMES[m] for m in M) + " |", "|---" * (3 + len(M)) + "|"]
        for c, v in A["noise"].items():
            a, d, f = c.split("/"); L.append(f"| {a} | {float(d):.0%} | {float(f):.0%} | " + " | ".join(p(v[m][key]) for m in M) + " |")
    L += ["", "Time to encode and rank (30 actions, 50% missing, 10% false): " + ", ".join(f"{NAMES[m]} {t(T['noise']['30/0.5/0.1'][m])}" for m in NAMES),
          "", "## B. A false source adds steps from another plan, then is withdrawn", "", "| Method | Correct before | Correct after | Top three after | Time to new ranking |", "|---|---|---|---|---|"]
    L += [f"| {NAMES[m]} | {p(v['before'])} | {p(v['after'])} | {p(v['after_top3'])} | {t(T['decoy'][m])} |" for m, v in A["decoy"].items()]
    L += ["", "## C. Plan length (30 actions, 50% missing, 10% false): accuracy, library size, time", "", "| Steps | Hypervector 2048 | Hypervector 8192 | Structured table | Graph kernel | Graph alignment |", "|---|---|---|---|---|---|"]
    for n, v in A["length"].items():
        L.append(f"| {n} | " + " | ".join(f"{100 * v[m]['top1']['mean']:.1f}, {kb(S[n][m])}, {t(T['length'][n][m])}" if m in v else "not run (slow)" for m in ("hdc2048", "hdc8192", "facts", "wl", "align")) + " |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true"); ap.add_argument("--tune", action="store_true")
    ap.add_argument("--jobs", type=int, default=1); ap.add_argument("--out", default="results"); a = ap.parse_args()
    cfg = dict(seeds=1 if a.quick else 5, n=60 if a.quick else 300, slow=20 if a.quick else 100)
    if a.tune: return tune(dict(slow=150))
    t0 = time.time()
    if a.jobs > 1:
        with ProcessPoolExecutor(a.jobs) as ex: runs = list(ex.map(run_seed, range(cfg["seeds"]), [cfg] * cfg["seeds"]))
    else: runs = [run_seed(s, cfg) for s in range(cfg["seeds"])]
    fp = hashlib.sha256(json.dumps([r[0] for r in runs], sort_keys=True).encode()).hexdigest()
    R = dict(config=cfg, settings={k: str(v) for k, v in SET.items()}, fingerprint=fp, sizes=runs[0][2], accuracy=[r[0] for r in runs], timing=[r[1] for r in runs],
             machine=f"{cpu_name()}, {os.environ['OMP_NUM_THREADS']} thread, {a.jobs} job(s), Python {platform.python_version()}, NumPy {np.__version__}, SciPy {scipy.__version__}")
    os.makedirs(a.out, exist_ok=True); json.dump(R, open(f"{a.out}/results.json", "w"), indent=1)
    md = report(R); open(f"{a.out}/results.md", "w", encoding="utf-8").write(md); print(md); print(f"total {time.time() - t0:.0f} s, fingerprint {fp[:16]}")


if __name__ == "__main__":
    main()
