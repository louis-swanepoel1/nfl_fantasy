"""Healthy segments: the measured dip in games played hurt (offline; numpy). reports/research_healthy_segments.md.

    python3 scripts/dev/healthy/dip.py > .cache/healthy/dip.md

Reads .cache/healthy/games.json.gz (research_healthy.py label). Within player-season: each player-season with at
least one game of the label and two games without it gives (mean over labelled games) - (mean over the others);
the table averages those differences weighted by the labelled games, SE clustered by player-season. "Regulars":
median snap share in his unlabelled games of the season >= 0.5.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import research_healthy as H  # noqa: E402

SOFT = H.SOFT


def metrics(g):
    opp = g["tgt"] + g["car"]
    return {"usage": H.usage(g), "snap": g["snap"], "ppr": g["ppr"],
            "ppo": g["ppr"] / opp if opp >= 1 else None,
            "ypt": g["ryd"] / g["tgt"] if g["tgt"] >= 1 and g["pos"] != "RB" else None}


def by_ps(games):
    d = defaultdict(list)
    for g in games:
        d[(g["season"], g["pid"])].append(g)
    for v in d.values():
        v.sort(key=lambda g: g["week"])
    return d


def regular(gs, lab):
    sn = [g["snap"] for g in gs if not g[lab] and g["snap"] is not None]
    return len(sn) >= 2 and float(np.median(sn)) >= 0.5


def dip(games, pos, lab, metric, body=None, regulars=True):
    diffs, wts, base = [], [], []
    for (s, pid), gs in by_ps(games).items():
        if gs[0]["pos"] != pos or (regulars and not regular(gs, lab)):
            continue
        hurt = [g for g in gs if g[lab] and (body is None or body(g.get("body")))]
        ok = [g for g in gs if not g[lab]]
        mh = [metrics(g)[metric] for g in hurt]
        mo = [metrics(g)[metric] for g in ok]
        mh = [x for x in mh if x is not None]
        mo = [x for x in mo if x is not None]
        if len(mh) < 1 or len(mo) < 2:
            continue
        diffs.append(np.mean(mh) - np.mean(mo))
        wts.append(len(mh))
        base.append(np.mean(mo))
    if len(diffs) < 5:
        return None
    d, w, b = np.array(diffs), np.array(wts, float), np.array(base)
    m = float(np.sum(w * d) / w.sum())
    se = float(np.sqrt(np.sum((w * (d - m)) ** 2)) / w.sum())
    bm = float(np.sum(w * b) / w.sum())
    return {"n_ps": len(d), "n_games": int(w.sum()), "base": bm, "diff": m, "pct": m / bm if bm else None,
            "z": m / se if se else None}


def fmt(r, pct=True):
    if r is None:
        return "—"
    p = f"{100 * r['pct']:+.0f}%" if pct and r["pct"] is not None else f"{r['diff']:+.2f}"
    return f"{p} (z {r['z']:+.1f})"


def recovery(games, pos, lab="pit", kmax=4):
    """k-th unlabelled game after a spell of labelled games, his usage / his 'clean' healthy usage (healthy games
    not within kmax games after a spell). Also the spell's own games."""
    out = defaultdict(list)
    for (s, pid), gs in by_ps(games).items():
        if gs[0]["pos"] != pos or not regular(gs, lab):
            continue
        after = {}
        k = None
        for i, g in enumerate(gs):
            if g[lab]:
                k = 0
                continue
            if k is not None:
                k += 1
                if k <= kmax:
                    after[i] = k
        clean = [H.usage(g) for i, g in enumerate(gs) if not g[lab] and i not in after and H.usage(g) is not None]
        if len(clean) < 2 or not after:
            continue
        cb = float(np.mean(clean))
        if cb <= 0:
            continue
        for i, g in enumerate(gs):
            u = H.usage(g)
            if u is None:
                continue
            if g[lab]:
                out["hurt"].append(u / cb - 1)
            elif i in after:
                out[after[i]].append(u / cb - 1)
    return {k: (float(np.mean(v)), len(v), float(np.mean(v) / (np.std(v) / np.sqrt(len(v))))) for k, v in out.items()}


