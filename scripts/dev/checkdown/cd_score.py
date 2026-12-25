"""QB check-downs research, step 2: score the pre-registered shift (research only; nothing is wired).

    python scripts/dev/checkdown/cd_score.py      # writes reports/qb_checkdowns_score.json, appends the registry

Reads the rows worker 1 froze (.cache/checkdown/rows.json.gz, from cd_measure.py: every graded RB row 2021-26 with
the served number, the targeted flag, role, start number, career starts). Rows are never redefined here; if the file
is missing, run cd_measure.py first.

Step 0  the gate, re-derived from the rows and checked against reports/qb_checkdowns_measure.json.
Step 1  the primary, shift_all: served + c on every targeted row, floored at 0; c for season Y = the median of
        (actual - served) over targeted rows of seasons before Y; 0 while fewer than 40 such rows.
Step 2  diagnostics (registered primary=False, never adoptable): shift_cell, shift_role, shift_first_starts,
        shift_starts_1_2, scale_rec. own_input is not run (it needs own_model's harness rebuilt; not cheap).
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cd_common as C  # noqa: E402  (sets the thread caps and sys.path)
import numpy as np  # noqa: E402
import pairwise  # noqa: E402
import protocol  # noqa: E402
import stats  # noqa: E402

IDEA = "qb_checkdowns"
REG = C.ROOT / "reports" / "registry" / "qb_checkdowns.jsonl"
OUT = C.ROOT / "reports" / "qb_checkdowns_score.json"
SOUND = "a new starter's first starts change the back's receiving work"
MIN_ROWS = 40        # registered: c = 0 while fewer than 40 earlier targeted rows
GATE_N, GATE_Z = 40, 2.0
CLOSE = 1.0          # registered: |served gap| < 1 point
BOOT = 2000
SEED = 20261225
NOT_RUN = {"own_input": "not run: needs the own_model harness rebuilt with one more input (own_model_exp.py, a "
                        "full rolling-origin refit); not cheap, and own_model.py is not to be edited in this job"}


READING = ("protocol.verdict passes shift_all on the sound path only because nothing is measurably harmed: the "
           "walk-forward constant is small and negative (the opposite sign to a higher floor) and reaches 0 by 2026, "
           "the MAE gain is 0, and close-pair pick-right is lower, not higher. The derived value is the control "
           "(c = 0), so adopting it changes nothing; worker 1 found no receiving change to model.")


def record(Reg, variant, result):
    """Append a result once: a rerun rewrites the JSON but never adds a second result line to the registry."""
    if Reg.entry(IDEA, variant)["result"] is None:
        Reg.record(IDEA, variant, result)
    else:
        print(f"  registry: {variant} already has a result; not appended again")


# ----------------------------------------------------------------------------------------------- rows
class Rows:
    def __init__(self):
        if not C.ROWS.exists():
            raise SystemExit(f"{C.ROWS} is missing: run python scripts/dev/checkdown/cd_measure.py first")
        with gzip.open(C.ROWS, "rt") as fh:
            d = json.load(fh)
        f = {k: j for j, k in enumerate(d["fields"])}
        r = d["rows"]
        col = lambda k: [x[f[k]] for x in r]   # noqa: E731
        self.n = len(r)
        self.key = [(x[f["pid"]], x[f["season"]], x[f["week"]], x[f["team"]]) for x in r]
        assert len(set(self.key)) == self.n, "row keys are not unique"
        self.pid = np.array(col("pid"), dtype=object)
        self.team = np.array(col("team"), dtype=object)
        self.season = np.array(col("season"), int)
        self.week = np.array(col("week"), int)
        self.cluster = np.array(col("cluster"), dtype=object)
        self.y = np.array(col("y"), float)
        self.served = np.array(col("served"), float)
        self.source = np.array(col("source"), dtype=object)
        self.targ = np.array(col("targeted"), bool)
        self.start = np.array(col("start_no"), int)
        self.vet = np.array(col("vet"), bool)
        self.role = np.array(col("role"), dtype=object)
        self.res = self.y - self.served
        assert abs(float(self.served.sum()) - d["served_sum"]) < 1e-6
        self.blend_files = d["blend_files"]


def gate_cells(R):
    cells = [("all targeted", R.targ)]
    ex = list(zip(C.EXP_CELLS, (R.targ & ~R.vet, R.targ & R.vet)))
    cells += ex
    cells += [(f"role {c}", R.targ & (R.role == c)) for c in C.ROLE_CELLS]
    cells += [(f"{e} | role {c}", m & (R.role == c)) for e, m in ex for c in C.ROLE_CELLS]
    assert len(cells) == 15
    return cells


def gate(R, measure):
    """The registered gate, from the rows; must equal worker 1's table."""
    table, passed = [], []
    theirs = measure["residual"]["gate_cells"]
    for name, m in gate_cells(R):
        st = C.cl_stats(R.res[m], R.cluster[m])
        row = {"cell": name, "n": st["n"], "mean": st["mean"], "median": st["median"], "se": st["se"], "z": st["z"],
               "share_over": st["share_over"],
               "passes": bool(st["n"] >= GATE_N and st["z"] is not None and abs(st["z"]) >= GATE_Z)}
        t = theirs[name]
        assert t["n"] == row["n"] and abs(t["mean"] - row["mean"]) < 1e-9 and abs(t["z"] - row["z"]) < 1e-9, name
        table.append(row)
        if row["passes"]:
            passed.append(name)
    assert sorted(passed) == sorted(c["cell"] for c in measure["gate"]["cells"])
    assert bool(passed) == bool(measure["gate"]["passed"])
    return table, passed


