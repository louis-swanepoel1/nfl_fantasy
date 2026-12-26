#!/usr/bin/env python3
"""why.py: why 2025 read worst for RB's share split (reports/season_guard.md, section 1). Reads the cache frames.py
wrote; scores nothing new that could adopt (descriptive tables only). Offline, numpy.

    why.py loss      # step 2: where the loss sits, season by season (week band, moved rows, direction, top 24,
                     #         the ten worst team-games, pick-right)
    why.py acts      # step 3: what the split acts on, season by season, and whether 2025 stands apart
    why.py signal    # step 4: the registered diagnostic signal's weekly values and fire seasons (no score)
    why.py rows      # step 3b: the readings that lined up with the season result, tested on the rows themselves
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frames as FR  # noqa: E402
import pairwise as PW  # noqa: E402

S = FR.SEASONS
BANDS = (("weeks 2-6", 2, 6), ("weeks 7-12", 7, 12), ("weeks 13-18", 13, 18))


def zc(d, cl):
    """mean, clustered z, n of a paired difference (as rainx.paired)."""
    n = len(d)
    if n < 20:
        return float("nan"), float("nan"), n
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d - d.mean())
    se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
    return float(d.mean()), (float(d.mean() / se) if se else 0.0), n


def dd(C, a, b):
    return np.abs(C["served_" + a] - C["y"]) - np.abs(C["served_" + b] - C["y"])


def row(label, cells):
    print(f"| {label} | " + " | ".join(cells) + " |")


def head(first):
    print(f"\n| {first} | " + " | ".join(str(s) for s in S) + " |")
    print("|---|" + "---|" * len(S))


def cut(C, d, mask):
    """per season: total points of miss gained (+) or lost (-), z, rows."""
    out = []
    for s in S:
        m = mask & (C["season"] == s)
        mu, z, n = zc(d[m], C["cluster"][m])
        out.append("n/a" if n < 20 else f"{d[m].sum():+.1f} (z {z:+.2f}, {n})")
    return out


def pick(C, a, b):
    """scripts/pairwise.py on the off arm's top 24 a week, per season: (all off, all on, close off, close on, pairs, close pairs)."""
    out = {}
    sw = C["season"] * 100 + C["week"]
    for s in S:
        ra, rb = [], []
        for q in np.unique(sw[C["season"] == s]):
            m = np.where(sw == q)[0]
            o = m[np.argsort(-C["served_" + a][m], kind="stable")][:24]
            for i in o:
                ra.append((int(q), float(C["served_" + a][i]), float(C["y"][i])))
                rb.append((int(q), float(C["served_" + b][i]), float(C["y"][i])))
        ha, hb = PW.hit_rate(ra), PW.hit_rate(rb)
        out[s] = (ha["hit"], hb["hit"], ha["close_hit"], hb["close_hit"], ha["pairs"], ha["close_pairs"], hb["close_pairs"])
    return out


