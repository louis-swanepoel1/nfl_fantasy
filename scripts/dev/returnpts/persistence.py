"""Return points against scrimmage points: how stable is each, week to week? (offline; numpy)
reports/research_return_points.md, section 1.

    python3 scripts/dev/returnpts/persistence.py [--json OUT]

Rows: nflverse weekly player stats, regular season 2020+, RB and WR (TEs do not return kicks). Each game is scored on
the league's own scoring_settings (the cached Sleeper league file, fs_facts.league_scoring; nothing hard-coded):
return points = model.return_points (kick and punt return yards, return TDs), scrimmage points = model.total_points
minus return points. Every "history" below is games strictly before the game it predicts.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
CACHE = ROOT / ".cache"
SEASONS = list(range(2020, 2027))
POS = ("RB", "WR")


def load(scoring=None):
    """{(player, season): [(week, ret, scr, ret_yards, pos, n_returns)]} in week order, games with a stat line."""
    import fs_facts
    from model import return_points, total_points
    sc = scoring or fs_facts.league_scoring(CACHE)
    out = defaultdict(list)
    for s in SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["position"] not in POS or r.get("season_type", "REG") != "REG":
                    continue
                ret = return_points(r, sc)
                tot = total_points(r, sc, r["position"])
                ry = float(r["kickoff_return_yards"] or 0) + float(r["punt_return_yards"] or 0)
                nr = float(r["kickoff_returns"] or 0) + float(r["punt_returns"] or 0)
                out[(r["player_id"], s)].append((int(r["week"]), ret, tot - ret, ry, r["position"], nr))
    for k in out:
        out[k].sort()
    return out, sc


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def boot(fn, groups, n=400, seed=7):
    """SE of fn(list of groups) by resampling groups (player-seasons or players)."""
    rng = np.random.default_rng(seed)
    g = list(groups)
    v = [fn([g[i] for i in rng.integers(0, len(g), len(g))]) for _ in range(n)]
    return float(np.nanstd(v))


# ---------------------------------------------------------------------------------------------- measures
def lag1(seqs):
    """Raw and within-player-season lag-1 correlation over consecutive games played."""
    a, b, da, db = [], [], [], []
    for x in seqs:
        x = np.asarray(x, float)
        if len(x) < 2:
            continue
        a += list(x[:-1]); b += list(x[1:])
        m = x.mean()
        da += list(x[:-1] - m); db += list(x[1:] - m)
    return corr(a, b), corr(da, db), len(a)


def split_half(seqs):
    """Odd-game mean against even-game mean across player-seasons; Spearman-Brown to the full length."""
    o = [np.mean(x[0::2]) for x in seqs]
    e = [np.mean(x[1::2]) for x in seqs]
    r = corr(o, e)
    return r, 2 * r / (1 + r)


def components(seqs):
    """Between player-season true SD and within (game) SD; games for a mean to be half signal."""
    means = np.array([np.mean(x) for x in seqs])
    n = np.array([len(x) for x in seqs])
    vw = np.array([np.var(x, ddof=1) for x in seqs])
    within = float(np.average(vw, weights=n - 1))
    between = float(max(np.var(means, ddof=1) - np.mean(within / n), 1e-9))
    return {"mean": float(np.average(means, weights=n)), "true_sd": between ** 0.5, "game_sd": within ** 0.5,
            "half_games": within / between, "rel_4": between / (between + within / 4),
            "rel_8": between / (between + within / 8)}


def predict_slopes(G, min_prior=4, lo_ret=1.0):
    """Next game's points on the history before it. One row per player-game with min_prior+ earlier games this
    season and a return history of lo_ret+ points a game. Slopes: each part on its own season-to-date mean and on
    its last-4 mean; and total points on both parts' season-to-date means together."""
    R = []
    for (pid, s), g in G.items():
        ret = np.array([x[1] for x in g]); scr = np.array([x[2] for x in g])
        for i in range(min_prior, len(g)):
            hr, hs = ret[:i].mean(), scr[:i].mean()
            if hr < lo_ret:
                continue
            R.append((ret[i], scr[i], hr, hs, ret[i - 4:i].mean(), scr[i - 4:i].mean(), hash(pid) % 10 ** 6, s))
    R = np.array(R, float)

    def ols(y, X):
        X = np.column_stack([np.ones(len(y))] + X)
        return np.linalg.lstsq(X, y, rcond=None)[0]

    def all_(R):
        return {"ret_on_ret_s": ols(R[:, 0], [R[:, 2]])[1], "scr_on_scr_s": ols(R[:, 1], [R[:, 3]])[1],
                "ret_on_ret_l4": ols(R[:, 0], [R[:, 4]])[1], "scr_on_scr_l4": ols(R[:, 1], [R[:, 5]])[1],
                "tot_on_scr_s": ols(R[:, 0] + R[:, 1], [R[:, 3], R[:, 2]])[1],
                "tot_on_ret_s": ols(R[:, 0] + R[:, 1], [R[:, 3], R[:, 2]])[2]}
    est = all_(R)
    ids = np.unique(R[:, 6])
    by = {i: R[R[:, 6] == i] for i in ids}
    rng = np.random.default_rng(3)
    draws = []
    for _ in range(300):
        pick = rng.choice(ids, len(ids))
        draws.append(all_(np.vstack([by[i] for i in pick])))
    se = {k: float(np.std([d[k] for d in draws])) for k in est}
    diff = [d["tot_on_ret_s"] - d["tot_on_scr_s"] for d in draws]
    return {"n": len(R), "players": len(ids), "slope": {k: float(v) for k, v in est.items()}, "se": se,
            "ret_minus_scr": float(est["tot_on_ret_s"] - est["tot_on_scr_s"]), "ret_minus_scr_se": float(np.std(diff)),
            "mean_ret": float(R[:, 0].mean()), "mean_scr": float(R[:, 1].mean()),
            "sd_ret_resid": float(np.std(R[:, 0] - R[:, 2])), "sd_scr_resid": float(np.std(R[:, 1] - R[:, 3]))}