# ----------------------------------------------------------------------------------------------- variants
def median_shift(R, groups):
    """served + c on each group's rows, floored at 0. groups: {name: mask}, disjoint. c for (group, season Y) = the
    median residual over the group's rows of seasons strictly before Y; 0 under MIN_ROWS of them.
    Returns (number, {group: {season: {c, n_train}}})."""
    out = R.served.copy()
    used = {}
    seen = np.zeros(R.n, bool)
    for g, m in groups.items():
        assert not (seen & m).any(), "groups overlap"
        seen |= m
        used[g] = {}
        for Y in C.T:
            tr = m & (R.season < Y)
            assert not tr.any() or int(R.season[tr].max()) < Y      # no residual from season >= Y
            c = float(np.median(R.res[tr])) if tr.sum() >= MIN_ROWS else 0.0
            te = m & (R.season == Y)
            out[te] = np.maximum(R.served[te] + c, 0.0)
            used[g][str(Y)] = {"c": c, "n_train": int(tr.sum()), "n_rows": int(te.sum())}
    return out, used


def rec_share(R):
    """His season-to-date receiving share of his own PPR points, from games strictly before the row's week (any
    team); None with no earlier game or no points."""
    D = C.Data.load()
    by = defaultdict(list)
    for (t, s, w), d in D.rb.items():
        for g, v in d.items():
            by[(g, s)].append((w, v["rec_pts"], v["ppr"]))
    out = np.full(R.n, np.nan)
    for i in range(R.n):
        e = [x for x in by.get((R.pid[i], int(R.season[i])), ()) if x[0] < R.week[i]]
        assert all(x[0] < R.week[i] for x in e)
        tot = sum(x[2] for x in e)
        if e and tot > 0:
            out[i] = min(max(sum(x[1] for x in e) / tot, 0.0), 1.0)
    return out


def lad1(x, r):
    """b minimising sum |r - b x| (one parameter): the |x|-weighted median of r / x."""
    k = x != 0
    if not k.any():
        return 0.0
    q, w = r[k] / x[k], np.abs(x[k])
    o = np.argsort(q)
    cw = np.cumsum(w[o]) / w.sum()
    return float(q[o][min(np.searchsorted(cw, 0.5), len(o) - 1)])


