#!/usr/bin/env python3
"""RB first game, Step 2: score the registered shift (idea rb_first_game_shift, primary net_median_k20) and every
registered diagnostic. Research only; nothing live reads this. Definitions: reg.py's docstring (binding).

    score.py JOIN CUTS_DIR MEASURE_JSON [--record]     # reports/research_rb_first_game.json (+ registry results)

numpy only reads the served frames (cuts_{RB,WR,TE}.npz); the arithmetic is shift.py and mategap/lean.py.
"""
from __future__ import annotations

import json
import os
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "mategap", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import importlib.util  # noqa: E402

import lean as LN  # noqa: E402  (mategap/lean.py)
import protocol as P  # noqa: E402


def _own(name):
    """This folder's module by path: mategap/ has a measure.py and a reg.py of its own on sys.path."""
    spec = importlib.util.spec_from_file_location(f"rbfirst_{name}", HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


M, REG, SH = _own("measure"), _own("reg"), _own("shift")

SEASONS = M.SEASONS
OUT_JSON = ROOT / "reports" / "research_rb_first_game.json"
GRID0 = tuple(0.5 * i for i in range(1, 9))          # 0.5 .. 4.0, as registered
EPS = 1e-12


def _r(x, nd=5):
    return None if x is None else round(x, nd)


def load_frame(cuts, pos):
    import numpy as np
    F = np.load(Path(cuts) / f"cuts_{pos}.npz", allow_pickle=True)
    return [{"season": int(s), "week": int(w), "pid": str(g), "team": str(t), "y": float(y), "served": float(v)}
            for s, w, g, t, y, v in zip(F["season"], F["week"], F["pid"], F["team"], F["y"], F["ref"])]


def tmask(frame, T):
    keys = {SH.key_of(r) for r in T}
    assert len(keys) == len(T), "a targeted player-week twice"
    m = [SH.key_of(r) in keys for r in frame]
    assert sum(m) == len(T), f"{len(T) - sum(m)} targeted rows without a frame row"
    return keys, m


def score_variant(frame, keys, mask, d_of, label=""):
    """One variant on one frame: MAE (all rows per season and pooled; T pooled and per season), pick-right."""
    y = [r["y"] for r in frame]
    a = [r["served"] for r in frame]
    season = [r["season"] for r in frame]
    clus = [f"{r['season']}|{r['week']}|{r['team']}" for r in frame]
    b = SH.after(frame, keys, d_of)
    assert all(p == q for p, q, m in zip(a, b, mask) if not m), "a row outside T moved"
    c = LN.compare(y, a, b, season, clus)
    sub = LN.pooled_subset(y, a, b, clus, mask)
    t_by = {}
    for s in ("pooled",) + SEASONS:
        ix = [i for i in range(len(y)) if mask[i] and (s == "pooled" or season[i] == s)]
        if not ix:
            t_by[str(s)] = {"n": 0}
            continue
        ps = LN.pooled_subset(y, a, b, clus, [mask[i] and (s == "pooled" or season[i] == s) for i in range(len(y))])
        t_by[str(s)] = {"n": len(ix), "mae_before": _r(statistics.fmean(abs(y[i] - a[i]) for i in ix)),
                        "mae_after": _r(statistics.fmean(abs(y[i] - b[i]) for i in ix)),
                        "gain": _r(ps["gain"]), "se": _r(ps["se"]), "z": _r(ps["z"], 3),
                        "bias_before": _r(statistics.fmean(y[i] - a[i] for i in ix)),
                        "bias_after": _r(statistics.fmean(y[i] - b[i] for i in ix)),
                        "median_before": _r(statistics.median(y[i] - a[i] for i in ix)),
                        "median_after": _r(statistics.median(y[i] - b[i] for i in ix)),
                        "mean_d": _r(statistics.fmean(b[i] - a[i] for i in ix))}
    tally = LN.pair_tally([("all", (r["season"], r["week"]), p, q, r["y"], m)
                           for r, p, q, m in zip(frame, a, b, mask)], close=REG.CLOSE)
    pick = {"pooled": LN.pick_summary(tally, boot=1000, seed=REG.SEED),
            "seasons": {str(s): LN.pick_summary(tally, [w for w in tally if w[0] == s], boot=1000, seed=REG.SEED)
                        for s in SEASONS}}
    moved = sum(abs(p - q) > EPS for p, q in zip(a, b))
    print(f"{label:24s} all gain {c['gain']:+.5f} z {c['z']:+.2f} | T gain {sub['gain']:+.4f} z {sub['z']:+.2f} "
          f"| moved {moved} | pick same {pick['pooled']['diff_same']} | T pairs {pick['pooled']['diff_same_l']}")
    return {"cmp": LN._cmp_out(c), "subset_T": {k: _r(v) for k, v in sub.items()}, "T": t_by, "pick": pick,
            "moved": moved, "n_all": len(frame), "n_T": sum(mask)}, c, sub


def season_d(d):
    return {str(k): _r(v, 4) for k, v in d.items()}


def weeks_summary(dw, T):
    """The by-week variant's shift as each season's mean over its T rows (and its range)."""
    out = {}
    for s in SEASONS:
        ds = [dw[(r["season"], r["week"])] for r in T if r["season"] == s]
        out[str(s)] = None if not ds else {"mean": _r(statistics.fmean(ds), 4), "min": _r(min(ds), 4),
                                           "max": _r(max(ds), 4)}
    return out


def recipe(frame, T, B, k=SH.K, how="median", net=True, label=""):
    keys, mask = tmask(frame, T)
    d = SH.by_season(T, B, SEASONS, k, how, net)
    res, c, sub = score_variant(frame, keys, mask, lambda r: d[r["season"]], label)
    res["d"] = season_d(d)
    res["d_2027"] = _r(d["next"], 4)
    res["n_T_before"] = {str(y): sum(r["season"] < y for r in T) for y in SEASONS + (max(SEASONS) + 1,)}
    return res, c, sub


def fixed_grid(frame, T):
    """In sample: one fixed shift every season. The curve on all rows (seasons at equal weight) and on T
    (row-pooled); the optimum on T with a team-game bootstrap; the plateau centre. The grid is extended past an
    edge while the best sits on it, then refined at 0.25 round the best."""
    keys, mask = tmask(frame, T)
    y = [r["y"] for r in frame]
    a = [r["served"] for r in frame]
    season = [r["season"] for r in frame]
    clus = [f"{r['season']}|{r['week']}|{r['team']}" for r in frame]
    curve = {}

    def point(d):
        if d in curve:
            return
        b = SH.after(frame, keys, lambda r: d)
        c = LN.compare(y, a, b, season, clus)
        s = LN.pooled_subset(y, a, b, clus, mask)
        curve[d] = {"gain": s["gain"], "se": s["se"], "z": s["z"], "all_gain": c["gain"], "all_se": c["se"],
                    "all_z": c["z"], "all_pct": c["pct"]}
    for d in (0.0,) + GRID0:
        point(d)
    best = lambda: max(curve, key=lambda d: (curve[d]["gain"], -d))      # noqa: E731
    while best() == max(curve) and max(curve) < 12.0:
        point(max(curve) + 0.5)
    b0 = best()
    for d in (b0 - 0.25, b0 + 0.25):
        if d > 0:
            point(d)
    grid = sorted(curve)
    tr = [(r["season"], r["week"], r["team"], r["y"], r["served"]) for r, m in zip(frame, mask) if m]
    cl = defaultdict(lambda: [0.0] * len(grid))
    for s, w, tm, yy, sv in tr:
        e = cl[(s, w, tm)]
        for i, d in enumerate(grid):
            e[i] += abs(yy - SH.apply(sv, d))
    vec = [cl[k] for k in sorted(cl)]
    rng = random.Random(REG.SEED)
    picks = []
    for _ in range(1000):
        acc = [0.0] * len(grid)
        for v in rng.choices(vec, k=len(vec)):
            for i in range(len(grid)):
                acc[i] += v[i]
        picks.append(grid[min(range(len(grid)), key=lambda i: (acc[i], grid[i]))])
    picks.sort()
    all_best = max(curve, key=lambda d: (curve[d]["all_gain"], -d))
    return {"grid": grid, "curve": {f"{d:g}": {k: _r(v, 5) for k, v in curve[d].items()} for d in grid},
            "optimum_T": best(), "optimum_all_rows": all_best,
            "boot": {"p05": picks[50], "p50": picks[500], "p95": picks[949], "team_games": len(vec),
                     "share_at_0": picks.count(0.0) / 1000},
            "plateau_centre": LN.plateau(curve), "on_edge": best() in (grid[0], grid[-1])}


VERDICT_KEYS = ("adopt", "path", "two_se", "small_win", "reasons", "watch", "expected_realised", "realised_factor",
                "wins_or_ties", "season_block", "seasons_needed", "season_count_ok", "registry", "pooled", "subset",
                "sound", "current", "seasons")


def main(join_path, cuts, measure_json, record=False):
    J = M.load(join_path)
    rows = J["rows"]
    assert J["pack_sha256"].startswith(M.PACK_SHA)
    T, B = M.targets(rows)
    assert len(T) == 97
    frames = {pos: load_frame(cuts, pos) for pos in ("RB", "WR", "TE")}
    assert len(frames["RB"]) == M.RB_ROWS
    rb = frames["RB"]
    reg = P.Registry(REG.PATH)
    out, scored = {}, {}

    # control first: exactly 0
    keys, mask = tmask(rb, T)
    res, c, sub = score_variant(rb, keys, mask, lambda r: 0.0, "control")
    assert res["moved"] == 0 and abs(c["gain"]) < EPS and all(abs(d["gain"]) < EPS for d in c["per"].values()), \
        "control must score exactly 0"
    assert res["pick"]["pooled"]["diff_same"]["diff"] == 0.0
    res["d"], res["d_2027"] = {str(s): 0.0 for s in SEASONS}, 0.0
    out["control"], scored["control"] = res, (c, sub)

    specs = {"net_median_k20": dict(k=20, how="median", net=True), "raw_median_k20": dict(k=20, how="median", net=False),
             "net_mean_k20": dict(k=20, how="mean", net=True), "net_median_k0": dict(k=0, how="median", net=True),
             "net_median_k50": dict(k=50, how="median", net=True)}
    for name, kw in specs.items():
        out[name], c, sub = recipe(rb, T, B, label=name, **kw)
        scored[name] = (c, sub)

    dw = SH.by_week(T, B, SH.K)
    res, c, sub = score_variant(rb, keys, mask, lambda r: dw[(r["season"], r["week"])], "net_median_weeks")
    res["d"] = weeks_summary(dw, T)
    res["d_2027"] = out["net_median_k20"]["d_2027"]
    out["net_median_weeks"], scored["net_median_weeks"] = res, (c, sub)

    placebo = {"placebo_standin_first": ("RB", M.seat_rows(rows, "RB", "standin", "event", 1),
                                         M.seat_rows(rows, "RB", "standin", "nosign")),
               "placebo_top1_second": ("RB", M.seat_rows(rows, "RB", "top1", "event", "2+"), B),
               "wr_top1_first": ("WR", M.seat_rows(rows, "REC", "top1", "event", 1, "WR"),
                                 M.seat_rows(rows, "REC", "top1", "nosign", None, "WR")),
               "te_top1_first": ("TE", M.seat_rows(rows, "REC", "top1", "event", 1, "TE"),
                                 M.seat_rows(rows, "REC", "top1", "nosign", None, "TE"))}
    for name, (pos, t2, b2) in placebo.items():
        out[name], c, sub = recipe(frames[pos], t2, b2, label=name)
        out[name].update(frame=pos, base_n=len(b2),
                         raw=M.describe(t2, b2)["pooled"])
        scored[name] = (c, sub)

    fg = fixed_grid(rb, T)
    print("fixed_grid optimum (T)", fg["optimum_T"], "boot", fg["boot"], "plateau", fg["plateau_centre"])

    def summ(name):
        c, sub = scored[name]
        res = out[name]
        pk = res["pick"]["pooled"]
        return (f"MAE gain {c['gain']:+.5f} a row on all {res.get('frame', 'RB')} rows (n {c['n']}, z {c['z']:+.2f}, "
                f"{100 * c['pct']:+.3f}%); targeted rows n {sub['n']} gain {sub['gain']:+.4f} (z {sub['z']:+.2f}); "
                f"close-pair pick-right after - before {pk['diff_same']['diff']} (z {pk['diff_same']['z']}) on "
                f"{pk['same']['close_pairs']} pairs, {pk['diff_same_l']['diff']} on the "
                f"{pk['same_l']['close_pairs']} holding a targeted row; d 2027 {res['d_2027']}")
    if record:
        for name in out:
            c, sub = scored[name]
            reg.record(REG.SHIFT, name, {"summary": summ(name), "gain": out[name]["cmp"]["gain"],
                                         "z": out[name]["cmp"]["z"], "d": out[name]["d"],
                                         "d_2027": out[name]["d_2027"], "subset_T": out[name]["subset_T"],
                                         "per": {str(s): (d["gain"], d["z"]) for s, d in
                                                 out[name]["cmp"]["per"].items()},
                                         "pick_same": out[name]["pick"]["pooled"]["diff_same"],
                                         "pick_same_T": out[name]["pick"]["pooled"]["diff_same_l"]})
        reg.record(REG.SHIFT, "fixed_grid", {
            "summary": f"in sample: optimum on T d {fg['optimum_T']:g} (team-game bootstrap p05 {fg['boot']['p05']:g}"
                       f", p50 {fg['boot']['p50']:g}, p95 {fg['boot']['p95']:g}), plateau centre "
                       f"{fg['plateau_centre']:g}; gain on T at the optimum "
                       f"{fg['curve'][format(fg['optimum_T'], 'g')]['gain']:+.4f} "
                       f"(z {fg['curve'][format(fg['optimum_T'], 'g')]['z']:+.2f})", **{k: fg[k] for k in
                                                                                    ("optimum_T", "boot", "plateau_centre", "curve")}})
    verdicts = {}
    for name in out:                                  # after the results are recorded: the verdict reads the registry
        c, sub = scored[name]
        v = P.verdict(c["per"], subset={k: sub[k] for k in ("gain", "se", "z", "n")}, sound=REG.SOUND,
                      registry_entry=reg.entry(REG.SHIFT, name))
        verdicts[name] = {k: v.get(k) for k in VERDICT_KEYS}
    res = {"primary": "net_median_k20", "sound": REG.SOUND, "close": REG.CLOSE, "seed": REG.SEED, "K": SH.K,
           "pack_sha256": J["pack_sha256"], "frames": {p: J["frames"][p]["sha256"] for p in ("RB", "WR", "TE")},
           "frame_rows": {p: len(frames[p]) for p in frames}, "store": J.get("store"),
           "measure": json.loads(Path(measure_json).read_text()), "variants": out, "verdicts": verdicts,
           "fixed_grid": fg, "recorded": bool(record)}
    OUT_JSON.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(verdicts["net_median_k20"], indent=1, default=str))
    print("d", out["net_median_k20"]["d"], "2027", out["net_median_k20"]["d_2027"])


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 3:
        print(__doc__)
    else:
        main(a[0], a[1], a[2], record="--record" in sys.argv)
