"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Research Dec 2026: RB on our own model (BACKLOG section 3). Offline; numpy.
Writes reports/research_rb_2026_12.json.

    python scripts/research_rb.py [--only decomp offsets ... round2 k] [--after]

RB is the one position where own_model (no Sleeper input) trails the Sleeper-input matrix: -1.13%
pooled 2021-26 after the 1 Dec news inputs. Backs not listed RB1 on the depth chart are about -2.8%
(more than the whole gap); listed RB1s are +0.3%.

Every test is own_model walked rolling origin 2021-26 (each week fitted only on earlier weeks)
against own_model as is, on identical graded rows, paired and clustered by team-game, seasons
pooled at equal weight; the verdict is own_model.adopt_verdict (the 2-SE path, or the
sound-and-not-harmful path) with the rows the change targets. The no-change control must score
exactly 0 +- 0.

Families:
  decomp     where the backup error sits (no fitting): own and the live designs against the actual
             points, by role (change of pace, goal line, pass down, handcuff), RB1's status this week
             and whether he played (ex post), game script (spread; final margin ex post), last game's
             snaps, the team's and the head coach's RB1 share; bias vs ranking (an ex-post level fix
             per slice, rank correlation within slices).
  offsets    median offsets by role: calibration tiers (own_model_eval.fit_np calib_tier) and an
             out-of-sample offset layer (median residual of earlier weeks' walk-forward projections)
  status     RB1's report this week (Questionable, limited, Doubtful) x the backup's share
  spikes     last game's snap jump and opportunity jump (spikes.py's signal) for backs
  vol        carry-share volatility over the last 6 games
  committee  the team's and the head coach's RB1 share (point-in-time, 2020+)
  passdown   pass-down role: targets per carry, RB-target share, third-down touches (play by play)
  split      separate fits for listed RB1s and the other backs; full interaction with non-RB1
  twostage   P(meaningful role) x points given the role
  ecr        the experts' view of the backfield: his share of the team backs' 1/weekly rank, the gap to
             the top-ranked teammate, the RB1's weekly vs rest-of-season rank (NEEDS, as the ranks)
  spikes2    the snap/opportunity jumps with returners left out (their last game is before the absence)
  combo      the best of ecr and spikes together
  round2     every other candidate on top of the chosen pair (expert share + snap jump)
  k          K: quick checks from the same machinery
--after: run once the pair is in own_model.FEATURES (decomposition and the gap to the matrix, keyed _after).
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

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import research_matchup as RM  # noqa: E402
import research_news as RN  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_rb_2026_12.json"
log = RM.log
RB = ("RB",)


# ---------------------------------------------------------------------------
# Context and RB columns (point-in-time unless marked ex post)
# ---------------------------------------------------------------------------
class RCtx(RN.NCtx):
    def __init__(self):
        super().__init__()
        t = time.time()
        self.rb = rb_columns(self)
        log(f"RB columns ({time.time() - t:.0f}s)")


def _games_csv():
    with (CACHE / "games.csv").open(newline="") as fh:
        return [g for g in csv.DictReader(fh) if g["game_type"] == "REG" and int(g["season"]) >= 2019]


def coach_rb1(hist, games) -> dict:
    """{(team, s, w): (coach's RB1 carry share over his earlier games (any team, 2020+), games)}.
    RB1 share of a game: the top back's carries / the team's RB carries."""
    top = {}
    for (team, s, w), tw in hist.team_week.items():
        if tw.get("rb_car", 0) >= 8:
            top[(team, s, w)] = None
    best = defaultdict(float)
    for g, gl in hist.games.items():
        for (s, w), x in gl:
            if x["pos"] == "RB" and (x["team"], s, w) in top:
                best[(x["team"], s, w)] = max(best[(x["team"], s, w)], x["car"])
    share = {k: best[k] / hist.team_week[k]["rb_car"] for k in top}
    coach = {}
    for g in games:
        s, w = int(g["season"]), int(g["week"])
        coach[(g["home_team"], s, w)] = g.get("home_coach")
        coach[(g["away_team"], s, w)] = g.get("away_coach")
    by_coach = defaultdict(list)   # coach -> [((s, w), share)]
    by_team = defaultdict(list)
    for k, v in share.items():
        team, s, w = k
        if coach.get(k):
            by_coach[coach[k]].append(((s, w), v))
        by_team[team].append(((s, w), v))
    for v in list(by_coach.values()) + list(by_team.values()):
        v.sort()
    return {"share": share, "coach": coach, "by_coach": by_coach, "by_team": by_team}


def _prior_mean(xs, s, w, n=34, prev_w=1.0, k=8.0, prior=0.62):
    """Shrunk mean of the last n entries strictly before (s, w)."""
    past = [v for (ks, kw), v in xs if (ks, kw) < (s, w)][-n:]
    if not past:
        return prior, 0
    return (sum(past) + k * prior) / (len(past) + k), len(past)


