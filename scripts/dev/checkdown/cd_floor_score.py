"""QB check-downs, round 2 step 2: score the pre-registered floor shift (research only; nothing is wired; numpy).

    python scripts/dev/checkdown/cd_floor_score.py   # -> reports/qb_checkdowns_floor_score.json, appends the registry once

Reads the rows cd_floor.py froze (.cache/checkdown/floor_rows.json.gz: round 1's RB rows with the card's range rebuilt
point in time) and the gate it decided (reports/qb_checkdowns_floor.json). Rows and ranges are never redefined here.
If the gate did not pass, nothing is fitted or scored.

Primary  floor_shift (reports/registry/qb_checkdowns_floor.jsonl): on targeted rows of THE gate cell only,
         p10' = min(p10 + c_Y, p25); c_Y = max(0, 10th percentile of (actual - p10) over the cell's targeted rows of
         seasons before Y); 0 while fewer than 100 such earlier rows. Scored on pinball loss at tau 0.1.
Diagnostics (never adoptable): floor_shift_role, floor_shift_first_starts.

Every choice (CHOICES) is fixed in this file before any score is computed.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cd_common as C  # noqa: E402  (sets the thread caps and sys.path)
import numpy as np  # noqa: E402
import protocol  # noqa: E402
import stats  # noqa: E402

IDEA, PRIMARY = "qb_checkdowns_floor", "floor_shift"
DIAGNOSTICS = ("floor_shift_role", "floor_shift_first_starts")
REGISTRY = protocol.REGISTRY_DIR / "qb_checkdowns_floor.jsonl"
MEASURE = C.ROOT / "reports" / "qb_checkdowns_floor.json"
FLOOR_ROWS = C.WORK / "floor_rows.json.gz"
OUT = C.ROOT / "reports" / "qb_checkdowns_floor_score.json"
SOUND = "a back's floor is higher in a new starting QB's first starts"
TAU = 0.1
MIN_ROWS = 100       # registered: c = 0 while fewer than 100 earlier rows
TARGET = 0.10

CHOICES = {
    "rows": "cd_floor.py's rows with a point-in-time range (has_range), unchanged; rows without one are left out of "
            "the fit and the score, as registered.",
    "earlier_rows": "for test season Y, the cell's targeted rows WITH a range of seasons before Y (a row without a "
                    "range has no p10 to measure from).",
    "percentile": "numpy.quantile(actual - p10, 0.1), linear interpolation, on the card's one-decimal p10.",
    "card_number": "p10' = round(min(p10 + c_Y, p25), 1): the card shows one decimal, and under-p10 is read on the "
                   "card's numbers as in step 1 (under = actual < p10', ties inside). In-doubt rows move on their "
                   "mixed keys, the ones step 1 read.",
    "loss": "pinball at tau 0.1: max(0.1 * (y - q), 0.9 * (q - y)); gain = base loss - new loss, + = the shift is "
            "better; per-row differences, SE clustered on round 1's `cluster` (the game, as step 1) with "
            "stats.cluster_mean.",
    "verdict": "per season = all rows with a range in that season; subset = the rows the variant may move, pooled "
               "over rows; protocol.verdict with season_check; 2026 one season among six. A season with c_Y = 0 "
               "scores exactly 0 and counts as a tie in the season count: said beside the count.",
    "floor_shift_role": "all targeted rows; one constant per role (lead-only, pass-only, both, other), each from "
                        "that role's earlier-season targeted rows, 100-row minimum.",
    "floor_shift_first_starts": "read literally ('as the primary, targeted rows limited to...'): THE cell's targeted "
                                "rows whose new QB has under 16 career starts (vet false); the constant from those "
                                "rows of earlier seasons, 100-row minimum. The other reading (all targeted rows with "
                                "such a QB, any role) was not registered and is not run.",
    "mae_and_picks": "p50 is never touched (asserted), so miss size (MAE) and pick-right on close pairs are exactly "
                     "unchanged; not re-scored.",
}


def record(Reg, variant, result):
    """Append a result once: a rerun rewrites the JSON but never adds a second result line to the registry."""
    if Reg.entry(IDEA, variant)["result"] is None:
        Reg.record(IDEA, variant, result)
    else:
        print(f"  registry: {variant} already has a result; not appended again")


class Rows:
    def __init__(self):
        with gzip.open(FLOOR_ROWS, "rt") as fh:
            d = json.load(fh)
        f = d["fields"]
        A = [dict(zip(f, x)) for x in d["rows"]]
        assert len(A) == 7967 and sum(1 for r in A if r["targeted"]) == 996, "step 1's rows changed"
        A = [r for r in A if r["has_range"]]
        arr = lambda k, t=float: np.array([r[k] for r in A], t)   # noqa: E731
        self.n = len(A)
        self.y, self.p10, self.p25, self.p50 = arr("y"), arr("p10"), arr("p25"), arr("p50")
        self.season, self.targ, self.vet = arr("season", int), arr("targeted", bool), arr("vet", bool)
        self.role = np.array([r["role"] for r in A], dtype=object)
        self.cluster = np.array([r["cluster"] for r in A], dtype=object)
        assert (self.p10 <= self.p25).all()


def pinball(y, q):
    return np.maximum(TAU * (y - q), (1 - TAU) * (q - y))


def shift(R, groups, c_fixed=None):
    """p10' for a variant. groups: {name: mask of the rows it may move}; each group has its own walk-forward constant
    from its own earlier-season rows. c_fixed (the control) overrides every constant."""
    q = R.p10.copy()
    info = {}
    for name, g in groups.items():
        per = {}
        for Y in C.T:
            tr = g & (R.season < Y)
            assert not (R.season[tr] >= Y).any(), "c_Y read a season at or after Y"
            n_tr = int(tr.sum())
            c = 0.0
            if n_tr >= MIN_ROWS:
                c = max(0.0, float(np.quantile(R.y[tr] - R.p10[tr], TAU)))
            if c_fixed is not None:
                c = c_fixed
            te = g & (R.season == Y)
            q[te] = np.round(np.minimum(R.p10[te] + c, R.p25[te]), 1)
            per[str(Y)] = {"c": c, "n_train": n_tr, "n_test": int(te.sum()),
                           "rows_moved": int((q[te] != R.p10[te]).sum()),
                           "capped_at_p25": int((R.p10[te] + c > R.p25[te]).sum()) if c else 0}
        info[name] = per
    return q, info


def paired(R, q, m):
    if not m.any():
        return {"gain": 0.0, "se": None, "z": None, "n": 0, "pct": None, "mae_a": None, "mae_b": None}
    a, b = pinball(R.y[m], R.p10[m]), pinball(R.y[m], q[m])
    d = stats.cluster_mean([float(x) for x in (a - b)], list(R.cluster[m]))
    la, lb = float(a.mean()), float(b.mean())
    return {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "clusters": d["n_clusters"],
            "pct": d["mean"] / la if la else None, "mae_a": la, "mae_b": lb,
            "rows_moved": int((q[m] != R.p10[m]).sum())}


def under(R, q, m):
    def one(mm):
        n = int(mm.sum())
        if not n:
            return {"n": 0}
        return {"n": n, "before": float((R.y[mm] < R.p10[mm]).mean()), "after": float((R.y[mm] < q[mm]).mean()),
                "under_before": int((R.y[mm] < R.p10[mm]).sum()), "under_after": int((R.y[mm] < q[mm]).sum())}
    return {"pooled": one(m), "seasons": {str(s): one(m & (R.season == s)) for s in C.T}}


def score(R, groups, entry):
    moved = np.zeros(R.n, bool)
    for g in groups.values():
        assert not (moved & g).any(), "groups overlap"
        moved |= g
    q, info = shift(R, groups)
    assert (q[~moved] == R.p10[~moved]).all(), "a row outside the variant's targets moved"
    assert (q >= R.p10 - 1e-9).all() and (q <= R.p25 + 1e-9).all()
    q0, _ = shift(R, groups, c_fixed=0.0)                       # the control
    assert (q0 == R.p10).all()
    all_ = np.ones(R.n, bool)
    ctl = paired(R, q0, all_)
    assert ctl["gain"] == 0.0 and ctl["se"] == 0.0 and ctl["z"] == 0.0, "the control does not score exactly 0"
    per = {s: paired(R, q, R.season == s) for s in C.T}
    sub = paired(R, q, moved)
    v = protocol.verdict(per, subset=sub, sound=SOUND, registry_entry=entry)
    return {"constants": info, "control": ctl,
            "pinball_all_rows": {"row_pooled": paired(R, q, all_), "season_pooled": protocol.pooled(per),
                                 "seasons": {str(s): d for s, d in per.items()}},
            "pinball_rows_it_may_move": {"row_pooled": sub,
                                         "seasons": {str(s): paired(R, q, moved & (R.season == s)) for s in C.T}},
            "pinball_all_targeted": paired(R, q, R.targ),
            "under_p10": {"rows_it_may_move": under(R, q, moved), "all_targeted": under(R, q, R.targ),
                          "no_change_rows": under(R, q, ~R.targ)},
            "seasons_with_a_shift": [int(s) for s in C.T if any(g[str(s)]["c"] > 0 for g in info.values())],
            "season_check": protocol.season_check(per),
            "verdict": {k: v[k] for k in ("adopt", "path", "two_se", "small_win", "reasons", "watch", "registry",
                                          "expected_realised", "realised_factor", "wins_or_ties", "seasons_needed",
                                          "season_count_ok", "season_block", "rule", "pooled", "subset")}}


def rnd(o):
    if isinstance(o, dict):
        return {str(k): rnd(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [rnd(v) for v in o]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (float, np.floating)):
        return round(float(o), 6)
    if isinstance(o, np.integer):
        return int(o)
    return o


def slim(res):
    v, a = res["verdict"], res["pinball_all_rows"]
    return {"run": True, "adopt": v["adopt"], "path": v["path"], "registry": v["registry"],
            "pooled": v["pooled"], "subset": {k: res["pinball_rows_it_may_move"]["row_pooled"][k]
                                              for k in ("gain", "se", "z", "n")},
            "row_pooled": {k: a["row_pooled"][k] for k in ("gain", "se", "z", "n", "pct")},
            "seasons_with_a_shift": res["seasons_with_a_shift"],
            "under_p10_rows_it_may_move": res["under_p10"]["rows_it_may_move"]["pooled"]}


def main():
    Reg = protocol.Registry(REGISTRY)
    assert Reg.primary(IDEA) == PRIMARY, "the pre-registration is missing"
    gate = json.loads(MEASURE.read_text())["gate"]
    doc = {"idea": IDEA, "step": "floor-2-score", "registry": str(REGISTRY.relative_to(C.ROOT)), "choices": CHOICES,
           "gate": {k: gate[k] for k in ("passed", "cell", "cells_looked_at", "rule", "caution")},
           "gate_cell": next((g for g in gate["cells"] if g["cell"] == gate["cell"]), None)}
    if not gate["passed"]:
        record(Reg, PRIMARY, {"run": False, "gate": {"passed": False, "cell": None}})
        for v in DIAGNOSTICS:
            record(Reg, v, {"run": False, "reason": "gate not passed"})
        doc["run"] = False
        OUT.write_text(json.dumps(rnd(doc), indent=1, sort_keys=True) + "\n")
        print("gate not passed: nothing scored")
        return
    R = Rows()
    cellname = gate["cell"]
    in_cell = np.ones(R.n, bool) if cellname == "all targeted" else (R.role == cellname.replace("role ", ""))
    cell = R.targ & in_cell
    assert int(cell.sum()) == doc["gate_cell"]["n"], "the gate cell's rows changed"
    assert abs(float((R.y[cell] < R.p10[cell]).mean()) - doc["gate_cell"]["rate_new_qb"]) < 1e-4
    doc["rows"] = {"with_range": R.n, "targeted": int(R.targ.sum()), "cell_targeted": int(cell.sum())}
    # ---- every choice above is fixed before any score below is computed ----
    variants = {
        PRIMARY: {cellname: cell},
        "floor_shift_role": {f"role {c}": R.targ & (R.role == c) for c in C.ROLE_CELLS},
        "floor_shift_first_starts": {f"{cellname}, new QB under 16 career starts": cell & ~R.vet},
    }
    assert sum(int(g.sum()) for g in variants["floor_shift_role"].values()) == int(R.targ.sum())
    res = {}
    for name, groups in variants.items():
        res[name] = rnd(score(R, groups, Reg.entry(IDEA, name)))
    doc["variants"] = res
    doc["mae_and_pick_right"] = "exactly unchanged: only p10 moves; p50 (the number MAE and picks read) is untouched"
    doc["run"] = True
    doc = rnd(doc)
    OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    for name in variants:
        record(Reg, name, slim(res[name]))

    for name, r in res.items():
        v, a = r["verdict"], r["pinball_all_rows"]
        print(f"\n{name}: adopt {v['adopt']} path {v['path']} registry {v['registry']} watch {v['watch']}")
        print("  two_se:", v["two_se"], "| small_win:", v["small_win"], "| sound reasons:", v["reasons"])
        print("  season pooled:", json.dumps(v["pooled"]), " expected realised:", v["expected_realised"])
        print("  row pooled:", json.dumps({k: a["row_pooled"][k] for k in ("gain", "se", "z", "n", "pct", "mae_a", "rows_moved")}))
        print("  rows it may move:", json.dumps({k: r["pinball_rows_it_may_move"]["row_pooled"][k]
                                                 for k in ("gain", "se", "z", "n", "pct", "mae_a", "rows_moved")}))
        for s, d in a["seasons"].items():
            cs = {g: (i[s]["c"], i[s]["n_train"]) for g, i in r["constants"].items()}
            u = r["under_p10"]["rows_it_may_move"]["seasons"][s]
            print(f"   {s} gain {d['gain']:+.6f} se {d['se']} z {d['z']} n {d['n']} c/n_train {cs} "
                  f"under {u.get('under_before')}->{u.get('under_after')} of {u.get('n')}")
        print("  under p10:", json.dumps({k: x["pooled"] for k, x in r["under_p10"].items()}))
        print("  wins or ties", v["wins_or_ties"], "of needed", v["seasons_needed"], "| shift seasons", r["seasons_with_a_shift"],
              "| season_check", r["season_check"])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
