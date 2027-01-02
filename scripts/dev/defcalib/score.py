"""DEF calibration, task 2: score the registered primary and diagnostics (research only; nothing live reads this).

    python scripts/dev/defcalib/score.py walk      # once: the two diagnostic re-walks -> .cache/defcalib/arm_*.npy
    python scripts/dev/defcalib/score.py           # every table, from the cached control and arms (about a minute)
    python scripts/dev/defcalib/score.py --record  # the same + one registry result per variant (once; never twice)

Registry: reports/registry/def_calibration_20270102.jsonl, idea def_calibration (registered before any score).
  PRIMARY      season_drift_shift  served + n/(n+K) x median(scored - served) over this season's earlier graded
                                   DEF rows (league-wide, point-in-time), floored at 0; K by nested walk-forward.
  DIAGNOSTICS  drift_unshrunk (K = 0), fit_median_def (own_model_eval opts fit_mode "median", this process only),
               calib_def_edges (opts calib_bins 5: the shift's bins at the calibration rows' own quintiles, this
               process only), live_walk_gap (task 1). None adoptable.
Control = task 1's served walk (.cache/defcalib/control_DEF_served.npy); it scores exactly 0 against itself, which
is asserted before anything else. Deterministic: no tree or boosted refit, 1 run, no seeds.
Scoring reuses kd_walk.compare / pool / nested / readings (paired MAE, SE clustered by team-game, equal season
weight) and protocol.verdict / protocol.pick_right (never kd_walk.pick_right).
Writes only .cache/defcalib/, reports/research_def_calibration.json ("score") and, with --record, the registry.
"""
from __future__ import annotations

import gzip
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure as M  # noqa: E402  (sets the paths and KDP_OUT before kd_walk is imported)

import numpy as np  # noqa: E402
import kd_walk as KD  # noqa: E402
import protocol as P  # noqa: E402

IDEA = "def_calibration"
GRID = (25, 50, 100, 200, 400, 800, 1600)      # as registered
FIRST_K = 200                                  # the first scored season's K (the grid's median), as registered
K_MAX, K_MIN = 102400, 0.39                    # how far an edge is extended (at 450 rows K 102400 weighs 0.4%)
FLOOR = 0.0                                    # the control's floor (own_model_eval._ridge / predict_np)
SEASONS = tuple(P.seasons_for("DEF", wide=True))
POOLED_ONLY = P.pooled_only_seasons(SEASONS)
SOUND = "a level read from this season's own graded DEF results, its weight chosen only on earlier seasons"
ARMS = {"fit_median_def": M.OUT / "arm_fit_median_def.npy", "calib_def_edges": M.OUT / "arm_calib_def_edges.npy"}
OPTS = {"fit_median_def": {"fit_mode": "median"}, "calib_def_edges": {"calib_bins": 5}}
BANDS = ("1-6", "7-12", "13+")


class Frame:
    """The scored DEF rows as arrays: what kd_walk.compare / nested / readings read from a Lab."""

    def __init__(self, rows, cluster=None):
        self.rows = rows
        self.n = len(rows)
        self.actual = np.array([r["actual"] for r in rows])
        self.season = np.array([r["season"] for r in rows])
        self.week = np.array([r["week"] for r in rows])
        self.cluster = np.array(cluster if cluster is not None else [r["cluster"] for r in rows])
        self.served = np.array([r["served"] for r in rows])


class Lab:
    def __init__(self, D):
        self.D = D

    def mask(self, pos, seasons=None):
        return np.isin(self.D.season, list(seasons or SEASONS))


def load():
    meta = json.loads(gzip.decompress(M.META.read_bytes()))
    rows = meta["rows"]
    ctl = np.load(M.CONTROL)
    assert len(ctl) == len(rows) and all(abs(a - r["served"]) < 1e-12 for a, r in zip(ctl, rows))
    assert sorted({r["season"] for r in rows}) == list(SEASONS)
    return meta, rows


# ====================================================================== the drift arm
def drift_d(D: Frame, K: float) -> np.ndarray:
    """d(s, w) per row: n/(n+K) x the median of (scored - served) over the season's rows in weeks before w."""
    res = D.actual - D.served
    d = np.zeros(D.n)
    for s in np.unique(D.season):
        ks = D.season == s
        for w in np.unique(D.week[ks]):
            prior = res[ks & (D.week < w)]
            n = len(prior)
            if n:
                d[ks & (D.week == w)] = n / (n + K) * float(np.median(prior))
    return d