def scale_rec(R, share):
    out = R.served.copy()
    used = {}
    x = R.served * np.nan_to_num(share, nan=0.0)
    for Y in C.T:
        tr = R.targ & (R.season < Y) & ~np.isnan(share)
        assert not tr.any() or int(R.season[tr].max()) < Y
        b = lad1(x[tr], R.res[tr]) if tr.sum() >= MIN_ROWS else 0.0
        te = R.targ & (R.season == Y)
        out[te] = np.maximum(R.served[te] + b * x[te], 0.0)
        used[str(Y)] = {"b": b, "n_train": int(tr.sum()), "n_rows": int(te.sum()),
                        "rows_with_share": int((te & ~np.isnan(share)).sum())}
    return out, used


# ----------------------------------------------------------------------------------------------- scoring
def paired(R, B, m):
    """B against served on mask m: gain + = B has the lower absolute error; SE clustered by team-game."""
    if not m.any():
        return {"gain": 0.0, "se": None, "z": None, "n": 0, "pct": None, "mae_a": None, "mae_b": None}
    d = stats.paired_diff(list(R.served[m] - R.y[m]), list(B[m] - R.y[m]), list(R.cluster[m]))
    return {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "clusters": d["n_clusters"],
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None, "mae_a": d["loss_a"], "mae_b": d["loss_b"],
            "rows_moved": int((B[m] != R.served[m]).sum())}


def mae_block(R, B, m):
    per = {s: paired(R, B, m & (R.season == s)) for s in C.T}
    return {"row_pooled": paired(R, B, m), "season_pooled": protocol.pooled(per),
            "seasons": {str(s): d for s, d in per.items()}}, per


class Pairs:
    """Close RB pairs of the served number: same season and week, |served gap| < CLOSE, the two numbers differ."""

    def __init__(self, R):
        I, J = [], []
        wk = defaultdict(list)
        for i in range(R.n):
            wk[(int(R.season[i]), int(R.week[i]))].append(i)
        for k in sorted(wk):
            ix = np.array(wk[k])
            a, b = np.triu_indices(len(ix), 1)
            gap = np.abs(R.served[ix[a]] - R.served[ix[b]])
            ok = (gap < CLOSE) & (gap > 0)
            I.append(ix[a][ok]); J.append(ix[b][ok])
        self.i, self.j = np.concatenate(I), np.concatenate(J)
        self.season = R.season[self.i]
        self.wk = self.season * 100 + R.week[self.i]
        self.any_targ = R.targ[self.i] | R.targ[self.j]
        self.R = R
        self.hit_a = self.hits(R.served)
        # the vector form equals pairwise.hit on a sample
        rng = np.random.default_rng(SEED)
        for p in rng.choice(len(self.i), size=min(500, len(self.i)), replace=False):
            i, j = self.i[p], self.j[p]
            assert pairwise.hit(R.served[i], R.served[j], R.y[i], R.y[j]) == self.hit_a[p]

    def hits(self, num):
        """pairwise.hit per pair: 1 the higher number scored more, 0.5 the scores tied, 0 less. A pair the number
        no longer orders (equal numbers after a shift) counts 0.5, a coin."""
        R = self.R
        dn = num[self.i] - num[self.j]
        dy = R.y[self.i] - R.y[self.j]
        h = np.where(dy == 0, 0.5, (np.sign(dn) == np.sign(dy)).astype(float))
        return np.where(dn == 0, 0.5, h)

    def compare(self, B, m, rng):
        """Pick-right of served (A) and B on pairs in mask m; the paired difference with a week-clustered bootstrap
        SE (a pair spans two team-games, so the week is the cluster)."""
        n = int(m.sum())
        if n == 0:
            return {"pairs": 0}
        ha, hb = self.hit_a[m], self.hits(B)[m]
        d = hb - ha
        wk = self.wk[m]
        u, inv = np.unique(wk, return_inverse=True)
        sd = np.bincount(inv, d, len(u))
        sn = np.bincount(inv, minlength=len(u)).astype(float)
        se = None
        if len(u) > 1:
            pick = rng.integers(0, len(u), size=(BOOT, len(u)))
            se = float(np.std(sd[pick].sum(1) / sn[pick].sum(1), ddof=1))
        diff = float(d.mean())
        return {"pairs": n, "weeks": int(len(u)), "hit_a": float(ha.mean()), "hit_b": float(hb.mean()), "diff": diff,
                "se": se, "z": (diff / se if se else (0.0 if diff == 0 else None)),
                "pairs_changed": int((d != 0).sum()), "pairs_unordered_by_b": int((B[self.i[m]] == B[self.j[m]]).sum())}

    def block(self, B, m, rng):
        return {"pooled": self.compare(B, m, rng),
                "seasons": {str(s): self.compare(B, m & (self.season == s), rng) for s in C.T}}


