"""Rule 1's share split, re-derived (owner, 22 Dec 2026: "Re-derive it"). reports/research_share_split.md.

    RECENCY_OUT=<scratch> python3 scripts/dev/recency/dump_roles.py      # role primitives (windows of 3, 4, 6)
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_grid.py reg     # register the grid (before any score)
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_grid.py share   # next-game share error
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_grid.py points  # Base MAE and pick-right

Offline, numpy. Share under (w, N) = w x [last N healthy games, weights N..1, model.role's own window with its noise
weights and last-season fill] + (1 - w) x [this season's healthy games]; no season game yet: the window alone.
Served today (model.SEASON_SHARE_BLEND 0.75, SHARE_WINDOW 4): WR/TE targets w 0.25, N 4; RB targets and carries, and
WR/TE carries, w 1, N 4. At RB a cell moves targets and carries together; at WR/TE targets only.
Registered primary per position: w picked at N = 4, walk-forward (season s scored with the w that was best on the
seasons before it, 2022-26; 2026 must not be worse). Every fixed cell and the (w, N) nested pick are diagnostics.
Not read by any build.
"""
from __future__ import annotations

import json
import sys

import numpy as np

import rec_common as RC

sys.path.insert(0, str(RC.ROOT / "scripts"))
import pairwise  # noqa: E402
import protocol as P  # noqa: E402

W = (0.0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 1.0)     # recent weight; 1.0 added to the brief's grid: it is RB's served value
NS = (3, 4, 6)
TODAY = {"WR": (0.25, 4), "TE": (0.25, 4), "RB": (1.0, 4)}
T = list(range(2021, 2027))
TOPK = {"RB": 24, "WR": 36, "TE": 12}
REG = RC.ROOT / "reports" / "registry" / "share_split_20261223.jsonl"
CELLS = [(w, n) for n in NS for w in W if not (w == 0.0 and n != 4)]      # w 0 reads no window: one cell


def nm(w, n):
    return f"w {w:g} N {n}"


def spec(pos, w, n):
    return ("wn_tc" if pos == "RB" else "wn", w, n)


def register():
    reg = P.Registry(REG)
    for level, obj in (("share", "MAE of the next healthy game's share (RB: targets, carries apart)"),
                       ("points", "Base model MAE on league points, rolling origin 2021-26, vol recomputed")):
        for pos in RC.SKILL:
            idea = f"{level} {pos}"
            reg.register(idea, "nested w at N 4", f"{obj}; w from {W} picked on earlier seasons, scored 2022-26, "
                         f"2026 not worse; served {TODAY[pos]}", primary=True)
            reg.register(idea, "nested (w, N)", f"{obj}; (w, N) picked on earlier seasons; N in {NS}", primary=False)
            for w, n in CELLS:
                if (w, n) != TODAY[pos]:
                    reg.register(idea, nm(w, n), f"{obj}; fixed cell", primary=False)
    print(f"registered: {REG}")


def cluster_mean(d, cl):
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    s = np.zeros(G)
    np.add.at(s, inv, d)
    s -= d.mean() * np.bincount(inv, minlength=G)
    return float(d.mean()), float(np.sqrt(G / max(G - 1, 1) * np.sum(s ** 2)) / len(d))


def compare(season, cl, ea, eb, mask, seasons=T):
    """Gain of b over a (+ = b better): per season paired, clustered by team-game; seasons pooled equally."""
    per = {}
    for s in seasons:
        k = mask & (season == s)
        if k.any():
            g, se = cluster_mean(ea[k] - eb[k], cl[k])
            per[s] = {"gain": g, "se": se, "mae": float(ea[k].mean()), "n": int(k.sum())}
    n = len(per)
    gain = sum(v["gain"] for v in per.values()) / n
    se = float(np.sqrt(sum(v["se"] ** 2 for v in per.values())) / n)
    mae = sum(v["mae"] for v in per.values()) / n
    z = lambda v: v["gain"] / v["se"] if v["se"] else 0.0   # noqa: E731
    return {"n": sum(v["n"] for v in per.values()), "pct": gain / mae, "z": gain / se if se else 0.0, "mae": mae,
            "won": sum(1 for v in per.values() if v["gain"] >= 0 or z(v) >= -1), "of": n,
            "s26": per[2026]["gain"] / per[2026]["mae"] if 2026 in per else None,
            "z26": z(per[2026]) if 2026 in per else None,
            "seasons": {s: v["gain"] / v["mae"] for s, v in per.items()}}


