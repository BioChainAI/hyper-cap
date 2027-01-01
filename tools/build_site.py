#!/usr/bin/env python3
"""Build docs/assets/js/data.js from the results files.

Every number the site shows comes from benchmarks/results/*/results.json,
verification/results.json, research/links/experiments/results.json,
research/plan-and-seal/results.json or the byte accounting in research/cryptographic/experiments/overhead.md. The twelve
kernel layouts come from protocol/, the copy of SHD-CCP's files.

Run from anywhere:  python tools/build_site.py
"""
import json, os, re, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))


def dig(row, path):
    for k in path:
        row = row[k]
    return row


def mean(rows, path, pct=False, nd=1):
    vals = [dig(r, path) for r in rows]
    m = st.fmean(vals)
    return round(100 * m, nd) if pct else m


def overhead_tables(md):
    """Parse overhead.md back into {frames: {scheme: [A, B, C]}} bytes per frame."""
    out, frames = {}, None
    for line in md.splitlines():
        m = re.match(r"## Session of ([\d,]+) frames", line)
        if m:
            frames = int(m.group(1).replace(",", ""))
            out[frames] = {}
            continue
        m = re.match(r"\|\s*(FN-DSA-\d+|SQIsign-I)\s*\|(.+)\|", line)
        if m and frames:
            cells = [c.strip() for c in m.group(2).split("|") if c.strip()]
            vals = []
            for c in cells:
                b = re.match(r"([\d,.]+) B \((\d+)%\)", c)
                vals.append([float(b.group(1).replace(",", "")), int(b.group(2))] if b else None)
            out[frames][m.group(1)] = vals
    return out


def main():
    h, p = J("benchmarks", "results", "hdc", "results.json"), J("benchmarks", "results", "plan", "results.json")
    v, lk = J("verification", "results.json"), J("research", "links", "experiments", "results.json")
    A, T, PA, PT = h["accuracy"], h["timing"], p["accuracy"], p["timing"]

    miss = ["0", "0.25", "0.5", "0.75"]
    false = ["0", "0.1", "0.2", "0.3", "0.4"]
    flat = {f"{mi}/{fa}": {m: mean(A, ["recovery", "acc", f"{mi}/{fa}", m], pct=True)
                           for m in ("hdc", "overlap", "mlp", "rule")}
            for mi in miss for fa in false}

    dims = ["512", "1024", "2048", "4096", "8192"]
    dimension = {d: {k: mean(A, ["dimension", d, k], pct=True) for k in ("recognise", "fill_missing")} for d in dims}

    share_methods = ("hdc", "minhash", "facts2", "tiles8")
    sharing = {w: {b: {m: mean(A, ["sharing", w, b, m], pct=True) for m in share_methods}
                   for b in ("32", "64", "128", "256", "512")}
               for w in ("far", "near")}

    scale_methods = ("index", "hdc2048", "minhash2048", "hdc8192", "minhash8192")
    scaling = {w: {n: {m: {"acc": mean(A, [w, n, m, "acc"], pct=True),
                          "bytes": dig(A[0], [w, n, m, "bytes"]),
                          "latency_us": round(1e6 * mean(T, [w.replace("scaling", "scaling"), n, m]), 1)}
                      for m in scale_methods}
                   for n in ("32", "64", "128", "256", "512")}
               for w in ("scaling", "scaling_near")}

    plan_methods = ("hdc", "steps", "facts", "wl", "align", "hdc_align", "facts_align")
    pnoise = {k: {m: {"top1": mean(PA, ["noise", k, m, "top1"], pct=True),
                      "ms": round(1e3 * mean(PT, ["noise", k, m]), 2)}
                  for m in plan_methods}
              for k in PA[0]["noise"].keys()}
    decoy = {m: {"before": mean(PA, ["decoy", m, "before"], pct=True),
                 "after": mean(PA, ["decoy", m, "after"], pct=True)} for m in plan_methods}
    lengths = ["8", "16", "32", "64"]
    length_methods = ("hdc2048", "hdc8192", "facts", "wl", "align")
    length = {n: {m: {"top1": mean(PA, ["length", n, m, "top1"], pct=True),
                      "bytes": p["sizes"][n].get(m)}
                  for m in length_methods if m in PA[0]["length"][n]}
              for n in lengths}

    timing = {
        "recognise_us": {m: round(1e6 * mean(T, ["recovery", "latency_s", m]), 1) for m in ("hdc", "overlap", "mlp")},
        "build_s": {m: round(mean(T, ["recovery", "build_s", m]), 2) for m in ("hdc", "mlp")},
        "add_ten_ms": {m: round(1e3 * mean(T, ["new_knowledge", m]), 2)
                       for m in ("hdc", "overlap", "mlp_finetune_new_only", "mlp_finetune_replay")},
        "replan_ms": {m: round(1e3 * mean(T, ["replan", m]), 2) for m in ("hdc", "overlap", "mlp")},
    }
    replan = {m: {k: mean(A, ["replan", m, k], pct=True) for k in ("before", "after")} for m in ("hdc", "overlap", "mlp")}
    new_knowledge = {m: {k: mean(A, ["new_knowledge", m, k], pct=True) for k in ("old", "new")}
                     for m in ("hdc", "overlap", "mlp_before", "mlp_finetune_replay")}

    keep = ("key", "title", "source", "claim", "status", "findings", "use")
    spec = J("protocol", "default_layouts.json")
    kernels = {"layouts": [{k: L.get(k) for k in ("number", "id", "name", "holds", "forms", "kinds", "even_parity", "fields")}
                           for L in spec["layouts"]],
               "styles": spec["styles"], "kinds": {k: v["name"] for k, v in J("protocol", "carrier_kinds.json")["kinds"].items()}}
    data = {
        "kernels": kernels,
        "fingerprints": {"hdc": h["fingerprint"][:16], "plan": p["fingerprint"][:16],
                         "math": v["fingerprint"], "links": lk["fingerprint"]},
        "env": {"machine": h["machine"], "python": v["python"], "numpy": v["numpy"],
                "hdc_config": h["config"], "plan_config": p["config"], "plan_settings": p["settings"]},
        "flat": flat, "dimension": dimension, "sharing": sharing, "scaling": scaling,
        "sizes": h["sizes"], "timing": timing, "replan": replan, "new_knowledge": new_knowledge,
        "plan": {"noise": pnoise, "decoy": decoy, "length": length, "sizes": p["sizes"]},
        "checks": [{k: c[k] for k in keep} for c in v["checks"]],
        "linksChecks": [{k: c[k] for k in keep} for c in lk["checks"]],
        "seal": J("research", "plan-and-seal", "results.json"),
        "overhead": overhead_tables(open(os.path.join(ROOT, "research", "cryptographic", "experiments",
                                                      "overhead.md"), encoding="utf-8").read()),
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    out = os.path.join(ROOT, "docs", "assets", "js", "data.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("/* Generated by tools/build_site.py from the results files. Do not edit by hand. */\n")
        f.write("window.HCDATA = " + blob + ";\n")
    print("wrote docs/assets/js/data.js", os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
