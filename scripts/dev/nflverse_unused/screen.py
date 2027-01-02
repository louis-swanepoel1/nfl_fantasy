"""Score the registered nflverse unused-data screen (idea nflverse_unused_screen). Research only, numpy.

A screen on residuals, not an adoption test: nothing live reads this and no switch changes. The statistics,
rows, reading and diagnostics are the ones registered in reports/registry/nflverse_unused_20270102.jsonl before
any residual was read; nothing here is tuned. Deterministic (OLS; no tree or boosted refits, so no seeds).

    export OPENBLAS_NUM_THREADS=1
    GH_FRAME=<scratch>/starterbias/out/frame.pkl GH_MEASURE=<scratch>/starterbias/sw/measure.pkl \
        python3 scripts/dev/nflverse_unused/screen.py [--record]

Reads <scratch>/nflverse_unused/indicators.pkl (build_indicators.py rebuilds it). Writes
reports/nflverse_unused_screen.json and prints the report tables. --record appends one result line per
registered screen variant (never on the nfu_* ideas, which stay "not run" for the build round).

Two controls run first and must hold or the script stops: x = 0 changes nothing (exactly 0); x shuffled within
season and position gives pooled |z| < 2 (seed SHUFFLE_SEED).
"""
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402
import research_gap_hunt as gh  # noqa: E402

SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad/nflverse_unused")
IND = Path(os.environ.get("NFU_IND") or SCRATCH / "indicators.pkl")
REG = ROOT / "reports" / "registry" / "nflverse_unused_20270102.jsonl"
OUT = ROOT / "reports" / "nflverse_unused_screen.json"
IDEA = "nflverse_unused_screen"
T = list(range(2021, 2027))
SHUFFLE_SEED = 20270102
MIN_OTHER = 300          # an other-position reading needs this many rows (set before any residual was read)
# candidate -> (target position, general stat it refines (frame column), other positions it could touch);
# the first two are the registrations' (register_candidates.py); the third is every position the formula is
# defined for besides the target (player formulas: the other skill positions; team formulas: none, the
# team-week value says nothing about another position's player beyond his team)
CAND = {
    "xyac_te": ("TE", "om_ppg", ("WR", "RB")),
    "neutral_tsh_wr": ("WR", "om_tsh", ("TE", "RB")),
    "tdprob_rb": ("RB", "rz", ("WR", "TE")),
    "k_stall": ("K", "implied", ()),
    "def_havoc": ("DEF", "recent", ()),
    "qb_air_epa": ("QB", "om_ppg", ()),
}


def zscore(x, m):
    """z within the rows m (pooled); a constant x standardises to 0 (the x = 0 control)."""
    z = np.full(len(x), np.nan)
    sd = float(np.std(x[m]))
    z[m] = 0.0 if sd == 0 else (x[m] - x[m].mean()) / sd
    return z


def ols(y, cols, cl):
    """OLS of y on an intercept and cols; team-game clustered sandwich SEs. Returns (coefs, ses) without the
    intercept. A zero-variance column returns slope 0, SE nan."""
    X = np.column_stack([np.ones(len(y))] + list(cols))
    if any(np.std(c) == 0 for c in cols):
        return np.zeros(len(cols)), np.full(len(cols), np.nan)
    bread = np.linalg.inv(X.T @ X)
    b = bread @ X.T @ y
    e = y - X @ b
    u, inv = np.unique(cl, return_inverse=True)
    S = np.zeros((len(u), X.shape[1]))
    np.add.at(S, inv, X * e[:, None])
    V = bread @ (S.T @ S) @ bread * (len(u) / max(len(u) - 1, 1))
    return b[1:], np.sqrt(np.diag(V))[1:]


def cse(v, cl):
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=v - v.mean())
    return float(np.sqrt((sums ** 2).sum()) / len(v) * np.sqrt(len(u) / max(len(u) - 1, 1)))


def rd(v, k=4):
    return None if v is None or not np.isfinite(v) else round(float(v), k)


def slope(A, z, m, extra=None):
    """The primary statistic on rows m: pooled and per season."""
    res = A["actual"] - A["served"]

    def one(mm):
        if mm.sum() < 30:
            return None
        cols = [z[mm]] + ([extra[mm]] if extra is not None else [])
        b, se = ols(res[mm], cols, A["cluster"][mm])
        return {"b": rd(b[0]), "se": rd(se[0]), "z": rd(b[0] / se[0] if se[0] and np.isfinite(se[0]) else 0.0, 2),
                "n": int(mm.sum())}
    out = {"pooled": one(m), "seasons": {str(s): one(m & (A["season"] == s)) for s in T}}
    return out


