"""Offline evaluation of QB rushing, availability and surroundings (numpy; not a runtime module).

    python scripts/qb_rush_eval.py          # writes reports/qb_rushing.json, prints a summary (~3 min)

Protocol (rolling origin, the owner's rule). For each season Y in 2021-2026, every
week of Y is predicted from a decision-matrix model fitted only on rows from
earlier weeks (matrix.Models, the exact live fit: ramp season weights, ridge, median
calibration of "own"). The modules' settings are fixed in advance (no tuning), and
their learned tables (start probabilities, calibrations) only use earlier weeks.
Rows: QB rows that played, actual known, Sleeper or last-4 at 3+ (calibrate.py's
rule), identical for every variant. Gains vs the live QB design ("own") are paired
and clustered by team-game (stats.paired_diff), per season and pooled.
Adopt only if pooled > 2 SE and >= 0.5% of MAE, ahead (or within 1 SE) in at least
4 of the 6 seasons, and not worse on 2026.

Variants are built without editing qb_proj.py or matrix.py: new fields are added to
the matrix rows here and M.FACTORS["QB"] is patched per variant (the hooks the chief
of staff would make; see reports/qb_rushing.md).
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import qb_avail as QA  # noqa: E402
import qb_context_eval as QE  # noqa: E402
import qb_proj as QP  # noqa: E402
import qb_rush as QR  # noqa: E402
import stats as ST  # noqa: E402
from actuals import week_projections, week_stats  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT, num  # noqa: E402

CURRENT = 2026
LAST_WEEK = {2026: 10}
SEASONS = range(2021, CURRENT + 1)
OUT = ROOT / "reports" / "qb_rushing.json"
RUSH_KEYS = ("rush_yd", "rush_td", "rush_40p", "rush_td_40p", "rush_td_50p")
OL = {"T", "G", "C", "OT", "OG", "OL"}
BAR_Z, BAR_PCT = 2.0, 0.5


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
def league():
    cfg = json.loads((ROOT / "config.json").read_text())
    p = CACHE / f"sleeper_league_{cfg['league_id']}.json"
    return json.loads(p.read_text()) if p.exists() else QE.readonly_fetcher().sleeper(f"/league/{cfg['league_id']}")


def weeks_of(s):
    return range(2, LAST_WEEK.get(s, 18) + 1)


def load():
    t = time.time()
    f = QE.readonly_fetcher()
    lg = league()
    ctx = QE.build_context(f, lg)
    raw = {s: f.player_weeks(s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    pbp = {s: QP.pbp_games(f, s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    sched = f.schedule_all()
    pj = QP.QBProjector(pbp, raw, sched, lg["scoring_settings"],
                        starter=lambda tm, s, w: ctx.expected_starter(tm, s, w)[0], names=dict(ctx.names),
                        status=lambda q, s, w: ctx.status.get((s, w, q)))
    rp = {s: QR.pbp_games(f, s, CURRENT, local_dir=CACHE / "pbp_raw") for s in range(FIRST_SEASON, CURRENT + 1)}
    rm = QR.RushModel(rp, sched, lg["scoring_settings"], starter=lambda tm, s, w: ctx.expected_starter(tm, s, w)[0])
    inj = {s: f.injuries(s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    av = QA.build(ctx, QA.games_from_qbproj(pbp), inj, sched)
    rows = {s: [r for r in QE.load_rows(s, range(2, 19)) if r["pos"] == "QB" and r.get("gsis")]
            for s in range(FIRST_SEASON, CURRENT + 1)}
    print(f"loaded in {time.time() - t:.0f}s", flush=True)
    return f, lg, ctx, pj, rm, av, rows, sched, raw


def as_starter(pj, q, team, s, w, raw=False):
    """qb_proj's projection for q as if he were the expected starter (no backup share)."""
    return pj.project(q, team, s, w, raw=raw, as_starter=True)


def ol_out_table(seasons):
    """(s, w, team) -> OL starters (50%+ of offensive snaps in the team's last 4 games) listed
    Out or Doubtful on that week's report. Snap counts are matched to the report by name."""
    out = {}
    for s in seasons:
        snaps = defaultdict(lambda: defaultdict(float))     # (team, name) -> {week: pct}
        sp = CACHE / f"snap_counts_{s}.csv"
        ip = CACHE / f"injuries_{s}.csv"
        if not sp.exists() or not ip.exists():
            continue
        for r in csv.DictReader(open(sp)):
            if r.get("game_type", "REG") == "REG" and r["position"] in OL:
                snaps[(r["team"], r["player"])][int(r["week"])] = num(r["offense_pct"])
        team_weeks = defaultdict(set)
        for (t, _), wk in snaps.items():
            team_weeks[t].update(wk)
        listed = defaultdict(set)
        for r in csv.DictReader(open(ip)):
            if r["position"] in OL and r["report_status"] in ("Out", "Doubtful") and r.get("game_type", "REG") == "REG":
                listed[(int(r["week"]), r["team"])].add(r["full_name"])
        for (w, t), names in listed.items():
            prev = sorted(x for x in team_weeks[t] if x < w)[-4:]
            if not prev:
                continue
            n = 0
            for nm in names:
                pc = snaps.get((t, nm), {})
                if prev and sum(pc.get(x, 0.0) for x in prev) / len(prev) >= 0.5:
                    n += 1
            out[(s, w, t)] = n
    return out


