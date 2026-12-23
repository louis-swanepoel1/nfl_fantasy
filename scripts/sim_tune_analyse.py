"""Analysis for scripts/sim_tune.py (research, numpy): plateaus, nested walk-forward picks, cluster bootstrap,
cells, calibration tables. Writes W/tune_derived.json (the derived values so far) and W/tune_tables.md."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

import sim_tune as T

RNG = np.random.default_rng(7)
POS = ("QB", "RB", "WR", "TE", "K", "DEF")


def cl_stat(d, cl):
    """Mean of d and its SE with clusters cl (integer ids)."""
    n = len(d)
    if n == 0:
        return 0.0, float("nan"), 0
    _, inv = np.unique(cl, return_inverse=True)
    m = d.mean()
    sums = np.bincount(inv, weights=d - m)
    c = len(sums)
    se = math.sqrt(c / max(c - 1, 1) * float((sums ** 2).sum())) / n
    return float(m), se, n


def z_of(d, cl):
    m, se, n = cl_stat(d, cl)
    return (m / se if se and se > 0 else 0.0), m, se, n


def plateau(L, cl, grid):
    """Best grid value, the plateau (within 1 paired SE of the best) and its centre, on loss matrix L[n, K]."""
    mean = L.mean(axis=0)
    b = int(mean.argmin())
    inside = []
    for k in range(len(grid)):
        m, se, _ = cl_stat(L[:, k] - L[:, b], cl)
        if k == b or m <= se:
            inside.append(grid[k])
    centre = float(np.median(inside))
    return {"best": grid[b], "plateau": [min(inside), max(inside)], "n_plateau": len(inside), "centre": centre,
            "pick": snap(centre, grid), "curve": [round(float(x), 5) for x in mean]}


def snap(x, grid, toward=1.0):
    return min(grid, key=lambda g: (round(abs(g - x), 6), abs(g - toward)))


def boot_opt(L, cl, grid, n=1000):
    _, inv = np.unique(cl, return_inverse=True)
    c = inv.max() + 1
    sums = np.zeros((c, L.shape[1]))
    np.add.at(sums, inv, L)
    picks = [grid[int(sums[RNG.integers(0, c, c)].sum(axis=0).argmin())] for _ in range(n)]
    return [float(np.quantile(picks, 0.05)), float(np.quantile(picks, 0.95))]


def nested(L, cl, season, grid, today_k, seasons, extra=None):
    """Each season scored at the plateau pick of the seasons before it, against today's value (negative = better)."""
    ki = grid.index(today_k) if today_k in grid else None
    d = np.zeros(len(L))
    use = np.zeros(len(L), bool)
    picks = {}
    for s in seasons[1:]:
        tr = season < s
        if not tr.any():
            continue
        p = plateau(L[tr], cl[tr], grid)["pick"]
        picks[s] = p
        te = season == s
        d[te] = L[te, grid.index(p)] - (L[te, ki] if ki is not None else 0)
        use |= te
    out = {"picks": picks}
    for name, mask in (("pooled", use), ("latest", use & (season == seasons[-1])),
                       ("targeted", use & extra if extra is not None else None)):
        if mask is None:
            continue
        z, m, se, n = z_of(-d[mask], cl[mask])          # + = the derived value is better
        out[name] = {"gain": round(m, 5), "se": round(se, 5), "z": round(z, 2), "n": n}
    return out


def fmt(x, d=3):
    return f"{x:.{d}f}"