def loss(C):
    print("## Step 2: where the loss sits")
    print("\nMiss size first. Served MAE off -> on, by season (points; + = the split helped):")
    for a, b in FR.PAIRS:
        c = FR.paired(C, a, b)
        head(f"{a} -> {b}")
        row("MAE off", [f"{c['per'][s]['mae_a']:.4f}" for s in S])
        row("MAE on", [f"{c['per'][s]['mae_b']:.4f}" for s in S])
        row("change, points a row", [f"{c['per'][s]['gain']:+.5f}" for s in S])
        row("change, % (z)", [f"{100 * c['per'][s]['pct']:+.3f}% ({c['per'][s]['z']:+.2f})" for s in S])
        row("season total, points", [f"{c['per'][s]['gain'] * c['per'][s]['n']:+.1f}" for s in S])
        p = pick(C, a, b)
        row("pick-right, all pairs", [f"{100 * p[s][0]:.2f} -> {100 * p[s][1]:.2f} ({p[s][4]})" for s in S])
        row("pick-right, close pairs", [f"{100 * p[s][2]:.2f} ({p[s][5]}) -> {100 * p[s][3]:.2f} ({p[s][6]})" for s in S])
    for a, b in (("A", "B"), ("F", "G")):
        d = dd(C, a, b)
        mv = np.nan_to_num(C["vol_" + b] - C["vol_" + a], nan=0.0)
        sd = C["served_" + b] - C["served_" + a]
        all_ = np.ones(len(d), bool)
        print(f"\n### {a} -> {b}: season total of the miss change in points (z, rows), by cut")
        head("Cut")
        row("all rows", cut(C, d, all_))
        for nm, lo, hi in BANDS:
            row(nm, cut(C, d, (C["week"] >= lo) & (C["week"] <= hi)))
        row("volume number moved 0.05+", cut(C, d, np.abs(mv) >= 0.05))
        row("volume number moved less", cut(C, d, np.abs(mv) < 0.05))
        row("split raised his volume 0.05+", cut(C, d, mv >= 0.05))
        row("split lowered his volume 0.05+", cut(C, d, mv <= -0.05))
        row("served number went up", cut(C, d, sd > 0))
        row("served number went down", cut(C, d, sd < 0))
        row("the week's top 24", cut(C, d, C["top"]))
        row("the rest", cut(C, d, ~C["top"]))
        row("his games this season under 4", cut(C, d, np.nan_to_num(C["om_g"]) < 4))
        row("4 or 5 games", cut(C, d, (np.nan_to_num(C["om_g"]) >= 4) & (np.nan_to_num(C["om_g"]) < 6)))
        row("6 or more games", cut(C, d, np.nan_to_num(C["om_g"]) >= 6))
        # the ten worst team-games of each season
        w10, b10, loo, both = [], [], [], []
        for s in S:
            m = C["season"] == s
            u, inv = np.unique(C["cluster"][m], return_inverse=True)
            sums = np.bincount(inv, weights=d[m])
            o = np.argsort(sums)
            worst, best = set(o[:10].tolist()), set(o[-10:].tolist())
            w10.append(f"{sums[o[:10]].sum():+.1f} of {sums.sum():+.1f} ({len(u)} games)")
            b10.append(f"{sums[o[-10:]].sum():+.1f}")
            k = ~np.isin(inv, list(worst))
            loo.append(f"z {zc(d[m][k], C['cluster'][m][k])[1]:+.2f}")
            k = ~np.isin(inv, list(worst | best))
            both.append(f"z {zc(d[m][k], C['cluster'][m][k])[1]:+.2f}")
        row("ten worst team-games, points", w10)
        row("ten best team-games, points", b10)
        row("z without the ten worst", loo)
        row("z without the ten worst and ten best", both)
    # does the same row lose in both pairs, and on every seed?
    print("\n### Does the loss repeat? Correlation of the row-by-row miss change between two measurements of the same split")
    head("Pairs compared")
    for (a, b), (c, e) in ((("A", "B"), ("F", "G")), (("F", "G"), ("Fs2", "Gs2")), (("F", "G"), ("Fs3", "Gs3")),
                           (("Fs2", "Gs2"), ("Fs3", "Gs3"))):
        d1, d2 = dd(C, a, b), dd(C, c, e)
        row(f"{a}->{b} v {c}->{e}, rows", [f"{np.corrcoef(d1[C['season'] == s], d2[C['season'] == s])[0, 1]:+.2f}" for s in S])
        cells = []
        for s in S:
            m = C["season"] == s
            u, inv = np.unique(C["cluster"][m], return_inverse=True)
            cells.append(f"{np.corrcoef(np.bincount(inv, weights=d1[m]), np.bincount(inv, weights=d2[m]))[0, 1]:+.2f}")
        row(f"{a}->{b} v {c}->{e}, team-games", cells)
    d1, d2 = dd(C, "F", "Fs2"), dd(C, "A", "B")
    row("seed noise (F->Fs2) v A->B, rows", [f"{np.corrcoef(d1[C['season'] == s], d2[C['season'] == s])[0, 1]:+.2f}" for s in S])
    print("\nSize of the moves (mean absolute change of the served number, points):")
    head("Pair")
    for a, b in FR.PAIRS + (("F", "Fs2"), ("A", "F"), ("B", "G")):
        mv = np.abs(C["served_" + b] - C["served_" + a])
        row(f"{a} -> {b}", [f"{mv[C['season'] == s].mean():.4f}" for s in S])
    head("A->B z by season if the R4 change is laid over it (B->G is R4 on the split arm, A->F on the plain arm)")
    for a, b in (("A", "B"), ("F", "G"), ("A", "F"), ("B", "G"), ("A", "G")):
        c = FR.paired(C, a, b)
        row(f"{a} -> {b}", [f"{100 * c['per'][s]['pct']:+.3f}% ({c['per'][s]['z']:+.2f})" for s in S])


