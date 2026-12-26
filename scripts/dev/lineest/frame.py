"""Point-in-time VALUES frame for the live readers of the later-week line estimate (idea line_estimate_live,
reports/registry/line_estimate_live.jsonl; the contract is scripts/dev/lineest/register.py). Offline; numpy.
Scores nothing against fantasy points and decides nothing: task 2 scores what this writes.

    python scripts/dev/lineest/frame.py rows          # group A's own_model values on today's code (~10 min, once)
    python scripts/dev/lineest/frame.py run 2024      # one season -> .cache/lineest/frame_<reader>_2024.json
    python scripts/dev/lineest/frame.py summary       # counts and checks of every season made -> frame_summary.json
    python scripts/dev/lineest/frame.py live 2026 10  # the control against the live functions on one origin

Frame: seasons 2021-26, build weeks w0 = 3..15, target weeks w0 + h, h = 2..5, to Week 17. The origin is
research_later_weeks.Source.ctx(season, w0): model.Ctx on the stats before w0, lines posted for w0 and w0 + 1 only,
so model.Data.lines returns its ESTIMATE for every later week (asserted equal to scripts/dev/futurenext/lines.py's
e0 on every team-week). Each reader's value is then made once per line variant by swapping ONLY the answer of
ctx.cur.lines for weeks >= w0 + 2 (LineSwap, an instance attribute on the frame's own Data; no live file edited):

    e0       today's estimate (the control)          pick   lines.py's nested pick (the primary)
    cl       the closing line (not point-in-time)    neutral  spread 0, total 44
    pts / mkt / mix   the ridge ratings at their own nested settings, and their average

Readers and rows
  K     kdef.KickerModel.project for every kicker kdef.team_kickers counts at w0. Sleeper's roster of the day is
        not stored, so the candidates are rebuilt from facts: every kicker with a stat line this season before w0,
        listed Active on the team he last kicked for, no depth chart (team_kickers then keeps who kicked for the
        team in the last 3 weeks, else the latest). `kicked`: he has a kicking line for that team in week w0 + h.
  DEF   kdef.DefenseModel.project for every team with a game in week w0 + h.
        K and DEF also carry k, the matrix scale of waivers.kdef_ros_live: matrix.scale(base, mean), base = the
        K/DEF model on week w0's game (posted line), mean = own_model's walk-forward mean for that row (fitted on
        rows before (season, w0): point-in-time). None (read as 1) on a bye at w0 or without a graded row at w0:
        the live code then reads next week's row, which the walk-forward fits a week too late to use here.
        Served later week = round(round(value, 1) * k, 1) (kdef.ros rounds, kdef_ros_live scales and rounds).
  SKILL RB/WR/TE, three groups by what the board would hold for him at w0:
        A  a matrix row at w0 (research_later_weeks.build(), kept in .cache/lineest/later_rows.json.gz by `rows`:
           own_model's level L, next week N and the neutral game, each fitted before (season, w0)). served = later_weeks.weekly on the mean basis with R1's
           lean as on main; it reads NO line, so it is one number for every variant (reads_line false).
           vol[variant] = Ctx.skill_week's points for week w0 + h; the volume model's own number is vol x k,
           k = matrix.scale(V0, L) (Ctx.skill_ros x k: the diagnostic skill_volume_number).
        B  no row at w0 but one at w0 + 1 (a bye at w0): served from next week's row, no line read. Counted only.
        C  no row at w0 or w0 + 1 but a usage profile: Ctx.skill_ros_live returns the volume model's weeks (k = 1),
           the one RB/WR/TE served number that reads the estimated line. served[variant] = round(vol, 1).
  QB    not run: model.qb_ros reads qb_proj.QBProjector.games (the schedule's own spread_line / total_line,
        qb_proj.py:243; None -> 0 / 44 at qb_proj.py:409), never model.Data.lines, so swapping the estimate
        changes nothing there.
Actual points: the matrix row's actual (league scoring on Sleeper's stat lines, the objective) where the week is in
the row store; K and DEF also carry actual_nfl (kdef.kicker_points / kdef.defense_points on nflverse lines), the
only actual for weeks the row store does not hold (2026 after calibrate.LAST_WEEK).
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "futurenext"))
sys.path.insert(0, str(HERE.parent))

import control  # noqa: E402

control.force_off()    # the control arm is today's estimate whatever data/line_estimate_switch.json says

import calibrate as C  # noqa: E402
import kdef  # noqa: E402
import later_weeks as LW  # noqa: E402
import lines as LN  # noqa: E402  (scripts/dev/futurenext/lines.py)
import matrix as MX  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import research_later_weeks as RL  # noqa: E402

OUT = ROOT / ".cache" / "lineest"
FEED = ROOT / ".cache" / "futurenext" / "lines_b.json.gz"
ROWS = OUT / "later_rows.json.gz"       # research_later_weeks.build() on today's code (`rows`); else its own cache
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
W0S = range(3, 16)
HS = (2, 3, 4, 5)
LAST_WEEK = 17
FEED_VARIANTS = ("pick", "pts", "mkt", "mix")
VARIANTS = ("e0", "pick", "cl", "neutral") + FEED_VARIANTS[1:]
SKILL = ("RB", "WR", "TE")
TOP = {"K": 12, "DEF": 12, "RB": 24, "WR": 24, "TE": 24}


def log(*a):
    print(*a, flush=True)


class LineSwap:
    """The frame-local override of model.Data.lines: today's answer for weeks before w0 + 2 and for variant e0;
    the variant's (team spread, total) for a later week. Nothing else in Data is touched."""

    def __init__(self, d, w0: int, table: dict):
        assert control.is_forced_off(), "the frame needs every line-estimate reader off (control.force_off)"
        self.orig, self.w0, self.table, self.variant = d.lines, w0, table, "e0"
        d.lines = self

    def __call__(self, team, week):
        sp, tot, px = self.orig(team, week)
        if self.variant == "e0" or week < self.w0 + 2 or sp is None:
            return sp, tot, px
        v = self.table[week][team].get(self.variant)
        if v is None:
            raise KeyError((self.variant, team, week))
        return v[0], v[1], True