def drift(D: Frame, K: float) -> np.ndarray:
    return np.maximum(D.served + drift_d(D, K), FLOOR)


def pooled_mae(D, pred, seasons=SEASONS) -> float:
    return float(np.mean([np.abs(pred[D.season == s] - D.actual[D.season == s]).mean() for s in seasons]))


def build_grid(D) -> dict:
    """The registered grid, extended past an edge until the curve turns (or K_MAX / K_MIN) and refined at half
    steps (geometric midpoints) round the pooled optimum. Returns {K: predictions} and the steps taken."""
    preds = {float(k): drift(D, k) for k in GRID}
    steps = []
    while True:
        ks = sorted(preds)
        mae = {k: pooled_mae(D, preds[k]) for k in ks}
        best = min(ks, key=lambda k: mae[k])
        if best == ks[-1] and ks[-1] * 2 <= K_MAX:
            preds[ks[-1] * 2] = drift(D, ks[-1] * 2)
            steps.append(f"upper edge {ks[-1]:g} best: added {ks[-1] * 2:g}")
        elif best == ks[0] and ks[0] / 2 >= K_MIN:
            preds[ks[0] / 2] = drift(D, ks[0] / 2)
            steps.append(f"lower edge {ks[0]:g} best: added {ks[0] / 2:g}")
        else:
            break
    i = ks.index(best)
    for a, b in ([(ks[i - 1], best)] if i else []) + ([(best, ks[i + 1])] if i + 1 < len(ks) else []):
        k = round(math.sqrt(a * b), 1)
        preds[k] = drift(D, k)
        steps.append(f"half step {k:g} between {a:g} and {b:g}")
    ks = sorted(preds)
    mae = {k: pooled_mae(D, preds[k]) for k in ks}
    best = min(ks, key=lambda k: mae[k])
    return {"preds": preds, "steps": steps, "edge": ("upper" if best == ks[-1] else "lower" if best == ks[0] else None),
            "pooled_mae": {f"{k:g}": mae[k] for k in ks}, "optimum": best}


# ====================================================================== scoring one arm
def coin_tables(rows, num) -> dict:
    per = M.by_season(rows, num)
    late = [r for r in rows if r["season"] == M.SEASON and r["week"] >= 13]
    return {"per_season": per, "pooled_2013_26": M.pooled_equal(per),
            "pooled_2021_26": M.pooled_equal({s: c for s, c in per.items() if int(s) >= 2021}),
            "s2026_weeks_13plus": M.cell(late, num),
            "weeks_13plus_all": M.cell([r for r in rows if r["week"] >= 13], num)}


def score_arm(D: Frame, arm: np.ndarray, entry, pick: dict | None, name: str) -> dict:
    base = D.served
    allm = np.ones(D.n, bool)
    per = {s: KD.compare(D, base, arm, D.season == s) for s in SEASONS}
    moved = np.abs(arm - base) >= M.MOVE
    tgt = KD.compare(D, base, arm, moved) if moved.any() else {"n": 0}
    subset = {k: tgt[k] for k in ("gain", "se", "z", "n", "pct")} if tgt.get("n") else None
    kw = dict(subset=subset, sound=SOUND, seasons=SEASONS, pooled_only=POOLED_ONLY)
    v = P.verdict(per, registry_entry=entry, **kw)
    rule = P.verdict(per, **kw)                      # the rule alone (a diagnostic is refused by the registry above)
    six = {s: d for s, d in per.items() if s >= P.POOLED_ONLY_BEFORE}
    bands = {}
    for b in BANDS:
        bm = np.array([M.band(w) == b for w in D.week])
        pb = {s: KD.compare(D, base, arm, bm & (D.season == s)) for s in SEASONS}
        bands[b] = {**KD.pool(pb), "thin": int(bm.sum()) < M.THIN}
    late = (D.season == M.SEASON) & (D.week >= 13)
    c = KD.compare(D, base, arm, late)
    bands["2026 weeks 13+"] = {**c, "thin": c.get("n", 0) < M.THIN}
    pr = None
    if pick is not None:
        a = pick["arms"][name]
        pr = {"pairs": a["pairs"], "control_hit": pick["control_hit"], "close": pick["close"], "pooled": a["pooled"],
              "seasons": {str(s): {k: d[k] for k in ("gain", "se", "z", "n", "hit_a", "hit_b")}
                          for s, d in sorted(a["seasons"].items())},
              "pooled_2021_26": P.pooled({s: d for s, d in a["seasons"].items() if s >= 2021})}
    pz = None if pr is None else pr["pooled"]["z"]
    pick_ok = pr is not None and pz is not None and pz >= -1
    out = {"seasons": {str(s): d for s, d in per.items()}, "pooled": KD.pool(per), "pooled_2021_26": KD.pool(six),
           "targeted": tgt, "moved_rows": int(moved.sum()), "rows": int(allm.sum()), "bands": bands,
           "pick_right": pr, "pick_ok": pick_ok, "verdict": v,
           "rule_alone": {k: rule.get(k) for k in ("adopt", "verdict", "path", "reasons", "two_se", "small_win",
                                                   "season_block", "guard", "expected_realised", "wins_or_ties",
                                                   "seasons_needed", "season_count_ok")},
           "passes": bool(v.get("adopt")) and pick_ok, "runs": 1, "seeds": None, "refits": False}
    return out