def third_down_touches(seasons=range(2020, P.CURRENT + 1)) -> dict:
    """{(gsis, s, w): [third/fourth-down touches (rushes + targets), two-minute touches, all touches]}
    from nflverse play by play (cached per season in .cache/rb_down_{s}.json)."""
    out = {}
    for s in seasons:
        path = CACHE / f"rb_down_{s}.json"
        if not path.exists():
            src = CACHE / "pbp_raw" / f"play_by_play_{s}.csv.gz"
            if not src.exists():
                continue
            agg = defaultdict(lambda: [0, 0, 0])
            with gzip.open(src, "rt", newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get("season_type") != "REG" or r.get("play_type") not in ("run", "pass"):
                        continue
                    g = r.get("rusher_player_id") or r.get("receiver_player_id")
                    if not g or g == "NA":
                        continue
                    k = f"{g}|{r['week']}"
                    a = agg[k]
                    a[2] += 1
                    if r.get("down") in ("3", "4", "3.0", "4.0"):
                        a[0] += 1
                    try:
                        if float(r.get("half_seconds_remaining") or 999) <= 120:
                            a[1] += 1
                    except ValueError:
                        pass
            path.write_text(json.dumps(agg))
        for k, v in json.loads(path.read_text()).items():
            g, w = k.split("|")
            out[(g, s, int(w))] = v
    return out


def rb_columns(ctx) -> dict:
    """Per row (RB rows; 0 elsewhere):
      team-week RB1 (listed depth 1, else the top carry share expected to play): his index, status
      roles from his last 6 games (this season; last season fills): carry share, RB-target share,
        targets per opportunity, carry-share volatility, goal-line share among the backs expected to play
      last game's snaps and the jump over the 3 before, opportunities and the jump
      the team's and the head coach's RB1 share before this week
      third-down touches share; spread from the schedule (team favoured by +x), final margin (ex post)."""
    D, cols, nc, hist = ctx.D, ctx.cols, ctx.cols_news, ctx.hist
    n = D.n
    z = lambda: np.zeros(n)  # noqa: E731
    out = {k: z() for k in ("rb_csh6", "rb_rtsh6", "rb_tpo", "rb_cvol", "rb_snap_l", "rb_snap_jump", "rb_opp_l",
                            "rb_opp_jump", "rb_team1", "rb_coach1", "rb_coach_n", "rb_3d", "rb_2m", "rb_fav",
                            "rb_margin", "rb_g6", "rb_glsh", "rb_is1", "rb1_q", "rb1_lim", "rb1_dbt", "rb1_out",
                            "rb1_pp", "rb1_played", "rb1_csh", "rb_snap_l2")}
    out["rb1_idx"] = np.full(n, -1)
    games = _games_csv()
    gm = {}
    for g in games:
        s, w = int(g["season"]), int(g["week"])
        try:
            sp = float(g["spread_line"]) if g.get("spread_line") not in ("", "NA", None) else 0.0
        except ValueError:
            sp = 0.0
        hs, as_ = g.get("home_score"), g.get("away_score")
        mg = (float(hs) - float(as_)) if hs not in ("", "NA", None) and as_ not in ("", "NA", None) else 0.0
        gm[(g["home_team"], s, w)] = (sp, mg)
        gm[(g["away_team"], s, w)] = (-sp, -mg)
    cr = coach_rb1(hist, games)
    td = third_down_touches()
    pp = np.array([r.get("p_play") if r.get("p_play") is not None else 1.0 for r in D.rows], float)
    gl = cols.col("gl")
    dr = np.array([r.get("depth_rank") if r.get("depth_rank") is not None else 99 for r in D.rows], float)
    csh = cols.col("om_csh_c")
    groups = defaultdict(list)
    for i in np.where(D.pos == "RB")[0]:
        groups[(int(D.season[i]), int(D.week[i]), ctx.team[i])].append(i)
    for (s, w, team), idx in groups.items():
        listed = [i for i in idx if dr[i] == 1]
        cand = listed or [i for i in idx if pp[i] >= 0.5] or idx
        one = max(cand, key=lambda i: (csh[i], -dr[i]))
        tgl = sum(gl[i] * pp[i] for i in idx)
        t1, _ = _prior_mean(cr["by_team"].get(team, []), s, w)
        c = cr["coach"].get((team, s, w))
        c1, cn = _prior_mean(cr["by_coach"].get(c, []), s, w) if c else (0.62, 0)
        sp, mg = gm.get((team, s, w), (0.0, 0.0))
        for i in idx:
            out["rb1_idx"][i] = one
            out["rb_is1"][i] = float(i == one)
            out["rb1_q"][i] = nc["nw_q"][one]
            out["rb1_lim"][i] = nc["nw_lim"][one]
            st = D.rows[one].get("status") or ""
            out["rb1_dbt"][i] = float(str(st).lower().startswith("doubt"))
            out["rb1_pp"][i] = pp[one]
            out["rb1_played"][i] = float(bool(D.rows[one].get("played")))
            out["rb1_csh"][i] = csh[one]
            out["rb_glsh"][i] = gl[i] * pp[i] / tgl if tgl > 0 else 0.0
            out["rb_team1"][i], out["rb_coach1"][i], out["rb_coach_n"][i] = t1, c1, cn
            out["rb_fav"][i], out["rb_margin"][i] = sp, mg
    for i in np.where(D.pos == "RB")[0]:
        g, s, w, team = ctx.lab.key[i], int(D.season[i]), int(D.week[i]), ctx.team[i]
        past = [(k, x) for k, x in hist.before(g, s, w) if k[0] >= s - 1] if g else []
        if not past:
            continue
        cur = [(k, x) for k, x in past if k[0] == s][-6:]
        win = cur if len(cur) >= 4 else past[-6:]
        shs, rts, car, tgt = [], [], 0.0, 0.0
        for (ks, kw), x in win:
            tw = hist.team_week.get((x["team"], ks, kw), {})
            if tw.get("rb_car", 0) > 0:
                shs.append(x["car"] / tw["rb_car"])
            if tw.get("tgt_RB", 0) > 0:
                rts.append(x["tgt"] / tw["tgt_RB"])
            car += x["car"]; tgt += x["tgt"]
        out["rb_g6"][i] = len(win)
        out["rb_csh6"][i] = statistics.mean(shs) if shs else 0.0
        out["rb_rtsh6"][i] = statistics.mean(rts) if rts else 0.0
        out["rb_tpo"][i] = tgt / (car + tgt) if car + tgt > 0 else 0.0
        out["rb_cvol"][i] = statistics.pstdev(shs) if len(shs) >= 3 else 0.0
        (ls, lw), last = past[-1]
        snaps = [hist.extra.get((g, k[0], k[1]), {}).get("snap") for k, _ in past[-4:]]
        sl = snaps[-1]
        prior = [x for x in snaps[:-1] if x is not None]
        out["rb_snap_l"][i] = sl if sl is not None else 0.0
        out["rb_snap_l2"][i] = statistics.mean([x for x in snaps[-2:] if x is not None] or [0.0])
        out["rb_snap_jump"][i] = (sl - statistics.mean(prior)) if (sl is not None and prior) else 0.0
        opps = [x["car"] + x["tgt"] for _, x in past[-4:]]
        out["rb_opp_l"][i] = opps[-1]
        out["rb_opp_jump"][i] = opps[-1] - statistics.mean(opps[:-1]) if len(opps) >= 2 else 0.0
        t3 = [td.get((g, k[0], k[1])) for k, _ in win]
        t3 = [x for x in t3 if x]
        tot = sum(x[2] for x in t3)
        out["rb_3d"][i] = sum(x[0] for x in t3) / tot if tot else 0.0
        out["rb_2m"][i] = sum(x[1] for x in t3) / tot if tot else 0.0
    return out


def roles(ctx) -> dict:
    """Mutually exclusive roles of backs not listed/identified as RB1 (from the last 6 games)."""
    rb = ctx.rb
    D = ctx.D
    is_rb = D.pos == "RB"
    non1 = is_rb & (rb["rb_is1"] == 0)
    cs, rt, glsh, tpo = rb["rb_csh6"], rb["rb_rtsh6"], rb["rb_glsh"], rb["rb_tpo"]
    out = {}
    hand = non1 & (cs < 0.15) & (rt < 0.2)
    pdown = non1 & ~hand & (tpo >= 0.30) & (rt >= cs)
    goal = non1 & ~hand & ~pdown & (glsh >= 0.35)
    split = non1 & ~hand & ~pdown & ~goal & (cs >= 0.35)
    cop = non1 & ~hand & ~pdown & ~goal & ~split
    out["handcuff (carry share < 15%, RB targets < 20%)"] = hand
    out["pass down (30%+ targets of his touches)"] = pdown
    out["goal line (35%+ of goal-line touches)"] = goal
    out["split (35%+ of carries)"] = split
    out["change of pace (the rest)"] = cop
    return out


# ---------------------------------------------------------------------------
# 1. Decomposition
# ---------------------------------------------------------------------------
def _slice_stats(ctx, live, mm):
    D, a = ctx.D, ctx.a
    act, o, lv = D.actual[mm], a[mm], live[mm]
    per = C.by_season(D, live, a, mm, E.TARGETS)
    pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
    eo, el = act - o, act - lv
    # level fix ceiling: the slice's own median residual added (ex post, in sample)
    fo = np.abs(eo - np.median(eo)).mean()
    fl = np.abs(el - np.median(el)).mean()

    def rho(x, y):
        if len(x) < 10:
            return None
        rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
        return round(float(np.corrcoef(rx, ry)[0, 1]), 3)
    return {"n": int(mm.sum()), "actual": round(float(act.mean()), 2), "actual_med": round(float(np.median(act)), 2),
            "own": round(float(o.mean()), 2), "live": round(float(lv.mean()), 2),
            "bias_own": round(float(np.median(eo)), 2), "bias_live": round(float(np.median(el)), 2),
            "under_own": round(float(np.mean(act < o)), 3), "under_live": round(float(np.mean(act < lv)), 3),
            "mae_own": round(float(np.abs(eo).mean()), 3), "mae_live": round(float(np.abs(el).mean()), 3),
            "mae_own_levelfix": round(float(fo), 3), "mae_live_levelfix": round(float(fl), 3),
            "rho_own": rho(o, act), "rho_live": rho(lv, act),
            "own_vs_live_pct": pl["pct"], "z": pl["z"], "gain": pl["gain"]}


def fam_decomp(ctx, quick=False):
    D, rb = ctx.D, ctx.rb
    live = ctx.live_pred()
    m0 = ctx.scored & (D.pos == "RB") & ~np.isnan(live)
    d1 = ctx.cols.col("depth1") == 1
    non1 = rb["rb_is1"] == 0
    sl = {"all RB": np.ones(D.n, bool), "listed RB1": d1, "not listed RB1": ~d1,
          "RB1 (listed or top share)": ~non1, "not RB1 (listed or top share)": non1}
    for k, v in roles(ctx).items():
        sl["role: " + k] = v
    sl.update({
        "non-RB1, RB1 no listing": non1 & (rb["rb1_q"] == 0) & (rb["rb1_lim"] == 0) & (rb["rb1_pp"] >= 0.9),
        "non-RB1, RB1 Questionable or limited": non1 & ((rb["rb1_q"] == 1) | (rb["rb1_lim"] == 1)),
        "non-RB1, RB1 p_play < 0.9": non1 & (rb["rb1_pp"] < 0.9),
        "non-RB1, RB1 played (ex post)": non1 & (rb["rb1_played"] == 1),
        "non-RB1, RB1 didn't play (ex post)": non1 & (rb["rb1_played"] == 0),
        "non-RB1, RB1 Q and didn't play (ex post)": non1 & ((rb["rb1_q"] == 1) | (rb["rb1_lim"] == 1)) & (rb["rb1_played"] == 0),
        "non-RB1, RB1 Q and played (ex post)": non1 & ((rb["rb1_q"] == 1) | (rb["rb1_lim"] == 1)) & (rb["rb1_played"] == 1),
        "non-RB1, favoured by 7+": non1 & (rb["rb_fav"] >= 7), "non-RB1, favoured 3-7": non1 & (rb["rb_fav"] >= 3) & (rb["rb_fav"] < 7),
        "non-RB1, within 3": non1 & (np.abs(rb["rb_fav"]) < 3), "non-RB1, underdog 3+": non1 & (rb["rb_fav"] <= -3),
        "non-RB1, won by 14+ (ex post)": non1 & (rb["rb_margin"] >= 14), "non-RB1, lost by 14+ (ex post)": non1 & (rb["rb_margin"] <= -14),
        "non-RB1, within 13 (ex post)": non1 & (np.abs(rb["rb_margin"]) < 14),
        "non-RB1, last game snaps < 20%": non1 & (rb["rb_snap_l"] < 0.2),
        "non-RB1, last game snaps 20-40%": non1 & (rb["rb_snap_l"] >= 0.2) & (rb["rb_snap_l"] < 0.4),
        "non-RB1, last game snaps 40%+": non1 & (rb["rb_snap_l"] >= 0.4),
        "non-RB1, snap jump +15 pts last game": non1 & (rb["rb_snap_jump"] >= 0.15),
        "non-RB1, snap drop 15 pts last game": non1 & (rb["rb_snap_jump"] <= -0.15),
        "non-RB1, coach RB1 share 70%+": non1 & (rb["rb_coach1"] >= 0.70),
        "non-RB1, coach RB1 share < 60%": non1 & (rb["rb_coach1"] < 0.60),
        "non-RB1, team RB1 share 70%+": non1 & (rb["rb_team1"] >= 0.70),
        "non-RB1, team RB1 share < 60%": non1 & (rb["rb_team1"] < 0.60),
        "non-RB1, carry-share volatility 0.12+": non1 & (rb["rb_cvol"] >= 0.12),
        "non-RB1, carry-share volatility < 0.06": non1 & (rb["rb_cvol"] < 0.06) & (rb["rb_g6"] >= 3),
        "non-RB1, returner": non1 & (ctx.cols.col("om_back") == 1),
        "non-RB1, own < 4": non1 & (ctx.a < 4), "non-RB1, own 4-8": non1 & (ctx.a >= 4) & (ctx.a < 8),
        "non-RB1, own 8+": non1 & (ctx.a >= 8),
        "non-RB1, no expert rank": non1 & (ctx.cols.col("ecr_wk_na") == 1),
        "non-RB1, rookie": non1 & (ctx.cols.col("om_rookie") == 1),
        "non-RB1, under 3 games in window": non1 & (rb["rb_g6"] < 3),
    })
    tot = None
    out = {}
    for name, k in sl.items():
        mm = m0 & k
        if mm.sum() < 40:
            continue
        st = _slice_stats(ctx, live, mm)
        if name == "all RB":
            tot = st["gain"] * st["n"]
        st["share_of_gap"] = round(st["gain"] * st["n"] / tot, 3) if tot else None
        out[name] = st
        log(f"  {name:44s} n {st['n']:5d} act {st['actual']:5.2f} own {st['own']:5.2f} live {st['live']:5.2f} "
            f"bias o/l {st['bias_own']:+.2f}/{st['bias_live']:+.2f} under {st['under_own']:.2f}/{st['under_live']:.2f} "
            f"mae {st['mae_own']:.2f}/{st['mae_live']:.2f} fix {st['mae_own_levelfix']:.2f}/{st['mae_live_levelfix']:.2f} "
            f"rho {st['rho_own']}/{st['rho_live']} own-live {100 * (st['own_vs_live_pct'] or 0):+.1f}% z {st['z']} "
            f"share {st['share_of_gap']}")
    ctx.results["decomp" + ctx.tag] = out
    # level vs ranking for the backs: the ex-post best constant offset by role closes how much?
    non = m0 & non1
    a, act = ctx.a, D.actual
    base_mae = np.abs(act[non] - a[non]).mean()
    adj = a.copy()
    for k in roles(ctx).values():
        mm = non & k
        if mm.sum():
            adj[mm] = np.maximum(a[mm] + np.median(act[mm] - a[mm]), 0)
    lvl_mae = np.abs(act[non] - adj[non]).mean()
    live_mae = np.abs(act[non] - live[non]).mean()
    ctx.results["decomp_level_vs_rank" + ctx.tag] = {
        "non_rb1_mae_own": round(float(base_mae), 3), "non_rb1_mae_live": round(float(live_mae), 3),
        "own_with_ex_post_role_offsets": round(float(lvl_mae), 3),
        "gap_closed_by_level": round(float((base_mae - lvl_mae) / (base_mae - live_mae)), 3) if base_mae != live_mae else None}
    log(f"  level vs rank (non-RB1): own {base_mae:.3f} live {live_mae:.3f} own + ex-post role offsets {lvl_mae:.3f}")
    # bias by own projection bin, non-RB1
    bins = []
    for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 8), (8, 11), (11, 99)):
        mm = non & (a >= lo) & (a < hi)
        if mm.sum() >= 40:
            st = _slice_stats(ctx, live, mm)
            bins.append({"bin": f"{lo}-{hi}", **{k: st[k] for k in ("n", "actual", "actual_med", "own", "live", "bias_own",
                                                                       "bias_live", "under_own", "under_live",
                                                                       "own_vs_live_pct", "z")}})
            log(f"  non-RB1 own {lo}-{hi}: n {st['n']} act med {st['actual_med']} own {st['own']} live {st['live']} "
                f"under {st['under_own']}/{st['under_live']} own-live {100 * (st['own_vs_live_pct'] or 0):+.1f}% z {st['z']}")
    ctx.results["decomp_bins" + ctx.tag] = bins


