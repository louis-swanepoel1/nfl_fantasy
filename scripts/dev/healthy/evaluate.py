"""Healthy segments: the registered candidates scored against main's served number (offline; numpy).

    .cache/venv/bin/python scripts/dev/healthy/evaluate.py POS [VARIANT ...]

Base = main's served number: WR/TE blendfix2's rebuilt walk-forward (wf2 + mat2, served by final_eval.served, equal
to final_<POS>.npy: checked), RB PR 64's (= main's) stored series leaned (common2 lean_series). A candidate is the
unleaned number + the recipe's L2 weight x (variant L2 - base L2) on the same block refits, then served. Weights:
WR 0.5; TE 0.25 on rows with a weekly scrape, else 1/3; RB the context stack's per-row L2 weight (eval2.rb_weights).
Targeted rows: (a) 2+ hurt games (pit) in his last 8 this season; (b) likely healthy this week after a hurt game.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dev" / "blendfix2"))
sys.path.insert(0, str(HERE))

import common2 as C  # noqa: E402
from refit import BASE, SCRATCH, VARIANTS  # noqa: E402


def base(pos):
    import train_blend as TB
    I0, M0, S0 = C.load(pos)
    if pos == "RB":
        return I0, M0, S0, np.asarray(S0["ship"], float), np.asarray(S0["shipL"], float)
    from final_eval import served
    I = TB.Inputs(pos, root=C.OUT / f"mat2_{pos}", wf_dir=C.OUT / "wf2")
    raw = np.asarray(TB.stored_numbers(I)["ship"], float)
    sv = served(pos, raw, S0["champ"], I.M, I)
    ref = np.load(C.OUT / f"final_{pos}.npy")
    assert np.allclose(np.nan_to_num(sv, nan=-9), np.nan_to_num(ref, nan=-9), atol=1e-9), "control differs"
    return I0, M0, S0, raw, sv


def serve(pos, p, S0, M):
    if pos == "RB":
        return C.lean_series(pos, p, S0["champ"], S0["implied"])
    from final_eval import served
    return served(pos, p, S0["champ"], M, None)


def l2_weight(I, pos):
    import eval2
    return eval2.weights(I, pos)[0]


def cands(pos):
    return json.loads(gzip.decompress((SCRATCH / f"cands_{pos}.json.gz").read_bytes()))["cands"]["pit"]


def subsets(M, c):
    n8 = np.array(c["n_hurt8"], float)
    aft = np.array(c["after_spell"], float)
    lh = np.array(c["lh"], float)
    return {"2+ hurt in last 8": n8 >= 2, "likely healthy after a hurt game": (lh == 1) & (aft == 1)}


def event_subsets(M):
    out = {"QB change": C.affected(M, "qb_change")}
    for name, col in (("a key teammate out", "a_mate_key_out"), ("returners", "om_back"), ("a new team", "a_ros_team_chg")):
        if col in M.ci:
            out[name] = np.nan_to_num(C.col(M, col)) > 0
    return out


def player_seasons(M, sv, k):
    """The player-season view: main's mean residual (actual - served) per player-season with 4+ rows; rows of the top
    10% (under-projected) and bottom 10% (over-projected), and each one's later half (how fast we catch up)."""
    keys = np.array([f"{s}-{p}" for s, p in zip(M.season, M.pid)])
    res = M.y - sv
    ids, mean = [], []
    for key in np.unique(keys[k]):
        m = k & (keys == key)
        if m.sum() >= 4:
            ids.append(key)
            mean.append(float(np.mean(res[m])))
    mean = np.array(mean)
    hi, lo = np.percentile(mean, 90), np.percentile(mean, 10)
    top = np.isin(keys, [i for i, v in zip(ids, mean) if v >= hi]) & k
    bot = np.isin(keys, [i for i, v in zip(ids, mean) if v <= lo]) & k
    late = np.zeros(M.n, bool)
    for key in ids:
        r = np.where(k & (keys == key))[0]
        r = r[np.argsort(M.week[r])]
        late[r[len(r) // 2:]] = True
    return {"top 10% player-seasons": top, "their later half": top & late, "bottom 10%": bot,
            "their later half ": bot & late}


def main(pos, names):
    I, M, S0, raw, sv = base(pos)
    k = C.base_mask(M, S0) & ~np.isnan(sv)
    c = cands(pos)
    T = subsets(M, c)
    wl2 = l2_weight(I, pos)
    b0 = np.load(C.OUT / f"refit_{pos}_{BASE[pos][0]}.npz")["L2"]
    print(f"### {pos}: registered forms vs main's served number, rows {int(k.sum())}; targeted (a) "
          f"{int((k & T['2+ hurt in last 8']).sum())}, (b) {int((k & T['likely healthy after a hurt game']).sum())}\n")
    hdr = ("| Form | Pooled | W/T | 2021 .. 2026 % | 2026 | (a) 2+ hurt in last 8 | (a) starters | (b) healthy after hurt | "
           "(b) starters | Top 12 | Top 24 | 2-SE | Sound |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    print(hdr)
    res = {}
    series = {"control": sv}
    ctl = SCRATCH / f"refit_{pos}_H0_control_2026.npz"
    if ctl.exists():
        x = np.load(ctl)["L2"]
        m = ~np.isnan(x)
        print(f"<!-- H0 control (2026 blocks) equals blendfix2 {BASE[pos][0]}: "
              f"{np.allclose(x[m], b0[m], atol=1e-9)}, rows {int(m.sum())}, max diff {np.max(np.abs(x[m] - b0[m])):.2e} -->")
    for n in names:
        f = SCRATCH / f"refit_{pos}_{n}.npz"
        if not f.exists():
            print(f"| {n} | not run yet |")
            continue
        d = np.nan_to_num(np.load(f)["L2"] - b0)
        series[n] = serve(pos, np.maximum(raw + wl2 * d, 0.0), S0, M)
    for n, cs in series.items():
        ra = C.evaluate(M, pos, sv, cs, k, T["2+ hurt in last 8"])
        rb = C.evaluate(M, pos, sv, cs, k, T["likely healthy after a hurt game"])
        f = ra["pooled"]
        s26 = f["seasons"].get(2026, {})
        seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
        z = lambda r: (r.get("z") or 0.0) if r.get("n") else 0.0  # noqa: E731
        sound = (f.get("z") is not None and f["z"] >= -1 and (s26.get("z") or 0) >= -1
                 and min(z(ra["targeted"]), z(rb["targeted"])) >= -1)
        res[n] = {"a": ra, "b": rb, "sound": sound}
        print(f"| {n} | {C.fmt(f)} | {f['won_or_tied']}/6 | {seas} | {100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | "
              f"{C.fmt(ra['targeted'])} | {C.fmt(ra['targeted_st'])} | {C.fmt(rb['targeted'])} | {C.fmt(rb['targeted_st'])} | "
              f"{C.fmt(ra['top12'])} | {C.fmt(ra['top24'])} | {'pass' if ra['two_se'] else 'fail'} | {'pass' if sound else 'fail'} |")
    print("\n| Form | " + " | ".join(event_subsets(M)) + " | rows moved > 0.5 |\n|---|" + "---|" * (len(event_subsets(M)) + 1))
    for n, cs in series.items():
        if n == "control":
            continue
        cells = [C.fmt(C.cmp(M, sv, cs, k & m)) + f" (n {int((k & m).sum())})" for m in event_subsets(M).values()]
        print(f"| {n} | " + " | ".join(cells) + f" | {int((k & (np.abs(cs - sv) > 0.5)).sum())} |")
    ps = player_seasons(M, sv, k)
    print("\n| Form | " + " | ".join(ps) + " |\n|---|" + "---|" * len(ps))
    for n, cs in series.items():
        if n != "control":
            print(f"| {n} | " + " | ".join(C.fmt(C.cmp(M, sv, cs, m)) + f" (n {int(m.sum())})" for m in ps.values()) + " |")
    for n, cs in series.items():
        np.save(SCRATCH / f"cand_{pos}_{n}.npy", cs)
    return res


if __name__ == "__main__":
    p = sys.argv[1]
    main(p, sys.argv[2:] or [v for v in VARIANTS if v != "H0_control"])