def fnum(x, d=3, sign=True):
    return "-" if x is None else (f"{x:+.{d}f}" if sign else f"{x:.{d}f}")


def show(name, r):
    p, q = r["pooled"], r["pooled_2021_26"]
    print(f"\n{name}: pooled 2013-26 gain {fnum(p['gain'], 4)} pts ({fnum(100 * p['pct'], 2)}%) se {fnum(p['se'], 4, False)} "
          f"z {fnum(p['z'], 2)}; 2021-26 gain {fnum(q['gain'], 4)} ({fnum(100 * q['pct'], 2)}%) z {fnum(q['z'], 2)}; "
          f"targeted n {r['targeted'].get('n')} z {fnum(r['targeted'].get('z'), 2)}; moved {r['moved_rows']}/{r['rows']}")
    pr = r["pick_right"]
    for s, d in r["seasons"].items():
        ps = pr["seasons"].get(s, {}) if pr else {}
        print(f"  {s} n {d['n']:>4} MAE {d['mae_a']:.3f} -> {d['mae_b']:.3f} gain {fnum(d['gain'], 4)} ({fnum(100 * d['pct'], 2)}%) "
              f"z {fnum(d['z'], 2)} | pick-right {fnum(ps.get('hit_a'), 3, False)} -> {fnum(ps.get('hit_b'), 3, False)} "
              f"z {fnum(ps.get('z'), 2)} ({ps.get('n')} pairs)")
    if pr:
        print(f"  pick-right pooled gain {fnum(pr['pooled']['gain'], 4)} z {fnum(pr['pooled']['z'], 2)} on {pr['pairs']} pairs")
    for b, d in r["bands"].items():
        print(f"  band {b:<15} n {d.get('n')} gain {fnum(d.get('gain'), 4)} z {fnum(d.get('z'), 2)}{'  thin' if d.get('thin') else ''}")
    v = r["verdict"]
    print(f"  verdict: {v['verdict']} path {v['path']} registry {v['registry']} blocks {v['season_block']} "
          f"sound-fail {v['reasons']} small-win-fail {v['small_win']} expected realised {v['expected_realised']}; "
          f"rule alone: {r['rule_alone']['verdict']} ({r['rule_alone']['path']}); passes {r['passes']}")


