#!/usr/bin/env python3
"""Checks that suite.py, suite.html and protocol/ agree, and refreshes what suite.html carries.

    python test_suite.py                 shared data in step, layouts match protocol/, browser engine matches Python (needs Node.js)
    python test_suite.py --full          the same at full size
    python test_suite.py --write         copy the shared tables and results/*.json from Python into suite.html first
    python test_suite.py --benchmarks    also check that hypervectors match benchmarks/hdc_benchmark.py (needs NumPy and scikit-learn)
"""
import argparse, concurrent.futures, json, os, random, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import suite as S
HTML = os.path.join(HERE, "suite.html"); ROOT = os.path.dirname(HERE)
SHARED = {k: getattr(S, k) for k in "VERSION SEEDS SPEC HOW LAYOUT_TEXT ROW_PARITY GOLDEN GOLDEN_FRAME".split()}
block = lambda d: json.dumps(d, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
NODE = """const fs=require('fs'),h=fs.readFileSync(process.argv[1],'utf8'),get=id=>h.split('id="'+id+'">')[1].split('</script>')[0];
const E=new Function(get('engine')+';return makeEngine')()(JSON.parse(get('shared')));console.log(E.runOne(process.argv[2],process.argv[3]).fingerprint)"""


def check(name, ok):
    print("ok   " if ok else "FAIL ", name)
    if not ok: sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    for f in ("write", "full", "benchmarks"): ap.add_argument("--" + f, action="store_true")
    a = ap.parse_args(); profile = "full" if a.full else "quick"; results = {p: load(HERE, "results", p + ".json") for p in S.SEEDS}; want = dict(shared=SHARED, supplied=results)
    html = open(HTML, encoding="utf-8").read()
    if a.write:
        for k, d in want.items(): html = re.sub(r'(<script type="application/json" id="%s">).*?(</script>)' % k, lambda m: m[1] + block(d) + m[2], html, flags=re.S)
        open(HTML, "w", encoding="utf-8").write(html)
    for k, d in want.items(): check(f"suite.html carries the current {k} data", f'id="{k}">' + block(d) + "</script>" in html)
    check("suite.html loads nothing from elsewhere", not re.search(r"(src|href)\s*=\s*[\"']?https?:|@import|url\(|fetch\(", html))
    P = load(ROOT, "protocol", "default_layouts.json")["layouts"]; kinds = load(ROOT, "protocol", "carrier_kinds.json")["kinds"]
    mine = [(i, L["number"], list(L["forms"]), L["kinds"], L["even"], L["fields"]) for i, L in S.LAYOUTS.items()]
    theirs = [(L["id"], L["number"], L["forms"], L["kinds"], bool(L.get("even_parity")), [(f["name"], f["lsb"], f["width"], bool(f.get("signed")), bool(f.get("zero"))) for f in L["fields"]]) for L in P]
    check("the twelve layouts equal protocol/default_layouts.json", mine == theirs)
    check("row parity equals protocol/carrier_kinds.json", S.ROW_PARITY == {int(k): v["row_parity"] for k, v in kinds.items() if v["body"] == "words" and k != "8"})
    if a.benchmarks:
        sys.path.insert(0, os.path.join(ROOT, "benchmarks")); import hdc_benchmark as B
        h, H, rnd = B.HDC(), S.Facts(8192), random.Random(1); ok = True
        for _ in range(20):
            r = rnd.sample(range(32), rnd.randint(5, 32)); v = [rnd.randrange(16) for _ in r]
            ok &= B.pack_sign(h.bundle(r, v), h.tie).tobytes() == H.encode(list(zip(r, v))).to_bytes(1024, "little")
        check("hypervectors equal benchmarks/hdc_benchmark.py bit for bit", ok)
    browser = lambda r: subprocess.run(["node", "-e", NODE, HTML, r["id"], profile], stdout=subprocess.PIPE, text=True).stdout.strip()
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = results[profile]["results"]
        for r, got in zip(rows, pool.map(browser, rows)): check(f"browser engine gives Python's counts: {r['id']} ({profile})", got == r["fingerprint"])


if __name__ == "__main__": main()