def line_table(G, feed, s, w0):
    """{week: {team: {variant: (team spread, total)}}} for weeks w0 + 2 .. w0 + 5 (to Week 17). cl is missing for
    a game with no closing line (not played yet)."""
    out = {}
    for h in HS:
        w = w0 + h
        if w > LAST_WEEK:
            continue
        est = LN.e0(G[s], w0, w)
        fd = feed.get(str(s), {}).get(str(w0), {}).get(str(h), {})
        tab = {}
        for g in G[s]:
            if g["week"] != w:
                continue
            if g["hs"] is None and not all(fd.get(t) for t in (g["home"], g["away"])):
                continue        # not played when the feed was made (lines.py keeps scored games): no row, no actual
            for t, sign in ((g["home"], 1.0), (g["away"], -1.0)):
                row = {"e0": tuple(est[t]), "neutral": (0.0, 44.0)}
                if g["spread"] is not None and g["total"] is not None:
                    row["cl"] = (sign * g["spread"], g["total"])
                for v in FEED_VARIANTS:
                    x = (fd.get(t) or {}).get(v)
                    if x is None:
                        raise SystemExit(f"feed lacks {v} for {s} w0={w0} h={h} {t}: run futurenext/lines.py run")
                    row[v] = (x[0], x[1])
                tab[t] = row
        if tab:
            out[w] = tab
    return out


def check_origin(ctx, swap, G, s, w0, table, chk):
    """Fail loudly unless Data.lines at this origin is the estimate for every later week and equals lines.py's e0,
    the posted weeks are the closing lines, and no fact at or after w0 is in the Data."""
    d = ctx.cur
    assert not [k for k in d.score if k[1] >= w0], "scores at or after the origin in Data"
    assert not [r for r in d.pw if int(r["week"]) >= w0], "stat lines at or after the origin in Data"
    cl = {(g["week"], t): (sg * g["spread"], g["total"]) for g in G[s] if g["spread"] is not None
          for t, sg in ((g["home"], 1.0), (g["away"], -1.0))}
    for w, tab in table.items():
        teams = {t for (t, wk) in d.games if wk == w}
        unplayed = {t for g in G[s] if g["week"] == w and g["hs"] is None for t in (g["home"], g["away"])}
        assert set(tab) <= teams and teams - set(tab) <= unplayed, (s, w0, w, teams ^ set(tab))
        chk["unplayed_team_weeks_left_out"] += len(teams - set(tab))
        for t, row in tab.items():
            sp, tot, px = swap.orig(t, w)
            assert px is True, ("a later week's line is not the estimate", s, w0, w, t)
            diff = max(abs(round(sp, 1) - row["e0"][0]), abs(round(tot, 1) - row["e0"][1]))
            chk["e0_n"] += 1
            chk["e0_max"] = max(chk["e0_max"], diff)
            assert diff == 0, ("Data.lines != lines.py e0", s, w0, w, t, (sp, tot), row["e0"])
    for w in (w0, w0 + 1):
        for (t, wk) in d.games:
            if wk == w and (w, t) in cl:
                sp, tot, px = swap.orig(t, w)
                chk["posted_n"] += 1
                assert px is False and (sp, tot) == cl[(w, t)], ("posted line", s, w0, w, t, sp, tot, cl[(w, t)])