# ---------------------------------------------------------------------------
# helpers for candidates
# ---------------------------------------------------------------------------
def non1_mask(ctx):
    return (ctx.D.pos == "RB") & (ctx.rb["rb_is1"] == 0)


def run(ctx, name, extra, sound=None, target=None, override=None, opts=None, pred=None):
    """extra: inputs added at RB; override: columns; pred: a ready prediction (layers)."""
    if pred is None:
        ov = {**ctx.cols_news, **ctx.rb}
        if override:
            ov.update(override)
        pred = ctx.walk(RM.add_fn({"RB": extra}), RB, override=ov, opts=opts)
    tgt = target if target is not None else non1_mask(ctx)
    res = ctx.judge(name, pred, RB, sound=sound, target=tgt)
    sub = {}
    D = ctx.D
    for sname, mask in subsets(ctx).items():
        mm = ctx.scored & mask & (D.pos == "RB")
        if mm.sum() >= 30:
            c = C.compare(D, ctx.a, pred, mm)
            sub[sname] = {"n": int(mm.sum()), "pct": c.get("pct"), "z": P._z(c)}
    ctx.results.setdefault("_subsets", {})[name] = sub
    ctx.results.setdefault("_weeks", {})[name] = weeks(ctx, pred)
    ctx.results.setdefault("_vs_live", {})[name] = vs_live(ctx, pred)
    log("    subsets: " + "; ".join(f"{k} {100 * (v['pct'] or 0):+.1f}% (z {v['z']})" for k, v in sub.items()))
    log(f"    vs live: {ctx.results['_vs_live'][name]}")
    return pred, res