def predictive(games, pos, lab="pit"):
    """Point-in-time usage level: in a game that is not labelled, with >= 1 labelled and >= 2 unlabelled earlier games
    this season, is his usage closer to the share over all earlier games (what the season window sees) or to the
    share over the earlier unlabelled games? Mean absolute error of each and the best weight on the healthy share."""
    ea, eh, ys, a_, h_ = [], [], [], [], []
    for (s, pid), gs in by_ps(games).items():
        if gs[0]["pos"] != pos:
            continue
        for i, g in enumerate(gs):
            if g[lab]:
                continue
            prior = gs[:i]
            hurt = [x for x in prior if x[lab]]
            ok = [x for x in prior if not x[lab]]
            if len(hurt) < 1 or len(ok) < 2:
                continue
            sa, sh, y = H._share(prior), H._share(ok), H.usage(g)
            if sa is None or sh is None or y is None:
                continue
            ea.append(abs(y - sa))
            eh.append(abs(y - sh))
            ys.append(y), a_.append(sa), h_.append(sh)
    ea, eh = np.array(ea), np.array(eh)
    d = ea - eh
    y, a, h = map(np.array, (ys, a_, h_))
    best = min(np.linspace(0, 1.5, 31), key=lambda wt: np.mean(np.abs(y - (a + wt * (h - a)))))
    return {"n": len(d), "mae_all": float(ea.mean()), "mae_healthy": float(eh.mean()),
            "gain_pct": float(d.mean() / ea.mean()), "z": float(d.mean() / (d.std() / np.sqrt(len(d)))),
            "best_w": float(best), "mean_gap": float(np.mean(h - a))}


def predictive_full(games, pos, cut=H.FULL_LOAD, gate_full=False):
    """The same check for the snap-load segment (H7): earlier games at 70%+ snaps vs all earlier games, in any game
    (gate_full: only games he then played at 70%+, which is hindsight)."""
    ea, eh = [], []
    for (s, pid), gs in by_ps(games).items():
        if gs[0]["pos"] != pos:
            continue
        for i, g in enumerate(gs):
            prior = gs[:i]
            full = [x for x in prior if x["snap"] is not None and x["snap"] >= cut]
            part = [x for x in prior if x["snap"] is not None and x["snap"] < cut]
            if len(full) < 2 or not part or (gate_full and not (g["snap"] or 0) >= cut):
                continue
            sa, sf, y = H._share(prior), H._share(full), H.usage(g)
            if sa is None or sf is None or y is None:
                continue
            ea.append(abs(y - sa))
            eh.append(abs(y - sf))
    ea, eh = np.array(ea), np.array(eh)
    d = ea - eh
    return {"n": len(d), "mae_all": float(ea.mean()), "mae_healthy": float(eh.mean()),
            "gain_pct": float(d.mean() / ea.mean()), "z": float(d.mean() / (d.std() / np.sqrt(len(d))))}


