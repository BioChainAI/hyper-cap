#!/usr/bin/env python3
"""Checks that this repository reads and writes the twelve default layouts exactly as the ecosystem does.

Run:  python protocol/test_kernels.py                          golden words, round trips, the envelope, the benchmark's packer
      python protocol/test_kernels.py --upstream ../SHD-CCP    also compares with SHD-CCP's own files and reference codec
"""
import argparse, ast, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kernels as K

GOLDEN = [   # published elsewhere, not produced here
    ("SHD-CCP-core spec/golden_vectors.json form1_sample", "einstein-tile", 0x169A542304112233,
     dict(form_id=1, cycle_step=3, wheel_unit=2, structure=1, gate=165, step_index=4, stream_slot=2, scale=3, core=68231731)),
    ("SHD-CCP-core RFC 07 contract vector", "blackwell-word", 0x9841D88D8B003CEA, dict(form_id=9, payload16=60)),
    ("SHD-CCP default_layouts.md, rain CAUSES 60%", "style-word", 0x9889CE71261658AA, dict(form_id=9, style=2, on=1, amount=600)),
    ("SHD-CCP default_layouts.md, word 0 CAUSES word 1, 60%", "style-link", 0xF000000001165801, {"from": 0, "to": 1, "style": 2, "on": 1, "amount": 600, "back": 1}),
]
n = 0


def check(name, ok):
    global n
    if not ok: sys.exit(f"FAIL  {name}")
    n += 1; print(f"ok    {name}")


def refused(f, *a, **k):
    try: f(*a, **k)
    except ValueError: return True
    return False