def score(R, P, B, targeted, rng, entry=protocol._ABSENT):
    """Every registered table for one variant. targeted = the rows the variant may move."""
    assert B.shape == R.served.shape and not np.isnan(B).any() and (B >= 0).all()
    assert (B[~targeted] == R.served[~targeted]).all(), "a row outside the variant's targets moved"
    allb, per = mae_block(R, B, np.ones(R.n, bool))
    tb, _ = mae_block(R, B, targeted)
    regb, _ = mae_block(R, B, R.targ)
    v = protocol.verdict(per, subset=tb["row_pooled"], sound=SOUND, registry_entry=entry)
    return {"mae_all_rows": allb, "mae_rows_it_moves": tb, "mae_registered_targeted_rows": regb,
            "pick_right_close_pairs_one_targeted": P.block(B, P.any_targ, rng),
            "pick_right_close_pairs_all": P.block(B, np.ones(len(P.i), bool), rng),
            "season_check": protocol.season_check(per),
            "verdict": {k: v[k] for k in ("adopt", "path", "two_se", "small_win", "reasons", "watch", "registry",
                                          "expected_realised", "realised_factor", "wins_or_ties", "seasons_needed",
                                          "season_count_ok", "season_block", "rule", "pooled", "subset")}}


def boot_median(R, m, rng):
    """Median residual on mask m with a team-game bootstrap interval."""
    cl = R.cluster[m]
    u, inv = np.unique(cl.astype(str), return_inverse=True)
    idx = [np.flatnonzero(inv == g) for g in range(len(u))]
    x = R.res[m]
    meds = np.empty(BOOT)
    for b in range(BOOT):
        meds[b] = np.median(x[np.concatenate([idx[g] for g in rng.integers(0, len(u), len(u))])])
    return {"n": int(m.sum()), "clusters": int(len(u)), "median": float(np.median(x)),
            "lo95": float(np.percentile(meds, 2.5)), "hi95": float(np.percentile(meds, 97.5)),
            "boot_se": float(meds.std(ddof=1))}


def curve(R):
    """In-sample only (never the adopted value): pooled MAE gain on targeted rows of one constant c, a grid."""
    grid = [round(-3.0 + 0.25 * j, 2) for j in range(25)]
    pts = []
    for c in grid:
        B = R.served.copy()
        B[R.targ] = np.maximum(R.served[R.targ] + c, 0.0)
        d = paired(R, B, R.targ)
        pts.append({"c": c, "gain": d["gain"], "se": d["se"], "z": d["z"]})
    best = max(pts, key=lambda p: p["gain"])
    se = max(best["se"] or 0.0, max(p["se"] or 0.0 for p in pts if abs(p["c"] - best["c"]) <= 0.25))
    plateau = [p["c"] for p in pts if best["gain"] - p["gain"] <= se]
    return {"note": "in-sample curve, all six seasons at once; the control c = 0 scores exactly 0",
            "grid": pts, "best_c": best["c"], "best_gain": best["gain"], "edge": best["c"] in (grid[0], grid[-1]),
            "plateau_within_1se": [min(plateau), max(plateau)], "plateau_centre": float(np.median(plateau))}


def line(name, d):
    z = d.get("z")
    pct = d.get("pct")
    return (f"  {name:34s} n {d.get('n', 0):5d}  gain {d['gain']:+.4f}"
            + ("" if pct is None else f" ({100 * pct:+.3f}%)")
            + ("" if d.get("se") is None else f"  se {d['se']:.4f}") + ("" if z is None else f"  z {z:+.2f}"))