def apart(vals, fmt="{:.3f}"):
    """cells for six seasons plus 2025 against the other five: (2025 - their mean) / their SD, and its rank."""
    v = np.array(vals, float)
    i = S.index(2025)
    o = np.delete(v, i)
    sd = o.std(ddof=1)
    z = (v[i] - o.mean()) / sd if sd > 0 else float("nan")
    rank = int((v > v[i]).sum()) + 1
    # the same reading for every season, to show how often a season looks "apart" by chance
    zs = []
    for j in range(len(v)):
        oo = np.delete(v, j)
        zs.append((v[j] - oo.mean()) / oo.std(ddof=1) if oo.std(ddof=1) > 0 else float("nan"))
    big = S[int(np.nanargmax(np.abs(zs)))] if not np.all(np.isnan(zs)) else S[0]
    return [fmt.format(x) for x in v] + [f"{z:+.1f} SD, rank {rank} of 6" + (" **apart**" if abs(z) > 2 else ""),
                                         f"{big} ({zs[S.index(big)]:+.1f})"]


def acts(C):
    print("## Step 3: what the split acts on, season by season")
    mvAB = np.abs(np.nan_to_num(C["vol_B"] - C["vol_A"], nan=0.0)) >= 0.05
    g = np.nan_to_num(C["om_g"], nan=0.0)
    print("\nom_g (his healthy games this season before the game): max", g.max(), "values", np.unique(g)[:25])
    print(f"\n| Reading | " + " | ".join(str(s) for s in S) + " | 2025 against the other five | season furthest from the rest (SD) |")
    print("|---|" + "---|" * (len(S) + 2))
    table = []

    def add(label, fn, fmt="{:.3f}", mask=None):
        vals = []
        for s in S:
            m = (C["season"] == s) if mask is None else (C["season"] == s) & mask
            vals.append(fn(m))
        cells = apart(vals, fmt)
        table.append((label, vals))
        row(label, cells)

    sh = lambda col, test: (lambda m: float(test(np.nan_to_num(C[col][m], nan=0.0)).mean()))  # noqa: E731
    add("rows a season", lambda m: float(m.sum()), "{:.0f}")
    add("share of rows the split moves (volume 0.05+)", lambda m: float(mvAB[m].mean()))
    add("mean size of the volume move, moved rows", lambda m: float(np.abs(C["vol_B"] - C["vol_A"])[m & mvAB].mean()))
    add("mean signed volume move, moved rows", lambda m: float((C["vol_B"] - C["vol_A"])[m & mvAB].mean()), "{:+.3f}")
    add("share of rows before his 4th game (targets: window alone)", sh("om_g", lambda x: x < 4))
    add("share of rows before his 6th game (carries: window alone)", sh("om_g", lambda x: x < 6))
    add("mean games played before the row", lambda m: float(g[m].mean()), "{:.2f}")
    add("games played, moved rows", lambda m: float(g[m & mvAB].mean()), "{:.2f}")
    # the next game's volume. The own model's share columns (om_tsh_c, om_csh_c, om_xtgt_cq, om_xcar_cq) do not read
    # the split (identical in every arm); the matrix's volume number `vol` does, and it is on the scale of his
    # carries + targets, so that is the quantity scored: |vol - (carries + targets)|, off v on.
    opp = C["y_car"] + C["y_tgt"]
    for a, b in (("A", "B"),):
        for nm, sub in (("all rows", np.ones(len(opp), bool)), ("rows the split moves", mvAB)):
            def gain(m, a=a, b=b, sub=sub):
                k = m & sub & ~np.isnan(opp)
                ea, eb = np.abs(C["vol_" + a][k] - opp[k]), np.abs(C["vol_" + b][k] - opp[k])
                return float(100 * (ea.mean() - eb.mean()) / ea.mean())
            add(f"volume number v his actual carries + targets: error gained by the split, %, {nm}", gain, "{:+.2f}")

            def gz(m, a=a, b=b, sub=sub):
                k = m & sub & ~np.isnan(opp)
                return zc(np.abs(C["vol_" + a][k] - opp[k]) - np.abs(C["vol_" + b][k] - opp[k]), C["cluster"][k])[1]
            add(f"  its z, {nm}", gz, "{:+.1f}")
    add("volume error without the split (carries + targets a row)", lambda m: float(np.nanmean(np.abs(C["vol_A"] - opp)[m])), "{:.3f}")
    # how much a back's game moved from one game to his next (same player, same season, consecutive rows)
    o = np.lexsort((C["week"], C["pid"], C["season"]))
    same = (C["pid"][o][1:] == C["pid"][o][:-1]) & (C["season"][o][1:] == C["season"][o][:-1])
    for act, nm in (("y_tgt", "targets"), ("y_car", "carries"), ("y_snap_sh", "snap share")):
        v = C[act][o]
        ch = np.abs(v[1:] - v[:-1])
        ss = C["season"][o][1:]
        add(f"game-to-game change in his {nm} (mean absolute)", lambda m, ch=ch, ss=ss, same=same:
            float(np.nanmean(ch[same & (ss == C["season"][m][0])])), "{:.3f}")
    for arm_col, nm in (("om_tsh_c_A", "target share (window)"), ("om_csh_c_A", "carry share (window)")):
        v = C[arm_col][o]
        ch = np.abs(v[1:] - v[:-1])
        ss = C["season"][o][1:]
        add(f"week-to-week change in his {nm}", lambda m, ch=ch, ss=ss:
            float(np.nanmean(ch[same & (ss == C["season"][m][0])])), "{:.4f}")
    add("targets as a share of a back's touches + targets", lambda m: float(np.nansum(C["y_tgt"][m]) / (np.nansum(C["y_tgt"][m]) + np.nansum(C["y_car"][m]))))
    add("targets a row", lambda m: float(np.nanmean(C["y_tgt"][m])), "{:.2f}")
    add("carries a row", lambda m: float(np.nanmean(C["y_car"][m])), "{:.2f}")
    add("actual points a row", lambda m: float(np.nanmean(C["y"][m])), "{:.2f}")
    add("served MAE (arm A)", lambda m: float(np.abs(C["served_A"] - C["y"])[m].mean()), "{:.3f}")

    def committee(m, cutv=0.5):
        tw = np.char.add(np.char.add(C["team"][m], "|"), C["week"][m].astype(str))
        u, inv = np.unique(tw, return_inverse=True)
        top = np.zeros(len(u))
        np.maximum.at(top, inv, np.nan_to_num(C["om_csh_c_A"][m], nan=0.0))
        return float((top < cutv).mean())
    add("team-weeks whose top back's carry share is under 50%", committee)
    add("team-weeks whose top back's carry share is under 40%", lambda m: committee(m, 0.4))
    add("rows on a committee team (the matrix's flag)", sh("committee", lambda x: x > 0))
    add("rows of a back just returned from injury", sh("a_ret_on", lambda x: x > 0))
    add("rows after missed games this season (om_miss)", sh("om_miss", lambda x: x > 0))
    add("rows with a teammate out (vacated role)", sh("vacated", lambda x: x > 0))
    add("rows with a carry-share teammate out", sh("a_mate_out_csh", lambda x: x > 0))
    add("mean vacated role", lambda m: float(np.nanmean(np.nan_to_num(C["vacated"][m]))), "{:.4f}")
    add("rookie rows", sh("om_rookie", lambda x: x > 0))
    add("rows in his first two seasons", sh("om_yrs", lambda x: x <= 1))
    add("depth-chart starter rows", sh("depth1", lambda x: x > 0))
    add("team's implied points", lambda m: float(np.nanmean(C["implied"][m])), "{:.2f}")
    # do any of these readings line up with the split's season result?
    print("\nSix seasons only: rank correlation of each reading with the split's season z (A->B / F->G, the three seeds' mean)")
    zAB = np.array([FR.paired(C, "A", "B")["per"][s]["z"] for s in S])
    zFG = np.mean([[FR.paired(C, a, b)["per"][s]["z"] for s in S] for a, b in FR.PAIRS[1:]], axis=0)
    rk = lambda x: np.argsort(np.argsort(x)).astype(float)  # noqa: E731
    print("| Reading | A->B | F->G mean |\n|---|---|---|")
    for label, vals in table:
        v = np.array(vals, float)
        if np.isnan(v).any() or v.std() == 0:
            continue
        print(f"| {label} | {np.corrcoef(rk(v), rk(zAB))[0, 1]:+.2f} | {np.corrcoef(rk(v), rk(zFG))[0, 1]:+.2f} |")
    print("\n(with six points a rank correlation needs 0.83+ to be worth a look at all (5% two-sided is 0.886), and "
          f"{len(table)} readings are tried, so two or three will pass by chance.)")