def turnover(G, level=20.0):
    """A returner = 20+ return yards a game over his last 4 games (this season). k games played later: share with
    any return, and share still at half that level or more over the game (single game) / over the next 4."""
    out = {}
    order = defaultdict(list)       # player -> seasons in order, for next season
    for (pid, s) in G:
        order[pid].append(s)
    for k in (1, 2, 4, 8):
        any_, half, n = 0, 0, 0
        for (pid, s), g in G.items():
            ry = np.array([x[3] for x in g]); nr = np.array([x[5] for x in g])
            for i in range(4, len(g) - k + 1):
                lv = ry[i - 4:i].mean()
                if lv < level:
                    continue
                n += 1
                any_ += nr[i + k - 1] > 0
                half += ry[i + k - 1] >= 0.5 * lv
        out[f"k{k}"] = {"n": n, "any_return": any_ / max(n, 1), "half_level": half / max(n, 1)}
    # the role over the next 4 games as a block, and next season
    n = keep = 0
    ns = ks = ks_play = 0
    for (pid, s), g in G.items():
        ry = np.array([x[3] for x in g])
        for i in range(4, len(g) - 3, 4):
            lv = ry[i - 4:i].mean()
            if lv >= level:
                n += 1
                keep += ry[i:i + 4].mean() >= 0.5 * lv
        if len(g) >= 6 and ry.mean() >= level and s < SEASONS[-1]:
            ns += 1
            g2 = G.get((pid, s + 1))
            if g2 and len(g2) >= 4:
                ks_play += 1
                ks += np.mean([x[3] for x in g2]) >= 0.5 * ry.mean()
    out["next4_block"] = {"n": n, "half_level": keep / max(n, 1)}
    out["next_season"] = {"n": ns, "played_4": ks_play / max(ns, 1), "half_level_of_all": ks / max(ns, 1),
                          "half_level_of_played": ks / max(ks_play, 1)}
    return out


def scrimmage_turnover(G, level=6.0):
    """The same question for scrimmage points: 6+ a game over the last 4 -> half that level or more k games on."""
    out = {}
    for k in (1, 2, 4, 8):
        half, n = 0, 0
        for g in G.values():
            sc = np.array([x[2] for x in g])
            for i in range(4, len(g) - k + 1):
                lv = sc[i - 4:i].mean()
                if lv < level:
                    continue
                n += 1
                half += sc[i + k - 1] >= 0.5 * lv
        out[f"k{k}"] = {"n": n, "half_level": half / max(n, 1)}
    n = keep = 0
    for g in G.values():
        sc = np.array([x[2] for x in g])
        for i in range(4, len(g) - 3, 4):
            lv = sc[i - 4:i].mean()
            if lv >= level:
                n += 1
                keep += sc[i:i + 4].mean() >= 0.5 * lv
    out["next4_block"] = {"n": n, "half_level": keep / max(n, 1)}
    return out