def subsets(ctx):
    rb = ctx.rb
    d1 = ctx.cols.col("depth1") == 1
    non1 = rb["rb_is1"] == 0
    out = {"listed RB1": d1, "not listed RB1": ~d1, "non-RB1": non1, "returner": ctx.cols.col("om_back") == 1,
           "RB1 Q/limited": non1 & ((rb["rb1_q"] == 1) | (rb["rb1_lim"] == 1)),
           "teammate out": ctx.lab.ev["teammate_out"]}
    for k, v in roles(ctx).items():
        out[k.split(" (")[0]] = v
    return out


def weeks(ctx, pred, season=P.CURRENT):
    D = ctx.D
    out = {}
    for w in sorted(set(D.week[ctx.scored & (D.season == season)].tolist())):
        mm = ctx.scored & (D.season == season) & (D.week == w) & (D.pos == "RB")
        if mm.sum() >= 10:
            c = C.compare(D, ctx.a, pred, mm)
            out[int(w)] = round(c.get("gain") or 0.0, 4)
    return out


def vs_live(ctx, pred):
    """RB: the variant against the live designs (+ = ours better), pooled and 2026, and on non-RB1."""
    D = ctx.D
    live = ctx.live_pred()
    out = {}
    for label, k in (("all", np.ones(D.n, bool)), ("not listed RB1", ctx.cols.col("depth1") == 0)):
        mm = ctx.scored & (D.pos == "RB") & ~np.isnan(live) & ~np.isnan(pred) & k
        per = C.by_season(D, live, pred, mm, E.TARGETS)
        pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
        cur = per.get(P.CURRENT) or {}
        out[label] = {"pct": pl["pct"], "z": pl["z"], "cur_pct": cur.get("pct"), "cur_z": P._z(cur)}
    return out


