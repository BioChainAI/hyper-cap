#!/usr/bin/env python3
"""Hypervector state recognition and replanning benchmark (synthetic data, CPU only).

Question: when cyber intelligence is missing, spoofed or changed, how well and how fast can a
system still recognise the situation it is in and pick the matching course of action (COA)?

Compared on identical inputs:
  hdc      binary hypervectors: XOR binding, majority bundling, Hamming search
  overlap  table that counts matching facts (optimal for this noise model, so it is the ceiling)
  rule     exact-match rule: fires only if every reported fact agrees with a stored situation
  mlp      scikit-learn neural network, trained WITH the same kinds of corruption it is tested on

Run:    python hdc_benchmark.py            (full, 5 seeds)
        python hdc_benchmark.py --jobs 4   (seeds in parallel: same accuracy, noisier timings)
        python hdc_benchmark.py --quick    (1 seed, small sample, a smoke test)
Output: results/results.json and results/results.md. Accuracy numbers are deterministic and are
covered by a SHA-256 fingerprint. Timings depend on the machine and are not.
"""
import argparse, hashlib, json, os, platform, time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")          # one core for every method; override to change

from concurrent.futures import ProcessPoolExecutor
import numpy as np
import sklearn
from sklearn.neural_network import MLPClassifier

FIELDS, VALUES = 32, 16                     # facts per situation, possible values per fact
FAMILIES, VARIANTS, CHANGED = 50, 10, 8     # 500 situations; variants differ from a template in <=8 facts
K = FAMILIES * VARIANTS
COAS = 40
DIM = 8192                                  # bits per hypervector
U64 = np.uint64


# ---------------------------------------------------------------- symbols: 64-bit SHD-CCP tiles
def tile(core, form_id=15, **f):
    """Pack an SHDCCP-EINSTEIN-2 word. Form 15 is that spec's external-codex escape, so `core`
    can carry an application symbol: role in the high 16 bits, value in the low 16."""
    g = lambda k: int(f.get(k, 0))
    return (int(core) | g("scale") << 32 | g("stream_slot") << 36 | g("step_index") << 40 |
            g("gate") << 44 | g("structure") << 52 | g("wheel_unit") << 54 |
            g("cycle_step") << 57 | int(form_id) << 60)


NONE = 0xFFFF
role_tile = lambda r: tile(r << 16 | NONE)
value_tile = lambda v: tile(NONE << 16 | v)


def splitmix(x):
    x = (x ^ (x >> U64(30))) * U64(0xBF58476D1CE4E5B9)
    x = (x ^ (x >> U64(27))) * U64(0x94D049BB133111EB)
    return x ^ (x >> U64(31))