def rows(C):
    """Step 3b: the season readings that lined up with the split's season result, tested where a real cause would
    have to show: on the rows themselves (does the split lose on rookies' rows, and win on the others?)."""
    print("## Step 3b: the readings that lined up, tested on rows (season total of the miss change in points, z, rows)")
    g = np.nan_to_num(C["om_g"], nan=0.0)
    on = g >= 4                                   # the split is only on from his 4th game
    nz = lambda c: np.nan_to_num(C[c], nan=0.0) > 0  # noqa: E731
    cuts = (("rookie, split on (4+ games)", nz("om_rookie") & on), ("not a rookie, split on", ~nz("om_rookie") & on),
            ("rookie, any game", nz("om_rookie")), ("not a rookie, any game", ~nz("om_rookie")),
            ("teammate out (vacated role), split on", nz("vacated") & on), ("nobody out, split on", ~nz("vacated") & on),
            ("depth-chart starter, split on", nz("depth1") & on), ("not the starter, split on", ~nz("depth1") & on),
            ("back from injury, split on", nz("a_ret_on") & on), ("not a returner, split on", ~nz("a_ret_on") & on),
            ("committee team, split on", nz("committee") & on), ("no committee, split on", ~nz("committee") & on))
    for a, b in FR.PAIRS:
        d = dd(C, a, b)
        print(f"\n### {a} -> {b}")
        print("| Rows | Pooled 2021-26 | " + " | ".join(str(s) for s in S) + " |")
        print("|---|---|" + "---|" * len(S))
        for nm, m in cuts:
            mu, z, n = zc(d[m], C["cluster"][m])
            row(nm, [f"{d[m].sum():+.1f} (z {z:+.2f}, {n})"] + cut(C, d, m))
    opp = C["y_car"] + C["y_tgt"]
    dv = np.abs(C["vol_A"] - opp) - np.abs(C["vol_B"] - opp)
    print("\n### The volume number itself (his carries + targets), error gained by the split: mean a row (z, rows)")
    print("| Rows | Pooled 2021-26 | " + " | ".join(str(s) for s in S) + " |")
    print("|---|---|" + "---|" * len(S))
    for nm, m in cuts[:2]:
        cells = []
        for k in [m] + [m & (C["season"] == s) for s in S]:
            mu, z, n = zc(dv[k], C["cluster"][k])
            cells.append(f"{mu:+.4f} (z {z:+.2f}, {n})")
        row(nm, cells)
    print("\n### Rookie rows a season, as a live build would see them: share of graded RB rows through week w")
    head("Through week")
    for w in (4, 6, 8, 10, 12, 15, 18):
        row(str(w), [f"{np.nan_to_num(C['om_rookie'])[(C['season'] == s) & (C['week'] <= w)].mean():.3f}" for s in S])