def main():
    games = H.read_games()
    print("## The dip: hurt games vs his other games, same player-season (regulars)\n")
    labs = [("pit", "point-in-time: listed (Q/D or limited/DNP)"), ("pit_any", "point-in-time: any injury listing"),
            ("pit_carry", "point-in-time: listed now or in the 2 previous game weeks"),
            ("expost", "ex post: low snaps, then listed or missed next game")]
    print("| Label | Pos | Player-seasons | Hurt games | Usage share | Snap share | PPR points | Points per opportunity | "
          "Yards per target |\n|---|---|---|---|---|---|---|---|---|")
    for lab, name in labs:
        for pos in H.POSITIONS:
            rs = {m: dip(games, pos, lab, m) for m in ("usage", "snap", "ppr", "ppo", "ypt")}
            u = rs["usage"]
            print(f"| {name} | {pos} | {u['n_ps'] if u else 0} | {u['n_games'] if u else 0} | {fmt(rs['usage'])} | "
                  f"{fmt(rs['snap'])} | {fmt(rs['ppr'])} | {fmt(rs['ppo'])} | {fmt(rs['ypt']) if pos != 'RB' else '—'} |")
    print("\n## By body part (point-in-time label, usage share and points)\n")
    print("| Pos | Body | Hurt games | Usage share | Snap share | PPR points |\n|---|---|---|---|---|---|")
    groups = [("soft tissue (hamstring, groin, calf, quad, hip...)", lambda b: b in SOFT),
              ("knee/ankle/foot", lambda b: b in ("knee", "ankle", "foot")),
              ("upper body / trunk", lambda b: b in ("upper", "trunk")),
              ("concussion", lambda b: b == "concussion"), ("illness/other", lambda b: b in ("illness", "other"))]
    for pos in H.POSITIONS:
        for bn, bf in groups:
            r = {m: dip(games, pos, "pit", m, body=bf) for m in ("usage", "snap", "ppr")}
            n = r["usage"]["n_games"] if r["usage"] else 0
            print(f"| {pos} | {bn} | {n} | {fmt(r['usage'])} | {fmt(r['snap'])} | {fmt(r['ppr'])} |")
    print("\n## All players, not just regulars (point-in-time label)\n")
    print("| Pos | Hurt games | Usage share | Snap share | PPR points |\n|---|---|---|---|---|")
    for pos in H.POSITIONS:
        r = {m: dip(games, pos, "pit", m, regulars=False) for m in ("usage", "snap", "ppr")}
        print(f"| {pos} | {r['usage']['n_games']} | {fmt(r['usage'])} | {fmt(r['snap'])} | {fmt(r['ppr'])} |")
    print("\n## Recovery: usage against his clean healthy level, k-th healthy game after a hurt spell (regulars)\n")
    print("| Pos | Label | In the spell | 1st game after | 2nd | 3rd | 4th |\n|---|---|---|---|---|---|---|")
    for lab in ("pit", "expost"):
        for pos in H.POSITIONS:
            r = recovery(games, pos, lab)
            cells = [f"{100 * r[k][0]:+.0f}% (n {r[k][1]}, z {r[k][2]:+.1f})" if k in r else "—"
                     for k in ("hurt", 1, 2, 3, 4)]
            print(f"| {pos} | {lab} | " + " | ".join(cells) + " |")
    print("\n## Point-in-time usage level in a healthy game after hurt games (no model)\n")
    print("| Pos | Label | Rows | MAE of the share, all earlier games | healthy earlier games only | gain | z | "
          "best weight on the healthy share | mean healthy - all |\n|---|---|---|---|---|---|---|---|---|")
    for lab in ("pit", "pit_any", "pit_carry"):
        for pos in H.POSITIONS:
            r = predictive(games, pos, lab)
            print(f"| {pos} | {lab} | {r['n']} | {r['mae_all']:.4f} | {r['mae_healthy']:.4f} | {100 * r['gain_pct']:+.1f}% | "
                  f"{r['z']:+.1f} | {r['best_w']:.2f} | {r['mean_gap']:+.4f} |")
    print("\n## The snap-load segment (H7): share in earlier 70%+-snap games vs all earlier games\n")
    print("| Pos | Rows | MAE, all earlier games | 70%+ games only | gain | z | Hindsight: games he then played at 70%+ (gain, z) |"
          "\n|---|---|---|---|---|---|---|")
    for pos in H.POSITIONS:
        r = predictive_full(games, pos)
        q = predictive_full(games, pos, gate_full=True)
        print(f"| {pos} | {r['n']} | {r['mae_all']:.4f} | {r['mae_healthy']:.4f} | {100 * r['gain_pct']:+.1f}% | {r['z']:+.1f} | "
              f"{100 * q['gain_pct']:+.1f}% (z {q['z']:+.1f}, n {q['n']}) |")


if __name__ == "__main__":
    main()