def atoms(tiles, dim):
    """One +1/-1 hypervector per 64-bit tile, regenerated from the tile alone, so the symbol
    codebook never has to be stored or sent."""
    t = np.array(tiles, dtype=U64)[:, None]
    words = splitmix(splitmix(t) + np.arange(1, dim // 64 + 1, dtype=U64) * U64(0x9E3779B97F4A7C15))
    bits = np.unpackbits(words.astype("<u8").view(np.uint8), axis=1, bitorder="little")
    return (bits.astype(np.int8) * 2 - 1)


def pack_sign(counts, tie):
    """Majority vote -> packed bits. A fixed random vector settles exact ties."""
    bits = (counts > 0) | ((counts == 0) & (tie > 0))
    return np.packbits(bits, axis=-1, bitorder="little").view("<u8")


def hamming(protos, q):
    return np.bitwise_count(protos ^ q).sum(axis=-1, dtype=np.int32)


class HDC:
    """Library of situations. `counts` is the editable form, `protos` the compact searchable form."""
    def __init__(self, dim=DIM, roles=FIELDS):
        self.dim = dim
        self.role = atoms([role_tile(r) for r in range(roles)], dim)
        self.value = atoms([value_tile(v) for v in range(VALUES)], dim)
        self.tie = atoms([tile(0, form_id=0)], dim)[0]
        self.bound = None if roles > 64 else self.role[:, None] * self.value[None]   # XOR in +1/-1 form

    def bundle(self, roles, vals):
        """Sum of bound facts. Integer, so adding then subtracting a fact is exact."""
        f = self.bound[roles, vals] if self.bound is not None else self.role[roles] * self.value[vals]
        return f.sum(axis=0, dtype=np.int16)

    def fit(self, S, spare=0):
        """`spare` reserves empty rows so that later additions do not copy the library."""
        self._c = np.zeros((len(S) + spare, self.dim), np.int16)
        self._p = np.zeros((len(S) + spare, self.dim // 64), np.uint64); self.n = 0
        for s in S: self.add(s)

    def add(self, s):
        c = self._c[self.n] = self.bundle(np.arange(len(s)), s)
        self._p[self.n] = pack_sign(c, self.tie); self.n += 1

    counts = property(lambda self: self._c[:self.n])
    protos = property(lambda self: self._p[:self.n])

    def classify(self, roles, vals):
        return int(hamming(self.protos, pack_sign(self.bundle(roles, vals), self.tie)).argmin())

    def read(self, k, role):
        """Unbind: ask situation k's single hypervector which value it holds for `role`."""
        cand = np.packbits(self.role[role] * self.value > 0, axis=1, bitorder="little").view("<u8")
        return int(hamming(cand, self.protos[k]).argmin())


# ---------------------------------------------------------------- synthetic world
# RandomState is used on purpose: NumPy guarantees its stream never changes between versions.
def make_world(rng, k_extra=0, fields=FIELDS, changed=CHANGED):
    fam = FAMILIES + -(-k_extra // VARIANTS)
    base = rng.randint(0, VALUES, (fam, fields))
    S = np.repeat(base, VARIANTS, axis=0)
    for s in S:
        idx = rng.permutation(fields)[:changed]
        s[idx] = rng.randint(0, VALUES, changed)
    return S[:K + k_extra]


def corrupt(rng, X, drop, spoof):
    """Remove `drop` of the facts, then replace `spoof` of the survivors with a wrong value.
    -1 marks a missing fact. Nothing tells the method which facts are false."""
    X = X.copy(); n, f = X.shape
    drop = np.broadcast_to(drop, n)[:, None]; spoof = np.broadcast_to(spoof, n)[:, None]
    order = rng.rand(n, f).argsort(1).argsort(1)
    n_drop = np.rint(drop * f); n_spoof = np.rint(spoof * (f - n_drop))
    wrong = (X + rng.randint(1, VALUES, X.shape)) % VALUES
    X = np.where((order >= n_drop) & (order < n_drop + n_spoof), wrong, X)
    X[order < n_drop] = -1
    return X


def onehot(X):
    out = np.zeros((len(X), FIELDS * VALUES), np.float32)
    i, j = np.nonzero(X >= 0); out[i, j * VALUES + X[i, j]] = 1
    return out


def overlap_classify(S, X):
    return np.array([(S == x).sum(1).argmax() for x in X])


def rule_correct(S, X, y):
    """Correct only if the true situation is consistent with every report AND no other one is."""
    ok = np.array([((S == x) | (x < 0)).all(1) for x in X])
    return ok[np.arange(len(y)), y] & (ok.sum(1) == 1)


def hdc_classify(h, X):
    return np.array([h.classify(r := np.nonzero(x >= 0)[0], x[r]) for x in X])


# ---------------------------------------------------------------- neural baseline
def train_mlp(S, rng, epochs, n_classes, seed):
    net = MLPClassifier((256,), learning_rate_init=2e-3, batch_size=128, random_state=seed)
    for e in range(epochs):
        if e == int(epochs * .7): net.set_params(learning_rate_init=5e-4); net._optimizer.learning_rate_init = 5e-4
        y = np.tile(np.arange(len(S)), 8)
        X = corrupt(rng, S[y], rng.uniform(0, .75, len(y)), rng.uniform(0, .4, len(y)))
        net.partial_fit(onehot(X), y, classes=np.arange(n_classes))
    return net


def timed(fn, reps=1):
    t = []
    for _ in range(reps):
        a = time.perf_counter(); out = fn(); t.append(time.perf_counter() - a)
    return float(np.median(t)), out


# ---------------------------------------------------------------- experiments
def exp_recovery(seed, cfg):
    """A. Recognise the situation from incomplete and partly false reports."""
    rng = np.random.RandomState(seed); S = make_world(rng, k_extra=10)
    S0 = S[:K]
    h = HDC(); t_hdc, _ = timed(lambda: h.fit(S0, spare=10))
    t_mlp, net = timed(lambda: train_mlp(S0, np.random.RandomState(seed + 100), cfg["epochs"], len(S), seed))
    acc = {}
    for drop in (0, .25, .5, .75):
        for spoof in (0, .1, .2, .3, .4):
            y = rng.randint(0, K, cfg["n"]); X = corrupt(rng, S0[y], drop, spoof)
            acc[f"{drop}/{spoof}"] = dict(
                hdc=float((hdc_classify(h, X) == y).mean()), overlap=float((overlap_classify(S0, X) == y).mean()),
                rule=float(rule_correct(S0, X, y).mean()), mlp=float((net.predict(onehot(X)) == y).mean()))
    # latency of one full decision, starting from the raw report
    y = rng.randint(0, K, 200); X = corrupt(rng, S0[y], .5, .2)
    lat = {n: float(np.median([timed(lambda: f(x[None]))[0] for x in X])) for n, f in dict(
        hdc=lambda x: hdc_classify(h, x), overlap=lambda x: overlap_classify(S0, x),
        mlp=lambda x: net.predict(onehot(x))).items()}
    size = dict(hdc_search=h.protos.nbytes, hdc_editable=h.counts.nbytes, overlap=S0.astype(np.uint8).nbytes,
                mlp=sum(w.nbytes for w in net.coefs_ + net.intercepts_))
    return dict(acc=acc), dict(latency_s=lat, build_s=dict(hdc=t_hdc, mlp=t_mlp)), size, (S, h, net)


def exp_dimension(seed, cfg):
    """A2. How many bits are needed? Half the facts missing, 20% of the rest false."""
    rng = np.random.RandomState(seed + 200); S = make_world(rng)
    y = rng.randint(0, K, cfg["n"]); X = corrupt(rng, S[y], .5, .2); out = {}
    for d in (512, 1024, 2048, 4096, 8192, 16384):
        h = HDC(d); h.fit(S); q = min(200, len(y))
        fill = [h.read(k, r) == S[k, r] for k, x in zip(y[:q], X[:q]) for r in np.nonzero(x < 0)[0]]
        out[str(d)] = dict(recognise=float((hdc_classify(h, X) == y).mean()), fill_missing=float(np.mean(fill)))
    out["overlap"] = dict(recognise=float((overlap_classify(S, X) == y).mean()), fill_missing=1.0)
    return out


def exp_new_knowledge(seed, cfg, world):
    """B. Ten new situations arrive after deployment. Can they be used, and is the old library intact?"""
    import copy
    S, h, net = world; rng = np.random.RandomState(seed + 300); new = np.arange(K, K + 10)
    def test_set(classes):
        y = rng.choice(classes, cfg["n"]); return corrupt(rng, S[y], .25, .1), y
    (Xo, yo), (Xn, yn) = test_set(np.arange(K)), test_set(new)
    score = lambda pred: dict(old=float((pred(Xo) == yo).mean()), new=float((pred(Xn) == yn).mean()))
    res, tim = {"mlp_before": score(lambda X: net.predict(onehot(X)))}, {}
    before = h.protos.copy()
    tim["hdc"], _ = timed(lambda: [h.add(S[k]) for k in new])
    assert np.array_equal(before, h.protos[:K])                      # old entries untouched
    res["hdc"] = score(lambda X: hdc_classify(h, X))
    tim["overlap"], T = timed(lambda: np.vstack([S[:K].astype(np.uint8), S[new].astype(np.uint8)]))
    res["overlap"] = score(lambda X: overlap_classify(T, X))
    def tune(replay, max_ep, stop):
        m = copy.deepcopy(net); r = np.random.RandomState(seed + 400); spent = 0; ep = 0
        while ep < max_ep:
            y = np.repeat(new, 200)
            if replay: y = np.concatenate([y, r.randint(0, K, 2000)])
            X = onehot(corrupt(r, S[y], r.uniform(0, .75, len(y)), r.uniform(0, .4, len(y))))
            spent += timed(lambda: m.partial_fit(X, y))[0]; ep += 1
            s = score(lambda X: m.predict(onehot(X)))
            if stop(s): break
        return s | {"epochs": ep}, spent
    goal = lambda s: s["new"] >= .98 and s["old"] >= res["mlp_before"]["old"] - .01
    res["mlp_finetune_new_only"], tim["mlp_finetune_new_only"] = tune(False, 60, lambda s: s["new"] >= .98)
    res["mlp_finetune_replay"], tim["mlp_finetune_replay"] = tune(True, 60, goal)
    res["mlp_finetune_replay"]["met_goal"] = bool(goal(res["mlp_finetune_replay"]))
    return res, tim


def exp_replan(seed, cfg, world):
    """C. Three honest sources each report 6 facts; one spoofing source reports 16 facts copied from a
    decoy situation. The source is later flagged and withdrawn. Is the COA right before and after?"""
    S, h, net = world; rng = np.random.RandomState(seed + 500); coa = rng.randint(0, COAS, len(S))
    hit = {m: [0, 0] for m in ("hdc", "overlap", "mlp")}; lat = {m: [] for m in hit}; n = cfg["episodes"]
    F = np.arange(FIELDS)
    for _ in range(n):
        s, decoy = rng.choice(K, 2, replace=False)
        src = [(r := rng.permutation(FIELDS)[:6], S[s, r]) for _ in range(3)]
        r = rng.permutation(FIELDS)[:16]; bad = (r, S[decoy, r])
        votes = np.zeros((FIELDS, VALUES), np.int16); state = np.zeros(DIM, np.int16)
        for a, b in src + [bad]:
            votes[a, b] += 1; state += h.bundle(a, b)
        clean = sum(h.bundle(a, b) for a, b in src)
        def plan_hdc(): return int(hamming(h.protos, pack_sign(state, h.tie)).argmin())
        def plan_tab(): return int(votes[F, S].sum(1).argmax())
        def plan_mlp():
            # vote counts as input: the best of four input forms tried (majority value scored far lower)
            return int(net.predict(votes.reshape(1, -1).astype(np.float32))[0])
        plans = dict(hdc=plan_hdc, overlap=plan_tab, mlp=plan_mlp)
        for m, p in plans.items(): hit[m][0] += coa[p()] == coa[s]
        def undo_h(): state.__isub__(h.bundle(*bad)); return plan_hdc()
        def undo_v(p): votes[bad] -= 1; return p()
        t, k = timed(undo_h); lat["hdc"].append(t); hit["hdc"][1] += coa[k] == coa[s]
        assert np.array_equal(state, clean)                          # withdrawal leaves no residue
        t, k = timed(lambda: undo_v(plan_tab)); lat["overlap"].append(t); hit["overlap"][1] += coa[k] == coa[s]
        t, k = timed(plan_mlp); lat["mlp"].append(t); hit["mlp"][1] += coa[k] == coa[s]
    return {m: dict(before=float(a / n), after=float(b / n)) for m, (a, b) in hit.items()}, \
           {m: float(np.median(t)) for m, t in lat.items()}


def exp_scaling(seed, cfg, near):
    """D. Larger states: each situation holds F facts drawn from 4096 possible (host, attribute) roles.
    Fixed-width hypervectors against an exact inverted index and a MinHash sketch of equal size.
    near=False: sibling situations differ in up to 25% of facts. near=True: in at most 8 facts, however
    large the state, which is the hard case for any fixed-width summary."""
    acc, tim = {}, {}; ROLES = 4096
    for F in (32, 64, 128, 256, 512):
        rng = np.random.RandomState(seed + 600 + F)
        R = np.repeat(np.array([rng.permutation(ROLES)[:F] for _ in range(FAMILIES)]), VARIANTS, axis=0)
        V = make_world(rng, fields=F, changed=8 if near else F // 4)
        ids = R * VALUES + V
        flat = ids.ravel(); order = flat.argsort(kind="stable")
        uniq, start = np.unique(flat[order], return_index=True); post = (order // F).astype(np.int32)
        ends = np.append(start[1:], flat.size)
        def index_q(r, v):
            q = r * VALUES + v; i = np.minimum(np.searchsorted(uniq, q), len(uniq) - 1); i = i[uniq[i] == q]
            if not len(i): return 0
            return int(np.bincount(np.concatenate([post[start[j]:ends[j]] for j in i]), minlength=K).argmax())
        n = cfg["n_scale"]; y = rng.randint(0, K, n); X = corrupt(rng, V[y], .5, .2)
        Q = [(R[k][m := x >= 0], x[m]) for k, x in zip(y, X)]
        methods = {"index": (index_q, flat.size * 4)}
        for d in (2048, 8192):
            h = HDC(d, ROLES)
            h._p = np.stack([pack_sign(h.bundle(r, v), h.tie) for r, v in zip(R, V)]); h.n = K
            methods[f"hdc{d}"] = (h.classify, h.protos.nbytes)
            salt = splitmix(np.arange(1, d // 32 + 1, dtype=U64))[:, None]
            sk = lambda q, salt=salt: (splitmix(q.astype(U64)[None] ^ salt) >> U64(32)).min(1).astype(np.uint32)
            lib = np.stack([sk(i) for i in ids])
            methods[f"minhash{d}"] = (lambda r, v, lib=lib, sk=sk: int((lib == sk(r * VALUES + v)).sum(1).argmax()), lib.nbytes)
        acc[str(F)], tim[str(F)] = {}, {}
        for name, (f, size) in methods.items():
            t, p = zip(*[timed(lambda: f(r, v)) for r, v in Q])
            acc[str(F)][name] = dict(acc=float(np.mean(np.array(p) == y)), bytes=int(size)); tim[str(F)][name] = float(np.median(t))
    return acc, tim


def exp_sharing(seed, cfg):
    """E. Four nodes watch the same 256-fact situation; each sees its own half of the facts, 20% of
    them false. Each may send only B bytes, and 30% of the 8-byte packets are lost. How often does the
    receiver identify the situation? Facts are sent either as 2-byte codes (needs a closed vocabulary
    agreed in advance) or as 8-byte tiles; hypervector and MinHash nodes each send a different slice."""
    F, ROLES, D, NODES = 256, 4096, 16384, 4; out = {}
    for near in (False, True):
        rng = np.random.RandomState(seed + 800 + near)
        R = np.repeat(np.array([rng.permutation(ROLES)[:F] for _ in range(FAMILIES)]), VARIANTS, axis=0)
        V = make_world(rng, fields=F, changed=8 if near else F // 4); ids = R * VALUES + V
        h = HDC(D, ROLES); P = np.stack([pack_sign(h.bundle(a, b), h.tie) for a, b in zip(R, V)])
        salt = splitmix(np.arange(1, D // 32 + 1, dtype=U64))[:, None]
        sk = lambda q: (splitmix(q.astype(U64)[None] ^ salt) >> U64(32)).min(1).astype(np.uint32)
        M = np.stack([sk(i) for i in ids])
        member = np.zeros((ROLES * VALUES, K), np.uint8); member[ids.T, np.arange(K)] = 1
        res = {}
        for B in (32, 64, 128, 256, 512):
            score = dict(facts2=0, tiles8=0, hdc=0, minhash=0)
            for _ in range(cfg["n_share"]):
                y = rng.randint(K); tot = {m: np.zeros(K, np.int64) for m in score}
                for i in range(NODES):
                    x = corrupt(rng, V[y][None], .5, .2)[0]; m = np.nonzero(x >= 0)[0]; rr, vv = R[y][m], x[m]
                    q = rng.permutation(rr * VALUES + vv); got = rng.rand(B // 8) >= .3      # surviving packets
                    f2 = q[:B // 2]; tot["facts2"] += member[f2[np.repeat(got, 4)[:len(f2)]]].sum(0, dtype=np.int64)
                    f8 = q[:B // 8]; tot["tiles8"] += member[f8[got[:len(f8)]]].sum(0, dtype=np.int64)
                    w = np.arange(i * B // 8, (i + 1) * B // 8)[got]                         # 64-bit words sent
                    tot["hdc"] -= hamming(P[:, w], pack_sign(h.bundle(rr, vv), h.tie)[w])
                    j = np.stack([2 * w, 2 * w + 1], 1).ravel(); tot["minhash"] += (M[:, j] == sk(q)[j]).sum(1)
                for k in score: score[k] += int(tot[k].argmax()) == y
            res[str(B)] = {k: v / cfg["n_share"] for k, v in score.items()}
        out["near" if near else "far"] = res
    return out


# ---------------------------------------------------------------- reporting
def agg(rows):
    """Mean and standard deviation over seeds, for arbitrarily nested dicts of numbers."""
    if isinstance(rows[0], dict): return {k: agg([r[k] for r in rows]) for k in rows[0]}
    return dict(mean=float(np.mean(rows)), sd=float(np.std(rows, ddof=1)) if len(rows) > 1 else 0.0)


def report(R):
    A, T = agg(R["accuracy"]), agg(R["timing"]); S = R["sizes"]
    p = lambda c: f"{100 * c['mean']:.1f} ± {100 * c['sd']:.1f}"
    def t(c): s = c["mean"]; return f"{s:.2f} s" if s >= 1 else f"{s * 1e3:.2f} ms" if s >= 1e-3 else f"{s * 1e6:.0f} µs"
    kb = lambda b: f"{b / 1024:,.0f} KB"
    L = ["# Results", "", f"Seeds: {R['config']['seeds']}. Values are percent, mean ± standard deviation over seeds. "
         f"Accuracy fingerprint: `{R['fingerprint'][:16]}`", "", f"Machine: {R['machine']}", "",
         "## A. Correct situation recognised (1 of 500)", "",
         "| Facts missing | Rest that is false | Hypervector | Overlap table | Neural net | Exact rule |", "|---|---|---|---|---|---|"]
    for k, v in A["recovery"]["acc"].items():
        d, s = map(float, k.split("/")); L.append(f"| {d:.0%} | {s:.0%} | {p(v['hdc'])} | {p(v['overlap'])} | {p(v['mlp'])} | {p(v['rule'])} |")
    L += ["", "| | Hypervector | Overlap table | Neural net |", "|---|---|---|---|",
          f"| Stored size | {kb(S['hdc_search'])} search, {kb(S['hdc_editable'])} editable | {kb(S['overlap'])} | {kb(S['mlp'])} |",
          "| One decision | " + " | ".join(t(T["recovery"]["latency_s"][m]) for m in ("hdc", "overlap", "mlp")) + " |",
          f"| Build or train | {t(T['recovery']['build_s']['hdc'])} | none | {t(T['recovery']['build_s']['mlp'])} |",
          "", "## A2. Hypervector width (50% missing, 20% of the rest false)", "",
          "| Bits | Situation recognised | Missing value read back by unbinding |", "|---|---|---|"]
    L += [f"| {k} | {p(v['recognise'])} | {p(v['fill_missing'])} |" for k, v in A["dimension"].items()]
    L += ["", "## B. Ten new situations added after deployment (25% missing, 10% of the rest false)", "",
          "| Method | New situations | Original 500 | Update time |", "|---|---|---|---|"]
    for k, n in dict(hdc="Hypervector", overlap="Overlap table", mlp_finetune_new_only="Neural net, tuned on new only",
                     mlp_finetune_replay="Neural net, tuned with replay").items():
        v = A["new_knowledge"][k]; L.append(f"| {n} | {p(v['new'])} | {p(v['old'])} | {t(T['new_knowledge'][k])} |")
    L += ["", f"Neural net on the original 500 before the update: {p(A['new_knowledge']['mlp_before']['old'])}.",
          "", "## C. Correct COA while a spoofing source is trusted, and after it is withdrawn", "",
          "| Method | Before | After | Withdraw and replan |", "|---|---|---|---|"]
    for k, n in dict(hdc="Hypervector", overlap="Overlap table", mlp="Neural net").items():
        v = A["replan"][k]; L.append(f"| {n} | {p(v['before'])} | {p(v['after'])} | {t(T['replan'][k])} |")
    L += ["", "## D. Larger states (50% missing, 20% of the rest false)", "",
          "Each cell: accuracy, library size, time per decision."]
    for key, title in dict(scaling="Similar situations differ in up to 25% of their facts",
                           scaling_near="Similar situations differ in at most 8 facts (hard case)").items():
        L += ["", f"**{title}**", "", "| Facts per situation | Exact index | Hypervector 2048 | MinHash, same size | "
              "Hypervector 8192 | MinHash, same size |", "|---|---|---|---|---|---|"]
        for F, v in A[key].items():
            L.append(f"| {F} | " + " | ".join(f"{100 * v[m]['acc']['mean']:.1f}, {kb(v[m]['bytes']['mean'])}, {t(T[key][F][m])}"
                     for m in ("index", "hdc2048", "minhash2048", "hdc8192", "minhash8192")) + " |")
    L += ["", "## E. Sharing between four nodes over a lossy link (256-fact situations, 30% packet loss)"]
    for key, title in dict(far="Similar situations differ in up to 25% of their facts",
                           near="Similar situations differ in at most 8 facts (hard case)").items():
        L += ["", f"**{title}**", "", "| Bytes sent per node | Hypervector slice | MinHash slice | Facts as 2-byte codes | Facts as 8-byte tiles |",
              "|---|---|---|---|---|"]
        L += [f"| {B} | " + " | ".join(p(v[m]) for m in ("hdc", "minhash", "facts2", "tiles8")) + " |" for B, v in A["sharing"][key].items()]
    return "\n".join(L) + "\n"


def cpu_name():
    try: return next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    except Exception: return platform.processor() or platform.machine()


def run_seed(s, cfg):
    a1, t1, size, world = exp_recovery(s, cfg)
    a2 = exp_dimension(s, cfg); a3, t3 = exp_new_knowledge(s, cfg, world); a4, t4 = exp_replan(s, cfg, world)
    (a5, t5), (a6, t6) = exp_scaling(s, cfg, False), exp_scaling(s, cfg, True)
    return (dict(recovery=a1, dimension=a2, new_knowledge=a3, replan=a4, scaling=a5, scaling_near=a6, sharing=exp_sharing(s, cfg)),
            dict(recovery=t1, new_knowledge=t3, replan=t4, scaling=t5, scaling_near=t6), size)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--seeds", type=int, default=5); ap.add_argument("--out", default="results")
    ap.add_argument("--jobs", type=int, default=1, help="seeds run in parallel; use 1 for trustworthy timings"); a = ap.parse_args()
    cfg = dict(seeds=1 if a.quick else a.seeds, n=200 if a.quick else 1000, episodes=100 if a.quick else 1000,
               n_scale=100 if a.quick else 400, n_share=100 if a.quick else 400, epochs=10 if a.quick else 60)
    assert tile(68231731, 1, scale=3, stream_slot=2, step_index=4, gate=165, structure=1, wheel_unit=2,
                cycle_step=3) == 0x169A542304112233                  # SHD-CCP-core golden vector
    t0 = time.time(); runs = []
    if a.jobs == 1:
        for s in range(cfg["seeds"]): runs.append(run_seed(s, cfg)); print(f"seed {s} done, {time.time() - t0:.0f} s", flush=True)
    else:
        with ProcessPoolExecutor(a.jobs) as ex: runs = list(ex.map(run_seed, range(cfg["seeds"]), [cfg] * cfg["seeds"]))
    accs, tims, size = [r[0] for r in runs], [r[1] for r in runs], runs[-1][2]
    # The fingerprint covers the methods that use integer arithmetic only. Neural-net training is
    # floating point and can differ in the last digits between CPUs.
    drop_mlp = lambda o: {k: drop_mlp(v) for k, v in o.items() if not k.startswith("mlp")} if isinstance(o, dict) else o
    fp = hashlib.sha256(json.dumps([drop_mlp(x) for x in accs], sort_keys=True).encode()).hexdigest()
    R = dict(config=cfg, fingerprint=fp, sizes=size, accuracy=accs, timing=tims,
             machine=f"{cpu_name()}, {os.environ['OMP_NUM_THREADS']} thread, {a.jobs} job(s), Python {platform.python_version()}, "
                     f"NumPy {np.__version__}, scikit-learn {sklearn.__version__}")
    os.makedirs(a.out, exist_ok=True)
    json.dump(R, open(f"{a.out}/results.json", "w"), indent=1)
    md = report(R); open(f"{a.out}/results.md", "w", encoding="utf-8").write(md)
    print(md); print(f"total {time.time() - t0:.0f} s, fingerprint {fp[:16]}")


if __name__ == "__main__":
    main()