def receivers_out(raw, inj):
    """(s, w, team) -> (air-yards share out, 1 if a 20%+ target-share receiver is out), last 4 team games."""
    by = defaultdict(lambda: defaultdict(list))   # (s, team) -> week -> rows
    for s in raw:
        p = CACHE / f"stats_player_week_{s}.csv"
        if not p.exists():
            continue
        for r in csv.DictReader(open(p)):
            if r.get("season_type", "REG") == "REG" and r["position"] in ("WR", "TE", "RB"):
                by[(s, r["team"])][int(r["week"])].append(r)
    gone = defaultdict(set)
    for s, rows in inj.items():
        for r in rows:
            if r["report_status"] in ("Out", "Doubtful") and r["position"] in ("WR", "TE", "RB"):
                gone[(s, int(r["week"]), r["team"])].add(r["gsis_id"])
    out = {}
    for (s, t), wk in by.items():
        for w in range(2, 19):
            prev = sorted(x for x in wk if x < w)[-4:]
            if not prev:
                continue
            ay = defaultdict(float); tg = defaultdict(float)
            for x in prev:
                for r in wk[x]:
                    ay[r["player_id"]] += max(num(r.get("receiving_air_yards")), 0.0); tg[r["player_id"]] += num(r["targets"])
            ta, tt = sum(ay.values()) or 1.0, sum(tg.values()) or 1.0
            g = gone.get((s, w, t), set())
            out[(s, w, t)] = (min(sum(ay[p] for p in g) / ta, 0.7), 1.0 if any(tg[p] / tt >= 0.2 for p in g) else 0.0)
    return out


def weather(sched):
    out = {}
    for g in sched:
        s, w = int(g["season"]), int(g["week"])
        temp = num(g.get("temp"), None)
        roof = g.get("roof") or ""
        indoor = roof in ("dome", "closed")
        turf = 0.0 if (g.get("surface") or "").strip() in ("grass", "") else 1.0
        for t in (g["home_team"], g["away_team"]):
            out[(s, w, t)] = {"temp_cold": 1.0 if (not indoor and temp is not None and temp < 40) else 0.0,
                              "turf": turf, "away": 1.0 if t == g["away_team"] else 0.0}
    return out