def reading(sl):
    """The registered, fixed reading of a primary."""
    pz = sl["pooled"]["z"]
    sign = 1 if pz > 0 else -1
    zs = [v["z"] for v in sl["seasons"].values() if v]
    same = sum(1 for v in zs if v * sign > 0)
    against = sum(1 for v in zs if v * sign < -2)
    if abs(pz) >= 2 and same >= 4 and against == 0:
        r = "signal"
    elif abs(pz) >= 1:
        r = "weak"
    else:
        r = "none"
    return {"reading": r, "same_sign": same, "of": len(zs), "beyond_2_other_way": against}


def forward(A, z, m):
    """The one-number forward correction: served + b_prev * z, b_prev from the 2021..(s-1) seasons only."""
    res = A["actual"] - A["served"]
    corr = A["served"].copy()
    bs = {}
    for s in T[1:]:
        tr = m & (A["season"] < s)
        b, _ = ols(res[tr], [z[tr]], A["cluster"][tr])
        bs[str(s)] = rd(b[0])
        te = m & (A["season"] == s)
        corr[te] = A["served"][te] + b[0] * z[te]
    d = np.abs(A["actual"] - corr) - np.abs(res)       # negative = the corrected number misses by less

    def one(mm):
        base = float(np.abs(res[mm]).mean())
        se = cse(d[mm], A["cluster"][mm])
        mean = float(d[mm].mean())
        return {"d_mae": rd(mean), "pct": rd(100 * mean / base, 3), "se": rd(se), "n": int(mm.sum()),
                "z": rd(-mean / se if se > 0 else 0.0, 2), "mae_served": rd(base, 3)}
    mm = m & (A["season"] >= T[1])
    mae = {"pooled_2022_26": one(mm), "seasons": {str(s): one(m & (A["season"] == s)) for s in T[1:]},
           "b_prev": bs, "note": "2021 has no earlier season: uncorrected, change 0"}
    rows = [{"season": int(A["season"][i]), "week": int(A["week"][i]), "pos": str(A["pos"][i]),
             "team": str(A["team"][i]), "pts": float(A["actual"][i]), "served": float(A["served"][i]),
             "corr": float(corr[i])} for i in np.where(mm)[0]]
    pr = protocol.pick_right(rows, "served", ["corr"])
    arm = pr["arms"]["corr"]
    pick = {"pairs": pr["pairs"], "control_hit": rd(pr["control_hit"]), "close": pr["close"],
            "pooled": {k: rd(v) if isinstance(v, float) else v for k, v in arm["pooled"].items()
                       if k in ("gain", "se", "z")},
            "seasons": {str(s): {"gain": rd(v["gain"]), "se": rd(v["se"]), "z": rd(v["z"], 2), "n": v["n"]}
                        for s, v in arm["seasons"].items()}}
    return mae, pick, float(np.abs(d[m]).max())


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1]) if np.std(a) > 0 and np.std(b) > 0 else float("nan")


