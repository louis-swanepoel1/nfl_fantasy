"""Where does our own projection lose to Sleeper's? (RB/WR/TE; offline, numpy OK)

    python scripts/own_gap.py [--cache DIR] [--experiments]

1. Walk-forward, identical rows: for 2025 (weeks 2-18) and 2026 (weeks 2-10),
   design "own" (every factor except Sleeper's) and "own_split" are fitted on
   everything before the week; Sleeper's projection is used as is. Rows: played,
   both projections present, someone projected 3+.
2. Per row the gap d = |own - actual| - |Sleeper - actual| (+ = we're worse).
   Each slice's contribution to the mean gap (sum of d in the slice / all rows)
   comes with a standard error clustered by team-game (stats.cluster_mean), and
   so does its "excess": contribution beyond its share of rows.
3. --experiments: point-in-time candidate features are added to the "own"
   factor list one at a time (offline only) and re-run walk-forward; the change
   in our error is a paired, clustered difference.
Writes reports/own_gap.json; the narrative is reports/own_gap.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fit_script_adj as FS  # noqa: E402  (row loading, numpy solver, game keys)
import matrix as M  # noqa: E402
import model  # noqa: E402
import stats as ST  # noqa: E402
from sources import ROOT, Fetcher, norm_name, num  # noqa: E402

SKILL = ("RB", "WR", "TE")
WINDOWS = {2025: range(2, 19), 2026: range(2, 11)}


# ---------------------------------------------------------------------------
# Point-in-time player history (nflverse weekly stats)
# ---------------------------------------------------------------------------
class History:
    def __init__(self, U, draft_csv: Path):
        self.pw = defaultdict(dict)       # gsis -> (season, week) -> {team, share}
        self.team_games = defaultdict(set)  # (season, team) -> weeks played
        for s, raw in U.raw.items():
            tot = {}
            for r in raw["team_weeks"]:
                if r.get("season_type", "REG") == "REG":
                    tot[(r["team"], int(r["week"]))] = num(r["targets"]) + num(r["carries"])
                    self.team_games[(s, r["team"])].add(int(r["week"]))
            for r in raw["player_weeks"]:
                if r["season_type"] != "REG" or r["position"] not in SKILL:
                    continue
                w = int(r["week"])
                t = tot.get((r["team"], w)) or 0
                opp = num(r["targets"]) + num(r["carries"])
                self.pw[r["player_id"]][(s, w)] = {"team": r["team"], "share": opp / t if t else 0.0}
        self.snaps = defaultdict(dict)  # (season, team, name) -> week -> offense share
        for s, raw in U.raw.items():
            for r in raw["snaps"]:
                if r.get("game_type", "REG") == "REG":
                    self.snaps[(s, r["team"], norm_name(r["player"]))][int(r["week"])] = num(r["offense_pct"])
        self.draft = {}
        if draft_csv.exists():
            with draft_csv.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get("gsis_id"):
                        self.draft[r["gsis_id"]] = (num(r.get("draft_year"), None), num(r.get("draft_ovr"), None))

    def snap4(self, s: int, w: int, team: str, name: str) -> float | None:
        wk = self.snaps.get((s, team, norm_name(name)), {})
        prior = [wk[x] for x in sorted(wk) if x < w and wk[x] > 0][-4:]
        return sum(prior) / len(prior) if prior else None

    def features(self, gsis: str | None, s: int, w: int, team: str) -> dict:
        """Known before kickoff of (s, w), except the 'post_' fields (diagnosis only)."""
        games = self.pw.get(gsis, {}) if gsis else {}
        before = sorted(k for k in games if k < (s, w))
        this = [k for k in before if k[0] == s]
        last4 = [games[k]["share"] for k in this[-4:]]
        prev_team = games[before[-1]]["team"] if before else None
        team_weeks = sorted(x for x in self.team_games.get((s, team), ()) if x < w)
        returning = bool(this) and bool(team_weeks) and team_weeks[-1] != this[-1][1] and prev_team == team
        missed = sum(1 for x in team_weeks if this and x > this[-1][1]) if returning else 0
        post = games.get((s, w), {}).get("share")
        base4 = sum(last4) / len(last4) if last4 else None
        trend = (last4[-1] - sum(last4[:-1]) / len(last4[:-1])) if len(last4) >= 2 else 0.0
        dy, ovr = self.draft.get(gsis, (None, None)) if gsis else (None, None)
        rookie = (not [k for k in before if k[0] < s]) and (dy is None or dy >= s)
        return {"games_season": len(this), "career_games": len(before), "rookie": rookie,
                "returning": returning, "missed": missed, "team_change": bool(prev_team) and prev_team != team,
                "share4": base4, "share_trend": trend, "post_share_delta": (post - base4) if (post is not None and base4 is not None) else None,
                "draft_ovr": ovr, "years_pro": (s - dy) if dy else None}


# ---------------------------------------------------------------------------
# Walk-forward predictions
# ---------------------------------------------------------------------------
def gsis_of(U, r):
    return r.get("gsis") or U.id_map.get(r.get("sleeper_id") or "")


def attach(U, H, by_week):
    """Point-in-time features on every row (training and test), plus offline-only
    candidate factors for the experiments."""
    prev_rank = {}
    ppg = defaultdict(list)  # (season, player key) -> actual points in games played
    for (s, w), rows in by_week.items():
        for r in rows:
            if r["pos"] in SKILL and r.get("played") and r.get("actual") is not None:
                ppg[(s, gsis_of(U, r) or r.get("name"))].append(r["actual"])
    for (s, w) in sorted(by_week):
        for r in by_week[(s, w)]:
            if r["pos"] not in SKILL:
                continue
            g = gsis_of(U, r)
            x = H.features(g, s, w, r["team"])
            key = g or (r.get("name"), r["pos"])
            pr = prev_rank.get((s, key))
            x["depth_move"] = (r.get("depth_rank") is not None and pr is not None and r["depth_rank"] != pr)
            if r.get("depth_rank") is not None:
                prev_rank[(s, key)] = r["depth_rank"]
            r["_x"] = x
            # Candidate factors (numeric, known before kickoff)
            r["f_returning"] = 1.0 if x["returning"] else 0.0
            r["f_missed"] = float(min(x["missed"], 4))
            r["f_new"] = 1.0 if x["games_season"] < 4 else 0.0
            r["f_rookie"] = 1.0 if x["rookie"] else 0.0
            r["f_draft"] = (math.log(x["draft_ovr"]) if x["draft_ovr"] else math.log(260.0)) * (1.0 if (x["years_pro"] or 9) <= 2 else 0.0)
            r["f_trend"] = x["share_trend"]
            r["f_team_change"] = 1.0 if x["team_change"] else 0.0
            r["f_share_x_imp"] = (x["share4"] or 0.0) * (r.get("implied") or 22.0)
            r["f_ret_x_vol"] = r["f_returning"] * (r.get("vol") or 0.0)
            prev = ppg.get((s - 1, g or r.get("name")))
            r["f_prev_ppg"] = sum(prev) / len(prev) if prev else 0.0
            r["f_prev_ppg_new"] = r["f_prev_ppg"] * r["f_new"]
            sn = H.snap4(s, w, r["team"], r.get("name") or "")
            r["f_snap4"] = sn if sn is not None else 0.0
            r["f_snap_x_imp"] = r["f_snap4"] * (r.get("implied") or 22.0)


CALIB_EDGES = [3, 5, 7, 9, 12, 15, 20]


def _bin(v):
    return sum(1 for e in CALIB_EDGES if v >= e)


def median_offsets(models, rows):
    """Median of (actual - own) per projection bin, from training rows only:
    least squares predicts the mean, but MAE rewards the median, and fringe
    players' points are skewed (many near-zero games, a few big ones)."""
    res = defaultdict(list)
    for r in rows:
        if r["pos"] in SKILL and r.get("played") and r.get("actual") is not None:
            v = models.predict(r, "own")[0]
            if v is not None:
                res[(r["pos"], _bin(v))].append(r["actual"] - v)
    return {k: sorted(v)[len(v) // 2] for k, v in res.items() if len(v) >= 30}


def walk(U, by_week, helped, designs=("own", "own_split"), extra=None, label="", calib=False):
    """{(season, week, idx): {design: prediction}} for RB/WR/TE rows in WINDOWS.
    calib=True moves "own" to the median by projection bin (see median_offsets)."""
    model.wls = FS._np_wls
    base_factors = list(M.FACTORS["skill"])
    if extra:
        M.FACTORS["skill"] = base_factors + list(extra)
    try:
        keys = sorted(by_week)
        train, out = [], {}
        for (s, w) in keys:
            if s in WINDOWS and w in WINDOWS[s]:
                models = M.Models(train, s, helped)
                off = median_offsets(models, [r for r in train if r["season"] >= s - 1]) if calib else {}
                for i, r in enumerate(by_week[(s, w)]):
                    if r["pos"] in SKILL and r.get("played") and r.get("actual") is not None:
                        p = {d: models.predict(r, d)[0] for d in designs}
                        if calib and p.get("own") is not None:
                            p["own"] = max(0.0, p["own"] + off.get((r["pos"], _bin(p["own"])), 0.0))
                        out[(s, w, i)] = p
            train.extend(by_week[(s, w)])
            if s == max(WINDOWS) and w >= max(WINDOWS[s]):
                break
    finally:
        M.FACTORS["skill"] = base_factors
    return out


def graded(by_week, preds):
    rows = []
    for (s, w, i), p in preds.items():
        r = by_week[(s, w)][i]
        own = p.get("own")
        if own is None or r.get("sleeper") is None:
            continue
        if max(own, r["sleeper"], r.get("vol") or 0) < 3:
            continue
        rows.append((s, w, i, r, p))
    return rows


# ---------------------------------------------------------------------------
# Slicing
# ---------------------------------------------------------------------------
def slices(r, home):
    x = r["_x"]
    sl, sp, tot = r["sleeper"], r.get("spread") or 0.0, (r.get("total") or 0.0) + 44
    out = [f"pos {r['pos']}",
           "weeks 2-4" if r["week"] <= 4 else "weeks 5-8" if r["week"] <= 8 else "weeks 9+",
           "Sleeper proj <6" if sl < 6 else "Sleeper proj 6-10" if sl < 10 else "Sleeper proj 10-15" if sl < 15 else "Sleeper proj 15+",
           "home" if home else "away",
           "fav 7+" if sp >= 7 else "fav 3-7" if sp >= 3 else "within 3" if sp > -3 else "dog 3-7" if sp > -7 else "dog 7+",
           "total <41" if tot < 41 else "total 41-47" if tot < 47 else "total 47+"]
    if x["rookie"]:
        out.append("rookie")
    elif x["games_season"] < 4:
        out.append("<4 games this season (not rookie)")
    if x["returning"]:
        out.append("returning from absence")
    if x["team_change"]:
        out.append("changed team")
    if x["depth_move"]:
        out.append("depth chart moved")
    if (r.get("vacated") or 0) > 0:
        out.append("teammate out (vacated > 0)")
    if x["share_trend"] >= 0.06:
        out.append("role trending up (known before)")
    elif x["share_trend"] <= -0.06:
        out.append("role trending down (known before)")
    d = x["post_share_delta"]
    if d is not None and d >= 0.08:
        out.append("role grew this week (after the fact)")
    elif d is not None and d <= -0.08:
        out.append("role shrank this week (after the fact)")
    return out


def analyse(rows, home_of, games):
    d = [abs(p["own"] - r["actual"]) - abs(r["sleeper"] - r["actual"]) for _, _, _, r, p in rows]
    cl = [games[r["season"]].get((r["week"], r["team"])) or ST.game_cluster(r["season"], r["week"], r["team"]) for _, _, _, r, _ in rows]
    n = len(d)
    total = ST.cluster_mean(d, cl)
    mae_own = sum(abs(p["own"] - r["actual"]) for *_, r, p in rows) / n
    mae_sl = sum(abs(r["sleeper"] - r["actual"]) for *_, r, p in rows) / n
    tags = [slices(r, home_of.get((r["season"], r["week"], r["team"]), False)) for *_, r, _ in rows]
    names = sorted({t for ts in tags for t in ts})
    res = []
    for name in names:
        ind = [1.0 if name in ts else 0.0 for ts in tags]
        k = sum(ind)
        contrib = ST.cluster_mean([di * a for di, a in zip(d, ind)], cl)
        excess = ST.cluster_mean([(di - total["mean"]) * a for di, a in zip(d, ind)], cl)
        inside = ST.cluster_mean([di for di, a in zip(d, ind) if a], [c for c, a in zip(cl, ind) if a])
        sub = [(r, p) for (*_, r, p), a in zip(rows, ind) if a]
        bias_own = sum(r["actual"] - p["own"] for r, p in sub) / len(sub)
        bias_sl = sum(r["actual"] - r["sleeper"] for r, p in sub) / len(sub)
        res.append({"slice": name, "n": int(k), "row_share_pct": round(100 * k / n, 1),
                    "gap_share_pct": round(100 * contrib["mean"] / total["mean"], 1) if total["mean"] else None,
                    "contrib": round(contrib["mean"], 4), "contrib_se": round(contrib["se"] or 0, 4),
                    "excess": round(excess["mean"], 4), "excess_se": round(excess["se"] or 0, 4),
                    "excess_z": round(excess["z"], 2) if excess["z"] is not None else None,
                    "gap_per_row": round(inside["mean"], 3), "gap_per_row_se": round(inside["se"] or 0, 3),
                    "bias_own": round(bias_own, 2), "bias_sleeper": round(bias_sl, 2)})
    res.sort(key=lambda x: -x["excess"])
    return {"n": n, "n_clusters": total["n_clusters"], "mae_own": round(mae_own, 3), "mae_sleeper": round(mae_sl, 3),
            "gap": round(total["mean"], 4), "gap_se": round(total["se"], 4),
            "gap_pct": round(100 * total["mean"] / mae_sl, 2), "slices": res}


def compare(rows_a, rows_b, games):
    """Paired: our error with the candidate feature vs without, same rows."""
    ka = {(s, w, i): (r, p) for s, w, i, r, p in rows_a}
    kb = {(s, w, i): p for s, w, i, r, p in rows_b}
    common = [k for k in ka if k in kb and kb[k].get("own") is not None]
    a = [ka[k][1]["own"] - ka[k][0]["actual"] for k in common]
    b = [kb[k]["own"] - ka[k][0]["actual"] for k in common]
    sl = [ka[k][0]["sleeper"] - ka[k][0]["actual"] for k in common]
    cl = [games[k[0]].get((k[1], ka[k][0]["team"])) or str(k) for k in common]
    d = ST.paired_diff(a, b, cl)
    gap_new = ST.paired_diff(b, sl, cl)  # + = we (with the feature) are still worse than Sleeper
    return {"n": d["n"], "gain": round(d["mean"], 4), "gain_se": round(d["se"] or 0, 4), "z": round(d["z"] or 0, 2),
            "gain_pct": round(100 * d["mean"] / d["loss_a"], 2), "mae_before": round(d["loss_a"], 3), "mae_after": round(d["loss_b"], 3),
            "gap_after": round(gap_new["mean"], 4), "gap_after_se": round(gap_new["se"] or 0, 4)}


EXPERIMENTS = {
    "returning": ["f_returning", "f_missed"],
    "new_role": ["f_new", "f_rookie", "f_draft"],
    "role_trend": ["f_trend"],
    "team_change": ["f_team_change"],
    "share_x_implied": ["f_share_x_imp"],
    "returning_x_vol": ["f_returning", "f_ret_x_vol"],
    "prev_season_ppg": ["f_prev_ppg", "f_prev_ppg_new"],
    "snap_share": ["f_snap4", "f_snap_x_imp"],
    "best_combo": ["f_share_x_imp", "f_snap4", "f_snap_x_imp", "f_prev_ppg", "f_prev_ppg_new"],
    "median_calibration": "calib",
    "combo_plus_median": ["calib", "f_share_x_imp", "f_snap4", "f_snap_x_imp", "f_prev_ppg", "f_prev_ppg_new"],
    # Chosen on 2025 alone: every candidate whose 2025 gain was positive (no 2026 peeking).
    "selected_on_2025": ["calib", "f_share_x_imp", "f_returning", "f_ret_x_vol", "f_snap4", "f_snap_x_imp"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=None)
    ap.add_argument("--experiments", action="store_true")
    ap.add_argument("--only", default=None, help="run just this experiment")
    args = ap.parse_args()
    f = Fetcher(Path(args.cache)) if args.cache else Fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    _, helped = M.load_selection()
    by_week = FS.load_rows(U)
    t = time.time()
    H = History(U, f.cache_dir / "db_playerids.csv")
    attach(U, H, by_week)
    print(f"features {time.time() - t:.0f}s", flush=True)
    games = {s: FS.game_keys(U.schedule, s) for s in range(2020, 2027)}
    home_of = {(int(g["season"]), int(g["week"]), g["home_team"]): True for g in U.schedule}
    t = time.time()
    preds = walk(U, by_week, helped)
    print(f"walk-forward {time.time() - t:.0f}s", flush=True)
    rows = graded(by_week, preds)
    out = {"windows": {}, "experiments": {}}
    for label, keep in (("2025", lambda s: s == 2025), ("2026 W2-10", lambda s: s == 2026), ("pooled", lambda s: True)):
        sub = [x for x in rows if keep(x[0])]
        out["windows"][label] = analyse(sub, home_of, games)
        a = out["windows"][label]
        print(f"\n{label}: n {a['n']}, own {a['mae_own']} vs Sleeper {a['mae_sleeper']}, gap {a['gap']:+.3f} ± {a['gap_se']} ({a['gap_pct']:+.1f}%)")
        for s_ in a["slices"][:8]:
            print(f"  {s_['slice']:<40} rows {s_['row_share_pct']:>5}%  gap {s_['gap_share_pct']}%  excess {s_['excess']:+.3f} ± {s_['excess_se']} (z {s_['excess_z']})  per row {s_['gap_per_row']:+.2f}  bias own {s_['bias_own']:+.2f} Sleeper {s_['bias_sleeper']:+.2f}")
        for pos in SKILL:
            ps = [x for x in sub if x[3]["pos"] == pos]
            if ps:
                g = analyse(ps, home_of, games)
                print(f"  {pos}: own {g['mae_own']} vs Sleeper {g['mae_sleeper']}, gap {g['gap']:+.3f} ± {g['gap_se']} ({g['gap_pct']:+.1f}%)")
                a.setdefault("by_pos", {})[pos] = {k: g[k] for k in ("n", "mae_own", "mae_sleeper", "gap", "gap_se", "gap_pct")}
    if args.experiments:
        prev = ROOT / "reports" / "own_gap.json"
        if args.only and prev.exists():
            out["experiments"] = json.loads(prev.read_text()).get("experiments", {})
        for name, feats in EXPERIMENTS.items():
            if args.only and name != args.only:
                continue
            t = time.time()
            calib = "calib" in feats
            extra = [x for x in feats if x != "calib"] if isinstance(feats, list) else []
            p2 = walk(U, by_week, helped, designs=("own",), extra=extra, calib=calib)
            r2 = graded(by_week, p2)
            res = {}
            for label, keep in (("2025", lambda s: s == 2025), ("2026 W2-10", lambda s: s == 2026)):
                res[label] = compare([x for x in rows if keep(x[0])], [x for x in r2 if keep(x[0])], games)
            out["experiments"][name] = {"features": feats, **res}
            print(f"exp {name:<16} " + " | ".join(f"{k}: gain {v['gain']:+.3f} ± {v['gain_se']} (z {v['z']}, {v['gain_pct']:+.2f}%), gap after {v['gap_after']:+.3f} ± {v['gap_after_se']}"
                                                   for k, v in res.items()) + f"  ({time.time() - t:.0f}s)", flush=True)
    (ROOT / "reports" / "own_gap.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