def players(work, md):
    rows = json.loads((work / "tune_players.json").read_text())
    grid = T.SPREAD_GRID
    today = T.today()["spread"]
    s = np.array([r["s"] for r in rows])
    w = np.array([r["w"] for r in rows])
    pos = np.array([r["pos"] for r in rows])
    y = np.array([r["y"] for r in rows], float)
    st = np.array([r["st"] for r in rows])
    cl = np.unique(np.array([f"{r['s']}|{r['w']}|{r['team']}" for r in rows]), return_inverse=True)[1]
    p10 = np.array([r["p10"] for r in rows], float)
    p90 = np.array([r["p90"] for r in rows], float)
    yy = y[:, None]
    L = (yy - p10) * (0.1 - (yy < p10)) + (yy - p90) * (0.9 - (yy < p90))
    below, above = yy < p10 - 1e-9, yy > p90 + 1e-9
    stage = np.array([T.stage_of(int(x)) for x in w])
    out, derived = {}, {}
    md.append("## Spread: player p10/p90 (pinball loss; hit rates beside it)\n")
    md.append("| Pos | Rows 2021-26 | Today | Best 2021-25 | Plateau 2021-25 | Centre (derived) | Pooled best 2021-26 (90% boot) | "
              "Nested picks 22/23/24/25/26 | Nested gain vs today, z | 2026 z | League starters z |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|")
    cov = ["\n| Pos | Value | Below p10 2021-25 | Above p90 2021-25 | Coverage error | Below p10 2026 | Above p90 2026 | Pinball 2021-25 | Pinball 2026 |",
           "|---|---|---|---|---|---|---|---|---|"]
    cells = ["\n| Pos | Weeks | Rows 2021-25 | Cell best | Cell plateau | Cost of the pooled value in the cell (SE) | Own value? |",
             "|---|---|---|---|---|---|---|"]
    curves = ["\n| Pos | " + " | ".join(str(g) for g in grid) + " |", "|---|" + "---|" * len(grid)]
    coverr = {}
    for p in POS:
        m = pos == p
        tr = m & (s <= 2025)
        pl = plateau(L[tr], cl[tr], grid)
        allp = plateau(L[m], cl[m], grid)
        bo = boot_opt(L[m], cl[m], grid)
        ne = nested(L[m], cl[m], s[m], grid, today[p], T.PLAYER_SEASONS, st[m])
        k = pl["pick"]
        derived[p] = k
        ce = np.abs(below[tr].mean(axis=0) - 0.1) + np.abs(above[tr].mean(axis=0) - 0.1)
        coverr[p] = {"best": grid[int(ce.argmin())], "curve": [round(float(x), 4) for x in ce]}
        out[p] = {"n": int(m.sum()), "today": today[p], "train": pl, "all": allp, "boot": bo, "nested": ne,
                  "coverage_error": coverr[p]}
        md.append(f"| {p} | {int(m.sum()):,} | {today[p]} | {pl['best']} | {pl['plateau'][0]}-{pl['plateau'][1]} | **{k}** | "
                  f"{allp['best']} ({bo[0]}-{bo[1]}) | {' / '.join(str(ne['picks'].get(x, '-')) for x in T.PLAYER_SEASONS[1:])} | "
                  f"{ne['pooled']['gain']:+.4f}, z {ne['pooled']['z']:+.1f} | {ne['latest']['z']:+.1f} | "
                  f"{ne['targeted']['z']:+.1f} (n {ne['targeted']['n']:,}) |")
        l26 = m & (s == 2026)
        for v in sorted({today[p], k, coverr[p]["best"]}):
            i = grid.index(v)
            tag = " (today)" if v == today[p] else ""
            tag += " (derived)" if v == k else ""
            cov.append(f"| {p} | {v}{tag} | {below[tr, i].mean():.1%} | {above[tr, i].mean():.1%} | {ce[i]:.3f} | "
                       f"{below[l26, i].mean():.1%} | {above[l26, i].mean():.1%} | {L[tr, i].mean():.4f} | {L[l26, i].mean():.4f} |")
        curves.append(f"| {p} | " + " | ".join(fmt(x, 4) for x in L[tr].mean(axis=0)) + " |")
        ki = grid.index(k)
        for name, _, _ in T.STAGES:
            c = tr & (stage == name)
            cp = plateau(L[c], cl[c], grid)
            dm, dse, n = cl_stat(L[c, ki] - L[c, grid.index(cp["best"])], cl[c])
            own = "yes" if dse > 0 and dm > 2 * dse and n >= 300 else "no"
            out[p][name] = {"n": n, "best": cp["best"], "plateau": cp["plateau"], "cost": dm, "se": dse, "own": own}
            cells.append(f"| {p} | {name} | {n:,} | {cp['best']} | {cp['plateau'][0]}-{cp['plateau'][1]} | "
                         f"{dm:.4f} ({dse:.4f}) | {own}{' (thin)' if n < 300 else ''} |")
    pp = np.array([r["pp"] for r in rows], float)
    seg = ["\n| Pos | Rows | Share of rows | Below p10 at 1.0 | Above p90 at 1.0 | Best spread | Plateau | Below / above at the derived value | Cost of the pooled value (SE) | Own value? |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    i1 = grid.index(1.0)
    for p in POS:
        for label, mk in (("no listing (99%+ to play)", pp >= 0.99), ("in doubt (under 99%)", pp < 0.99)):
            c = (pos == p) & (s <= 2025) & mk
            if c.sum() < 50:
                seg.append(f"| {p} | {label} | {int(c.sum())} rows: thin | | | | | |")
                continue
            cp = plateau(L[c], cl[c], grid)
            kd = grid.index(derived[p])
            dm, dse, _ = cl_stat(L[c, kd] - L[c, grid.index(cp["best"])], cl[c])
            seg.append(f"| {p} | {label} | {int(c.sum()):,} ({c.sum() / ((pos == p) & (s <= 2025)).sum():.0%}) | {below[c, i1].mean():.1%} | "
                       f"{above[c, i1].mean():.1%} | {cp['best']} | {cp['plateau'][0]}-{cp['plateau'][1]} | "
                       f"{below[c, kd].mean():.1%} / {above[c, kd].mean():.1%} | {dm:.4f} ({dse:.4f}) | "
                       f"{'yes' if dse > 0 and dm > 2 * dse and c.sum() >= 300 else 'no'} |")
            out[p][label] = {"n": int(c.sum()), "best": cp["best"], "plateau": cp["plateau"]}
    md.append("\nBy the row's chance to play (2021-25): is the spread correcting the range, or the chance to play?")
    md.extend(seg)
    md.append("\nPinball loss by spread, 2021-25 (lower is better):")
    md.extend(curves)
    md.append("\nHit rates (target 10% each side) at today's value, the derived value and the coverage-error best "
              "(diagnostic `coverage_error`):")
    md.extend(cov)
    md.append("\nCells by season stage (2021-25):")
    md.extend(cells)
    return out, derived


def dnp(work, md):
    lr = json.loads((work / "tune_league_control.json").read_text())["lineups"]
    have = [r for r in lr if r["row"]]
    out = {"starters": len(lr), "with_row": len(have)}
    md.append("\n## lineup_dnp_factor: starters in final lineups who sat / expected sitters\n")
    md.append("| Seasons | Weeks | Starters | With a row | Sat | Expected | Ratio |")
    md.append("|---|---|---|---|---|---|---|")

    def line(label, weeks, rs, allr):
        sat, exp = sum(r["sat"] for r in rs), sum(r["exp"] for r in rs)
        md.append(f"| {label} | {weeks} | {len(allr):,} | {len(rs):,} | {sat} | {exp:.1f} | {sat / exp if exp else 0:.3f} |")
        return {"sat": sat, "exp": round(exp, 1), "ratio": round(sat / exp, 4) if exp else None}
    for s in T.LEAGUE_SEASONS:
        out[s] = line(str(s), "2-14", [r for r in have if r["s"] == s], [r for r in lr if r["s"] == s])
    out["train"] = line("2023-25 (derived)", "2-14", [r for r in have if r["s"] <= 2025], [r for r in lr if r["s"] <= 2025])
    out["all"] = line("2023-26", "2-14", have, lr)
    for name, lo, hi in T.STAGES:
        out[name] = line("2023-26", name, [r for r in have if lo <= r["w"] <= hi], [r for r in lr if lo <= r["w"] <= hi])
    for label, f in (("unlisted (chance 99%+)", lambda r: r["p_play"] >= 0.99), ("listed or doubtful (under 99%)", lambda r: r["p_play"] < 0.99)):
        out[label] = line("2023-26, " + label, "2-14", [r for r in have if f(r)], [r for r in lr if r["row"] and f(r)])
    ts = sorted({(r["s"], r["rid"]) for r in have})
    agg = {k: [0.0, 0.0] for k in ts}
    for r in have:
        agg[(r["s"], r["rid"])][0] += r["sat"]
        agg[(r["s"], r["rid"])][1] += r["exp"]
    for label, keys in (("train", [k for k in ts if k[0] <= 2025]), ("all", ts)):
        a = np.array([agg[k] for k in keys])
        bs = []
        for _ in range(2000):
            i = RNG.integers(0, len(a), len(a))
            bs.append(a[i, 0].sum() / a[i, 1].sum())
        out[label]["boot90"] = [round(float(np.quantile(bs, 0.05)), 3), round(float(np.quantile(bs, 0.95)), 3)]
        out[label]["team_seasons"] = len(keys)
    nest = {}
    for s in T.LEAGUE_SEASONS[1:]:
        b = [r for r in have if r["s"] < s]
        nest[s] = round(sum(r["sat"] for r in b) / sum(r["exp"] for r in b), 3)
    out["nested"] = nest
    md.append(f"\nBootstrap over team-seasons (90%): 2023-25 {out['train']['boot90']} ({out['train']['team_seasons']} team-seasons), "
              f"2023-26 {out['all']['boot90']} ({out['all']['team_seasons']}). Nested ratio from the seasons before: "
              + ", ".join(f"{s}: {v}" for s, v in nest.items()) + ".")
    return out, round(out["train"]["ratio"], 2)


def game_arrays(games):
    p = np.array([g["p"] for g in games])
    y = np.array([g["y"] for g in games])
    pm = np.array([g["pm"] for g in games])
    ym = np.array([g["ym"] for g in games])
    pc = np.clip(p, 1e-3, 1 - 1e-3)
    return {"brier": (p - y) ** 2, "ll": -(y * np.log(pc) + (1 - y) * np.log(1 - pc)),
            "mb": ((pm - ym) ** 2).mean(axis=1), "p": p, "y": y, "pm": pm, "ym": ym,
            "s": np.array([g["s"] for g in games]), "w": np.array([g["w"] for g in games]),
            "below": np.array([[g["pts"][i] < g["p10"][i] for i in (0, 1)] for g in games]),
            "above": np.array([[g["pts"][i] > g["p90"][i] for i in (0, 1)] for g in games])}


def grid_table(md, doc, prefix, grid, title, today_v):
    A = {g: game_arrays(doc["games"][f"{prefix}_{g}"]) for g in grid}
    a0 = A[grid[0]]
    md.append(f"\n{title}\n")
    md.append("| Value | Brier | Median-game Brier | Objective (sum) | Log loss | Team below p10 | Team above p90 | Brier 2023-25 | Brier 2026 |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    tr = a0["s"] <= 2025
    for g in grid:
        a = A[g]
        md.append(f"| {g}{' (today)' if g == today_v else ''} | {a['brier'].mean():.4f} | {a['mb'].mean():.4f} | "
                  f"{(a['brier'] + a['mb']).mean():.4f} | {a['ll'].mean():.4f} | {a['below'].mean():.1%} | {a['above'].mean():.1%} | "
                  f"{a['brier'][tr].mean():.4f} | {a['brier'][~tr].mean():.4f} |")
    return A


def corr(work, md, control):
    doc = json.loads((work / "tune_league_corr.json").read_text())
    grid = T.CORR_GRID
    md.append("\n## corr_scale: matchup odds (at the derived spread and factor)")
    A = grid_table(md, doc, "corr", grid, f"All {len(doc['games']['corr_1.0'])} regular-season matchups 2023-26:", 1.0)
    a0 = A[grid[0]]
    s, w = a0["s"], a0["w"]
    cl = s * 100 + w
    out = {}
    for key, name in (("obj", "Brier + median Brier (primary)"), ("ll", "log loss (diagnostic)")):
        L = np.stack([(A[g]["brier"] + A[g]["mb"]) if key == "obj" else A[g]["ll"] for g in grid], axis=1)
        tr = s <= 2025
        pl = plateau(L[tr], cl[tr], grid)
        allp = plateau(L, cl, grid)
        bo = boot_opt(L, cl, grid)
        close = np.abs(control["p"] - 0.5) <= 0.15
        ne = nested(L, cl, s, grid, 1.0, T.LEAGUE_SEASONS, close)
        out[key] = {"train": pl, "all": allp, "boot": bo, "nested": ne}
        md.append(f"\n**{name}.** Best 2023-25: {pl['best']}; plateau {pl['plateau'][0]}-{pl['plateau'][1]} "
                  f"({pl['n_plateau']} of {len(grid)} grid values); centre **{pl['centre']}** (pick {pl['pick']}). "
                  f"Pooled best 2023-26: {allp['best']} (90% bootstrap {bo[0]}-{bo[1]}; plateau {allp['plateau'][0]}-{allp['plateau'][1]}). "
                  f"Nested picks: {ne['picks']}. Nested gain vs 1.0: pooled {ne['pooled']['gain']:+.5f} (z {ne['pooled']['z']:+.2f}, "
                  f"n {ne['pooled']['n']}), 2026 z {ne['latest']['z']:+.2f}, close games z {ne['targeted']['z']:+.2f} (n {ne['targeted']['n']}).")
        if key == "obj":
            md.append("\n| Weeks | Matchups 2023-26 | Cell best | Cell plateau | Cost of the pooled pick in the cell (SE) | Own value? |")
            md.append("|---|---|---|---|---|---|")
            ki = grid.index(pl["pick"])
            for nm, lo, hi in T.STAGES:
                c = (w >= lo) & (w <= hi)
                cp = plateau(L[c], cl[c], grid)
                dm, dse, n = cl_stat(L[c, ki] - L[c, grid.index(cp["best"])], cl[c])
                ts = len({(int(a), g) for a, gs in zip(s[c], doc["games"]["corr_1.0"]) for g in ()}) or n // 6
                md.append(f"| {nm} | {n} | {cp['best']} | {cp['plateau'][0]}-{cp['plateau'][1]} | {dm:.5f} ({dse:.5f}) | "
                          f"{'yes' if dse > 0 and dm > 2 * dse else 'no'} |")
    return out, out["obj"]["train"]["pick"]


def calib(md, name, a):
    md.append(f"\n{name}: favourite's chance against how often he won; chance to beat the median against how often.")
    md.append("\n| Favourite's chance | Games | Mean chance | Won | | Beat-median chance | Teams | Mean chance | Did |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    pf = np.maximum(a["p"], 1 - a["p"])
    won = np.where(a["p"] >= 0.5, a["y"], 1 - a["y"])
    pm, ym = a["pm"].ravel(), a["ym"].ravel()
    b1 = [(0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 1.01)]
    b2 = [(0, 0.25), (0.25, 0.45), (0.45, 0.55), (0.55, 0.75), (0.75, 1.01)]
    for i in range(5):
        left = "| | | | |"
        if i < len(b1):
            lo, hi = b1[i]
            m = (pf >= lo) & (pf < hi)
            left = f"| {lo:.0%}-{min(hi, 1):.0%} | {int(m.sum())} | {pf[m].mean():.1%} | {won[m].mean():.1%} |" if m.any() else f"| {lo:.0%}-{min(hi, 1):.0%} | 0 | | |"
        lo, hi = b2[i]
        m = (pm >= lo) & (pm < hi)
        md.append(left + f" | {lo:.0%}-{min(hi, 1):.0%} | {int(m.sum())} | {pm[m].mean():.1%} | {ym[m].mean():.1%} |")


def final(work, md, derived):
    doc = json.loads((work / "tune_league_final.json").read_text())
    A = {k: game_arrays(v) for k, v in doc["games"].items()}
    c = A["control"]
    cl = c["s"] * 100 + c["w"]
    close = np.abs(c["p"] - 0.5) <= 0.15
    out = {}
    md.append("\n## The set against today's values (the same draws)\n")
    md.append("| Setting | Brier | Median Brier | Log loss | Favourite won | Team below p10 | Team above p90 | Gain in Brier + median Brier vs today (SE), z | 2026 z | Close games z |")
    md.append("|---|---|---|---|---|---|---|---|---|---|")
    for k, a in A.items():
        d = (c["brier"] + c["mb"]) - (a["brier"] + a["mb"])
        z, m, se, n = z_of(d, cl)
        l = c["s"] == 2026
        z26 = z_of(d[l], cl[l])[0]
        zc = z_of(d[close], cl[close])[0]
        fav = np.where(a["p"] > 0.5, a["y"], np.where(a["p"] < 0.5, 1 - a["y"], 0.5)).mean()
        out[k] = {"brier": float(a["brier"].mean()), "mb": float(a["mb"].mean()), "ll": float(a["ll"].mean()),
                  "gain": m, "se": se, "z": z, "z2026": z26, "z_close": zc, "n": n, "config": doc["configs"][k]}
        md.append(f"| {k} | {a['brier'].mean():.4f} | {a['mb'].mean():.4f} | {a['ll'].mean():.4f} | {fav:.1%} | "
                  f"{a['below'].mean():.1%} | {a['above'].mean():.1%} | {m:+.5f} ({se:.5f}), z {z:+.2f} | {z26:+.2f} | {zc:+.2f} |")
    md.append("\nBy season (Brier / median Brier / log loss):\n")
    md.append("| Season | Matchups | Today | Candidate |")
    md.append("|---|---|---|---|")
    for s in T.LEAGUE_SEASONS:
        m = c["s"] == s
        md.append(f"| {s} | {int(m.sum())} | " + " | ".join(
            f"{A[k]['brier'][m].mean():.4f} / {A[k]['mb'][m].mean():.4f} / {A[k]['ll'][m].mean():.4f}" for k in ("control", "candidate")) + " |")
    md.append("\n### Calibration tables, before and after")
    calib(md, "Today's values", A["control"])
    calib(md, "Candidate", A["candidate"])
    me = json.loads((T.ROOT / "config.json").read_text()).get("my_roster_id", 11)
    md.append(f"\n### The owner's 2026 win odds, week by week (roster {me}; final lineups, pre-kickoff numbers)\n")
    md.append("| Week | Win chance today | Candidate | Beat median today | Candidate | Points for-against | Result | Beat median |")
    md.append("|---|---|---|---|---|---|---|---|")
    tot = [0.0, 0.0, 0.0]
    for gc, gn in zip(doc["games"]["control"], doc["games"]["candidate"]):
        if gc["s"] != 2026 or me not in (gc["a"], gc["b"]):
            continue
        i = 0 if gc["a"] == me else 1
        f = (lambda g: g["p"] if i == 0 else 1 - g["p"])
        y = gc["y"] if i == 0 else 1 - gc["y"]
        tot[0] += f(gc); tot[1] += f(gn); tot[2] += y
        md.append(f"| {gc['w']} | {f(gc):.0%} | {f(gn):.0%} | {gc['pm'][i]:.0%} | {gn['pm'][i]:.0%} | "
                  f"{gc['pts'][i]:.1f}-{gc['pts'][1 - i]:.1f} | {'W' if y == 1 else 'L' if y == 0 else 'T'} | {'yes' if gc['ym'][i] else 'no'} |")
    md.append(f"| Sum | {tot[0]:.1f} wins expected | {tot[1]:.1f} | | | | {tot[2]:.0f} wins | |")
    return out


def run(work: Path):
    md, res = [], {}
    res["spread"], spread = players(work, md)
    derived = {"spread": spread}
    if (work / "tune_league_control.json").exists():
        cdoc = json.loads((work / "tune_league_control.json").read_text())
        control = game_arrays(cdoc["games"]["control"])
        res["dnp"], derived["dnp"] = dnp(work, md)
        res["rows"] = {"matchups": len(control["p"]), "by_season": {int(s): int((control["s"] == s).sum()) for s in T.LEAGUE_SEASONS},
                       "starters": res["dnp"]["starters"], "with_row": res["dnp"]["with_row"]}
        if (work / "tune_league_corr.json").exists():
            res["corr"], derived["corr"] = corr(work, md, control)
        if (work / "tune_league_diag.json").exists():
            doc = json.loads((work / "tune_league_diag.json").read_text())
            md.append("\n## Diagnostics (registered, never adoptable)")
            grid_table(md, doc, "dnp", T.DNP_GRID, "`brier_grid`: lineup_dnp_factor on the matchups (derived spread, derived corr_scale):", 0.08)
            grid_table(md, doc, "g", T.GLOBAL_GRID, "`global_multiplier_matchups`: every position's derived spread x g:", 1.0)
        if (work / "tune_league_final.json").exists():
            res["final"] = final(work, md, derived)
    (work / "tune_derived.json").write_text(json.dumps(derived))
    (work / "tune_tables.md").write_text("\n".join(md) + "\n")
    (work / "sim_tune_results.json").write_text(json.dumps(res, indent=1, default=str))
    print("\n".join(md))
    print("derived", derived)