def attach(f, lg, ctx, pj, rm, av, rows, sched, raw):
    """New QB fields on every row (training and test): all point-in-time."""
    sc = lg["scoring_settings"]
    t0 = time.time()
    games = {}
    for g in sched:
        s, w = int(g["season"]), int(g["week"])
        sp, tot = num(g.get("spread_line"), None), num(g.get("total_line"), None)
        games[(s, w, g["home_team"])] = (g["away_team"], sp, tot)
        games[(s, w, g["away_team"])] = (g["home_team"], None if sp is None else -sp, tot)
    inj = {s: f.injuries(s, CURRENT) for s in raw}
    olt = ol_out_table(raw)
    rec = receivers_out(raw, inj)
    wx = weather(sched)
    # relief points (backup on the field, didn't start): mean and median, by season, for qb_av
    rel = defaultdict(list)
    for s, rs in rows.items():
        for r in rs:
            if r.get("played") and r.get("actual") is not None and r.get("qb_start") == 0.0:
                gst = ctx.game_starter(s, r["week"], r["team"])
                if gst and gst != r["gsis"]:
                    rel[s].append(r["actual"])
    for s, rs in rows.items():
        prev = [x for y in range(s - 3, s) for x in rel.get(y, [])] or [1.0]
        relief_mean = av.relief_mean(s)   # the runtime helper (qb_avail.expected_if_on uses the same)
        relief_med = statistics.median(prev)
        for r in rs:
            w, team, q = r["week"], r["team"], r["gsis"]
            a = av.start_prob(q, team, s, w)
            r["qb_ps"] = a["p_start_if_on"]
            r["qb_pfield"] = a["p_field"]
            r["qb_pstart"] = a["p_start"]
            r["qb_pfull"] = a["p_full"]
            r["_moved"] = a["moved"]
            r["_role"] = a["role"]
            tm = a["team"]
            cur = pj.project(q, team, s, w)   # qb_own from the current qb_proj (as a rebuild would)
            if cur:
                r["qb_own"] = cur["pts"]
            full = as_starter(pj, q, tm, s, w)
            fpts = full["pts"] if full else (r.get("qb_own") or 0.0)
            r["qb_full"] = fpts
            r["qb_av"] = r["qb_ps"] * fpts + (1 - r["qb_ps"]) * relief_mean
            r["qb_av_med"] = r["qb_ps"] * fpts + (1 - r["qb_ps"]) * relief_med
            r["_relief"] = (relief_mean, relief_med)
            # rushing: ours (qb_rush) in place of qb_proj's rushing parts
            rush = rm.project(q, tm, s, w, dropbacks=full["dropbacks"] if full else None)
            old_full = sum((full or {}).get("parts", {}).get(k, 0.0) for k in RUSH_KEYS)
            new_full = rush["pts"] if rush else old_full
            r["rush_new"] = new_full
            r["rush_old"] = old_full
            r["qb_full_r"] = fpts - old_full + new_full
            r["qb_av_r"] = r["qb_ps"] * r["qb_full_r"] + (1 - r["qb_ps"]) * relief_mean
            own = r.get("qb_own")
            ratio = (own / fpts) if (own is not None and fpts > 0) else 1.0
            r["qb_own_r"] = (own if own is not None else fpts) - ratio * old_full + ratio * new_full
            r["rush_designed"] = rush["stats"]["designed"] if rush else 0.0
            r["rush_gl"] = rush["gl_share"] if rush else 0.0
            # trade fix: a QB first on another team's chart is that team's starter
            r["qb_start_t"] = 1.0 if a["role"] == "starter" else 0.0
            r["qb_own_t"] = fpts if a["moved"] else own
            if a["moved"]:
                opp, sp, tot = games.get((s, w, tm), (None, None, None))
                r["_t_implied"] = (tot or 44) / 2 + (sp or 0) / 2
            # surroundings
            r["ol_out"] = float(olt.get((s, w, team), 0))
            ra, top = rec.get((s, w, team), (0.0, 0.0))
            r["rec_air_out"], r["top_rec_out"] = ra, top
            x = wx.get((s, w, team), {})
            r["temp_cold"], r["turf"], r["away"] = x.get("temp_cold", 0.0), x.get("turf", 0.0), x.get("away", 0.0)
            sp = r.get("spread") or 0.0
            r["blowout"] = 1.0 if abs(sp) >= 10 else 0.0
            r["exit_risk"] = 1 - r["qb_pfull"]
            r["_cl"] = ST.game_cluster(s, w, team, games.get((s, w, team), (None,))[0])
        print(f"  attached {s} ({time.time() - t0:.0f}s)", flush=True)
    return rows


# ---------------------------------------------------------------------------
# Rolling-origin walk
# ---------------------------------------------------------------------------
def graded(r):
    return (r.get("played") and r.get("actual") is not None
            and max(r.get("sleeper") or 0, r.get("recent") or 0) >= 3)


def apply_trade(r):
    """Row as the matrix would build it for a traded QB: his new team's starter."""
    x = dict(r)   # always a copy: transforms never touch the shared rows
    if not r.get("_moved"):
        return x
    x["qb_own"], x["qb_start"] = r["qb_full"], 1.0
    x["implied"] = r.get("_t_implied", r.get("implied"))
    return x


HOOKS = {
    "A": None,                                       # agent A's hook as merged (qb_proj.own_value)
    "off": lambda r, v: v,                           # no hook: the design's value for everyone
    # non-starters by p(start | on) < 0.5 get qb_av as is
    "av": lambda r, v: max(r["qb_av"], 0.0) if (r.get("pos") == "QB" and r.get("qb_ps", 1.0) < 0.5) else v,
    # A's hook only when he probably didn't start given he got in (p(start | on) < 0.5); a backup
    # who more likely than not started (a questionable starter) keeps the design's value ...
    "A_ps": lambda r, v: _A(r, v) if r.get("qb_ps", 0.0) < 0.5 else v,
    # ... or gets his full-game projection as the starter (the median of the mix)
    "A_step": lambda r, v: _A(r, v) if r.get("qb_ps", 0.0) < 0.5 else (
        max(r["qb_full"], 0.0) if r.get("pos") == "QB" and r.get("qb_start", 1.0) == 0.0 else v),
}


def _A(r, v):
    return _A_HOOK(r, v)


_A_HOOK = QP.own_value


