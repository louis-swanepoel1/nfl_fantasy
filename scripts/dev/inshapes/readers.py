"""Who reads a Blend store column (derive-input-shapes, task 1): read-only over data/models/blend_<pos>/.

    python scripts/dev/inshapes/readers.py PATTERN [PATTERN...]     # regex on the column name

Per position and member: linear members count a column with a non-zero coefficient, tree members a column some
split uses, the champion (Base) a name in its input list. Standard library only; not read by any build."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
POS = ("RB", "WR", "TE")


def served_members(ex: dict) -> set:
    out = set()

    def walk(o):
        if isinstance(o, dict):
            out.update(o.get("members") or [])
            for v in o.values():
                walk(v)
    walk(ex.get("recipes", {}))
    return out


def load(pos: str) -> dict:
    """{member: {"kind", "served", "cols": {name: weight or split count}}} from the position's export."""
    d = ROOT / "data" / "models" / f"blend_{pos}"
    ex = json.loads((d / "export.json").read_text())
    served = served_members(ex)
    out = {}
    for f in sorted(d.glob("*.json")):
        if f.stem == "export":
            continue
        m = json.loads(f.read_text())
        kind, cols = m.get("kind"), {}
        if kind == "linear":
            cols = {c[0]: c[-1] for c in m["cols"] if c[-1]}
        elif kind == "trees":
            names = m["cols"]
            for t in m["trees"]:
                for node in t:
                    if node[0] >= 0:
                        cols[names[node[0]]] = cols.get(names[node[0]], 0) + 1
        elif kind == "champion":
            cols = {n: 1 for n in m["names"]}
        elif kind == "credibility":
            cols = {m["band_col"]: 1}
        else:
            cols = {c[0] if isinstance(c, list) else c: 1 for c in (m.get("cols") or [])}
        out[f.stem] = {"kind": kind, "served": f.stem in served or (kind == "credibility"), "cols": cols,
                       "base": m.get("base")}
    for n, m in out.items():       # a credibility member stands on its base member: served makes the base served
        if m.get("base") and m["served"] and m["base"] in out:
            out[m["base"]]["served"] = True
    return out


_CACHE: dict = {}


def readers(pattern: str) -> dict:
    """{pos: {member: [columns matching]}} over served members only (an unserved member is named under '_unserved')."""
    rx, out = re.compile(pattern), {}
    for pos in POS:
        mem = _CACHE.setdefault(pos, load(pos))
        got = {}
        for n, m in mem.items():
            hit = sorted(c for c in m["cols"] if rx.fullmatch(c))
            if hit:
                got[n if m["served"] else f"_unserved:{n}"] = hit
        if got:
            out[pos] = got
    return out


def short(pattern: str) -> str:
    r = readers(pattern)
    return "; ".join(f"{p}: " + ", ".join(f"{m} ({len(c)})" for m, c in sorted(ms.items())) for p, ms in r.items()) or "none"


if __name__ == "__main__":
    for pat in sys.argv[1:]:
        print(f"{pat}\n   {short(pat)}")