def random_word(name, rnd):
    L, v = K.LAYOUTS[name], {}
    for f in L["fields"]:
        size = 1 << f["width"]
        v[f["name"]] = 0 if f.get("zero") else rnd.randrange(size) - (size // 2 if f.get("signed") else 0)
    v["form_id"] = rnd.randint(*L["forms"])
    return K.pack(name, **v), v


def benchmark_packer():
    """tile() from benchmarks/hdc_benchmark.py, taken from its source so that scikit-learn is not needed."""
    src = open(os.path.join(HERE, "..", "benchmarks", "hdc_benchmark.py"), encoding="utf-8").read()
    ns = {}; exec(compile(ast.Module([x for x in ast.parse(src).body if getattr(x, "name", "") == "tile"], []), "tile", "exec"), ns)
    return ns["tile"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--upstream", help="path to a BioChainAI/SHD-CCP checkout"); a = ap.parse_args()
    rnd = random.Random(12)
    check("there are twelve, numbered 1 to 12", [L["number"] for L in K.LAYOUTS.values()] == list(range(1, 13)))
    check("each covers every bit once, with a 4-bit Form ID at bits 60-63", all(
        sorted(b for f in L["fields"] for b in range(f["lsb"], f["lsb"] + f["width"])) == list(range(64))
        and [(f["lsb"], f["width"]) for f in L["fields"] if f["name"] == "form_id"] == [(60, 4)] for L in K.LAYOUTS.values()))
    for src, name, word, fields in GOLDEN:
        got = K.unpack(name, word)
        check(f"golden word {word:016X}: {src}", all(got[k] == v for k, v in fields.items()) and K.pack(name, **got) == word)
    for name in K.LAYOUTS:
        ok = True
        for _ in range(200):
            w, v = random_word(name, rnd); got = K.unpack(name, w)
            ok &= all(got[k] == x for k, x in v.items() if k != "parity")
        check(f"{name}: 200 random words round-trip", ok)
    check("a Form of 0xFF does not fit any layout", all(refused(K.pack, name, form_id=0xFF) for name in K.LAYOUTS))
    w, _ = random_word("blackwell-word", rnd)
    check("one word can be legal under several layouts, so a bare word needs a Kind",
          sum(not refused(K.unpack, name, w) for name in K.LAYOUTS) > 1)

    tile = benchmark_packer(); names = [f["name"] for f in K.LAYOUTS["einstein-tile"]["fields"] if f["name"] not in ("core", "form_id")]
    ok = True
    for _ in range(1000):
        w, v = random_word("einstein-tile", rnd); ok &= tile(v["core"], v["form_id"], **{k: v[k] for k in names}) == w
    check("the benchmark's tile() writes layout 1: 1,000 random words agree", ok)

    for k in (10, 12, 14):
        ok = True
        for kind in (1, 3, 9, 10):
            words = [random_word(rnd.choice(K.layouts_of(kind)), rnd)[0] if kind != 10 else
                     K.pack("style-link", **{"from": i, "to": i + 1, "style": 4, "on": 1, "back": 1}) for i in range(k - 2)]
            lanes = K.seal_frame(kind, words, k); ok &= len(lanes) == k and K.open_envelope(lanes) == [(kind, words, None)]
        check(f"a frame with {k} data lanes carries {k - 2} words ({64 * (k - 2)} bits) of Kind 1, 3, 9 or 10", ok)
    words = [random_word("blackwell-word", rnd)[0] for _ in range(8)]; lanes = K.seal_frame(3, words)
    flip = lambda l, i, b: [w ^ (1 << b) if j == i else w for j, w in enumerate(l)]
    check("Kind 3: all 512 single-bit flips in the 8 words are repaired",
          all(K.open_envelope(flip(lanes, i, b)) == [(3, words, (i - 1, b))] for i in range(1, 9) for b in range(64)))
    words = [random_word("einstein-tile", rnd)[0] for _ in range(8)]; lanes = K.seal_frame(9, words)
    check("Kind 9: all 640 single-bit flips in the 10 data lanes are detected, none repaired",
          all(refused(K.open_envelope, flip(lanes, i, b)) for i in range(10) for b in range(64)))
    ok = True
    for kind, name in ((11, "style-link"), (12, "verse-tile"), (13, "owl-codex-packet")):
        words = [random_word(name, rnd)[0] for _ in range(8)]; lanes = K.seal_frame(kind, words)
        ok &= K.layouts_of(kind) == [name] and K.open_envelope(lanes) == [(kind, words, None)]
        ok &= K.open_envelope(flip(lanes, 1, 60)) == [(11, words, (0, 60))] if kind == 11 else refused(K.open_envelope, flip(lanes, 1, 60))
    check("Kinds 11, 12 and 13 travel in a frame; only Kind 11 repairs a flipped bit by itself", ok)
    check("only layout 8 has no Kind, so it cannot be sealed", [L["number"] for L in K.LAYOUTS.values() if not L["kinds"]] == [8])

    if a.upstream:
        up = os.path.join(a.upstream, "SHD-CCP_Kernel_Ontology")
        for f in ("default_layouts.json", "carrier_kinds.json"):
            check(f"{f} is byte-identical to SHD-CCP's", open(os.path.join(HERE, f), "rb").read() ==
                  open(os.path.join(up, "00_Ontology_Core", f), "rb").read())
        sys.path.insert(0, os.path.join(up, "Agent_Tooling")); import interop as ix, layouts as ly
        ok = all(ly.pack(name, **v) == w for name in K.LAYOUTS for w, v in (random_word(name, rnd) for _ in range(200)))
        check("2,400 random words: SHD-CCP's reference codec writes the same bits", ok)
        for kind, name in ((3, "blackwell-word"), (9, "einstein-tile")):
            words = [random_word(name, rnd)[0] for _ in range(8)]; body = b"".join(w.to_bytes(8, "big") for w in words)
            sealed = ix.seal([ix.Segment(ix.KINDS[kind]["name"], body)])
            check(f"Kind {kind} frames: each side opens what the other sealed", sealed == K.seal_frame(kind, words) and
                  ix.open_envelope(K.seal_frame(kind, words))[0].words == words and K.open_envelope(sealed)[0][1] == words)
    print(f"\n{n} checks pass")


if __name__ == "__main__":
    main()