def walk(rows, season, names, transform=None, design="own", hook="A"):
    """Predictions for every graded row of `season` (dict id -> value), each week fitted on
    earlier rows only, with M.FACTORS["QB"] = names. hook: how matrix.Models.predict treats
    QBs who aren't the expected starter (HOOKS)."""
    saved = M.FACTORS["QB"]
    M.FACTORS["QB"] = list(names)
    saved_hook = QP.own_value
    if HOOKS.get(hook) is not None:
        QP.own_value = HOOKS[hook]
    try:
        tf = transform or (lambda r: r)
        allr = {s: [tf(r) for r in rs] for s, rs in rows.items()}
        past = [r for y in range(FIRST_SEASON, season) for r in allr[y]]
        out = {}
        for w in weeks_of(season):
            models = M.Models(past + [r for r in allr[season] if r["week"] < w], season, {})
            for r in allr[season]:
                if r["week"] == w and graded(r):
                    v = models.predict(r, design)[0]
                    out[(r["season"], r["week"], r["gsis"])] = v if v is not None else (r.get("recent") or 0.0)
        return out
    finally:
        M.FACTORS["QB"] = saved
        QP.own_value = saved_hook


def rowkey(r):
    return (r["season"], r["week"], r["gsis"])


def compare(rows, base_pred, var_pred, seasons=SEASONS, label=""):
    per, pooled_a, pooled_b, pooled_c = {}, [], [], []
    for s in seasons:
        rs = [r for r in rows[s] if graded(r) and r["week"] in weeks_of(s)]
        ea = [base_pred[rowkey(r)] - r["actual"] for r in rs]
        eb = [var_pred[rowkey(r)] - r["actual"] for r in rs]
        cl = [r["_cl"] for r in rs]
        g = QE.gain(ea, eb, cl)
        g["mae"] = round(float(np.mean(np.abs(eb))), 4)
        per[s] = g
        pooled_a += ea; pooled_b += eb; pooled_c += cl
    pg = QE.gain(pooled_a, pooled_b, pooled_c)
    pg["mae"] = round(float(np.mean(np.abs(pooled_b))), 4)
    wins = sum(1 for s in seasons if per[s]["gain"] > 0 or (per[s]["se"] and abs(per[s]["gain"]) <= per[s]["se"]))
    adopt = bool(pg["z"] is not None and pg["z"] > BAR_Z and pg["pct"] >= BAR_PCT and wins >= 4
                 and per[CURRENT]["gain"] >= 0)
    return {"label": label, "per_season": per, "pooled": pg, "wins_or_ties": wins, "adopt": adopt}


def sleeper_pred(rows):
    return {rowkey(r): (r["sleeper"] if r.get("sleeper") is not None else (r.get("recent") or 0.0))
            for s in rows for r in rows[s] if graded(r)}


def fmt(c):
    p = c["pooled"]
    ps = "  ".join(f"{s}:{v['gain']:+.3f}±{v['se']:.3f}" for s, v in c["per_season"].items())
    return (f"{c['label']:44s} pooled {p['gain']:+.3f}±{p['se']:.3f} ({p['pct']:+.2f}%, z {p['z']}) "
            f"wins {c['wins_or_ties']}/6 {'ADOPT' if c['adopt'] else ''}\n      {ps}")