def oos_offset_layer(ctx, pred, tier, min_n=40, back=1):
    """pred + the median out-of-sample residual of earlier weeks' rows in the same tier (and
    projection bin when there are enough), seasons >= s - back. tier: int array (-1 = no layer)."""
    D = ctx.D
    out = pred.copy()
    res = D.actual - pred
    ok = ctx.scored & (D.pos == "RB") & ~np.isnan(pred)
    for s in E.TARGETS:
        for w in sorted(set(D.week[ok & (D.season == s)].tolist())):
            test = ok & (D.season == s) & (D.week == w)
            train = ok & (D.season >= s - back) & ((D.season < s) | (D.week < w))
            for t in np.unique(tier[test]):
                if t < 0:
                    continue
                tr = train & (tier == t)
                if tr.sum() < min_n:
                    continue
                k = test & (tier == t)
                out[k] = np.maximum(pred[k] + np.median(res[tr]), 0.0)
    return out


# ---------------------------------------------------------------------------
# 2. Candidates
# ---------------------------------------------------------------------------
SOUND_ROLE = ("a back's outcome distribution depends on his role: a handcuff mostly scores near zero unless the "
              "RB1 sits, a pass-down back has a floor from receptions; one median offset per projection bin mixes them")


def role_tier(ctx):
    D = ctx.D
    t = np.full(D.n, -1)
    t[(D.pos == "RB") & (ctx.rb["rb_is1"] == 1)] = 0
    for j, k in enumerate(roles(ctx).values()):
        t[k] = j + 1
    return t


def fam_offsets(ctx, quick=False):
    D = ctx.D
    non1 = non1_mask(ctx).astype(float)
    ov = {"rb_non1": non1}
    run(ctx, "offsets: calib tier non-RB1", [], SOUND_ROLE, override=ov, opts={"calib_tier": "rb_non1"})
    nd1 = (ctx.cols.col("depth1") == 0).astype(float)
    run(ctx, "offsets: calib tier not listed RB1", [], SOUND_ROLE, override={"rb_nd1": nd1}, opts={"calib_tier": "rb_nd1"})
    for back in (1, 2):
        t = role_tier(ctx)
        pred = oos_offset_layer(ctx, ctx.a, t, back=back)
        run(ctx, f"offsets: OOS layer by role (back {back})", [], SOUND_ROLE, pred=pred)
    t = np.where(D.pos == "RB", (ctx.rb["rb_is1"] == 0).astype(int), -1)
    pred = oos_offset_layer(ctx, ctx.a, t)
    run(ctx, "offsets: OOS layer RB1 / non-RB1", [], SOUND_ROLE, pred=pred)
    # role flags as inputs
    rl = roles(ctx)
    flags = {f"rb_role{j}": v.astype(float) for j, v in enumerate(rl.values())}
    run(ctx, "offsets: role flags as inputs", list(flags), SOUND_ROLE, override=flags)


SOUND_STATUS = ("a backup's workload depends on whether the RB1 plays and how much: an RB1 listed Questionable or "
                "limited plays less or not at all, and the backup's carries rise")


def fam_status(ctx, quick=False):
    rb = ctx.rb
    non1 = non1_mask(ctx).astype(float)
    q = ((rb["rb1_q"] == 1) | (rb["rb1_lim"] == 1)).astype(float) * non1
    miss = (1 - rb["rb1_pp"]) * non1
    ov = {"rb_s_q": q, "rb_s_qx": q * rb["rb_csh6"], "rb_s_miss": miss, "rb_s_missx": miss * rb["rb_csh6"],
          "rb_s_missx1": miss * rb["rb1_csh"]}
    tgt = (q == 1) | (miss > 0.1)
    sets = {"status: RB1 Q/limited": ["rb_s_q"], "status: RB1 Q x share": ["rb_s_q", "rb_s_qx"],
            "status: RB1 miss chance": ["rb_s_miss"], "status: miss x share": ["rb_s_miss", "rb_s_missx"],
            "status: miss x RB1 share": ["rb_s_miss", "rb_s_missx1"],
            "status: all": list(ov)}
    for name, names in sets.items():
        run(ctx, name, names, SOUND_STATUS, target=tgt, override=ov)


SOUND_SPIKE = "a back whose snaps jumped last game has a bigger role now (spikes.py: role changes persist)"


def fam_spikes(ctx, quick=False):
    rb = ctx.rb
    ov = {"rb_snap_l": rb["rb_snap_l"], "rb_snap_jump": rb["rb_snap_jump"], "rb_opp_jump": rb["rb_opp_jump"],
          "rb_snap_l2": rb["rb_snap_l2"], "rb_snap_jump_n1": rb["rb_snap_jump"] * non1_mask(ctx)}
    tgt = np.abs(rb["rb_snap_jump"]) >= 0.15
    for name, names in {"spikes: last snaps": ["rb_snap_l"], "spikes: snap jump": ["rb_snap_jump"],
                        "spikes: snap + opp jump": ["rb_snap_jump", "rb_opp_jump"],
                        "spikes: last-2 snaps": ["rb_snap_l2"], "spikes: snap jump non-RB1": ["rb_snap_jump_n1"],
                        "spikes: all": list(ov)}.items():
        run(ctx, name, names, SOUND_SPIKE, target=tgt, override=ov)


def fam_spikes2(ctx, quick=False):
    """Round 2: a returner's last game is before his absence (often the game he got hurt in), so it
    isn't his current role: the jump inputs are 0 for returners. With the third-down share too."""
    rb = ctx.rb
    nb = (ctx.cols.col("om_back") == 0).astype(float)
    ov = {"rb_snap_jump_nb": rb["rb_snap_jump"] * nb, "rb_opp_jump_nb": rb["rb_opp_jump"] * nb,
          "rb_snap_l_nb": rb["rb_snap_l"] * nb + ctx.cols.col("snap4") * (1 - nb), "rb_3d": rb["rb_3d"]}
    tgt = (np.abs(rb["rb_snap_jump"]) >= 0.15) & (nb == 1)
    sets = {"spikes2: jumps, not returners": ["rb_snap_jump_nb", "rb_opp_jump_nb"],
            "spikes2: jumps + last snaps, not returners": ["rb_snap_jump_nb", "rb_opp_jump_nb", "rb_snap_l_nb"],
            "spikes2: jumps (not returners) + third down": ["rb_snap_jump_nb", "rb_opp_jump_nb", "rb_3d"],
            "spikes2: snap jump only, not returners": ["rb_snap_jump_nb"]}
    for name, names in sets.items():
        run(ctx, name, names, SOUND_SPIKE, target=tgt, override=ov)