def main():
    A = gh.load()
    I = pickle.loads(IND.read_bytes())
    assert (I["key"] == A["key"]).all(), "indicator rows are not the frame's rows"
    base = A["graded"] & np.isin(A["season"], T) & np.isfinite(A["served"]) & np.isfinite(A["actual"])
    rng = np.random.default_rng(SHUFFLE_SEED)
    primary, mae, pick, other, repl, rost, ctl = {}, {}, {}, {}, {}, {}, {}
    for c, (pos, g, others) in CAND.items():
        x = I["x_" + c]
        m = base & (A["pos"] == pos) & np.isfinite(x)
        z = zscore(x, m)
        # control 1: x = 0 changes nothing, exactly
        z0 = zscore(np.zeros(len(x)), m)
        s0 = slope(A, z0, m)
        _, _, worst0 = forward(A, z0, m)
        # control 2: x shuffled within season and position
        xs = x.copy()
        for s in T:
            i = np.where(m & (A["season"] == s))[0]
            xs[i] = x[rng.permutation(i)]
        ssh = slope(A, zscore(xs, m), m)
        ctl[c] = {"zero_slope": s0["pooled"]["b"], "zero_max_change": worst0,
                  "shuffle_b": ssh["pooled"]["b"], "shuffle_z": ssh["pooled"]["z"]}
        if s0["pooled"]["b"] != 0 or worst0 != 0.0:
            sys.exit(f"CONTROL FAILED ({c}): x = 0 does not score exactly 0: {ctl[c]}")
    bad = [c for c in ctl if abs(ctl[c]["shuffle_z"]) >= 2]
    if bad:
        print("CONTROL FAILED: shuffled x reaches |z| >= 2 for", bad, json.dumps(ctl, indent=1))
        if "--force" not in sys.argv:
            sys.exit(1)
    for c, (pos, g, others) in CAND.items():
        x = I["x_" + c]
        m = base & (A["pos"] == pos) & np.isfinite(x)
        z = zscore(x, m)
        sl = slope(A, z, m)
        sl.update(reading(sl))
        sl["pos"] = pos
        primary[c] = sl
        mae[c], pick[c], _ = forward(A, z, m)
        other[c] = {}
        for p in others:
            mo = base & (A["pos"] == p) & np.isfinite(x)
            if mo.sum() >= MIN_OTHER:
                so = slope(A, zscore(x, mo), mo)
                so.update(reading(so))
                other[c][p] = so
        gv = A[g]
        mg = m & np.isfinite(gv)
        mr = m & (A["rank"] <= 2 * gh.TOP[pos])
        sr = slope(A, zscore(x, mr), mr)
        sr.update(reading(sr))
        rost[c] = sr
        if mg.sum() < 30:       # the registered general stat is not a row fact at this position: said, not swapped
            repl[c] = {"general": g, "n": int(mg.sum()), "not_computable":
                       f"`{g}` is unknown on every {pos} row of the frame; no other stat was put in its place"}
            continue
        zx, zg = zscore(x, mg), zscore(gv, mg)
        b, se = ols((A["actual"] - A["served"])[mg], [zx[mg], zg[mg]], A["cluster"][mg])
        repl[c] = {"general": g, "n": int(mg.sum()), "corr_x_g": rd(corr(x[mg], gv[mg]), 3),
                   "corr_actual_x": rd(corr(A["actual"][mg], x[mg]), 3),
                   "corr_actual_g": rd(corr(A["actual"][mg], gv[mg]), 3),
                   "seasons": {str(s): {"corr_actual_x": rd(corr(A["actual"][k], x[k]), 3),
                                        "corr_actual_g": rd(corr(A["actual"][k], gv[k]), 3)}
                               for s in T for k in [mg & (A["season"] == s)]},
                   "b_x_given_g": rd(b[0]), "se_x": rd(se[0]), "z_x": rd(b[0] / se[0], 2),
                   "b_g_given_x": rd(b[1]), "z_g": rd(b[1] / se[1], 2)}
    res = {"idea": IDEA, "rows": {"frame_rows": int(len(A["pos"])), "graded_2021_26": int(base.sum()),
                                  "also_in_gap_hunt_k": int((base & A["k"]).sum())},
           "shuffle_seed": SHUFFLE_SEED, "controls": ctl, "resid_slope_target_pos": primary, "fwd_corr_mae": mae,
           "fwd_corr_pick_right": pick, "resid_slope_other_pos": other, "replace_vs_general": repl,
           "rosterable_rows": rost}
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    tables(res)
    if "--record" in sys.argv:
        record(res)


def summaries(res):
    P, M, K = res["resid_slope_target_pos"], res["fwd_corr_mae"], res["fwd_corr_pick_right"]
    O, R, Q = res["resid_slope_other_pos"], res["replace_vs_general"], res["rosterable_rows"]
    s = {
        "resid_slope_target_pos": "; ".join(
            f"{c} {P[c]['pos']}: {P[c]['reading']}, b {P[c]['pooled']['b']:+.3f} z {P[c]['pooled']['z']:+.2f}, "
            f"{P[c]['same_sign']}/6 seasons" for c in CAND) + ". Screen only, no adoption claim.",
        "fwd_corr_mae": "; ".join(
            f"{c}: {M[c]['pooled_2022_26']['pct']:+.2f}% (z {M[c]['pooled_2022_26']['z']:+.2f})" for c in CAND)
        + ". MAE change vs served 2022-26, minus = smaller miss; z + = better.",
        "fwd_corr_pick_right": "; ".join(
            f"{c}: {100 * K[c]['pooled']['gain']:+.2f} pts of % (z {K[c]['pooled']['z']:+.2f}, "
            f"{K[c]['pairs']} pairs)" for c in CAND) + ". Close pairs from served, 2022-26.",
        "resid_slope_other_pos": "; ".join(
            f"{c} at {p}: b {v['pooled']['b']:+.3f} z {v['pooled']['z']:+.2f} ({v['reading']})"
            for c in CAND for p, v in O[c].items()) + ". Team formulas and the QB formula have no other position.",
        "replace_vs_general": "; ".join(
            (f"{c} vs {R[c]['general']}: corr with actual {R[c]['corr_actual_x']:+.3f} vs "
             f"{R[c]['corr_actual_g']:+.3f}, x given g z {R[c]['z_x']:+.2f}") if "z_x" in R[c]
            else f"{c} vs {R[c]['general']}: not computable ({R[c]['general']} unknown at its position)"
            for c in CAND) + ".",
        "rosterable_rows": "; ".join(
            f"{c}: b {Q[c]['pooled']['b']:+.3f} z {Q[c]['pooled']['z']:+.2f} ({Q[c]['reading']}, "
            f"n {Q[c]['pooled']['n']})" for c in CAND) + ".",
    }
    return s