def nested(season, mask, errs, cands, today):
    """Walk-forward pick: season s takes the candidate with the lowest season-pooled error on the seasons before it."""
    out = np.full(len(season), np.nan)
    picks = {}
    for s in T[1:]:
        def score(c):
            return np.mean([errs[c][mask & (season == y)].mean() for y in T if y < s])
        best = min(cands, key=lambda c: (round(score(c), 12), abs(c[0] - today[0]) + abs(c[1] - today[1])))
        picks[s] = best
        k = mask & (season == s)
        out[k] = errs[best][k]
    return out, picks


def cell(c):
    return f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f})"


def report(label, season, cl, mask, errs, today, extra=None, reg=None, idea=None):
    base = errs[today]
    res = {"n": int(mask.sum()), "mae": float(base[mask].mean()), "cells": {}}
    print(f"\n### {label}: {res['n']} rows, served {nm(*today)} MAE {res['mae']:.4f}")
    print("| w (recent) | " + " | ".join(f"N {n}" for n in NS) + " |\n|---|" + "---|" * len(NS))
    for w in W:
        row = []
        for n in NS:
            c = (w, 4) if w == 0.0 else (w, n)
            if c == today:
                row.append("**served**")
                continue
            r = compare(season, cl, base, errs[c], mask)
            res["cells"][nm(*c)] = r
            row.append(f"{cell(r)} {r['won']}/{r['of']}, 26 {100 * r['s26']:+.2f}%")
            if reg is not None and (w != 0.0 or n == 4) and (idea, nm(*c)) not in reg._res:
                reg.record(idea, nm(*c), {"pct": r["pct"], "z": r["z"], "s26": r["s26"]})
        print(f"| {w:g} | " + " | ".join(row) + " |")
    for name, cands in (("nested w at N 4", [(w, 4) for w in W]), ("nested (w, N)", CELLS)):
        e, picks = nested(season, mask, errs, cands, today)
        r = compare(season, cl, base, np.where(np.isnan(e), base, e), mask, T[1:])
        best_all = min(cands, key=lambda c: np.mean([errs[c][mask & (season == y)].mean() for y in T]))
        r["picks"] = {s: nm(*c) for s, c in picks.items()}
        r["best_all"] = nm(*best_all)
        res[name] = r
        print(f"- {name}: picks " + ", ".join(f"{s} {nm(*c)}" for s, c in picks.items())
              + f" -> 2022-26 {cell(r)}, {r['won']}/{r['of']} seasons, 2026 {100 * r['s26']:+.2f}% (z {r['z26']:+.1f}); "
              f"best on all seasons {nm(*best_all)}")
        if reg is not None and (idea, name) not in reg._res:
            reg.record(idea, name, {"pct": r["pct"], "z": r["z"], "s26": r["s26"], "z26": r["z26"], "picks": r["picks"]})
    for best in dict.fromkeys(res[k]["best_all"] for k in ("nested w at N 4", "nested (w, N)")):
        w, n = [float(x) for x in best.replace("w ", "").split(" N ")]
        c = (w, int(n))
        for sn, sm in (extra or {}).items():
            if c != today and (mask & sm).any():
                r = compare(season, cl, base, errs[c], mask & sm)
                print(f"  - {sn} ({r['n']} rows), {best} v served: {cell(r)}")
                res.setdefault("subsets", {}).setdefault(best, {})[sn] = r
    return res