def show(name, res):
    print(f"\n== {name}")
    for lab, key in (("MAE all RB rows", "mae_all_rows"), ("MAE rows it moves", "mae_rows_it_moves")):
        b = res[key]
        print(line(lab + " (row-pooled)", b["row_pooled"]))
        print(line(lab + " (seasons equal)", b["season_pooled"]))
        print("    by season: " + "  ".join(
            f"{s} {d['gain']:+.4f}" + ("" if d.get("z") is None else f" (z {d['z']:+.1f})") + f" n {d['n']}"
            for s, d in b["seasons"].items()))
    for lab, key in (("close pairs, 1+ targeted", "pick_right_close_pairs_one_targeted"),
                     ("close pairs, all", "pick_right_close_pairs_all")):
        p = res[key]["pooled"]
        print(f"  pick-right {lab:26s} pairs {p['pairs']:6d}  A {100 * p['hit_a']:.2f}%  B {100 * p['hit_b']:.2f}%  "
              f"diff {100 * p['diff']:+.3f} pts" + ("" if p["se"] is None else f"  se {100 * p['se']:.3f}")
              + ("" if p["z"] is None else f"  z {p['z']:+.2f}") + f"  changed {p['pairs_changed']}")
        print("    by season: " + "  ".join(
            f"{s} {100 * d['diff']:+.2f}" + ("" if d.get("z") is None else f" (z {d['z']:+.1f})") + f" n {d['pairs']}"
            for s, d in res[key]["seasons"].items() if d.get("pairs")))
    v = res["verdict"]
    print(f"  verdict: adopt {v['adopt']}, path {v['path']}, watch {v['watch']}, registry {v['registry']}, "
          f"expected realised {v['expected_realised']}")
    print(f"    2-SE: {v['two_se']}\n    small win: {v['small_win']}\n    sound: {v['reasons']}\n"
          f"    season_check: {res['season_check']}")


