#!/usr/bin/env python3
"""Build docs/index.html from docs/viewer.template.html and the results files.

Run from anywhere:  python tools/build_viewer.py
Every number the viewer shows comes from benchmarks/results/*/results.json or verification/results.json.
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))


def mean(rows, *path):
    vals = []
    for r in rows:
        for k in path: r = r[k]
        vals.append(r)
    return round(100 * float(np.mean(vals)), 1)


def main():
    h, p, v = J("benchmarks", "results", "hdc", "results.json"), J("benchmarks", "results", "plan", "results.json"), J("verification", "results.json")
    A = h["accuracy"]
    flat = {c: {m: mean(A, "recovery", "acc", c, m) for m in ("hdc", "overlap", "mlp", "rule")} for c in ("0.5/0.2", "0.75/0.2")}
    P = p["accuracy"]; key = "30/0.5/0.1"
    plan = {m: mean(P, "noise", key, m, "top1") for m in ("hdc", "steps", "facts", "wl", "align", "hdc_align", "facts_align")}
    decoy = {m: mean(P, "decoy", m, "after") for m in ("hdc", "facts", "align", "hdc_align")}
    length = {n: {m: mean(P, "length", n, m, "top1") for m in ("hdc2048", "facts")} for n in ("8", "16", "32", "64")}
    sizes = {n: {m: p["sizes"][n][m] for m in ("hdc2048", "facts")} for n in ("8", "16", "32", "64")}
    share = {b: {m: mean(A, "sharing", "far", b, m) for m in ("hdc", "minhash", "facts2", "tiles8")} for b in ("32", "64", "128")}
    near = {b: {m: mean(A, "sharing", "near", b, m) for m in ("hdc", "minhash", "facts2", "tiles8")} for b in ("32", "64", "128")}
    data = dict(fingerprints=dict(hdc=h["fingerprint"][:16], plan=p["fingerprint"][:16], math=v["fingerprint"]),
                flat=flat, plan=plan, decoy=decoy, length=length, sizes=sizes, share=share, near=near,
                checks=[{k: c[k] for k in ("key", "title", "source", "claim", "status", "findings", "use")} for c in v["checks"]])
    t = open(os.path.join(ROOT, "docs", "viewer.template.html"), encoding="utf-8").read()
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    open(os.path.join(ROOT, "docs", "index.html"), "w", encoding="utf-8").write(t.replace("/*DATA*/null", blob))
    print("wrote docs/index.html")


if __name__ == "__main__":
    main()
