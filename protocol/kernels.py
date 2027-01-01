#!/usr/bin/env python3
"""The twelve default 64-bit SHD-CCP kernel layouts, and the envelope that says which one a word uses.

default_layouts.json and carrier_kinds.json are unchanged copies from BioChainAI/SHD-CCP (MIT). Every layout in this
file is read from them, so nothing here defines a field. Python standard library only.

    pack("einstein-tile", form_id=15, core=7)     fields -> word
    unpack("einstein-tile", word)                 word -> fields, refusing what the layout does not allow
    seal(9, words)                                one envelope: Carrier header, words, XOR of all before it
    open_envelope(words)                          [(kind, words, corrected)], refusing damage it cannot repair
    seal_frame(9, words, k=10)                    the k data lanes of one 1,024-bit frame
"""
import json, os
from functools import reduce

HERE = os.path.dirname(os.path.abspath(__file__))
_load = lambda name: json.load(open(os.path.join(HERE, name), encoding="utf-8"))
SPEC = _load("default_layouts.json")
KINDS = {int(k): v for k, v in _load("carrier_kinds.json")["kinds"].items()}
LAYOUTS = {L["id"]: L for L in SPEC["layouts"]}           # the twelve; the legacy layout is never written
STYLES = ["", *SPEC["styles"]]
M64 = (1 << 64) - 1
xor = lambda words: reduce(lambda a, b: a ^ b, words, 0)
even = lambda word: word.bit_count() % 2 == 0


def pack(layout_id, **values):
    """Fields left out are 0, except a Form with one legal value. Even parity is filled in where the layout has it."""
    L = LAYOUTS[layout_id]; lo, hi = L["forms"]
    if lo == hi: values.setdefault("form_id", lo)
    word = 0
    for f in L["fields"]:
        v, size = values.pop(f["name"], 0), 1 << f["width"]
        low, high = (-size // 2, size // 2) if f.get("signed") else (0, size)
        if type(v) is not int or not low <= v < high: raise ValueError(f"{layout_id}: {f['name']} = {v!r} does not fit")
        word |= (v % size) << f["lsb"]
    if values: raise ValueError(f"{layout_id} has no field {', '.join(values)}")
    if L.get("even_parity") and not even(word): word ^= 1 << 59
    unpack(layout_id, word)
    return word


def unpack(layout_id, word):
    L, out = LAYOUTS[layout_id], {}
    if type(word) is not int or not 0 <= word <= M64: raise ValueError("not a 64-bit word")
    for f in L["fields"]:
        v = word >> f["lsb"] & (1 << f["width"]) - 1
        if f.get("signed") and v >> f["width"] - 1: v -= 1 << f["width"]
        if f.get("zero") and v: raise ValueError(f"{layout_id}: {f['name']} must be 0")
        out[f["name"]] = v
    if not L["forms"][0] <= out["form_id"] <= L["forms"][1]: raise ValueError(f"{layout_id} does not use Form {out['form_id']}")
    if L.get("even_parity") and not even(word): raise ValueError(f"{layout_id}: odd parity")
    return out


def layouts_of(kind):
    """The layouts a Carrier Kind may hold. Kind 1 holds the five modes and Kind 10 two layouts; the Form picks one."""
    return [L["id"] for L in LAYOUTS.values() if kind in L["kinds"]]


def layout_of(kind, word):
    """Which of the twelve a word uses. Needs the Kind: a bare word does not say, because the layouts share Forms."""
    for name in layouts_of(kind):
        lo, hi = LAYOUTS[name]["forms"]
        if lo <= word >> 60 <= hi: return name
    raise ValueError(f"Kind {kind} has no default layout for Form {word >> 60}")


def seal(kind, words, sequence=0):
    if kind not in KINDS or not layouts_of(kind) or KINDS[kind]["body"] != "words":
        raise ValueError(f"Kind {kind} is not registered for words of a default layout")
    for w in words: unpack(layout_of(kind, w), w)
    header = pack("carrier", frame=1, kind=kind, sequence=sequence & 0xFFFF, payload=8 * len(words))
    return [header, *words, xor([header, *words])]


def open_envelope(words):
    out, i = [], 0
    while i < len(words):
        h = unpack("carrier", words[i]); kind, n = h["kind"], h["payload"] // 8
        if h["frame"] != 1 or kind not in KINDS or KINDS[kind]["body"] != "words" or h["payload"] % 8:
            raise ValueError("not a header for a segment of words")
        if i + n + 2 > len(words): raise ValueError("truncated")
        body, syndrome, fixed = list(words[i + 1:i + 1 + n]), xor(words[i:i + n + 2]), None
        odd = [j for j, w in enumerate(body) if not even(w)] if KINDS[kind]["row_parity"] else []
        if len(odd) == 1 and syndrome.bit_count() == 1:
            body[odd[0]] ^= syndrome; fixed = (odd[0], syndrome.bit_length() - 1)
        elif syndrome or odd: raise ValueError("damaged: the envelope's parity does not match")
        for w in body: unpack(layout_of(kind, w), w)
        out.append((kind, body, fixed)); i += n + 2
    return out


def seal_frame(kind, words, k=10, sequence=0):
    """The k data lanes of one frame: header, k - 2 words, envelope parity. The other 16 - k lanes are Reed-Solomon."""
    if len(words) != k - 2: raise ValueError(f"{k} data lanes hold {k - 2} words, a header and a parity word")
    return seal(kind, words, sequence)