def share_level():
    import own_model_eval as OE
    reg = P.Registry(REG)
    rows = OE.augmented_rows(lambda *a: None)
    roles = RC.load_roles()
    ids = OE.sleeper_to_gsis()
    gid = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "") or f"{r.get('name')}|{r['team']}"  # noqa: E731
    actual = {}
    for i, e in roles.items():
        for g in e["sea"]:
            actual[(rows[i]["season"], g[3], gid(rows[i]))] = (g[0], g[1])
    A = {k: [] for k in ("pos", "season", "cl", "n", "yt", "yc", "gap")}
    pr = {c: ([], []) for c in CELLS}
    bad = 0
    for i, e in sorted(roles.items()):
        r = rows[i]
        a = actual.get((r["season"], r["week"], gid(r)))
        if a is None or r["season"] not in T:
            continue
        ts, cs = RC.served(e, r["pos"])
        t0, c0 = RC.shares(e, r["pos"], spec(r["pos"], *TODAY[r["pos"]]))
        bad += abs(t0 - e["share"]) > 2e-5 or abs(c0 - e["cshare"]) > 2e-5
        R, Rc, S, Sc, n = RC.parts(e)
        A["pos"].append(r["pos"]), A["season"].append(r["season"]), A["n"].append(n)
        A["cl"].append(f"{r['season']}|{r['week']}|{r['team']}"), A["yt"].append(a[0]), A["yc"].append(a[1])
        A["gap"].append(abs(R - S) if S is not None else 0.0)
        for c in CELLS:
            t, cc = RC.shares(e, r["pos"], ("wn_tc", *c))
            pr[c][0].append(t), pr[c][1].append(cc)
    A = {k: np.array(v) for k, v in A.items()}
    print(f"rows {len(A['pos'])}; served share not reproduced on {bad}")
    res = {}
    n = A["n"]
    for pos, kinds in (("WR", "t"), ("TE", "t"), ("RB", "tc")):
        for kind in kinds:
            m = A["pos"] == pos
            y = A["yt"] if kind == "t" else A["yc"]
            errs = {c: np.abs(np.array(pr[c][0 if kind == "t" else 1]) - y) for c in CELLS}
            thr = np.quantile(A["gap"][m & (n >= 4)], 0.8)
            extra = {"games 1-3": n <= 3, "games 4-7": (n >= 4) & (n <= 7), "games 8+": n >= 8,
                     "window far from season (4+ games)": (n >= 4) & (A["gap"] > thr)}
            label = f"{pos} {'target' if kind == 't' else 'carry'} share"
            idea = f"share {pos}"
            res[label] = report(label, A["season"], A["cl"], m, errs, TODAY[pos], extra,
                                reg if kind == "t" else None, idea)
    (RC.WORK / "split_share.json").write_text(json.dumps(res, indent=1, default=float))


def points_level():
    import champ_grid as CG
    reg = P.Registry(REG)
    L = CG.Lab()
    D = L.R.D
    preds = {}
    done = RC.WORK / "split_preds.npz"
    if done.exists():
        z = np.load(done)
        preds = {tuple(json.loads(k)): z[k] for k in z.files}
    for c in CELLS:
        if c in preds:
            continue
        pred = L.run(nm(*c), lambda p, c=c: spec(p, *c))
        preds[c] = pred
        np.savez_compressed(done, **{json.dumps(list(k)): v for k, v in preds.items()})
    cl = np.array([f"{s}|{w}|{t}" for s, w, t in zip(D.season, D.week, [r["team"] for r in L.rows])])
    res = {}
    for pos in RC.SKILL:
        m = D.graded & (D.pos == pos) & ~np.isnan(L.R.base) & np.isin(D.season, T)
        errs = {c: np.abs(preds[c] - D.actual) for c in CELLS}
        ctl = float(np.nanmax(np.abs(preds[TODAY[pos]][m] - L.R.base[m])))
        print(f"\ncontrol check {pos}: max |served cell - Base as served| = {ctl:.6f} points")
        res[pos] = report(f"{pos} Base MAE (points)", D.season, cl, m, errs, TODAY[pos],
                          {k: v for k, v in L.masks.items()}, reg, f"points {pos}")
        res[pos]["control_diff"] = ctl
        # pick-right: pairs inside a week's top K at the position by the served Base number
        hr = {}
        idx = np.where(m)[0]
        groups = {}
        for i in idx:
            groups.setdefault((int(D.season[i]), int(D.week[i])), []).append(i)
        top = [i for g in groups.values() for i in sorted(g, key=lambda j: (-L.R.base[j], j))[:TOPK[pos]]]
        for c in CELLS:
            rws = [((int(D.season[i]), int(D.week[i])), float(preds[c][i]), float(D.actual[i])) for i in top]
            h = pairwise.hit_rate(rws)
            hr[nm(*c)] = {"hit": h["hit"], "close_hit": h["close_hit"], "pairs": h["pairs"], "close_pairs": h["close_pairs"]}
        res[pos]["pick_right"] = hr
        t = hr[nm(*TODAY[pos])]
        print(f"pick-right, top {TOPK[pos]} {pos} a week (pairs {t['pairs']}, close {t['close_pairs']}): served "
              f"{100 * t['hit']:.2f}% / close {100 * t['close_hit']:.2f}%")
        print("| w | " + " | ".join(f"N {n} all / close" for n in NS) + " |\n|---|" + "---|" * len(NS))
        for w in W:
            print(f"| {w:g} | " + " | ".join(
                "{:+.2f} / {:+.2f}".format(100 * (hr[nm(*((w, 4) if w == 0 else (w, n)))]["hit"] - t["hit"]),
                                           100 * (hr[nm(*((w, 4) if w == 0 else (w, n)))]["close_hit"] - t["close_hit"]))
                for n in NS) + " |")
    (RC.WORK / "split_points.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    {"reg": register, "share": share_level, "points": points_level}[sys.argv[1]]()