# ---------------------------------------------------------------------------
# Diagnosis: where the gap to Sleeper is
# ---------------------------------------------------------------------------
def diagnose(rows, base, ctx, lg, f):
    sc = lg["scoring_settings"]
    out = {}
    for s in SEASONS:
        proj = {w: week_projections(f, s, w) for w in weeks_of(s)}
        stt = {w: week_stats(f, s, w) for w in weeks_of(s)}
        rs = [r for r in rows[s] if graded(r) and r["week"] in weeks_of(s)]
        n = len(rs)
        cats = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
        swap = [[], [], []]
        for r in rs:
            v = base[rowkey(r)]
            sl = r["sleeper"] if r.get("sleeper") is not None else (r.get("recent") or 0.0)
            d = abs(v - r["actual"]) - abs(sl - r["actual"])
            a = stt[r["week"]].get(r.get("sleeper_id") or "", {})
            snap = (a.get("off_snp") or 0) / a["tm_off_snp"] if a.get("tm_off_snp") else None
            gst = ctx.game_starter(s, r["week"], r["team"])
            exp = r.get("qb_start") == 1.0
            if r.get("_moved"):
                cat = "traded/new team"
            elif exp and gst == r["gsis"]:
                cat = "starter, partial game" if snap is not None and snap < 0.8 else "starter, full game"
            elif exp:
                cat = "expected starter who didn't start"
            elif gst == r["gsis"]:
                cat = "surprise start"
            else:
                cat = "relief (off the bench)"
            c = cats[cat]
            c[0] += 1; c[1] += d; c[2] += abs(v - r["actual"]); c[3] += abs(sl - r["actual"])
            if cat.startswith("starter"):
                sp = proj[r["week"]].get(r.get("sleeper_id") or "", {}) or {}
                sl_r = sum((sp.get(k) or 0) * sc.get(k, 0) for k in RUSH_KEYS + ("rush_2pt",))
                act_r = sum((a.get(k) or 0) * sc.get(k, 0) for k in RUSH_KEYS + ("rush_2pt",))
                swap[0].append(abs(r["rush_old"] - act_r)); swap[1].append(abs(r["rush_new"] - act_r)); swap[2].append(abs(sl_r - act_r))
        out[s] = {"n": n, "gap": round(sum(c[1] for c in cats.values()) / n, 4),
                  "slices": {k: {"rows": c[0], "gap_per_row": round(c[1] / c[0], 3), "share_of_gap": round(c[1] / n, 4),
                                 "own_mae": round(c[2] / c[0], 3), "sleeper_mae": round(c[3] / c[0], 3)}
                             for k, c in sorted(cats.items())},
                  "starter_rushing_mae": {"qb_proj": round(float(np.mean(swap[0])), 3), "qb_rush": round(float(np.mean(swap[1])), 3),
                                          "sleeper": round(float(np.mean(swap[2])), 3), "rows": len(swap[0])}}
    return out


# ---------------------------------------------------------------------------
# Component checks (rushing) and availability calibration
# ---------------------------------------------------------------------------
def rushing_components(rows, rm, pj):
    """Expected starters who played: projected vs actual rushing points and parts, by season."""
    out = {}
    for s in SEASONS:
        xs = []
        for r in rows[s]:
            if r["week"] not in weeks_of(s) or r.get("_role") != "starter" or not r.get("played"):
                continue
            act = rm.actual(r["gsis"], s, r["week"], r["team"])
            if not act or act["db"] < 10:
                continue
            pjr = rm.project(r["gsis"], r["team"], s, r["week"])
            xs.append((r["rush_old"], r["rush_new"], act, pjr, r["_cl"]))
        if not xs:
            continue
        sc = rm.sc
        act_pts = [a["rush_yd"] * sc["rush_yd"] + a["rush_td"] * sc["rush_td"] + a["rush_40p"] * sc.get("rush_40p", 0) for _, _, a, _, _ in xs]
        e_old = [o - y for (o, _, _, _, _), y in zip(xs, act_pts)]
        e_new = [n - y for (_, n, _, _, _), y in zip(xs, act_pts)]
        g = QE.gain(e_old, e_new, [x[4] for x in xs])
        corr = {}
        for k, pk in (("designed", "designed"), ("scrambles", "scrambles"), ("rush_yd", "rush_yd"), ("rush_td", "rush_td")):
            a = [x[2][k] for x in xs]; p = [x[3]["stats"][pk] for x in xs]
            corr[k] = round(float(np.corrcoef(a, p)[0, 1]), 3)
        out[s] = {"rows": len(xs), "mae_qb_proj": round(float(np.mean(np.abs(e_old))), 3),
                  "mae_qb_rush": round(float(np.mean(np.abs(e_new))), 3), "gain": g, "corr": corr,
                  "mean_actual": round(float(np.mean(act_pts)), 3), "mean_qb_rush": round(float(np.mean([x[1] for x in xs])), 3),
                  "mean_qb_proj": round(float(np.mean([x[0] for x in xs])), 3)}
    return out


def availability_calibration(rows, ctx, av):
    """Brier of p_field (did he take a snap) against the current p_play, and of p_start against
    the expected-starter flag, on every QB row (played or not)."""
    out = {}
    for s in SEASONS:
        a, b, c, d, e, g, n = [], [], [], [], [], [], 0
        for r in rows[s]:
            if r["week"] not in weeks_of(s) or r.get("played") is None:
                continue
            on = 1.0 if r["played"] else 0.0
            a.append((r["qb_pfield"] - on) ** 2); b.append(((r.get("p_play") if r.get("p_play") is not None else 1.0) - on) ** 2)
            st = 1.0 if ctx.game_starter(s, r["week"], r["team"]) == r["gsis"] else 0.0
            c.append((r["qb_pstart"] - st) ** 2); d.append((r.get("qb_start", 0.0) - st) ** 2)
            if r["played"] and graded(r):
                e.append((r["qb_ps"] - st) ** 2); g.append((r.get("qb_start", 0.0) - st) ** 2)
            n += 1
        out[s] = {"rows": n, "brier_p_field": round(float(np.mean(a)), 4), "brier_p_play_now": round(float(np.mean(b)), 4),
                  "brier_p_start": round(float(np.mean(c)), 4), "brier_start_flag": round(float(np.mean(d)), 4),
                  "graded_rows": len(e), "brier_p_start_if_on": round(float(np.mean(e)), 4),
                  "brier_start_flag_graded": round(float(np.mean(g)), 4)}
    return out