# ----------------------------------------------------------------------------------------------- main
def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    R = Rows()
    measure = json.loads(C.OUT.read_text())
    assert R.n == measure["residual"]["gate_cells"]["all targeted"]["n"] + int((~R.targ).sum())
    assert set(np.unique(R.season)) == set(C.T)
    print(f"rows {R.n} (served from {dict(zip(*np.unique(R.source, return_counts=True)))}), targeted "
          f"{int(R.targ.sum())} in {len(set(R.cluster[R.targ]))} team-games")
    Reg = protocol.Registry(REG)
    assert Reg.primary(IDEA) == "shift_all"

    # ---- step 0: the gate
    table, passed = gate(R, measure)
    out = {"spec": "reports/registry/qb_checkdowns.jsonl (idea qb_checkdowns); rows from cd_measure.py",
           "rows": {"n": R.n, "targeted": int(R.targ.sum()), "team_games_targeted": len(set(R.cluster[R.targ])),
                    "targeted_by_season": {str(s): int((R.targ & (R.season == s)).sum()) for s in C.T},
                    "source": {str(a): int(b) for a, b in zip(*np.unique(R.source, return_counts=True))},
                    "blend_files": R.blend_files},
           "gate": {"rule": f"n >= {GATE_N} and |z| >= {GATE_Z:g} of the mean residual (actual - served), SE "
                            "clustered by team-game, seasons pooled", "passed": bool(passed), "cells_passed": passed,
                    "cells": table, "beside_reference": measure["gate"]["beside_reference"]}}
    print(f"GATE re-derived: {'PASSED' if passed else 'NOT PASSED'} ({len(passed)} of 15): {'; '.join(passed)}")
    if not passed:
        record(Reg, "shift_all", {"run": False, "reason": "no gap: no pre-declared cell with n >= 40 and "
                                                               "|z| >= 2", "cells": table})
        out["outcome"] = "no gap, nothing scored"
        OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")
        print("no gap, nothing scored")
        return

    P = Pairs(R)
    print(f"close pairs (|served gap| < {CLOSE:g}): {len(P.i)}, with a targeted row {int(P.any_targ.sum())}")
    out["close_pairs"] = {"rule": f"same season and week, both RB, 0 < |served gap| < {CLOSE:g}; hit = "
                                  "pairwise.hit (ties half); SE = week-clustered bootstrap, "
                                  f"{BOOT} resamples", "all": int(len(P.i)), "one_targeted": int(P.any_targ.sum())}

    # ---- control: the unchanged served number scores exactly 0
    ctl = score(R, P, R.served.copy(), R.targ, rng)
    for k in ("mae_all_rows", "mae_rows_it_moves"):
        assert ctl[k]["row_pooled"]["gain"] == 0.0 and ctl[k]["row_pooled"]["se"] == 0.0
        assert all(d["gain"] == 0.0 for d in ctl[k]["seasons"].values())
    for k in ("pick_right_close_pairs_one_targeted", "pick_right_close_pairs_all"):
        assert ctl[k]["pooled"]["diff"] == 0.0 and ctl[k]["pooled"]["pairs_changed"] == 0
    out["control"] = {"mae_gain": 0.0, "pick_right_diff": 0.0, "note": "the unchanged served number, asserted"}
    print("control: exactly 0 on MAE and pick-right")

    # ---- step 1: the primary
    variants, used = {}, {}
    B, u = median_shift(R, {"all targeted": R.targ})
    assert u["all targeted"]["2021"]["c"] == 0.0 and (B[R.season == 2021] == R.served[R.season == 2021]).all()
    res = score(R, P, B, R.targ, rng, entry=Reg.entry(IDEA, "shift_all"))
    assert res["mae_all_rows"]["seasons"]["2021"]["gain"] == 0.0
    res["c_by_season"] = u["all targeted"]
    tr = R.targ
    res["derived_value"] = {
        "nested_walk_forward": {s: d["c"] for s, d in u["all targeted"].items()},
        "pick_for_next_season_from_2021_26": float(np.median(R.res[tr])),
        "pooled_median_residual": boot_median(R, tr, rng),
        "pooled_mean_residual": {k: C.cl_stats(R.res[tr], R.cluster[tr])[k] for k in ("mean", "se", "z")},
        "not_targeted_median_residual": boot_median(R, ~R.targ, rng),
        "curve": curve(R), "control": "c = 0 (today: no shift) scores exactly 0"}
    variants["shift_all"] = res
    show("shift_all (PRIMARY)", res)
    dv = res["derived_value"]
    print("  c by season: " + "  ".join(f"{s} {d['c']:+.3f} (train n {d['n_train']})" for s, d in u["all targeted"].items()))
    pm = dv["pooled_median_residual"]
    print(f"  pooled median residual {pm['median']:+.3f} [{pm['lo95']:+.3f}, {pm['hi95']:+.3f}]; not targeted "
          f"{dv['not_targeted_median_residual']['median']:+.3f}; in-sample best c {dv['curve']['best_c']:+.2f} "
          f"(gain {dv['curve']['best_gain']:+.4f}), plateau {dv['curve']['plateau_within_1se']}, centre "
          f"{dv['curve']['plateau_centre']:+.2f}")

    # ---- step 2: diagnostics (never adoptable)
    # shift_cell: each targeted row takes the constant of the most specific gate cell that passed and holds it
    # (cross, then role, then experience, then all); cells are made disjoint that way.
    order = [n for n, _ in gate_cells(R)][::-1]          # crosses, roles, experience, all
    masks = dict(gate_cells(R))
    left, groups = R.targ.copy(), {}
    for n in order:
        if n in passed and (masks[n] & left).any():
            groups[n] = masks[n] & left
            left = left & ~masks[n]
    assert not left.any()
    B, u = median_shift(R, groups)
    variants["shift_cell"] = dict(score(R, P, B, R.targ, rng, entry=Reg.entry(IDEA, "shift_cell")), c_by_season=u,
                                  cells_used={g: int(m.sum()) for g, m in groups.items()},
                                  note="rows are assigned to the most specific passed cell; constants are trained "
                                       "on that cell's assigned rows only")
    B, u = median_shift(R, {f"role {c}": R.targ & (R.role == c) for c in C.ROLE_CELLS})
    variants["shift_role"] = dict(score(R, P, B, R.targ, rng, entry=Reg.entry(IDEA, "shift_role")), c_by_season=u)
    m = R.targ & ~R.vet
    B, u = median_shift(R, {"first starts (<16)": m})
    variants["shift_first_starts"] = dict(score(R, P, B, m, rng, entry=Reg.entry(IDEA, "shift_first_starts")),
                                          c_by_season=u)
    m = R.targ & (R.start <= 2)
    B, u = median_shift(R, {"starts 1-2": m})
    variants["shift_starts_1_2"] = dict(score(R, P, B, m, rng, entry=Reg.entry(IDEA, "shift_starts_1_2")),
                                        c_by_season=u)
    share = rec_share(R)
    B, u = scale_rec(R, share)
    variants["scale_rec"] = dict(score(R, P, B, R.targ, rng, entry=Reg.entry(IDEA, "scale_rec")), b_by_season=u,
                                 share_on_targeted={"with_share": int((R.targ & ~np.isnan(share)).sum()),
                                                    "mean": float(np.nanmean(share[R.targ]))})
    for n in ("shift_cell", "shift_role", "shift_first_starts", "shift_starts_1_2", "scale_rec"):
        assert variants[n]["verdict"]["adopt"] is False and variants[n]["verdict"]["registry"]
        show(n + " (diagnostic)", variants[n])
        k = "b_by_season" if n == "scale_rec" else "c_by_season"
        print("  constants: " + json.dumps({g: {s: round(d.get("c", d.get("b")), 3) for s, d in v.items()}
                                           for g, v in (variants[n][k].items() if n != "scale_rec"
                                                        else [("b", variants[n][k])])}))

    # ---- record (append only, through the Registry)
    def brief(r):
        a, t = r["mae_all_rows"], r["mae_rows_it_moves"]
        p1, p2 = r["pick_right_close_pairs_one_targeted"]["pooled"], r["pick_right_close_pairs_all"]["pooled"]
        return {"run": True,
                "mae_all": {k: a["season_pooled"].get(k) for k in ("gain", "se", "z", "pct", "n")},
                "mae_targeted": {k: t["row_pooled"].get(k) for k in ("gain", "se", "z", "pct", "n")},
                "mae_all_by_season": {s: {k: d.get(k) for k in ("gain", "z", "n")} for s, d in a["seasons"].items()},
                "pick_right_one_targeted": {k: p1.get(k) for k in ("pairs", "hit_a", "hit_b", "diff", "se", "z")},
                "pick_right_all_close": {k: p2.get(k) for k in ("pairs", "hit_a", "hit_b", "diff", "se", "z")},
                "adopt": r["verdict"]["adopt"], "path": r["verdict"]["path"], "watch": r["verdict"]["watch"],
                "two_se": r["verdict"]["two_se"], "small_win": r["verdict"]["small_win"],
                "sound": r["verdict"]["reasons"], "registry": r["verdict"]["registry"],
                "season_check": r["season_check"], "expected_realised": r["verdict"]["expected_realised"],
                "constants": r.get("c_by_season", r.get("b_by_season")), "detail": "reports/qb_checkdowns_score.json"}

    prim = brief(variants["shift_all"])
    prim["gate"] = {"passed": True, "cells_passed": passed,
                    "note": "passed as written on the mean residual; rows with no new QB show the same mean "
                            "residual (served is a median, points are skewed right)"}
    prim["reading"] = READING
    record(Reg, "shift_all", prim)
    for n in ("shift_cell", "shift_role", "shift_first_starts", "shift_starts_1_2", "scale_rec"):
        record(Reg, n, brief(variants[n]))
    for n, why in NOT_RUN.items():
        record(Reg, n, {"run": False, "reason": why})
    assert protocol.registry_refusal(Reg.entry(IDEA, "shift_all")) is None
    out["reading"] = READING
    out["variants"] = variants
    out["not_run"] = NOT_RUN
    out["registry"] = {"file": str(REG.relative_to(C.ROOT)), "primary": Reg.primary(IDEA),
                       "primary_refusal": protocol.registry_refusal(Reg.entry(IDEA, "shift_all"))}
    OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(f"\nnot run: {NOT_RUN}\nwrote {OUT} and appended {REG} in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