def main():
    G, sc = load()
    res = {"scoring": {k: sc.get(k) for k in ("kr_yd", "pr_yd", "st_td", "rec", "rec_yd", "rush_yd")}}
    # samples: player-seasons of 8+ games
    ps = {k: g for k, g in G.items() if len(g) >= 8}
    returners = {k: g for k, g in ps.items() if np.mean([x[1] for x in g]) >= 1.0}
    regulars = {k: g for k, g in ps.items() if np.mean([x[2] for x in g]) >= 5.0}
    res["n"] = {"player_seasons_8g": len(ps), "returner_seasons": len(returners), "scrimmage_regulars": len(regulars)}
    T = {}
    for name, sample, idx in (("return points, returners (1+ a game)", returners, 1),
                              ("scrimmage points, the same returners", returners, 2),
                              ("scrimmage points, regulars (5+ a game)", regulars, 2),
                              ("return points, every RB/WR", ps, 1), ("scrimmage points, every RB/WR", ps, 2)):
        seqs = [np.array([x[idx] for x in g], float) for g in sample.values()]
        raw, within, n = lag1(seqs)
        sh, sb = split_half(seqs)
        c = components(seqs)
        T[name] = {"seasons": len(seqs), "pairs": n, "lag1_raw": raw, "lag1_within": within,
                   "lag1_within_se": boot(lambda q: lag1(q)[1], seqs, 200),
                   "split_half": sh, "split_half_sb": sb, "split_half_se": boot(lambda q: split_half(q)[0], seqs, 200),
                   **c, "cv_game": c["game_sd"] / c["mean"],
                   "below_half": float(np.mean([np.mean(x < 0.5 * x.mean()) for x in seqs if x.mean() > 0])),
                   "zero": float(np.mean([np.mean(x == 0) for x in seqs]))}
    res["persistence"] = T
    res["predict"] = {"returners 1+ a game": predict_slopes(G, lo_ret=1.0),
                      "returners 2+ a game": predict_slopes(G, lo_ret=2.0),
                      "returners 3+ a game": predict_slopes(G, lo_ret=3.0)}
    res["turnover"] = {"return (20+ yd/g last 4)": turnover(G, 20.0), "return (40+ yd/g last 4)": turnover(G, 40.0),
                       "scrimmage (6+ pts/g last 4)": scrimmage_turnover(G, 6.0),
                       "scrimmage (10+ pts/g last 4)": scrimmage_turnover(G, 10.0)}
    by = {}
    for s in SEASONS:
        Gs = {k: g for k, g in G.items() if k[1] == s}
        t = turnover(Gs, 20.0)
        by[s] = {"k1_any": t["k1"]["any_return"], "k4_half": t["k4"]["half_level"], "n": t["k1"]["n"]}
    res["turnover_by_season"] = by

    print("| Series | Player-seasons | Mean a game | Game SD | CV | Games under half his mean | True SD (between) | "
          "Games to half signal | Lag-1 raw | Lag-1 within (SE) | Split-half (SE) | Full-season reliability |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k, v in T.items():
        print(f"| {k} | {v['seasons']} | {v['mean']:.2f} | {v['game_sd']:.2f} | {v['cv_game']:.2f} | "
              f"{100 * v['below_half']:.0f}% | {v['true_sd']:.2f} | {v['half_games']:.1f} | {v['lag1_raw']:.2f} | "
              f"{v['lag1_within']:+.3f} ({v['lag1_within_se']:.3f}) | {v['split_half']:.2f} ({v['split_half_se']:.2f}) | "
              f"{v['split_half_sb']:.2f} |")
    print()
    print("| Rows | n (players) | Return on its season mean | Scrimmage on its season mean | Return on last 4 | "
          "Scrimmage on last 4 | Total on scrimmage mean | Total on return mean | Return − scrimmage (SE) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k, v in res["predict"].items():
        s, e = v["slope"], v["se"]
        print(f"| {k} | {v['n']} ({v['players']}) | {s['ret_on_ret_s']:.2f} ({e['ret_on_ret_s']:.2f}) | "
              f"{s['scr_on_scr_s']:.2f} ({e['scr_on_scr_s']:.2f}) | {s['ret_on_ret_l4']:.2f} ({e['ret_on_ret_l4']:.2f}) | "
              f"{s['scr_on_scr_l4']:.2f} ({e['scr_on_scr_l4']:.2f}) | {s['tot_on_scr_s']:.2f} ({e['tot_on_scr_s']:.2f}) | "
              f"{s['tot_on_ret_s']:.2f} ({e['tot_on_ret_s']:.2f}) | {v['ret_minus_scr']:+.2f} ({v['ret_minus_scr_se']:.2f}) |")
    print()
    print("| Role | Rows | 1 game on | 2 | 4 | 8 | Next 4 games as a block | Next season |")
    print("|---|---|---|---|---|---|---|---|")
    for k, v in res["turnover"].items():
        ns = v.get("next_season")
        extra = (f"{100 * ns['half_level_of_all']:.0f}% of {ns['n']} ({100 * ns['half_level_of_played']:.0f}% of those "
                 f"who played 4+)" if ns else "–")
        cells = " | ".join(f"{100 * v[f'k{j}']['half_level']:.0f}%"
                           + (f" (any return {100 * v[f'k{j}']['any_return']:.0f}%)" if "any_return" in v[f"k{j}"] else "")
                           for j in (1, 2, 4, 8))
        print(f"| {k} | {v['k1']['n']} | {cells} | {100 * v['next4_block']['half_level']:.0f}% | {extra} |")
    print()
    print("By season, returners (20+ yd/g last 4): any return next game / half his level 4 games on: "
          + "; ".join(f"{s} {100 * v['k1_any']:.0f}% / {100 * v['k4_half']:.0f}% (n {v['n']})" for s, v in by.items()))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