def start_table(av):
    t = av.tables(CURRENT, 11)
    return {"cells": {"|".join(k): {kk: round(v, 3) for kk, v in x.items()} for k, x in t["cell"].items()},
            "status": {k: {kk: round(v, 3) for kk, v in x.items()} for k, x in t["status"].items()},
            "backup_given_starter_sits": round(t["b_given_not_e"], 3),
            "backup_on_when_starter_starts": {str(k): round(v, 3) for k, v in t["relief"].items()},
            "starter_full_game": {str(k): round(v, 3) for k, v in t["full"].items()}, "team_weeks": t["n"]}


# ---------------------------------------------------------------------------
# Research checks: what persists (year to year, and with the coach)
# ---------------------------------------------------------------------------
def persistence(rm, sched):
    coach = {}
    for g in sched:
        s = int(g["season"])
        coach[(s, g["home_team"])] = g.get("home_coach"); coach[(s, g["away_team"])] = g.get("away_coach")
    qs = defaultdict(lambda: defaultdict(lambda: [0.0] * len(QR.V)))   # q -> s -> sums over 10+ db games
    ng = defaultdict(lambda: defaultdict(int))
    tq = defaultdict(lambda: defaultdict(float))  # (s, team) -> q -> db
    for q, games in rm.qb.items():
        for s, w, t, v in games:
            if v[QR.IV["db"]] >= 10:
                qs[q][s] = [a + b for a, b in zip(qs[q][s], v)]; ng[q][s] += 1
                tq[(s, t)][q] += v[QR.IV["db"]]
    tg = defaultdict(lambda: [0.0, 0.0])
    for t, games in rm.team.items():
        for s, w, v in games:
            tg[(s, t)][0] += v[QR.IT["gl_rush"]]; tg[(s, t)][1] += 1
    I = QR.IV
    metrics = {"designed runs/game": lambda v, n: v[I["run"]] / n, "scrambles/dropback": lambda v, n: v[I["scr"]] / v[I["db"]],
               "rush yards/game": lambda v, n: (v[I["run_yds"]] + v[I["scr_yds"]]) / n,
               "rush TD/game": lambda v, n: (v[I["run_td"]] + v[I["scr_td"]]) / n,
               "goal-line rushes/game": lambda v, n: v[I["gl"]] / n}
    out = {}
    for lab, fn in metrics.items():
        a, b = [], []
        for q, by in qs.items():
            for s in by:
                if s - 1 in by and ng[q][s] >= 8 and ng[q][s - 1] >= 8:
                    a.append(fn(by[s - 1], ng[q][s - 1])); b.append(fn(by[s], ng[q][s]))
        out[lab] = {"r_year_to_year": round(float(np.corrcoef(a, b)[0, 1]), 3), "pairs": len(a)}
    # goal-line share vs rush TD/game as predictors of next season's rush TDs
    a, b, c = [], [], []
    for q, by in qs.items():
        for s in by:
            if s - 1 in by and ng[q][s] >= 8 and ng[q][s - 1] >= 8:
                v0, n0 = by[s - 1], ng[q][s - 1]
                a.append(v0[I["gl"]] / n0); b.append((v0[I["run_td"]] + v0[I["scr_td"]]) / n0)
                c.append((by[s][I["run_td"]] + by[s][I["scr_td"]]) / ng[q][s])
    out["next season rush TD/game from"] = {"goal-line rushes/game": round(float(np.corrcoef(a, c)[0, 1]), 3),
                                            "rush TD/game": round(float(np.corrcoef(b, c)[0, 1]), 3)}
    # coach: team designed QB runs/game, season to season: same coach new QB vs same QB new coach
    team_runs = {}
    for (s, t), m in tq.items():
        main = max(m, key=m.get)
        v, n = qs[main][s], ng[main][s]
        if n >= 8:
            team_runs[(s, t)] = (main, coach.get((s, t)), v[I["run"]] / n)
    same_coach, same_qb = ([], []), ([], [])
    for (s, t), (q, c, x) in team_runs.items():
        prev = team_runs.get((s - 1, t))
        if prev and prev[1] == c and prev[0] != q:
            same_coach[0].append(prev[2]); same_coach[1].append(x)
        for (s2, t2), (q2, c2, x2) in team_runs.items():
            if s2 == s - 1 and q2 == q and c2 != c:
                same_qb[0].append(x2); same_qb[1].append(x)
    out["designed runs: same coach, new QB"] = {"r": round(float(np.corrcoef(*same_coach)[0, 1]), 3), "pairs": len(same_coach[0])}
    out["designed runs: same QB, new coach"] = {"r": round(float(np.corrcoef(*same_qb)[0, 1]), 3), "pairs": len(same_qb[0])}
    return out