SIGNAL_JSON = FR.CACHE.parent / "signal_rookie_share.json"
SIGNAL_WEEK = 6


def signal(C):
    """The registered diagnostic signal's values (reports/registry/season_guard_20261225.jsonl,
    signal_rookie_share_w6_fixed / _walk): R(s, w), the bars and the fire seasons. No guarded score here (worker 2)."""
    import json
    rk = np.nan_to_num(C["om_rookie"], nan=0.0) > 0
    R = {s: {int(w): float(rk[(C["season"] == s) & (C["week"] <= w)].mean())
             for w in sorted(set(C["week"][C["season"] == s].tolist()))} for s in S}
    at = {s: R[s][SIGNAL_WEEK] for s in S}
    fixed_bar = max(at[s] for s in (2021, 2022, 2023, 2024))
    walk_bar = {s: (max(at[t] for t in S if t < s) if s > S[0] else None) for s in S}
    out = {"reading": "share of the season's graded RB rows with week <= w whose back is a rookie (om_rookie > 0)",
           "week": SIGNAL_WEEK, "R": {str(s): {str(w): v for w, v in R[s].items()} for s in S},
           "signal_rookie_share_w6_fixed": {"bar": fixed_bar, "fires": [s for s in (2025, 2026) if at[s] > fixed_bar]},
           "signal_rookie_share_w6_walk": {"bar": {str(s): walk_bar[s] for s in S},
                                           "fires": [s for s in S if walk_bar[s] is not None and at[s] > walk_bar[s]]},
           "signal_after_week": SIGNAL_WEEK}
    SIGNAL_JSON.write_text(json.dumps(out, indent=1))
    head("Rookie share of RB rows through week")
    for w in (3, 4, 5, 6, 8, 10, 12, 15):
        row(str(w), [f"{R[s][w]:.3f}" for s in S])
    row("bar, fixed from 2021-24", [f"{fixed_bar:.3f}"] * len(S))
    row("fires (fixed bar; 2021-24 cannot)", ["-" if s < 2025 else ("FIRES" if at[s] > fixed_bar else "no") for s in S])
    row("bar, walk-forward (largest earlier season)", ["-" if walk_bar[s] is None else f"{walk_bar[s]:.3f}" for s in S])
    row("fires (walk-forward)", ["-" if walk_bar[s] is None else ("FIRES" if at[s] > walk_bar[s] else "no") for s in S])
    print("\nwrote", SIGNAL_JSON)


if __name__ == "__main__":
    C = FR.load()
    {"loss": loss, "acts": acts, "rows": rows, "signal": signal}[sys.argv[1]](C)