def fam_vol(ctx, quick=False):
    rb = ctx.rb
    ov = {"rb_cvol": rb["rb_cvol"], "rb_cvol_n1": rb["rb_cvol"] * non1_mask(ctx)}
    run(ctx, "vol: carry-share volatility", ["rb_cvol"], "an unstable carry share is a less certain role",
        target=rb["rb_cvol"] >= 0.12, override=ov)
    run(ctx, "vol: volatility non-RB1", ["rb_cvol_n1"], "an unstable carry share is a less certain role",
        target=rb["rb_cvol"] >= 0.12, override=ov)


SOUND_COMM = ("a head coach's RB1 share is a scheme habit (2020+): under a bell-cow coach the backup gets little, "
              "under a committee coach he gets a steady share")


def fam_committee(ctx, quick=False):
    rb = ctx.rb
    non1 = non1_mask(ctx)
    is1 = ~non1 & (ctx.D.pos == "RB")
    ov = {"rb_team1": rb["rb_team1"], "rb_coach1": rb["rb_coach1"],
          "rb_coach1_n1": rb["rb_coach1"] * non1, "rb_coach1_1": rb["rb_coach1"] * is1,
          "rb_team1_n1": rb["rb_team1"] * non1}
    for name, names in {"committee: team RB1 share": ["rb_team1"], "committee: coach RB1 share": ["rb_coach1"],
                        "committee: coach x role": ["rb_coach1_n1", "rb_coach1_1"],
                        "committee: team x non-RB1": ["rb_team1_n1"],
                        "committee: team + coach": ["rb_team1", "rb_coach1"]}.items():
        run(ctx, name, names, SOUND_COMM, override=ov)


SOUND_PD = "a pass-down back's targets are a separate, steadier role than his carries (PPR)"


def fam_passdown(ctx, quick=False):
    rb = ctx.rb
    ov = {k: rb[k] for k in ("rb_tpo", "rb_rtsh6", "rb_3d", "rb_2m")}
    ov["rb_3d_n1"] = rb["rb_3d"] * non1_mask(ctx)
    tgt = roles(ctx)["pass down (30%+ targets of his touches)"]
    for name, names in {"passdown: targets per touch": ["rb_tpo"], "passdown: RB-target share": ["rb_rtsh6"],
                        "passdown: third-down share": ["rb_3d"], "passdown: two-minute share": ["rb_2m"],
                        "passdown: third-down non-RB1": ["rb_3d_n1"],
                        "passdown: all": ["rb_tpo", "rb_rtsh6", "rb_3d", "rb_2m"]}.items():
        run(ctx, name, names, SOUND_PD, target=tgt, override=ov)


def walk_split(ctx, groups, names_fn=None, override=None):
    """own_model walked with a separate fit per group of RB rows (each group a boolean mask)."""
    D = ctx.D
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = ctx.cols.D, ctx.cols.clean, dict(ctx.cols.cache)
    cols.cache.update({**ctx.cols_news, **ctx.rb, **(override or {})})
    fn = names_fn or (lambda p: OM.FEATURES[p])
    out = ctx.a.copy()
    names = fn("RB")
    need = [n for n in names if n in OM.NEEDS]
    have = cols.present(need)
    for s in E.TARGETS:
        for w in C.proto_weeks(s):
            test_all = D.graded & (D.season == s) & (D.week == w) & (D.pos == "RB")
            if not test_all.any():
                continue
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for gmask in groups:
                test = test_all & gmask
                if not test.any():
                    continue
                m = E.fit_np(D, cols, train & have & gmask, "RB", s, names, OM.RIDGE["RB"], True)
                t_in = test & have
                if m is not None and t_in.any():
                    out[t_in] = E.predict_np(D, cols, m, t_in, "RB")
                rest = test & ~have
                if rest.any():
                    m0 = E.fit_np(D, cols, train & gmask, "RB", s, [n for n in names if n not in OM.NEEDS],
                                  OM.RIDGE["RB"], True)
                    if m0 is not None:
                        out[rest] = E.predict_np(D, cols, m0, rest, "RB")
    return out


SOUND_SPLIT = ("an RB1's points come from a stable workload, a backup's from whether he gets one: the inputs "
               "weigh differently, so one ridge for both mixes two models")


def fam_split(ctx, quick=False):
    D = ctx.D
    non1 = non1_mask(ctx)
    is1 = (D.pos == "RB") & ~non1
    pred = walk_split(ctx, [is1, non1])
    run(ctx, "split: RB1 / non-RB1 fits", [], SOUND_SPLIT, pred=pred)
    d1 = ctx.cols.col("depth1") == 1
    pred = walk_split(ctx, [(D.pos == "RB") & d1, (D.pos == "RB") & ~d1])
    run(ctx, "split: listed / not listed fits", [], SOUND_SPLIT, pred=pred)
    # interactions: the core usage inputs x non-RB1
    core = ["om_csh_c", "om_xcar_cq", "om_xpts_cq", "om_shr", "snap4", "ecr_wk_l", "om_lead", "om_tsh_c"]
    ov = {f"{n}_n1": ctx.cols.col(n) * non1 for n in core}
    ov["rb_non1"] = non1.astype(float)
    run(ctx, "split: core x non-RB1 interactions", list(ov), SOUND_SPLIT, override=ov)


SOUND_TWO = ("a backup's points are a mixture: no meaningful role (near zero) or a role (his usual points); "
             "the chance of a role moves with the RB1's status and last week's usage")