# The live QB factors at e722726 (before this change); agent A's backup hook is on by default.
LIVE_QB = ["recent", "sleeper", "xfp", "implied", "coach", "wind", "short_rest", "li", "spread", "total",
           "opp_allowed", "rec_out", "qb_own", "qb_start"]


def combined(rows, base, sl, base_names, sub):
    """This change on top of agent A's (qb_proj median backup share + the backup hook in
    matrix.Models.predict): which combination is best? Each against the live design (A's hook on)."""
    new = sub(sub(base_names, "qb_own", "qb_av"), "qb_start", "qb_ps")
    combos = {
        "live without A's hook": (base_names, None, "off"),
        "trade + qb_av + qb_ps, with A's hook": (new, apply_trade, "A"),
        "trade + qb_av + qb_ps, no hook": (new, apply_trade, "off"),
        "trade + qb_av + qb_ps, hook = qb_av when p(start | on) < 0.5": (new, apply_trade, "av"),
        "trade fix only, with A's hook": (base_names, apply_trade, "A"),
        "trade fix, A's hook only when p(start | on) < 0.5": (base_names, apply_trade, "A_ps"),
        "trade fix, A's hook if p < 0.5, else full game as starter": (base_names, apply_trade, "A_step"),
        "trade + qb_av + qb_ps, A's hook only when p < 0.5": (new, apply_trade, "A_ps"),
        "trade + qb_av + qb_ps, A's hook if p < 0.5, else full game": (new, apply_trade, "A_step"),
    }
    out = {}
    for lab, (names, tf, hook) in combos.items():
        pred = {}
        for s in SEASONS:
            pred.update(walk(rows, s, names, tf, hook=hook))
        c = compare(rows, base, pred, label=lab)
        c["vs_sleeper"] = compare(rows, sl, pred, label=lab + " vs Sleeper")
        out[lab] = c
        print("[combined]", fmt(c), flush=True)
        vs = c["vs_sleeper"]
        print(f"     vs Sleeper: pooled {vs['pooled']['pct']:+.2f}% |",
              "  ".join(f"{k}:{v['pct']:+.1f}%" for k, v in vs["per_season"].items()), flush=True)
    return out


