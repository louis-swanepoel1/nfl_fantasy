"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Research Dec 2026: a backfield that turns into a split (owner, 2 Dec 2026). Offline; numpy.
Writes reports/research_backfield_split.json.

    python scripts/research_split.py facts --team CIN [--season 2026]   # one backfield, week by week
    python scripts/research_split.py trigger                            # residuals on share fallers/risers
    python scripts/research_split.py test [--only ...]                  # candidate inputs, rolling origin

The example exposed the question; nothing here names a player, team or position rule. `facts`
prints any team's backs by week (snaps, carry share of the team's backs, targets, red-zone,
inside-10 and inside-5 carries from play by play, points, and our walk-forward projection).
`trigger` and `test` run on every RB player-week 2021-26 (and WR/TE target shares where said).

Every test is own_model walked rolling origin 2021-26 against own_model as is, identical graded
rows, paired and clustered by team-game (scripts/research_rb.py's harness): the 2-SE path or the
sound-and-not-harmful path, targeted rows = the trigger rows (a back whose recent carry share is
0.10+ off his season share). The no-change control must score exactly 0 +- 0.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_backfield_split.json"
ZONES = (20, 10, 5)     # red zone, inside the 10, inside the 5 (yards from the goal line)
MARGIN = 0.10           # the trigger: recent share this far from the season share


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Play by play: carries by field zone, per rusher and week; game weather
# ---------------------------------------------------------------------------
def zone_carries(seasons=range(2020, P.CURRENT + 1), cache_dir: Path | None = None) -> dict:
    """{(gsis, s, w): [carries, red zone, inside 10, inside 5, goal-to-go, rushing TDs]} from nflverse
    play by play (designed and scramble rushes; kneels and two-point tries left out), and
    {(team, s, w): {"wind": mph, "temp": F, "roof": str, "wet": bool}} for the game."""
    cache_dir = cache_dir or CACHE
    out, wx = {}, {}
    for s in seasons:
        path = cache_dir / f"rb_zone_{s}.json"
        src = CACHE / "pbp_raw" / f"play_by_play_{s}.csv.gz"
        if not path.exists() or (src.exists() and src.stat().st_mtime > path.stat().st_mtime):
            if not src.exists():
                continue
            agg = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
            w_ = {}
            with gzip.open(src, "rt", newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get("season_type") != "REG" or not r.get("posteam"):
                        continue
                    k2 = f"{r['posteam']}|{r['week']}"
                    if k2 not in w_:
                        txt = (r.get("weather") or "").lower()
                        w_[k2] = {"wind": OM._num(r.get("wind"), -1.0), "temp": OM._num(r.get("temp"), -99.0),
                                  "roof": r.get("roof") or "",
                                  "wet": any(x in txt for x in ("rain", "shower", "snow", "drizzle", "storm"))}
                    if r.get("rush_attempt") != "1" or r.get("qb_kneel") == "1" or r.get("two_point_attempt") == "1":
                        continue
                    g = r.get("rusher_player_id")
                    if not g or g == "NA":
                        continue
                    a = agg[f"{g}|{r['week']}"]
                    yl = OM._num(r.get("yardline_100"), 99.0)
                    a[0] += 1
                    for j, z in enumerate(ZONES):
                        if yl <= z:
                            a[1 + j] += 1
                    if r.get("goal_to_go") == "1":
                        a[4] += 1
                    if r.get("touchdown") == "1":
                        a[5] += 1
            try:
                path.write_text(json.dumps({"car": agg, "wx": w_}))
            except OSError:
                pass
            data = {"car": agg, "wx": w_}
        else:
            data = json.loads(path.read_text())
        for k, v in data["car"].items():
            g, w = k.split("|")
            out[(g, s, int(w))] = v
        for k, v in data["wx"].items():
            t, w = k.split("|")
            wx[(t, s, int(w))] = v
    return out, wx


def team_backs(hist, team, s, w):
    """[(gsis, game)] of the team's backs with a stat line that week."""
    out = []
    for g in hist.team_players.get((team, s, w), ()):
        ks = hist.keys.get(g, [])
        import bisect
        i = bisect.bisect_left(ks, (s, w))
        if i < len(ks) and ks[i] == (s, w) and hist.games[g][i][1]["pos"] == "RB":
            out.append((g, hist.games[g][i][1]))
    return out


def names_from_cache(season) -> dict:
    out = {}
    with (CACHE / f"stats_player_week_{season}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            out[r["player_id"]] = r.get("player_display_name") or r["player_id"]
    return out


# ---------------------------------------------------------------------------
# facts: one backfield, week by week
# ---------------------------------------------------------------------------
def facts(team: str, season: int, proj: dict | None = None) -> dict:
    """proj: {(gsis, week): (median, mean)} walk-forward projections (optional)."""
    hist = E.history_from_cache()
    zc, wx = zone_carries(range(season, season + 1))
    nm = names_from_cache(season)
    weeks = [w for w in hist.team_games.get((team, season), []) if hist.played(team, season, w)]
    tot = defaultdict(lambda: defaultdict(float))
    table = []
    for w in weeks:
        backs = team_backs(hist, team, season, w)
        tcar = sum(g["car"] for _, g in backs)
        tz = [sum(zc.get((b, season, w), [0] * 6)[j] for b, _ in backs) for j in range(6)]
        x = wx.get((team, season, w), {})
        for b, g in sorted(backs, key=lambda t: -t[1]["car"]):
            z = zc.get((b, season, w), [0] * 6)
            snap = hist.extra.get((b, season, w), {}).get("snap")
            pr = (proj or {}).get((b, w))
            row = {"week": w, "name": nm.get(b, b), "gsis": b, "snap": snap, "car": g["car"],
                   "csh": g["car"] / tcar if tcar else 0.0, "tgt": g["tgt"], "rz": z[1], "rz_team": tz[1],
                   "i10": z[2], "i10_team": tz[2], "i5": z[3], "i5_team": tz[3], "gtg": z[4], "gtg_team": tz[4],
                   "tds": g["tds"], "pts": g["pts"], "proj": pr[0] if pr else None, "mean": pr[1] if pr else None,
                   "wind": x.get("wind"), "temp": x.get("temp"), "wet": x.get("wet"), "roof": x.get("roof")}
            table.append(row)
            t = tot[b]
            for k in ("car", "tgt", "rz", "i10", "i5", "gtg", "pts"):
                t[k] += row[k]
            t["g"] += 1
    return {"team": team, "season": season, "rows": table, "names": {b: nm.get(b, b) for b in tot},
            "totals": {b: dict(v) for b, v in tot.items()}}


def print_facts(f: dict, min_car: float = 10.0):
    keep = {b for b, t in f["totals"].items() if t["car"] >= min_car}
    log(f"{f['team']} backs {f['season']} (those with {min_car:g}+ carries)")
    log("wk  back                 snap  car  csh  tgt   rz  i10   i5  gtg  td   pts   proj  mean  resid  weather")
    for r in f["rows"]:
        if r["gsis"] not in keep:
            continue
        sn = f"{100 * r['snap']:4.0f}%" if r["snap"] is not None else "    -"
        pj = f"{r['proj']:5.1f} {r['mean']:5.1f} {r['pts'] - r['proj']:+6.1f}" if r["proj"] is not None else "    -     -      -"
        wxs = f"{r['roof']} wind {r['wind']:.0f} temp {r['temp']:.0f}{' WET' if r['wet'] else ''}" if r["wind"] is not None else ""
        log(f"{r['week']:2d}  {r['name'][:20]:20s} {sn} {r['car']:4.0f} {100 * r['csh']:3.0f}% {r['tgt']:4.0f} "
            f"{r['rz']:2d}/{r['rz_team']:<2d} {r['i10']:1d}/{r['i10_team']:<2d} {r['i5']:1d}/{r['i5_team']:<2d} "
            f"{r['gtg']:1d}/{r['gtg_team']:<2d} {r['tds']:2.0f} {r['pts']:5.1f}  {pj}  {wxs}")


# ---------------------------------------------------------------------------
# The harness (numpy): columns, the trigger's residuals, the candidate inputs
# ---------------------------------------------------------------------------
SOUND = ("a back's share of his team's backs' work moves in steps (a committee forms, a role is lost or won), "
         "and the step shows in his last games before it shows in a season-weighted share")


class Lab:
    def __init__(self, zone_dir=None):
        import numpy as np
        import research_rb as RR
        self.np, self.RR = np, RR
        t = time.time()
        c = self.c = RR.RCtx()
        self.D, self.a, self.hist, self.key, self.scored = c.D, c.a, c.hist, c.lab.key, c.scored
        self.results = {}
        self.cols = split_columns(self, zone_dir)
        self.base_ov = dict(self.cols)   # only the new columns: the control must score exactly 0
        self.preds = {}
        log(f"lab ready ({time.time() - t:.0f}s)")

    def col(self, k):
        return self.cols[k] if k in self.cols else self.c.cols.col(k)


def _ratio(xs, num, den):
    d = sum(x[den] for x in xs)
    return sum(x[num] for x in xs) / d if d > 0 else None


def split_columns(L, zone_dir=None) -> dict:
    """Point-in-time (games strictly before the row's week, this season, for his current team):
      sp_n         games in the window
      sp_sea       his share of the team's backs' carries, season (sum over sum, his games)
      sp_l2/3/4    the same over his last 2/3/4;  sp_d2/3/4 = last N minus season (0 under N+1 games)
      sp_ew2       exponentially weighted share, half-life 2 games;  sp_ew2_d minus season
      sp_d3_neg/pos, sp_dx3 (d3 x the team's recent RB carries a game)
      sp_sn_d3     offensive snap share, last 3 minus season
      sp_rz, sp_rz4, sp_rz_d, sp_rz_x      red-zone carry share of the team's backs: season, last 4
                   (both shrunk), last 4 minus season, season minus his carry share
      sp_i10, sp_i104, sp_i10_d, sp_i10_x  the same inside the 10
      sp_mate_d3   the largest d3 among his team's other backs expected to play
      sp_t_d3      (RB, WR, TE) share of team targets, last 3 minus season
      sp_act       (ex post) his carry share in the row's own game; -1 when he has no stat line."""
    np, D, hist = L.np, L.D, L.hist
    zc, _ = zone_carries(cache_dir=zone_dir)
    game_of = {(g, k[0], k[1]): x for g, v in hist.games.items() for k, x in v}
    tz = defaultdict(lambda: [0] * 6)
    for (g, s, w), z in zc.items():
        x = game_of.get((g, s, w))
        if x and x["pos"] == "RB":
            t = tz[(x["team"], s, w)]
            for j in range(6):
                t[j] += z[j]
    names = ("sp_n", "sp_sea", "sp_l2", "sp_l3", "sp_l4", "sp_d2", "sp_d3", "sp_d4", "sp_ew2", "sp_ew2_d", "sp_d3_neg",
             "sp_d3_pos", "sp_dx3", "sp_sn_d3", "sp_rz", "sp_rz4", "sp_rz_d", "sp_rz_x", "sp_i10", "sp_i104",
             "sp_i10_d", "sp_i10_x", "sp_mate_d3", "sp_t_d3", "sp_tcar")
    out = {k: np.zeros(D.n) for k in names}
    out["sp_act"] = np.full(D.n, -1.0)
    K = 4.0
    team = L.c.team
    pp = np.array([r.get("p_play") if r.get("p_play") is not None else 1.0 for r in D.rows], float)
    groups = defaultdict(list)
    for i in np.where(np.isin(D.pos, ("RB", "WR", "TE")))[0]:
        g, s, w, tm, pos = L.key[i], int(D.season[i]), int(D.week[i]), team[i], D.pos[i]
        cur = [(k, x) for k, x in hist.before(g, s, w) if k[0] == s and x["team"] == tm] if g else []
        if pos == "RB":
            groups[(s, w, tm)].append(i)
            me = game_of.get((g, s, w))
            tw = hist.team_week.get((tm, s, w), {})
            if me and me["team"] == tm and tw.get("rb_car", 0) > 0:
                out["sp_act"][i] = me["car"] / tw["rb_car"]
        if not cur:
            continue
        gs = []
        for k, x in cur:
            tw = hist.team_week.get((tm, k[0], k[1]), {})
            z, t = zc.get((g, k[0], k[1]), [0] * 6), tz.get((tm, k[0], k[1]), [0] * 6)
            gs.append({"car": x["car"], "tcar": tw.get("rb_car", 0.0), "tgt": x["tgt"], "ttgt": tw.get("tgt", 0.0),
                       "rz": z[1], "trz": t[1], "i10": z[2], "ti10": t[2],
                       "snap": hist.extra.get((g, k[0], k[1]), {}).get("snap")})
        n = len(gs)
        out["sp_n"][i] = n
        ts = _ratio(gs, "tgt", "ttgt")
        if n >= 4 and ts is not None:
            out["sp_t_d3"][i] = (_ratio(gs[-3:], "tgt", "ttgt") or ts) - ts
        if pos != "RB":
            continue
        sea = _ratio(gs, "car", "tcar")
        if sea is None:
            continue
        out["sp_sea"][i] = sea
        for N in (2, 3, 4):
            ln = _ratio(gs[-N:], "car", "tcar")
            ln = sea if (ln is None or n <= N) else ln
            out[f"sp_l{N}"][i] = ln
            out[f"sp_d{N}"][i] = ln - sea
        wts = [0.5 ** ((n - 1 - j) / 2.0) for j in range(n)]
        den = sum(a * x["tcar"] for a, x in zip(wts, gs))
        ew = sum(a * x["car"] for a, x in zip(wts, gs)) / den if den > 0 else sea
        out["sp_ew2"][i], out["sp_ew2_d"][i] = ew, ew - sea
        d3 = out["sp_d3"][i]
        out["sp_d3_neg"][i], out["sp_d3_pos"][i] = min(d3, 0.0), max(d3, 0.0)
        tc = hist.team_recent(tm, s, w)["rb_car"]
        out["sp_tcar"][i] = tc
        out["sp_dx3"][i] = d3 * tc
        sn = [x["snap"] for x in gs if x["snap"] is not None]
        sn3 = [x["snap"] for x in gs[-3:] if x["snap"] is not None]
        if n >= 4 and sn and sn3:
            out["sp_sn_d3"][i] = statistics.mean(sn3) - statistics.mean(sn)
        for z, tzk in (("rz", "trz"), ("i10", "ti10")):
            a = (sum(x[z] for x in gs) + K * sea) / (sum(x[tzk] for x in gs) + K)
            a4 = (sum(x[z] for x in gs[-4:]) + K * a) / (sum(x[tzk] for x in gs[-4:]) + K)
            nm = "sp_" + z
            out[nm][i], out[nm + "4"][i], out[nm + "_d"][i], out[nm + "_x"][i] = a, a4, a4 - a, a - sea
    for idx in groups.values():
        for i in idx:
            o = [out["sp_d3"][j] for j in idx if j != i and pp[j] >= 0.5 and out["sp_n"][j] >= 4]
            out["sp_mate_d3"][i] = max(o) if o else 0.0
    return out


def trig_masks(L, col="sp_d3", margin=MARGIN, min_n=5):
    np, D = L.np, L.D
    ok = (D.pos == "RB") & (L.cols["sp_n"] >= min_n) & (L.c.cols.col("om_back") == 0)
    return ok, ok & (L.cols[col] <= -margin), ok & (L.cols[col] >= margin)


def _resid(L, mask, pred=None):
    np, D = L.np, L.D
    pred = L.a if pred is None else pred
    m = L.scored & mask & ~np.isnan(pred)
    if m.sum() < 5:
        return {"n": int(m.sum())}
    r = D.actual[m] - pred[m]
    live = L.c.live_pred()
    ml = m & ~np.isnan(live)
    return {"n": int(m.sum()), "actual": float(D.actual[m].mean()), "proj": float(pred[m].mean()),
            "mean_resid": float(r.mean()), "median_resid": float(np.median(r)), "under": float((r < 0).mean()),
            "mae": float(np.abs(r).mean()), "mae_live": float(np.abs(D.actual[ml] - live[ml]).mean())}


def _rl(name, d):
    if d.get("n", 0) < 5:
        return f"{name:34s} n {d.get('n', 0)}"
    return (f"{name:34s} n {d['n']:5d} actual {d['actual']:5.2f} proj {d['proj']:5.2f} mean resid {d['mean_resid']:+5.2f} "
            f"median {d['median_resid']:+5.2f} under {100 * d['under']:4.1f}% MAE {d['mae']:.2f} (live {d['mae_live']:.2f})")


def trigger(L):
    np, D = L.np, L.D
    res = {}
    ok, _, _ = trig_masks(L)
    # 1. which share predicts the next game's share? (rows where he played)
    m = ok & (L.cols["sp_act"] >= 0) & np.isin(D.season, E.TARGETS)
    y = L.cols["sp_act"][m]
    cand = {"season": L.cols["sp_sea"][m], "last 2": L.cols["sp_l2"][m], "last 3": L.cols["sp_l3"][m],
            "last 4": L.cols["sp_l4"][m], "half-life 2": L.cols["sp_ew2"][m], "om_csh_c (half-life 6)": L.c.cols.col("om_csh_c")[m]}
    log(f"1. next game's carry share (n {int(m.sum())}): MAE of each share; blend weight on it beside the season share")
    sh = {}
    fall = (L.cols["sp_d3"][m] <= -MARGIN)
    rise = (L.cols["sp_d3"][m] >= MARGIN)
    for k, x in cand.items():
        A = np.column_stack([cand["season"], x])
        wgt = np.linalg.lstsq(A, y, rcond=None)[0] if k != "season" else np.array([1.0, 0.0])
        sh[k] = {"mae": float(np.abs(y - x).mean()), "mae_fall": float(np.abs(y - x)[fall].mean()),
                 "bias_fall": float((y - x)[fall].mean()), "bias_rise": float((y - x)[rise].mean()),
                 "w_season": float(wgt[0]), "w_this": float(wgt[1])}
        log(f"   {k:24s} MAE {sh[k]['mae']:.4f}  fallers MAE {sh[k]['mae_fall']:.4f} bias {sh[k]['bias_fall']:+.3f}  "
            f"risers bias {sh[k]['bias_rise']:+.3f}  blend: {wgt[0]:.2f} season + {wgt[1]:.2f} this")
    A = np.column_stack([cand["season"], cand["last 3"], np.ones(m.sum())])
    sh["ols season + last 3 + c"] = [float(v) for v in np.linalg.lstsq(A, y, rcond=None)[0]]
    log(f"   OLS share = {sh['ols season + last 3 + c'][0]:.2f} season + {sh['ols season + last 3 + c'][1]:.2f} last 3 + {sh['ols season + last 3 + c'][2]:.3f}"
        f"   (fallers n {int(fall.sum())}: season {cand['season'][fall].mean():.3f}, last 3 {cand['last 3'][fall].mean():.3f}, actual {y[fall].mean():.3f};"
        f" risers n {int(rise.sum())}: {cand['season'][rise].mean():.3f}, {cand['last 3'][rise].mean():.3f}, {y[rise].mean():.3f})")
    res["share"] = sh
    # 2. our residual by the size of the step
    log("2. our walk-forward residual (actual - median projection) by last-N minus season carry share")
    res["resid"] = {}
    for N in (2, 3, 4):
        d = L.cols[f"sp_d{N}"]
        for nm, mm in ((f"last {N}: -0.10 or lower", d <= -0.10), (f"last {N}: -0.10 to -0.05", (d > -0.10) & (d <= -0.05)),
                       (f"last {N}: within 0.05", (d > -0.05) & (d < 0.05)), (f"last {N}: +0.05 to +0.10", (d >= 0.05) & (d < 0.10)),
                       (f"last {N}: +0.10 or higher", d >= 0.10)):
            res["resid"][nm] = _resid(L, ok & mm)
            log("   " + _rl(nm, res["resid"][nm]))
    d1 = L.c.cols.col("depth1") == 1
    _, f3, r3 = trig_masks(L)
    for nm, mm in (("fallers, listed RB1", f3 & d1), ("fallers, not listed RB1", f3 & ~d1), ("risers, listed RB1", r3 & d1),
                   ("risers, not listed RB1", r3 & ~d1), ("fallers 2026", f3 & (D.season == P.CURRENT)),
                   ("risers 2026", r3 & (D.season == P.CURRENT)), ("all eligible RB", ok)):
        res["resid"][nm] = _resid(L, mm)
        log("   " + _rl(nm, res["resid"][nm]))
    # 3. how long it lasts: rows after the trigger first fires in a player-season
    log("3. games after the step first shows (first trigger row of a player-season = game 0)")
    res["lasts"] = {}
    for nm, tm in (("fallers", f3), ("risers", r3)):
        seq = defaultdict(list)
        for i in np.where((D.pos == "RB") & L.scored)[0]:
            seq[(L.key[i], int(D.season[i]))].append(i)
        buckets = defaultdict(list)
        for idx in seq.values():
            idx.sort(key=lambda i: D.week[i])
            first = next((j for j, i in enumerate(idx) if tm[i]), None)
            if first is None:
                continue
            for j in range(first, min(first + 5, len(idx))):
                buckets[j - first].append(idx[j])
        for k in sorted(buckets):
            mm = np.zeros(D.n, bool)
            mm[buckets[k]] = True
            r = _resid(L, mm)
            act = L.cols["sp_act"][mm]
            r["share_act"] = float(act[act >= 0].mean()) if (act >= 0).any() else None
            r["share_sea"], r["share_l3"] = float(L.cols["sp_sea"][mm].mean()), float(L.cols["sp_l3"][mm].mean())
            r["csh_model"] = float(L.c.cols.col("om_csh_c")[mm].mean())
            res["lasts"][f"{nm} +{k}"] = r
            log("   " + _rl(f"{nm} game +{k}", r) + f" | share: season {r['share_sea']:.2f} last3 {r['share_l3']:.2f} model {r['csh_model']:.2f} actual {r['share_act']:.2f}")
    # 4. red zone, and receivers
    log("4. red-zone carry share (last 4 minus season, shrunk), inside the 10, and target-share steps at WR/TE")
    res["other"] = {}
    okr = (D.pos == "RB") & (L.cols["sp_n"] >= 5) & (L.c.cols.col("om_back") == 0)
    for nm, mm in (("red zone l4 - season <= -0.08", okr & (L.cols["sp_rz_d"] <= -0.08)),
                   ("red zone l4 - season >= +0.08", okr & (L.cols["sp_rz_d"] >= 0.08)),
                   ("inside 10 l4 - season <= -0.08", okr & (L.cols["sp_i10_d"] <= -0.08)),
                   ("inside 10 l4 - season >= +0.08", okr & (L.cols["sp_i10_d"] >= 0.08)),
                   ("red zone share - carry share <= -0.08", okr & (L.cols["sp_rz_x"] <= -0.08)),
                   ("red zone share - carry share >= +0.08", okr & (L.cols["sp_rz_x"] >= 0.08))):
        res["other"][nm] = _resid(L, mm)
        log("   " + _rl(nm, res["other"][nm]))
    for p in ("WR", "TE"):
        okp = (D.pos == p) & (L.cols["sp_n"] >= 5) & (L.c.cols.col("om_back") == 0)
        for nm, mm in ((f"{p} target share l3 - season <= -0.05", okp & (L.cols["sp_t_d3"] <= -0.05)),
                       (f"{p} target share l3 - season >= +0.05", okp & (L.cols["sp_t_d3"] >= 0.05)), (f"all eligible {p}", okp)):
            res["other"][nm] = _resid(L, mm)
            log("   " + _rl(nm, res["other"][nm]))
    L.results["trigger"] = res


def judge(L, name, pred, pos="RB", target=None, sound=SOUND):
    import calibrate as C
    np, D = L.np, L.D
    tab = E.by_pos_season(D, L.a, pred, positions=(pos,))[pos]
    if target is None:
        _, f, r = trig_masks(L)
        target = f | r
    subs = {}
    _, f, r = trig_masks(L)
    for k, mm in (("target", target), ("fallers", f), ("risers", r)):
        c = C.compare(D, L.a, pred, L.scored & mm & (D.pos == pos))
        c["z"] = P._z(c)
        subs[k] = {kk: c.get(kk) for kk in ("n", "pct", "z", "gain")}
    sub = C.compare(D, L.a, pred, L.scored & target & (D.pos == pos))
    sub["z"] = P._z(sub)
    v = OM.adopt_verdict(tab["seasons"], sub, sound)
    pl = tab["pooled"]
    cur = tab["seasons"].get(P.CURRENT) or {}
    out = {"pooled_pct": pl.get("pct"), "z": pl.get("z"), "seasons": {int(Y): d.get("pct") for Y, d in tab["seasons"].items()},
           "wins_or_ties": v["wins_or_ties"], "cur_pct": cur.get("pct"), "cur_z": P._z(cur), "subs": subs,
           "two_se": not v["two_se"] if isinstance(v["two_se"], list) else None, "path": v["path"], "adopt": bool(v["adopt"]),
           "reasons": v["reasons"] or v["two_se"]}
    L.results.setdefault("tests", {})[name] = out
    pc = lambda x: f"{100 * (x or 0):+.2f}%"  # noqa: E731
    ss = " ".join(f"{100 * (x or 0):+.1f}" for x in out["seasons"].values())
    log(f"{name:36s} {pos} {pc(out['pooled_pct'])} z {out['z']} [{ss}] w/t {out['wins_or_ties']} | 2026 {pc(out['cur_pct'])} z {out['cur_z']} | "
        f"target n {subs['target']['n']} {pc(subs['target']['pct'])} z {subs['target']['z']} | fall {pc(subs['fallers']['pct'])} z {subs['fallers']['z']} "
        f"rise {pc(subs['risers']['pct'])} z {subs['risers']['z']} | {out['path'] or 'no'}")
    return out


CANDIDATES = [   # name, {pos: inputs}
    ("control", {}),
    ("d3: last 3 - season", {"RB": ["sp_d3"]}),
    ("d2: last 2 - season", {"RB": ["sp_d2"]}),
    ("d4: last 4 - season", {"RB": ["sp_d4"]}),
    ("ew2: half-life-2 share", {"RB": ["sp_ew2"]}),
    ("ew2 - season", {"RB": ["sp_ew2_d"]}),
    ("d3 fall / rise apart", {"RB": ["sp_d3_neg", "sp_d3_pos"]}),
    ("d3 x team RB carries", {"RB": ["sp_dx3"]}),
    ("snaps: last 3 - season", {"RB": ["sp_sn_d3"]}),
    ("rz: season + last 4 share", {"RB": ["sp_rz", "sp_rz4"]}),
    ("rz: last 4 - season", {"RB": ["sp_rz_d"]}),
    ("rz: share over carry share", {"RB": ["sp_rz_x"]}),
    ("rz: all three", {"RB": ["sp_rz", "sp_rz_d", "sp_rz_x"]}),
    ("i10: season + last 4 share", {"RB": ["sp_i10", "sp_i104"]}),
    ("i10: last 4 - season", {"RB": ["sp_i10_d"]}),
    ("i10: share over carry share", {"RB": ["sp_i10_x"]}),
    ("mate: teammate's d3", {"RB": ["sp_mate_d3"]}),
    ("d3 + mate + rz_d", {"RB": ["sp_d3", "sp_mate_d3", "sp_rz_d"]}),
    ("WR: target share l3 - season", {"WR": ["sp_t_d3"]}),
    ("TE: target share l3 - season", {"TE": ["sp_t_d3"]}),
]


def tests(L, only=None, save_dir=None):
    np = L.np
    import research_matchup as RM
    for name, extra in CANDIDATES:
        if only and not any(o in name for o in only) and name != "control":
            continue
        pos = next(iter(extra), "RB")
        pred = L.c.walk(RM.add_fn(extra), (pos,), override=L.base_ov)
        L.preds[name] = pred
        tgt = None
        if pos != "RB":
            tgt = (L.D.pos == pos) & (L.cols["sp_n"] >= 5) & (np.abs(L.cols["sp_t_d3"]) >= 0.05)
        judge(L, name, pred, pos, tgt)
    if not only or any("hl" in o for o in only):
        import own_model_exp as X
        for hl in (6, 3, 2):     # 6 = as is: the rebuilt fields must score exactly 0
            ov = X.refields(L.c.lab.R, USAGE_HL={**OM.USAGE_HL, "RB": hl})
            pred = L.c.walk(lambda p: OM.FEATURES[p], ("RB",), override={**L.base_ov, **ov})
            L.preds[f"usage hl {hl}"] = pred
            judge(L, f"shares: RB usage half-life {hl}" + (" (control)" if hl == 6 else ""), pred)
            if hl == 2:
                L.hl2 = ov
    if save_dir:
        np.savez_compressed(Path(save_dir) / "split_preds.npz", **{k.replace(" ", "_").replace(":", "").replace("/", "_"): v for k, v in L.preds.items()})


def example(L, team, season):
    """The team's backs' rows this season: the share inputs as the model read them each week."""
    np, D = L.np, L.D
    log(f"{team} backs {season}: the role inputs each week (point-in-time)")
    log("wk back                 n  season  last3  last4   ew2  om_csh_c  b_step  snap_jump  esh  rz_sea  rz_l4  proj  actual")
    rows = []
    for i in np.where((D.season == season) & (D.pos == "RB") & (L.c.team == team))[0]:
        if L.cols["sp_n"][i] < 1 or L.c.cols.col("om_csh_c")[i] < 0.15:
            continue
        r = {"week": int(D.week[i]), "name": D.rows[i].get("name"), "n": int(L.cols["sp_n"][i]),
             **{k: float(L.cols[k][i]) for k in ("sp_sea", "sp_l3", "sp_l4", "sp_ew2", "sp_rz", "sp_rz4", "sp_tcar")},
             **{k: float(L.c.cols.col(k)[i]) for k in ("om_csh_c", "om_b_step", "om_b_snap_jump", "om_rb_esh", "om_xcar_cq", "om_xtgt_cq", "om_shr")},
             "proj": float(L.a[i]), "actual": float(D.actual[i]) if D.graded[i] else None,
             "preds": {k: float(v[i]) for k, v in L.preds.items()}}
        rows.append(r)
    for r in sorted(rows, key=lambda r: (r["week"], -r["om_csh_c"])):
        act = f"{r['actual']:5.1f}" if r["actual"] is not None else "    -"
        log(f"{r['week']:2d} {r['name'][:20]:20s} {r['n']:2d}  {r['sp_sea']:.2f}   {r['sp_l3']:.2f}   {r['sp_l4']:.2f}  {r['sp_ew2']:.2f}   {r['om_csh_c']:.2f}    "
            f"{r['om_b_step']:+.2f}    {r['om_b_snap_jump']:+.2f}   {r['om_rb_esh']:.2f}   {r['sp_rz']:.2f}   {r['sp_rz4']:.2f} {r['proj']:5.1f}  {act}")
    L.results["example"] = rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("facts", "trigger", "test", "all"))
    ap.add_argument("--team", default=None)
    ap.add_argument("--season", type=int, default=P.CURRENT)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--zone-cache", default=None, help="directory for the play-by-play zone cache")
    a = ap.parse_args()
    if a.cmd == "facts":
        f = facts(a.team, a.season)
        print_facts(f)
        return
    zdir = Path(a.zone_cache) if a.zone_cache else None
    ctx = Lab(zdir)
    if a.cmd in ("trigger", "all"):
        trigger(ctx)
    if a.cmd in ("test", "all"):
        tests(ctx, a.only, zdir)
    if a.team:
        proj = {(ctx.key[i], int(ctx.D.week[i])): (float(ctx.a[i]), float("nan")) for i in range(ctx.D.n)
                if ctx.D.season[i] == a.season and ctx.D.pos[i] == "RB" and ctx.a[i] == ctx.a[i]}
        f = facts(a.team, a.season, proj)
        print_facts(f)
        ctx.results["facts"] = f
        example(ctx, a.team, a.season)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.update(ctx.results)
    OUT.write_text(json.dumps(E._clean(old), indent=1))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