def by_variant(swap, table, w, team, fn):
    """{variant: fn()} with the line swapped; a variant whose line equals e0's must return e0's value."""
    out = {}
    for v in VARIANTS:
        if v not in table[w][team]:
            continue
        swap.variant = v
        out[v] = fn()
    swap.variant = "e0"
    return out


def same_line_same_value(table, w, team, vals, chk):
    for v, x in vals.items():
        if v != "e0" and table[w][team][v] == table[w][team]["e0"]:
            chk["same_line_n"] += 1
            assert x == vals["e0"], ("identical line, different value", w, team, v)


def r4(x):
    return None if x is None else round(float(x), 10)


class Store:
    """The matrix rows (calibrate.Data) and own_model's walk-forward means for K and DEF."""

    def __init__(self, seasons):
        self.D = C.Data(E.augmented_rows(log), C.opponents())
        self.cols = E.Cols(self.D)
        ids = E.sleeper_to_gsis()
        D = self.D
        self.key = [(r.get("sleeper_id") if r["pos"] == "DEF" else (r.get("gsis") or ids.get(r.get("sleeper_id") or "")))
                    for r in D.rows]
        self.at = {}
        self.week_keys = defaultdict(set)       # (season, week) -> skill keys with a row
        for i, r in enumerate(D.rows):
            if self.key[i]:
                self.at[(r["season"], r["week"], r["pos"], self.key[i])] = i
                if r["pos"] in SKILL:
                    self.week_keys[(r["season"], r["week"])].add(self.key[i])
        t = time.time()
        self.walk = E.walk(D, self.cols, lambda p: OM.FEATURES[p], seasons=list(seasons), positions=("K", "DEF"),
                           calib=False)
        log(f"own_model walk-forward (K, DEF) {time.time() - t:.0f}s")

    def actual(self, s, w, pos, key, team):
        i = self.at.get((s, w, pos, key))
        if i is None or self.D.rows[i]["team"] != team or self.D.rows[i].get("actual") is None:
            return None, None
        return float(self.D.actual[i]), bool(self.D.graded[i])

    def mean0(self, s, w0, pos, key, team):
        i = self.at.get((s, w0, pos, key))
        if i is None or self.D.rows[i]["team"] != team or np.isnan(self.walk[i]):
            return None, None
        return float(self.walk[i]), self.D.rows[i].get("model")


def nfl_actuals(src, s):
    """nflverse actuals for the whole season: {(team, week, gsis): kicker points}, {(team, week): defence points}."""
    full = src.ctx(s, 23).cur
    kact = {}
    for r in full.pw:
        if r["position"] == "K":
            kact[(r["team"], int(r["week"]), r["player_id"])] = kdef.kicker_points(r, src.scoring)
    dact = {}
    for (team, wk), row in full.team_rows.items():
        g, sc = full.games.get((team, wk)), full.score.get((team, wk))
        if g and sc is not None:
            dact[(team, wk)] = kdef.defense_points(row, full.team_rows.get((g["opp"], wk)), sc[1], src.scoring)
    return kact, dact