# ---------------------------------------------------------------------------
def main():
    M.use_numpy()
    f, lg, ctx, pj, rm, av, rows, sched, raw = load()
    attach(f, lg, ctx, pj, rm, av, rows, sched, raw)
    base_names = list(LIVE_QB)
    sub = lambda names, a, b: [b if n == a else n for n in names]  # noqa: E731
    t = time.time()
    base = {}
    for s in SEASONS:
        base.update(walk(rows, s, base_names))
    print(f"baseline walk {time.time() - t:.0f}s", flush=True)
    sl = sleeper_pred(rows)
    report = {"protocol": __doc__.split("Variants")[0].strip(), "bar": {"z": BAR_Z, "pct": BAR_PCT, "wins": 4},
              "baseline_vs_sleeper": compare(rows, sl, base, label="own design vs Sleeper (+ = own better)")}
    print(fmt(report["baseline_vs_sleeper"]))
    print("    per season vs Sleeper:", "  ".join(f"{k}:{v['pct']:+.1f}%" for k, v in
                                                 report["baseline_vs_sleeper"]["per_season"].items()))
    report["combined"] = combined(rows, base, sl, base_names, sub)
    report["diagnosis"] = diagnose(rows, base, ctx, lg, f)
    for s, d in report["diagnosis"].items():
        print(s, d["n"], "gap", d["gap"], {k: (v["rows"], v["share_of_gap"]) for k, v in d["slices"].items()})
    variants = {
        # availability
        "qb_start -> p(start | on the field)": (sub(base_names, "qb_start", "qb_ps"), None),
        "+ p(start | on the field)": (base_names + ["qb_ps"], None),
        "qb_own -> availability-weighted (qb_av)": (sub(base_names, "qb_own", "qb_av"), None),
        "qb_own -> qb_av, qb_start -> qb_ps": (sub(sub(base_names, "qb_own", "qb_av"), "qb_start", "qb_ps"), None),
        "gate recent and xfp by p(start | on)": (base_names + ["recent_g", "xfp_g"], "gate"),
        "trade fix (new team's starter)": (base_names, "trade"),
        "trade fix + qb_av + qb_ps": (sub(sub(base_names, "qb_own", "qb_av"), "qb_start", "qb_ps"), "trade"),
        "qb_own -> qb_av (median relief), qb_start -> qb_ps": (sub(sub(base_names, "qb_own", "qb_av_med"), "qb_start", "qb_ps"), None),
        "qb_av + qb_ps, and gated recent/xfp": (sub(sub(base_names, "qb_own", "qb_av"), "qb_start", "qb_ps") + ["recent_g", "xfp_g"], "gate"),
        "trade + qb_av + qb_ps, recent/xfp replaced by gated": (
            sub(sub(sub(sub(base_names, "qb_own", "qb_av"), "qb_start", "qb_ps"), "recent", "recent_g"), "xfp", "xfp_g"), "gate+trade"),
        "trade + qb_av + qb_ps, backups (p<0.5) own model": (sub(sub(base_names, "qb_own", "qb_av"), "qb_start", "qb_ps"), "split"),
        "qb_av + qb_ps with qb_rush rushing (qb_av_r)": (sub(sub(base_names, "qb_own", "qb_av_r"), "qb_start", "qb_ps"), None),
        "+ exit risk (1 - p full game)": (base_names + ["exit_risk"], None),
        "+ blowout (|spread| >= 10)": (base_names + ["blowout"], None),
        # rushing
        "qb_own with qb_rush rushing": (sub(base_names, "qb_own", "qb_own_r"), None),
        "+ qb_rush rushing points": (base_names + ["rush_new"], None),
        "+ designed runs and goal-line share": (base_names + ["rush_designed", "rush_gl"], None),
        # surroundings
        "+ OL starters out": (base_names + ["ol_out"], None),
        "+ air-yards share out": (base_names + ["rec_air_out"], None),
        "+ top receiver (20%+ targets) out": (base_names + ["top_rec_out"], None),
        "rec_out -> air-yards share out": (sub(base_names, "rec_out", "rec_air_out"), None),
        "+ cold (< 40F outdoors)": (base_names + ["temp_cold"], None),
        "+ turf": (base_names + ["turf"], None),
        "+ away": (base_names + ["away"], None),
    }

    def gate(r):
        x = dict(r)
        p = r.get("qb_ps", 1.0)
        x["recent_g"] = (r.get("recent") or 0.0) * p
        x["xfp_g"] = (r.get("xfp") or r.get("recent") or 0.0) * p
        return x
    def split(r):
        x = apply_trade(r)
        if r.get("qb_ps", 1.0) < 0.5:
            x["pos"] = "QBb"   # fitted as its own position (design own_split): a backup model
        return x
    M.GROUPS["QBb"] = "QB"
    tfs = {None: None, "gate": gate, "trade": apply_trade, "gate+trade": lambda r: gate(apply_trade(r)), "split": split}
    BEST = "trade fix + qb_av + qb_ps"
    report["variants"] = {}
    for lab, (names, tf) in variants.items():
        t = time.time()
        pred = {}
        for s in SEASONS:
            pred.update(walk(rows, s, names, tfs[tf], design="own_split" if tf == "split" else "own"))
        c = compare(rows, base, pred, label=lab)
        c["factors_added"] = [n for n in names if n not in base_names]
        c["factors_removed"] = [n for n in base_names if n not in names]
        report["variants"][lab] = c
        print(fmt(c), f"({time.time() - t:.0f}s)", flush=True)
        if lab == BEST:
            report["best_vs_sleeper"] = compare(rows, sl, pred, label=f"{BEST} vs Sleeper (+ = ours better)")
            print(fmt(report["best_vs_sleeper"]))
            report["diagnosis_best"] = diagnose(rows, pred, ctx, lg, f)
            for s, d in report["diagnosis_best"].items():
                print("  after:", s, "gap", d["gap"], {k: (v["rows"], v["share_of_gap"]) for k, v in d["slices"].items()})
    # combined: every variant that is adopted, plus the best availability set
    report["rushing_components"] = rushing_components(rows, rm, pj)
    report["availability_brier"] = availability_calibration(rows, ctx, av)
    report["start_table"] = start_table(av)
    report["persistence"] = persistence(rm, sched)
    print(json.dumps({k: report[k] for k in ("rushing_components", "availability_brier", "persistence")}, indent=1))
    OUT.write_text(json.dumps(report, indent=1, default=str))
    return report, rows, base


if __name__ == "__main__":
    main()