def fam_twostage(ctx, quick=False):
    """P(role) by a ridge-logistic on earlier rows; points given role by own_model fitted on role rows;
    the prediction is the median of the mixture (zero-ish part: the median of no-role rows)."""
    D, rb = ctx.D, ctx.rb
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = ctx.cols.D, ctx.cols.clean, dict(ctx.cols.cache)
    cols.cache.update({**ctx.cols_news, **rb})
    # role ex post: 6+ fantasy points? use 5+ opportunities is not in the rows; points >= 5 as "role"
    role = D.actual >= 5.0
    names = [n for n in OM.FEATURES["RB"] if n not in OM.NEEDS]
    stage_in = names + ["rb_snap_l", "rb_snap_jump", "rb_csh6", "rb1_pp", "rb_coach1"]
    non1 = non1_mask(ctx)
    out = ctx.a.copy()
    for s in E.TARGETS:
        for w in C.proto_weeks(s):
            test = D.graded & (D.season == s) & (D.week == w) & non1
            if not test.any():
                continue
            train = ((D.season < s) | ((D.season == s) & (D.week < w))) & D.trainable & non1 & (D.season >= s - 3)
            X = cols.X(stage_in, train)
            mu, sd = X.mean(0), X.std(0)
            sd[sd == 0] = 1
            Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
            y = role[train].astype(float)
            beta = np.zeros(Z.shape[1])
            for _ in range(25):   # IRLS with a ridge
                p = 1 / (1 + np.exp(-Z @ beta))
                Wt = p * (1 - p) + 1e-6
                H = Z.T @ (Wt[:, None] * Z) + np.eye(Z.shape[1]) * 1.0
                beta = beta + np.linalg.solve(H, Z.T @ (y - p) - beta * 1.0)
            Xt = cols.X(stage_in, test)
            pt = 1 / (1 + np.exp(-np.hstack([np.ones((len(Xt), 1)), (Xt - mu) / sd]) @ beta))
            m = E.fit_np(D, cols, train & role, "RB", s, names, 1.0, False)
            if m is None:
                continue
            g = E._ridge(cols, m, test)
            # median of the mixture: his role residuals around the stage-2 fit, and the no-role outcomes
            hi_res = D.actual[train & role] - E._ridge(cols, m, train & role)
            q = np.quantile(hi_res, np.linspace(0.01, 0.99, 50))
            lo_vals = np.quantile(D.actual[train & ~role], np.linspace(0.01, 0.99, 50))
            pred = np.empty(len(pt))
            for j in range(len(pt)):
                vals = np.concatenate([g[j] + q, lo_vals])
                wts = np.concatenate([np.full(50, pt[j] / 50), np.full(50, (1 - pt[j]) / 50)])
                o = np.argsort(vals)
                cw = np.cumsum(wts[o])
                pred[j] = max(vals[o][np.searchsorted(cw, 0.5)], 0.0)
            out[test] = pred
    run(ctx, "twostage: P(5+ pts) x points given role (non-RB1)", [], SOUND_TWO, pred=out)
    blend = ctx.a.copy()
    k = non1 & ~np.isnan(out)
    blend[k] = 0.5 * ctx.a[k] + 0.5 * out[k]
    run(ctx, "twostage: blended 50/50 with own (non-RB1)", [], SOUND_TWO, pred=blend)


ECR_NEED = ["ecr_wk_l", "ecr_wk_l2", "ecr_wk_inv", "ecr_wk_na", "ecr_ros_l", "ecr_ros_l2", "ecr_ros_inv", "ecr_ros_na",
            "ecr_pre_l", "ecr_pre_na", "ecr_pre_fade"]


def ecr_team_columns(ctx) -> dict:
    """The experts' view of the backfield (dated weekly and rest-of-season ranks of every back on the
    team this week): his share of the team's 1/rank, his log-rank gap to the team's RB1, and the RB1's
    weekly rank against his rest-of-season rank (experts expecting the RB1 limited or out)."""
    D, cols, rb = ctx.D, ctx.cols, ctx.rb
    have = cols.present(ECR_NEED)
    wl, rl = cols.col("ecr_wk_l"), cols.col("ecr_ros_l")
    wi = cols.col("ecr_wk_inv") * (1 - cols.col("ecr_wk_na"))
    ri = cols.col("ecr_ros_inv") * (1 - cols.col("ecr_ros_na"))
    out = {k: np.zeros(D.n) for k in ("rb_e_sh", "rb_e_rsh", "rb_e_gap", "rb_e1_drop", "rb_e1_drop_n1", "rb_e_top")}
    groups = defaultdict(list)
    for i in np.where((D.pos == "RB") & have)[0]:
        groups[(int(D.season[i]), int(D.week[i]), ctx.team[i])].append(i)
    for idx in groups.values():
        sw, sr = sum(wi[i] for i in idx), sum(ri[i] for i in idx)
        top = min(idx, key=lambda i: wl[i])
        for i in idx:
            out["rb_e_sh"][i] = wi[i] / sw if sw > 0 else 0.0
            out["rb_e_rsh"][i] = ri[i] / sr if sr > 0 else 0.0
            others = [j for j in idx if j != i]
            out["rb_e_gap"][i] = (wl[i] - min(wl[j] for j in others)) if others else -1.0
            out["rb_e_top"][i] = float(i == top)
            one = int(rb["rb1_idx"][i])
            if one >= 0 and one != i and have[one]:
                d = wl[one] - rl[one]
                out["rb_e1_drop"][i] = d
                out["rb_e1_drop_n1"][i] = d * (rb["rb_is1"][i] == 0)
    return out


def presence_override(extra):
    """The NEEDS presence mask for own_model.FEATURES['RB'] + extra, when extra are ECR-derived inputs
    (rows without a dated scrape use the model without the ranks and without these)."""
    return lambda ctx: {("__present",) + tuple([n for n in OM.FEATURES["RB"] if n in OM.NEEDS] + list(extra)):
                        ctx.cols.present(ECR_NEED)}


SOUND_ECR = ("the experts' weekly ranks carry the week's workload news (adopted 29 Nov); how they rank a back "
             "against his teammates, and the RB1 this week against his rest of season, is that news for the backfield")


def run_needs(ctx, name, extra, sound, override, target=None):
    """run() with ECR-derived inputs treated as NEEDS (fit and used only on rows with a scrape)."""
    saved = OM.NEEDS
    OM.NEEDS = frozenset(saved | set(extra))
    try:
        ov = {**override, **presence_override(extra)(ctx)}
        return run(ctx, name, extra, sound, target=target, override=ov)
    finally:
        OM.NEEDS = saved


def fam_ecr(ctx, quick=False):
    ov = ecr_team_columns(ctx)
    ctx.rb.update(ov)
    tgt = non1_mask(ctx)
    for name, names in {"ecr: expert share of backfield": ["rb_e_sh"],
                        "ecr: weekly + ROS share": ["rb_e_sh", "rb_e_rsh"],
                        "ecr: gap to top teammate": ["rb_e_gap"],
                        "ecr: RB1 weekly vs ROS": ["rb_e1_drop"],
                        "ecr: RB1 drop (backups)": ["rb_e1_drop_n1"],
                        "ecr: experts' top back": ["rb_e_top"],
                        "ecr: share + RB1 drop": ["rb_e_sh", "rb_e1_drop"],
                        "ecr: all": list(ov)}.items():
        run_needs(ctx, name, names, SOUND_ECR, ov, target=tgt)


def combo_columns(ctx) -> dict:
    rb = ctx.rb
    nb = (ctx.cols.col("om_back") == 0).astype(float)
    ov = ecr_team_columns(ctx)
    ov.update({"rb_snap_jump_nb": rb["rb_snap_jump"] * nb, "rb_opp_jump_nb": rb["rb_opp_jump"] * nb,
               "rb_3d": rb["rb_3d"]})
    return ov