def run(s: int):
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    G, _ = LN.load()
    feed = json.loads(gzip.decompress(FEED.read_bytes()))
    src = RL.Source()
    st = Store([s])
    D = st.D
    kact, dact = nfl_actuals(src, s)
    gid = {(g["week"], t): g["id"] for g in G[s] for t in (g["home"], g["away"])}
    cached = defaultdict(list)
    rows_file = ROWS if ROWS.exists() else RL.ROWS_CACHE
    # LINEEST_GROUP_C_ONLY=1 (the weekly season guard, train_weekly.le_child): no group-A rows file is read, so no
    # group-A row is made; groups B and C (the guard's line-reading rows) come from the row store alone, unchanged.
    c_only = os.environ.get("LINEEST_GROUP_C_ONLY") == "1"
    for r in ([] if c_only else json.loads(gzip.decompress(rows_file.read_bytes()))):
        if r["s"] == s and r["h"] in HS and r["w0"] in W0S:
            cached[r["w0"]].append(r)
    chk = Counter(e0_max=0.0)
    vw_max = v0_max = 0.0
    K, DF, SK, lines_out = [], [], [], {}
    groups = Counter()
    for w0 in W0S:
        table = line_table(G, feed, s, w0)
        if not table:
            continue
        ctx = src.ctx(s, w0)
        d = ctx.cur
        swap = LineSwap(d, w0, table)
        check_origin(ctx, swap, G, s, w0, table, chk)
        lines_out[w0] = {w: {t: {v: list(x) for v, x in row.items()} for t, row in tab.items()} for w, tab in table.items()}
        km, dm = kdef.KickerModel(ctx), kdef.DefenseModel(ctx)
        assert dm.components is None
        # ---- K
        kicks = {g: {w: t for w, t in ws.items() if w < w0} for g, ws in kdef.kick_weeks(d).items()}
        synth = {}
        for g, ws in kicks.items():
            if ws:
                synth["gsis:" + g] = {"player_id": "gsis:" + g, "gsis_id": g, "position": "K", "status": "Active",
                                      "team": ws[max(ws)], "full_name": g}
        tk = kdef.team_kickers(synth, w0, kicks, lambda sp: sp.get("gsis_id"))
        by_team = kdef.kicks_by_team(d.pw)
        n_team = Counter(tk.values())
        for sid, team in sorted(tk.items()):
            sp, g = synth[sid], synth[sid]["gsis_id"]
            base0 = km.project(sid, sp, team, w0)
            mean0, row_model = st.mean0(s, w0, "K", g, team)
            k = MX.scale(base0, mean0) if base0 is not None and mean0 is not None else None
            for w in table:
                if (team, w) not in d.games or team not in table[w]:
                    continue
                vals = by_variant(swap, table, w, team, lambda: km.project(sid, sp, team, w))
                same_line_same_value(table, w, team, vals, chk)
                act, graded = st.actual(s, w, "K", g, team)
                nfl = kact.get((team, w, g))
                K.append({"s": s, "w0": w0, "h": w - w0, "w": w, "pos": "K", "id": g, "team": team,
                          "opp": d.games[(team, w)]["opp"], "game": gid[(w, team)],
                          "incumbent": kdef.kicker_status(by_team, g, team, w0) == "incumbent",
                          "n_team": n_team[team], "kicked": nfl is not None,
                          "actual": act if act is not None else nfl, "actual_src": "sleeper" if act is not None else
                          ("nflverse" if nfl is not None else None), "actual_nfl": nfl, "graded_row": graded,
                          "k": r4(k), "base0": r4(base0), "mean0": r4(mean0), "row_model0": row_model,
                          "val": {v: r4(x) for v, x in vals.items()}})
        # ---- DEF
        for w in table:
            for team in sorted(table[w]):
                vals = by_variant(swap, table, w, team, lambda: dm.project(team, w))
                same_line_same_value(table, w, team, vals, chk)
                base0 = dm.project(team, w0)
                mean0, row_model = st.mean0(s, w0, "DEF", team, team)
                k = MX.scale(base0, mean0) if base0 is not None and mean0 is not None else None
                act, graded = st.actual(s, w, "DEF", team, team)
                nfl = dact.get((team, w))
                DF.append({"s": s, "w0": w0, "h": w - w0, "w": w, "pos": "DEF", "id": team, "team": team,
                           "opp": d.games[(team, w)]["opp"], "game": gid[(w, team)],
                           "actual": act if act is not None else nfl, "actual_src": "sleeper" if act is not None else
                           ("nflverse" if nfl is not None else None), "actual_nfl": nfl, "graded_row": graded,
                           "k": r4(k), "base0": r4(base0), "mean0": r4(mean0), "row_model0": row_model,
                           "val": {v: r4(x) for v, x in vals.items()}})
        # ---- SKILL, group A: a matrix row at w0 (served by today's method, no line read)
        profs = {}
        own = LW.base_own_wanted()
        for r in cached.get(w0, []):
            g, w, pos = r["key"], r["w"], r["pos"]
            team = D.rows[r["i"]]["team"]
            if g not in profs:
                profs[g] = ctx.profile("gsis:" + g, {"player_id": "gsis:" + g, "gsis_id": g, "position": pos,
                                                     "full_name": D.rows[r["i"]].get("name") or g, "team": team})
            prof = profs[g]
            if not prof or w not in table or team not in table[w]:
                chk["skill_a_skipped"] += 1
                continue
            vals = by_variant(swap, table, w, team, lambda: ctx.skill_week(prof, w)["exp_pts"])
            same_line_same_value(table, w, team, vals, chk)
            if r.get("Vw") is not None:
                vw_max = max(vw_max, abs(vals["e0"] - r["Vw"]))
            L, N, neu = r["L"], r["N"], r["neutral"]
            x0 = ctx.skill_week(prof, w0)
            v0 = None if x0 is None else x0["exp_pts"]
            if v0 is not None and r.get("V0") is not None:
                v0_max = max(v0_max, abs(v0 - r["V0"]))
            served = {}
            for basis in ("mean", "median"):
                bo = LW.base_own_value(N, neu, L) if own else None
                served[basis] = LW.weekly({w0: L, w0 + 1: N, w: 0.0}, w0, next_v=N, neutral_v=neu, level_v=L, pos=pos,
                                          basis=basis, base_own=bo)[w]
            SK.append({"s": s, "w0": w0, "h": r["h"], "w": w, "pos": pos, "id": g, "team": team,
                       "opp": d.games[(team, w)]["opp"], "game": gid[(w, team)], "cluster": r["cluster"], "group": "A",
                       "name": D.rows[r["i"]].get("name") or g,
                       "reads_line": False, "actual": r["actual"], "L": r4(L), "N": r4(N), "neutral": r4(neu),
                       "k": r4(MX.scale(v0, L)), "V0": r4(v0), "served": served["mean"],
                       "served_median": served["median"], "vol": {v: r4(x) for v, x in vals.items()}})
            groups[("A", r["h"])] += 1
        # ---- SKILL, groups B and C: graded in week w0 + h with no matrix row at w0
        a_keys, b_keys = st.week_keys[(s, w0)], st.week_keys[(s, w0 + 1)]
        for w in table:
            for i in np.where((D.season == s) & (D.week == w) & np.isin(D.pos, SKILL) & D.graded)[0]:
                g, r = st.key[i], D.rows[i]
                if not g or g in a_keys:
                    continue
                if g in b_keys:
                    groups[("B", w - w0)] += 1
                    continue
                team, pos = r["team"], r["pos"]
                last = d.last_team.get(g) or (ctx.prev.last_team.get(g) if ctx.prev is not None else None)
                if last != team or team not in table[w]:
                    groups[("C_other_team_or_unknown", w - w0)] += 1
                    continue
                if g not in profs:
                    profs[g] = ctx.profile("gsis:" + g, {"player_id": "gsis:" + g, "gsis_id": g, "position": pos,
                                                         "full_name": r.get("name") or g, "team": team})
                prof = profs[g]
                if not prof or prof["team"] != team:
                    groups[("C_no_profile", w - w0)] += 1
                    continue
                vals = by_variant(swap, table, w, team, lambda: ctx.skill_week(prof, w)["exp_pts"])
                same_line_same_value(table, w, team, vals, chk)
                SK.append({"s": s, "w0": w0, "h": w - w0, "w": w, "pos": pos, "id": g, "team": team,
                           "opp": d.games[(team, w)]["opp"], "game": gid[(w, team)], "cluster": str(D.cluster[i]),
                           "group": "C", "name": r.get("name") or g, "reads_line": True, "actual": float(D.actual[i]), "k": 1.0,
                           "served": round(vals["e0"], 1), "vol": {v: r4(x) for v, x in vals.items()}})
                groups[("C", w - w0)] += 1
        log(f"{s} W{w0}: K {len(K)} DEF {len(DF)} SKILL {len(SK)} ({time.time() - t0:.0f}s)")
    # control rank at the origin (1 = best), within (w0, h, position)
    for rows, val in ((K, lambda r: r["val"]["e0"]), (DF, lambda r: r["val"]["e0"]), (SK, lambda r: r["served"])):
        grp = defaultdict(list)
        for r in rows:
            grp[(r["w0"], r["h"], r["pos"])].append(r)
        for rs in grp.values():
            for n, r in enumerate(sorted(rs, key=lambda r: -val(r)), 1):
                r["rank"] = n
            if rs[0]["pos"] in ("K", "DEF"):   # and on the served (scaled) control
                for n, r in enumerate(sorted(rs, key=lambda r: -round(round(val(r), 1) * (r["k"] or 1.0), 1)), 1):
                    r["rank_k"] = n
    lvl = defaultdict(dict)                    # skill: rank of this week's level among the origin's matrix rows
    for r in SK:
        if r["group"] == "A":
            lvl[(r["w0"], r["pos"])][r["id"]] = r["L"]
    order = {k: {g: n for n, (g, _) in enumerate(sorted(v.items(), key=lambda x: -x[1]), 1)} for k, v in lvl.items()}
    for r in SK:
        r["rank_level"] = order.get((r["w0"], r["pos"]), {}).get(r["id"])
    meta = {"season": s, "variants": VARIANTS, "checks": {**chk, "skill_vol_e0_vs_rows_Vw_max": round(vw_max, 9),
                                             "skill_V0_vs_rows_V0_max": round(v0_max, 9)},
            "skill_rows_file": None if c_only else str(rows_file.relative_to(ROOT)),
            "skill_rows_made": None if c_only else time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                  time.gmtime(rows_file.stat().st_mtime)),
            "group_c_only": c_only,
            "skill_groups": {f"{a}|h{h}": n for (a, h), n in sorted(groups.items())},
            "r1_lean": {"base_own_wanted": bool(own), "share": LW.R1_FLAT_SHARE, "bases": LW.R1_FLAT_BASES},
            "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0)}
    for name, rows in (("K", K), ("DEF", DF), ("SKILL", SK)):
        (OUT / f"frame_{name}_{s}.json").write_text(json.dumps({"meta": meta, "rows": rows}))
    (OUT / f"frame_LINES_{s}.json").write_text(json.dumps({"meta": meta, "lines": lines_out}))
    log(json.dumps(meta["checks"]), meta["skill_groups"])