# ====================================================================== the diagnostic re-walks (run once)
def walk():
    """measure.walk()'s frame, rebuilt; the unpatched walk must equal the cached control to 1e-9 on every row,
    then the two patched walks (own_model_eval's experiment opts: nothing in own_model is edited)."""
    import calibrate as C
    import history_window as HW
    import own_model as OM
    import own_model_eval as E
    import derived_kdef
    import def_priors as DP
    t = time.time()
    meta, keep = load()
    before = (OM.FIT_MODE["DEF"], OM.CALIB_EDGES, OM.CALIB_MODE, OM.ridge("DEF"))
    rows, extra = M.private_rows(E, C, OM)
    allrows = list(rows) + extra + E.wide_rows()
    D = C.Data(allrows, C.opponents())
    D.is_wide = np.array([bool(r.get("_wide")) for r in allrows])
    cols = E.Cols(D)
    W = HW.Window("wide")

    class Shim:
        pass
    shim = Shim()
    shim.rows, shim.cols = allrows, cols
    remade = DP.nq_col(shim, derived_kdef.get("own_model.NQ_VET_STARTS", OM.NQ_VET_STARTS))
    stored = cols.col(DP.FIELD)
    for n in OM.FEATURES["DEF"]:
        cols.col(n)
    cols.cache[DP.FIELD] = np.where(D.is_wide, remade, stored)
    isdef = D.pos == "DEF"
    at = {}
    for i in np.where(isdef)[0]:
        r = allrows[i]
        if D.graded[i]:
            at.setdefault((int(r["season"]), int(r["week"]), r["team"], bool(D.is_wide[i])), i)
    idx = np.array([at[(r["season"], r["week"], r["team"], r["season"] < 2021)] for r in keep])
    ctl = E.walk_window(D, cols, lambda p: OM.FEATURES[p], W, positions=("DEF",))[idx]
    gap = float(np.max(np.abs(ctl - np.array([r["served"] for r in keep]))))
    M.log(f"unpatched re-walk vs the cached control: max |diff| {gap:.2e} on {len(keep)} rows ({time.time() - t:.0f}s)")
    assert gap < 1e-9, "the re-walk does not reproduce task 1's control"
    info = {"rewalk_max_diff": gap}
    for name, opts in OPTS.items():
        p = E.walk_window(D, cols, lambda p: OM.FEATURES[p], W, positions=("DEF",), opts=dict(opts))[idx]
        assert not np.isnan(p).any(), name
        np.save(ARMS[name], p)
        M.log(f"{name}: opts {opts}, saved {ARMS[name].name} ({time.time() - t:.0f}s)")
    assert before == (OM.FIT_MODE["DEF"], OM.CALIB_EDGES, OM.CALIB_MODE, OM.ridge("DEF")), "a served setting moved"
    info["settings_after"] = {"fit_mode": before[0], "calib_edges": list(before[1]), "calib_mode": before[2],
                              "ridge": before[3]}
    (M.OUT / "arm_walk_info.json").write_text(json.dumps(info))