SOUND_COMBO = SOUND_ECR + "; " + SOUND_SPIKE


def fam_combo(ctx, quick=False):
    ov = combo_columns(ctx)
    ctx.rb.update(ov)
    for name, names in {"combo: share + jumps": ["rb_e_sh", "rb_snap_jump_nb", "rb_opp_jump_nb"],
                        "combo: share + jumps + third down": ["rb_e_sh", "rb_snap_jump_nb", "rb_opp_jump_nb", "rb_3d"],
                        "combo: share + gap + jumps": ["rb_e_sh", "rb_e_gap", "rb_snap_jump_nb", "rb_opp_jump_nb"],
                        "combo: share + snap jump": ["rb_e_sh", "rb_snap_jump_nb"]}.items():
        run_needs(ctx, name, names, SOUND_COMBO, ov)


CHOSEN = ["rb_e_sh", "rb_snap_jump_nb"]


def fam_round2(ctx, quick=False):
    """Greedy round 2: the chosen pair (expert share of the backfield + last game's snap jump, not
    for returners) becomes the control; every other candidate is tried on top of it."""
    ov = combo_columns(ctx)
    ctx.rb.update(ov)
    rb = ctx.rb
    non1 = non1_mask(ctx)
    extra = {"rb_s_miss": (1 - rb["rb1_pp"]) * non1, "rb_s_q": ((rb["rb1_q"] == 1) | (rb["rb1_lim"] == 1)) * non1 * 1.0}
    rb.update(extra)
    saved_f, saved_n = OM.FEATURES["RB"], OM.NEEDS
    OM.FEATURES["RB"] = saved_f + CHOSEN
    OM.NEEDS = frozenset(saved_n | {"rb_e_sh"})
    old_a = ctx.a
    try:
        cols_ov = {**ctx.cols_news, **rb, **presence_override([])(ctx)}
        base = ctx.walk(lambda p: OM.FEATURES[p], RB, override=cols_ov)
        ctx.a = base
        ctx.results["round2_base_vs_live"] = vs_live(ctx, base)
        log(f"round 2 base vs live: {ctx.results['round2_base_vs_live']}")
        sets = {"r2: + opp jump": ["rb_opp_jump_nb"], "r2: + third down": ["rb_3d"],
                "r2: + ROS share": ["rb_e_rsh"], "r2: + gap to top": ["rb_e_gap"], "r2: + experts' top": ["rb_e_top"],
                "r2: + RB1 weekly vs ROS": ["rb_e1_drop_n1"], "r2: + RB1 miss chance": ["rb_s_miss"],
                "r2: + RB1 Q": ["rb_s_q"], "r2: + coach RB1 share": ["rb_coach1"], "r2: + targets per touch": ["rb_tpo"],
                "r2: + last snaps": ["rb_snap_l"], "r2: + volatility": ["rb_cvol"]}
        need = {"rb_e_rsh", "rb_e_gap", "rb_e_top", "rb_e1_drop_n1"}
        for name, names in sets.items():
            if set(names) & need:
                run_needs(ctx, name, names, SOUND_COMBO, cols_ov)
            else:
                run(ctx, name, names, SOUND_COMBO, override=cols_ov)
        run(ctx, "r2: calib tier non-RB1", [], SOUND_ROLE, override={**cols_ov, "rb_non1": non1.astype(float)},
            opts={"calib_tier": "rb_non1"})
    finally:
        OM.FEATURES["RB"], OM.NEEDS = saved_f, saved_n
        ctx.a = old_a


def fam_k(ctx, quick=False):
    """K (-0.35% vs the matrix): the same machinery's cheap levers. Median offsets per projection bin
    (K has none), weaker/stronger ridge, and an out-of-sample offset layer."""
    D = ctx.D
    K = ("K",)
    saved = OM.CALIB_POS
    OM.CALIB_POS = tuple(saved) + ("K",)
    try:
        pred = ctx.walk(lambda p: OM.FEATURES[p], K)
    finally:
        OM.CALIB_POS = saved
    ctx.judge("k: median offsets", pred, K, sound="fantasy points are skewed; the median minimises MAE")
    for rm in (0.1, 10.0):
        pred = ctx.walk(lambda p: OM.FEATURES[p], K, opts={"ridge_mult": rm})
        ctx.judge(f"k: ridge x{rm:g}", pred, K)
    live = ctx.live_pred()
    mm = ctx.scored & (D.pos == "K") & ~np.isnan(live)
    per = C.by_season(D, live, ctx.a, mm, E.TARGETS)
    pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
    ctx.results["k_vs_live"] = {"pct": pl["pct"], "z": pl["z"]}
    log(f"  K own vs live {100 * (pl['pct'] or 0):+.2f}% z {pl['z']}")


FAMILIES = {"decomp": fam_decomp, "offsets": fam_offsets, "status": fam_status, "spikes": fam_spikes,
            "spikes2": fam_spikes2, "vol": fam_vol, "committee": fam_committee, "passdown": fam_passdown,
            "split": fam_split, "twostage": fam_twostage, "ecr": fam_ecr, "combo": fam_combo, "round2": fam_round2,
            "k": fam_k}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--after", action="store_true", help="own_model with the adopted inputs: results keyed _after")
    a = ap.parse_args()
    ctx = RCtx()
    ctx.tag = "_after" if a.after else ""
    c = ctx.judge("control", ctx.a.copy(), RB, store=False, quiet=True)
    assert all(not (d["pooled"]["pct"] or 0) and not (d["pooled"]["z"] or 0) for d in c["positions"].values()), \
        "control must be 0 +- 0"
    ctx.results["control"] = "0 +- 0 at RB"
    ctx.results["control_vs_live" + ctx.tag] = vs_live(ctx, ctx.a)
    log(f"own_model vs live at RB: {ctx.results['control_vs_live' + ctx.tag]}")
    for name, fn in FAMILIES.items():
        if a.only and name not in a.only:
            continue
        t = time.time()
        fn(ctx, quick=a.quick)
        log(f"-- {name} done ({time.time() - t:.0f}s)")
        old = json.loads(OUT.read_text()) if OUT.exists() else {}
        for k, v in E._clean(ctx.results).items():
            if k.startswith("_") and isinstance(v, dict):
                old.setdefault(k, {}).update(v)
            else:
                old[k] = v
        OUT.write_text(json.dumps(old, indent=1, default=str))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