def summary():
    out = {"readers": {}, "checks": {}, "skill_groups": {}}
    for s in SEASONS:
        for name in ("K", "DEF", "SKILL"):
            f = OUT / f"frame_{name}_{s}.json"
            if not f.exists():
                continue
            F = json.loads(f.read_text())
            out["checks"][s], out["skill_groups"][s] = F["meta"]["checks"], F["meta"]["skill_groups"]
            rows = F["rows"]
            c = out["readers"].setdefault(name, {}).setdefault(s, {})
            c["rows"] = len(rows)
            c["by_h"] = dict(sorted(Counter(r["h"] for r in rows).items()))
            c["with_actual"] = sum(r["actual"] is not None for r in rows)
            c["pick_differs_from_e0"] = sum(abs((r.get("val") or r["vol"])["pick"] - (r.get("val") or r["vol"])["e0"]) > 1e-9
                                            for r in rows)
            c["cl_missing"] = sum("cl" not in (r.get("val") or r["vol"]) for r in rows)
            if name == "K":
                c["kicked"] = sum(r["kicked"] for r in rows)
                c["kicked_incumbent"] = sum(r["kicked"] and r["incumbent"] for r in rows)
                c["teams_with_2_kickers_rows"] = sum(r["n_team"] > 1 for r in rows)
            if name in ("K", "DEF"):
                c["k_known"] = sum(r["k"] is not None for r in rows)
                c["actual_sleeper"] = sum(r["actual_src"] == "sleeper" for r in rows)
                c["startable_with_actual"] = sum(r["rank"] <= TOP[name] and r["actual"] is not None
                                                 and r.get("kicked", True) for r in rows)
            else:
                c["by_pos"] = dict(Counter(r["pos"] for r in rows))
                c["reads_line"] = sum(r["reads_line"] for r in rows)
                c["reads_line_served_changes_pick"] = sum(r["reads_line"] and round(r["vol"]["pick"], 1) != r["served"]
                                                          for r in rows)
                c["startable"] = sum(r["rank"] <= TOP[r["pos"]] for r in rows)
                c["startable_reads_line"] = sum(r["rank"] <= TOP[r["pos"]] and r["reads_line"] for r in rows)
    (OUT / "frame_summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    print(json.dumps(out, sort_keys=True))


def live(s: int, w0: int):
    """The control against the live functions on one origin: kdef's .ros weeks, waivers.kdef_ros_live with the
    frame's (base, mean) as the matrix row, and Ctx.skill_ros_live with the cached own_model values as the
    matrix / next-week rows, each against the frame's stored control."""
    import waivers
    src = RL.Source()
    ctx = src.ctx(s, w0)
    km, dm = kdef.KickerModel(ctx), kdef.DefenseModel(ctx)
    res = Counter()
    worst = defaultdict(float)
    for name in ("K", "DEF"):
        for r in json.loads((OUT / f"frame_{name}_{s}.json").read_text())["rows"]:
            if r["w0"] != w0:
                continue
            sid = "gsis:" + r["id"] if name == "K" else r["team"]
            sp = {"player_id": sid, "gsis_id": r["id"], "position": "K", "team": r["team"]}
            ros = km.ros(sid, sp, r["team"], w0) if name == "K" else dm.ros(r["team"], w0)
            a = abs(ros["weekly"][r["w"]] - round(r["val"]["e0"], 1))
            ctx.matrix_values = ({sid: {"base": r["base0"], "mean": r["mean0"], "healthy": r["mean0"]}}
                                 if r["k"] is not None else {})
            ctx.next_values = {}
            got = waivers.kdef_ros_live(ctx, sid, ros["weekly"], w0)["weekly"][r["w"]]
            b = abs(got - round(round(r["val"]["e0"], 1) * (r["k"] or 1.0), 1))
            res[name] += 1
            worst[name + " ros"], worst[name + " kdef_ros_live"] = max(worst[name + " ros"], a), max(worst[name + " kdef_ros_live"], b)
            if r.get("row_model0") is not None and r["base0"] is not None:
                worst[name + " base0 vs matrix row model"] = max(worst[name + " base0 vs matrix row model"],
                                                                 abs(r["base0"] - r["row_model0"]))
                res[name + " rows with a matrix row at w0"] += 1
    for r in json.loads((OUT / f"frame_SKILL_{s}.json").read_text())["rows"]:
        if r["w0"] != w0:
            continue
        sid = "gsis:" + r["id"]
        prof = ctx.profile(sid, {"player_id": sid, "gsis_id": r["id"], "full_name": r["name"], "position": r["pos"],
                                 "team": r["team"]})
        if r["group"] == "A":
            ctx.matrix_values = {sid: {"base": r["V0"], "healthy": r["L"], "mean": r["L"], "neutral": r["neutral"],
                                       "neutral_med": r["neutral"]}}
            ctx.next_values = {sid: {"healthy": r["N"], "mean": r["N"]}} if r["N"] is not None else {}
            ctx.base_raw_values = {"live": {sid: {"healthy": r["L"], "mean": r["L"], "neutral": r["neutral"],
                                                  "neutral_med": r["neutral"]}},
                                   "next": {sid: {"healthy": r["N"], "mean": r["N"]}} if r["N"] is not None else {}}
        else:
            ctx.matrix_values, ctx.next_values, ctx.base_raw_values = {}, {}, {}
        got = ctx.skill_ros_live(prof, sid, w0)
        key = "SKILL " + r["group"]
        res[key] += 1
        worst[key + " skill_ros_live"] = max(worst[key + " skill_ros_live"], abs(got["weekly"][r["w"]] - r["served"]))
        if r["group"] == "A":
            res["SKILL A later=own_neutral"] += got.get("later") == "own_neutral"
    print(json.dumps({"origin": [s, w0], "rows": res, "max_abs_diff": {k: round(v, 6) for k, v in worst.items()}},
                     sort_keys=True, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "run":
        for y in sys.argv[2:]:
            run(int(y))
    elif cmd == "rows":      # the group A values (L, N, neutral) on today's own_model; reports/ is not written
        OUT.mkdir(parents=True, exist_ok=True)
        ROWS.write_bytes(gzip.compress(json.dumps(RL.build()).encode(), 5))
    elif cmd == "summary":
        summary()
    elif cmd == "live":
        live(int(sys.argv[2]), int(sys.argv[3]))
    else:
        sys.exit(__doc__)