# ====================================================================== everything
def main(record: bool = False):
    t = time.time()
    meta, rows = load()
    D = Frame(rows)
    lab = Lab(D)
    reg = P.Registry(M.REGISTRY)

    # ---- 1. the control against itself: exactly 0 on every season, before anything else
    ctl = score_arm(D, D.served.copy(), None, None, "control")
    for s, d in ctl["seasons"].items():
        assert d["gain"] == 0 and d["se"] == 0, (s, d)
    assert ctl["pooled"]["gain"] == 0 and ctl["pooled"]["se"] == 0 and ctl["moved_rows"] == 0
    print("control against itself: gain 0, se 0 on every season 2013-26 and pooled")

    # ---- 2. the primary's K: grid, nested pick, the three readings
    G = build_grid(D)
    preds = G["preds"]
    nest = KD.nested(lab, "DEF", preds, FIRST_K, list(SEASONS))
    base_preds = {float(k): preds[float(k)] for k in GRID}
    nest_base = KD.nested(lab, "DEF", base_preds, FIRST_K, list(SEASONS))
    rd = KD.readings(lab, "DEF", preds, FIRST_K, list(SEASONS))
    D_sw = Frame(rows, cluster=[f"{r['season']}-{r['week']:02d}" for r in rows])
    rd_sw = KD.readings(Lab(D_sw), "DEF", preds, FIRST_K, list(SEASONS))
    cells = {}
    for b in BANDS:
        bm = np.array([M.band(w) == b for w in D.week])
        rb = KD.readings(lab, "DEF", preds, FIRST_K, list(SEASONS), mask=bm)
        cells[b] = {**KD.cell_test(rd, rb, M.THIN), "plateau_centre": rb.get("plateau_centre"),
                    "pooled_mae": rb.get("pooled_mae")}
    control_mae = pooled_mae(D, D.served)
    kread = {"grid_registered": list(GRID), "grid_final": sorted(preds), "grid_steps": G["steps"],
             "edge_never_turned": G["edge"], "first_season_K": FIRST_K,
             "nested_picks": {str(s): k for s, k in nest["picks"].items()}, "nested_next_2027": nest["next"],
             "nested_picks_registered_grid": {str(s): k for s, k in nest_base["picks"].items()},
             "nested_next_2027_registered_grid": nest_base["next"],
             "pooled_mae_by_K": rd["pooled_mae"], "control_pooled_mae": control_mae,
             "pooled_optimum": rd["optimum"], "interval95_team_game": rd["interval95"],
             "interval95_season_week": rd_sw["interval95"], "plateau": rd["plateau"],
             "plateau_centre": rd["plateau_centre"], "plateau_season_week": rd_sw["plateau"],
             "plateau_centre_season_week": rd_sw["plateau_centre"], "week_band_cells": cells,
             "boot": KD.BOOT, "seed": KD.SEED}
    print("\nK readings:", json.dumps({k: v for k, v in kread.items() if k != "week_band_cells"}, default=str))
    print("  bands:", json.dumps(cells, default=str))

    arms = {"season_drift_shift": nest["pred"], "drift_unshrunk": drift(D, 0.0),
            "drift_nested_registered_grid": nest_base["pred"],
            "drift_at_pooled_optimum": preds[rd["optimum"]]}
    for name, path in ARMS.items():
        if path.exists():
            arms[name] = np.load(path)
    for a in arms.values():
        assert len(a) == D.n and not np.isnan(a).any()

    # ---- 3. pick-right: protocol.pick_right, the pairs set once from the control, every arm on them
    prow = [{"season": r["season"], "week": r["week"], "pos": "DEF", "team": r["team"], "pts": r["actual"],
             "served": r["served"], **{n: float(a[i]) for n, a in arms.items()}} for i, r in enumerate(rows)]
    pick = P.pick_right(prow, "served", list(arms), by="season")
    for n in ("season_drift_shift", "drift_unshrunk", "drift_nested_registered_grid", "drift_at_pooled_optimum"):
        for s, d in pick["arms"][n]["seasons"].items():
            assert d["gain"] == 0, f"pick-right moved under a league-wide shift: {n} {s} {d['gain']}"
    print(f"\npick-right: {pick['pairs']} close pairs (within {pick['close']}) from the control, control hit "
          f"{pick['control_hit']:.4f}; the drift arms' change is exactly 0 on every season")

    # ---- 4. every arm
    res = {}
    registered = {"season_drift_shift", "drift_unshrunk", "fit_median_def", "calib_def_edges"}
    for name, a in arms.items():
        entry = reg.entry(IDEA, name) if name in registered else None
        res[name] = score_arm(D, a, entry, pick, name)
        res[name]["registered"] = name in registered
        for i, r in enumerate(rows):
            r["_arm"] = float(a[i])
        res[name]["coin"] = coin_tables(rows, "_arm")
        show(name, res[name])
    coin_ctl = coin_tables(rows, "served")

    # ---- 5. the ledger's 2026 rows: the published number, and the published number + this season's drift
    led = {}
    try:
        lrows = [r for r in M.ledger_part(rows, keep_rows=True)["rows"] if r.get("played") and r.get("med") is not None]
        kn = nest["picks"][M.SEASON]
        res26 = [(r["week"], r["actual"] - r["served"]) for r in rows if r["season"] == M.SEASON]

        def d26(w, K):
            prior = [e for (x, e) in res26 if x < w]
            return len(prior) / (len(prior) + K) * float(np.median(prior)) if prior else 0.0

        def coin(vals):
            e = np.array(vals)
            n = len(e)
            k = float(((e > 0) + 0.5 * (e == 0)).sum())
            return {"n": n, "share": k / n, "z": (k / n - 0.5) / math.sqrt(0.25 / n), "mean_err": float(e.mean()),
                    "med_err": float(np.median(e)), "mae": float(np.abs(e).mean())}
        for tag, sel in (("season", lrows), ("to_week_16", [r for r in lrows if r["week"] <= 16]),
                         ("week_16", [r for r in lrows if r["week"] == 16])):
            if not sel:
                continue
            led[tag] = {"published": coin([r["actual"] - r["med"] for r in sel]),
                        "season_drift_shift": coin([r["actual"] - max(r["med"] + d26(r["week"], kn), FLOOR) for r in sel]),
                        "drift_unshrunk": coin([r["actual"] - max(r["med"] + d26(r["week"], 0.0), FLOOR) for r in sel])}
        led["K_2026"] = kn
        led["d_2026_by_week"] = {str(w): {"primary": d26(w, kn), "unshrunk": d26(w, 0.0)} for w in range(2, 18)}
        walk_at = {(r["week"], r["team"]): i for i, r in enumerate(rows) if r["season"] == M.SEASON}
        m = [(r, walk_at.get((r["week"], M.SLEEPER_TEAM.get(r["team"], r["team"])))) for r in lrows]
        m = [(r, i) for r, i in m if i is not None]
        led["matched_rows"] = len(m)
        led["walk_numbers_on_matched_rows"] = {"served": coin([r["actual"] - rows[i]["served"] for r, i in m]),
                                               **{n: coin([r["actual"] - float(a[i]) for r, i in m])
                                                  for n, a in arms.items()}}
        print("\nledger 2026:", json.dumps(led, default=lambda x: round(float(x), 4))[:1500])
    except Exception as e:
        led = {"error": f"{type(e).__name__}: {e}"}
        print("ledger part failed:", led["error"])

    prim = res["season_drift_shift"]
    out = {"made": M.datetime.now(M.timezone.utc).isoformat(), "idea": IDEA, "registry": str(M.REGISTRY.relative_to(M.ROOT)),
           "rows": D.n, "seasons": list(SEASONS), "pooled_only": list(POOLED_ONLY), "move": M.MOVE, "floor": FLOOR,
           "runs": 1, "seeds": None, "refits": False, "control_self_check": "gain 0, se 0 on every season",
           "k": kread, "arms": res, "control_coin": coin_ctl, "ledger": led,
           "pick_right_pairs": pick["pairs"], "pick_right_control_hit": pick["control_hit"],
           "primary_passes": prim["passes"], "rule": P.RULE,
           "diagnostic_walk": json.loads((M.OUT / "arm_walk_info.json").read_text())
           if (M.OUT / "arm_walk_info.json").exists() else None}
    out = KD.clean(out)
    full = json.loads(M.REPORT.read_text())
    full["score"] = out
    M.REPORT.write_text(json.dumps(full, indent=1, default=str) + "\n")
    print(f"\nprimary_passes: {prim['passes']}  (wrote {M.REPORT.relative_to(M.ROOT)} 'score', {time.time() - t:.0f}s)")

    if record:
        for name in ("season_drift_shift", "drift_unshrunk", "fit_median_def", "calib_def_edges"):
            if name not in res:
                print("not recorded (arm not walked):", name)
                continue
            if reg.entry(IDEA, name)["result"] is not None:
                print("already recorded, left alone:", name)
                continue
            r = out["arms"][name]
            body = {"per_season": r["seasons"], "pooled": r["pooled"], "pooled_2021_26": r["pooled_2021_26"],
                    "targeted": r["targeted"], "moved_rows": r["moved_rows"], "rows": r["rows"],
                    "verdict": r["verdict"], "rule_alone": r["rule_alone"], "pick_right": r["pick_right"],
                    "pick_ok": r["pick_ok"], "passes": r["passes"], "bands": r["bands"],
                    "coin": {"arm_pooled_2013_26": r["coin"]["pooled_2013_26"], "arm_2026": r["coin"]["per_season"]["2026"],
                             "arm_2026_weeks_13plus": r["coin"]["s2026_weeks_13plus"],
                             "control_pooled_2013_26": out["control_coin"]["pooled_2013_26"],
                             "control_2026": out["control_coin"]["per_season"]["2026"],
                             "control_2026_weeks_13plus": out["control_coin"]["s2026_weeks_13plus"]},
                    "runs": 1, "seeds": None, "refits": False,
                    "summary": (f"pooled 2013-26 gain {fnum(r['pooled']['gain'], 4)} pts ({fnum(100 * r['pooled']['pct'], 2)}%), "
                                f"z {fnum(r['pooled']['z'], 2)}; 2021-26 z {fnum(r['pooled_2021_26']['z'], 2)}; targeted z "
                                f"{fnum(r['targeted'].get('z'), 2)}; pick-right {fnum(r['pick_right']['pooled']['gain'], 4)} "
                                f"(z {fnum(r['pick_right']['pooled']['z'], 2)}, {r['pick_right']['pairs']} pairs); "
                                f"{r['verdict']['verdict']}" + (f" ({r['verdict']['path']})" if r['verdict']['path'] else "")
                                + f"; passes {r['passes']}; 1 run, no seeds")}
            if name in ("season_drift_shift", "drift_unshrunk"):
                body["k"] = {k: v for k, v in out["k"].items() if k != "week_band_cells"} if name == "season_drift_shift" \
                    else {"K": 0}
                body["ledger"] = {k: v.get(name) if isinstance(v, dict) and name in v else None
                                  for k, v in out["ledger"].items() if k in ("season", "to_week_16", "week_16")}
            reg.record(IDEA, name, body)
            print("recorded", IDEA, "/", name)
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "walk":
        walk()
    else:
        main(record="--record" in sys.argv)
