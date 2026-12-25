"""Store-against-live parity for the WR carry-over switch (reports/wr_carryover_share.md, Stage 2). Offline, numpy.

    RECENCY_OUT=<scratch>/on PY scripts/dev/wrcarry/parity.py dump              # stage 1's dump, model.WR_CARRY_ON on
    PY scripts/dev/wrcarry/parity.py cmp STORED_ROLES ON_ROLES                  # model.role's share against search.cand

`dump` reruns stage 1's point-in-time dump (search.dump: rule 3's out_now as served) with the switch patched on, so
each row's `share` is what model.role serves when on. `cmp` compares it, row by row, with the stage-1 driver's F* share
(search.cand on the stored roles: window, season games, last season's games) on every WR row, and checks TE and RB rows
are unchanged."""
import gzip
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("wrcarry_search", HERE / "search.py")
S = importlib.util.module_from_spec(_spec)
sys.modules["wrcarry_search"] = S
_spec.loader.exec_module(S)
FSTAR = ("p", 0.4, 24, 17)


def load(p):
    return json.loads(gzip.decompress(Path(p).read_bytes()))


def cmp(stored, on):
    a, b = load(stored), load(on)
    assert set(a) == set(b), "the two dumps hold different rows"
    out = {}
    for pos in ("WR", "TE", "RB"):
        ids = [i for i in a if a[i].get("rpos") == pos]
        if not ids:
            continue
        live = np.array([b[i]["share"] for i in ids])
        old = np.array([a[i]["share"] for i in ids])
        Pm = S.prims(a, ids)
        ref = S.cand(Pm, FSTAR) if pos == "WR" else old
        d = np.abs(live - ref)
        ch = np.abs(live - old) > 1e-9
        out[pos] = {"rows": len(ids), "max_abs_diff_vs_formula": float(d.max()), "rows_over_1e-5": int((d > 1e-5).sum()),
                    "rows_changed_by_switch": int(ch.sum())}
        if pos == "WR":
            n = Pm["n"]
            out[pos]["changed_by_n"] = {b_: int((ch & (n >= lo) & (n <= hi)).sum()) for b_, lo, hi in
                                        (("n<3", 0, 2), ("3-5", 3, 5), ("6-24", 6, 24), ("25+", 25, 99))}
            out[pos]["formula_rows_changed_1e-5"] = int((np.abs(ref - old) > 1e-5).sum())
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "dump":
        import model
        model.WR_CARRY_ON = True
        S.dump()
    else:
        cmp(sys.argv[2], sys.argv[3])