def record(res):
    reg = protocol.Registry(REG)
    s = summaries(res)
    for v in s:
        if reg.entry(IDEA, v)["result"] is not None:
            sys.exit(f"{v} already has a result; not recorded twice")
    for v, line in s.items():
        body = dict(res[v])
        body["summary"] = line
        if v == "resid_slope_target_pos":
            body["controls"] = res["controls"]
            body["shuffle_seed"] = res["shuffle_seed"]
        reg.record(IDEA, v, body)
    print("recorded", len(s), "variants")


def tables(res):
    P, M, K = res["resid_slope_target_pos"], res["fwd_corr_mae"], res["fwd_corr_pick_right"]
    O, R, Q, C = (res["resid_slope_other_pos"], res["replace_vs_general"], res["rosterable_rows"],
                  res["controls"])
    p = print
    p(json.dumps(res["rows"]))
    p("\n| Candidate | Pos | Rows | Miss size 2022-26 | z | Pick-right, close pairs | z | Pairs | Slope, pts per SD "
      "| z | Seasons with the pooled sign | Reading |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in CAND:
        a, k, s = M[c]["pooled_2022_26"], K[c], P[c]
        p(f"| `{c}` | {s['pos']} | {s['pooled']['n']} | {a['d_mae']:+.4f} ({a['pct']:+.2f}%) | {a['z']:+.2f} | "
          f"{100 * k['pooled']['gain']:+.2f} | {k['pooled']['z']:+.2f} | {k['pairs']} | {s['pooled']['b']:+.3f} | "
          f"{s['pooled']['z']:+.2f} | {s['same_sign']} of 6 | {s['reading']} |")
    for c in CAND:
        p(f"\n**`{c}` ({P[c]['pos']})**\n\n| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z "
          "| Pairs |\n|---|---|---|---|---|---|---|---|---|---|")
        for s in T:
            v = P[c]["seasons"][str(s)]
            a, k = M[c]["seasons"].get(str(s)), K[c]["seasons"].get(str(s))
            tail = (f"{a['d_mae']:+.4f} | {a['pct']:+.2f}% | {a['z']:+.2f} | {100 * k['gain']:+.2f} | {k['z']:+.2f} "
                    f"| {k['n']}") if a else "0 (uncorrected) | 0 | | 0 | | "
            p(f"| {s} | {v['n']} | {v['b']:+.3f} | {v['z']:+.2f} | {tail} |")
    p("\n| Candidate | x = 0: slope | x = 0: largest change | Shuffled x: slope | z |\n|---|---|---|---|---|")
    for c in CAND:
        p(f"| `{c}` | {C[c]['zero_slope']} | {C[c]['zero_max_change']} | {C[c]['shuffle_b']:+.3f} | "
          f"{C[c]['shuffle_z']:+.2f} |")
    p("\n| Candidate | Other position | Rows | Slope | z | Seasons | Reading |\n|---|---|---|---|---|---|---|")
    for c in CAND:
        for q, v in O[c].items():
            p(f"| `{c}` | {q} | {v['pooled']['n']} | {v['pooled']['b']:+.3f} | {v['pooled']['z']:+.2f} | "
              f"{v['same_sign']} of 6 | {v['reading']} |")
    p("\n| Candidate | General stat | Rows | corr(x, g) | corr(actual, x) | corr(actual, g) | Seasons x ahead "
      "| x given g: slope | z | g given x: z |\n|---|---|---|---|---|---|---|---|---|---|")
    for c in CAND:
        r = R[c]
        if "z_x" not in r:
            p(f"| `{c}` | `{r['general']}` | {r['n']} | not computable: {r['not_computable']} | | | | | | |")
            continue
        ahead = sum(1 for v in r["seasons"].values() if abs(v["corr_actual_x"]) > abs(v["corr_actual_g"]))
        p(f"| `{c}` | `{r['general']}` | {r['n']} | {r['corr_x_g']:+.3f} | {r['corr_actual_x']:+.3f} | "
          f"{r['corr_actual_g']:+.3f} | {ahead} of 6 | {r['b_x_given_g']:+.3f} | {r['z_x']:+.2f} | {r['z_g']:+.2f} |")
    p("\n| Candidate | Rosterable rows | Slope | z | Seasons | Reading | By season z 2021 .. 2026 |\n"
      "|---|---|---|---|---|---|---|")
    for c in CAND:
        v = Q[c]
        zs = ", ".join(f"{v['seasons'][str(s)]['z']:+.2f}" if v["seasons"][str(s)] else "-" for s in T)
        p(f"| `{c}` | {v['pooled']['n']} | {v['pooled']['b']:+.3f} | {v['pooled']['z']:+.2f} | "
          f"{v['same_sign']} of 6 | {v['reading']} | {zs} |")


if __name__ == "__main__":
    main()
