"""Part B: in-season breakouts, adaptive levels and new-player acclimation, tested as hypotheses
(offline; numpy). Writes reports/own_model_breakout.json.

    python scripts/own_model_breakout.py

The case studies (Kenneth Walker, KC 2026; Jaxon Smith-Njigba, SEA 2025) are where the hypotheses
come from, not the test. Each hypothesis is a point-in-time trigger (only games before the week),
and every trigger is tested on ALL eligible RB/WR/TE player-weeks 2021-26:
  - trigger count (player-weeks, and player-seasons where it first fires);
  - persistence: over his next 4 games, how often he beats his prior level (om_shr: points a game,
    this and last season, shrunk), by how much, and how long it lasts (games until his trailing
    3-game average falls back under the prior);
  - what our model misses: the control's residual (actual - projection) over those games;
  - rolling-origin MAE (own_model with the trigger's inputs vs the control, identical rows, paired by
    team-game): pooled, per season, on the triggered rows, and the player-season catch-up view;
  - the verdict: own_model.adopt_verdict (2-SE, or sound-and-not-harmful).
The control is own_model as adopted in Part A (scripts/own_model.py FEATURES as committed).
"""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_model_exp2 as X2  # noqa: E402
import own_views as V  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "own_model_breakout.json"
SKILL = ("RB", "WR", "TE")
SEASONS = range(2020, 2027)


def norm(n: str) -> str:
    n = re.sub(r"[^a-z ]", "", (n or "").lower())
    return re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n).strip()


def _f(v):
    try:
        x = float(v)
        return 0.0 if math.isnan(x) else x
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------------------
# Game-level extras: snap share and PFR broken tackles, matched by name, team and week
# ---------------------------------------------------------------------------
def extras() -> dict:
    """{(gsis, season, week): {"snap": offense pct, "brk": rushing broken tackles, "pcar": PFR carries,
    "yaco": rushing yards after contact}}."""
    out = {}
    for s in SEASONS:
        key = {}
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] == "REG" and r["position"] in SKILL:
                    key[(norm(r["player_display_name"]), r["team"], int(r["week"]))] = r["player_id"]
        p = CACHE / f"snap_counts_{s}.csv"
        if p.exists():
            with p.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r["game_type"] != "REG":
                        continue
                    g = key.get((norm(r["player"]), r["team"], int(r["week"])))
                    if g:
                        out.setdefault((g, s, int(r["week"])), {})["snap"] = _f(r["offense_pct"])
        p = CACHE / f"advstats_week_rush_{s}.csv"
        if p.exists():
            with p.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r["game_type"] != "REG":
                        continue
                    g = key.get((norm(r["pfr_player_name"]), r["team"], int(r["week"])))
                    if g:
                        d = out.setdefault((g, s, int(r["week"])), {})
                        d["brk"] = _f(r["rushing_broken_tackles"])
                        d["pcar"] = _f(r["carries"])
                        d["yaco"] = _f(r["rushing_yards_after_contact"])
    return out


# Point-in-time trend features: own_model.trend (the same code the board runs)
THR = {**OM.TREND, "ays": 0.10, "eff": 0.25, "snap": 0.15, "bell_now": 0.60, "bell_before": 0.50}
KAL_RATIOS = OM.KAL_RATIOS
BRK_K = OM.BRK_K


def trend(hist, ex, g, s, w, pos, team, shr):
    hist.extra = ex
    return OM.trend(hist, g, s, w, pos, team, shr)


def triggers(f: dict, r: dict, pos: str) -> dict:
    """{name: bool} for one row (point-in-time features f, row r)."""
    st = f.get("b_step")
    T = {}
    T["usage_up"] = st is not None and st >= THR["usage"][pos]
    T["usage_down"] = st is not None and st <= -THR["usage"][pos]
    T["eff_up"] = f.get("b_eff", 0.0) >= THR["eff"]
    T["eff_down"] = f.get("b_eff", 0.0) <= -THR["eff"]
    T["snap_up"] = f.get("b_snap_step", 0.0) >= THR["snap"]
    T["new_role"] = T["usage_up"] and (r.get("om_newteam") == 1.0 or V.events(r)["qb_change"] or r.get("om_mate_out") == 1.0)
    T["form_hot"] = f.get("b_form", 0.0) >= max(3.0, THR["form"] * (r.get("om_shr") or 0.0))
    T["form_cold"] = f.get("b_form", 0.0) <= -max(3.0, THR["form"] * (r.get("om_shr") or 0.0))
    if pos == "RB":
        T["bell_cow"] = f.get("b_l3_sh", 0.0) >= THR["bell_now"] and (f.get("b_prior_sh") or 1.0) < THR["bell_before"]
        T["brk_top"] = f.get("b_brk", 0.0) >= BRK_TOP
    else:
        T["ays_up"] = f.get("b_ays_step", 0.0) >= THR["ays"]
        T["wopr_up"] = f.get("b_wopr_step", 0.0) >= 0.15
        T["pass_rate_up"] = f.get("b_pr_shift", 0.0) >= THR["pass_rate"]
    return T


BRK_TOP = 0.11   # set from the 2020 distribution in main() (top fifth of backs)


# ---------------------------------------------------------------------------
class BLab(X2.Lab):
    def __init__(self, log=print):
        E.LAYER = True
        super().__init__(log)
        t = time.time()
        hist = E.history_from_cache()
        ex = extras()
        D = self.D
        self.F = []
        for i, r in enumerate(D.rows):
            if r["pos"] in SKILL:
                self.F.append(trend(hist, ex, self.key[i], r["season"], r["week"], r["pos"], r.get("team"),
                                    float(r.get("om_shr") or 0.0)))
            else:
                self.F.append({})
        global BRK_TOP
        b20 = [f["b_brk"] for f, r in zip(self.F, D.rows) if r["season"] == 2020 and r["pos"] == "RB" and "b_brk" in f
               and (r.get("om_g") or 0) >= 4]
        if b20:
            BRK_TOP = float(np.quantile(b20, 0.8))
        self.T = [triggers(f, r, r["pos"]) if r["pos"] in SKILL else {} for f, r in zip(self.F, D.rows)]
        self.tnames = sorted({k for t in self.T for k in t})
        log(f"trend features and triggers ({time.time() - t:.0f}s); broken-tackle top fifth >= {BRK_TOP:.3f}")

    def col(self, name):
        return np.array([f.get(name, 0.0) or 0.0 for f in self.F], float)

    def tmask(self, name):
        return np.array([bool(t.get(name)) for t in self.T])

    # -- trigger statistics ---------------------------------------------------------
    def trigger_stats(self, name, pos):
        D, base = self.D, self.R.base
        by = defaultdict(list)
        for i in np.where(np.isin(D.season, E.TARGETS) & (D.pos == pos))[0]:
            by[(self.key[i], int(D.season[i]))].append(i)
        fires, hits_p, hits_m, eff_p, eff_m, dur = 0, 0, 0, [], [], []
        rows_on = 0
        for (_k, _s), idx in by.items():
            idx.sort(key=lambda i: D.week[i])
            first = next((j for j, i in enumerate(idx) if self.T[i].get(name)), None)
            rows_on += sum(1 for i in idx if self.T[i].get(name))
            if first is None:
                continue
            nxt = [i for i in idx[first:first + 4] if D.graded[i] and not np.isnan(base[i])]
            if len(nxt) < 2:
                continue
            fires += 1
            prior = float(D.rows[idx[first]].get("om_shr") or 0.0)
            act = D.actual[nxt]
            hits_p += act.mean() > prior
            hits_m += (act - base[nxt]).mean() > 0
            eff_p.append(act.mean() - prior)
            eff_m.append((act - base[nxt]).mean())
            seq = [D.actual[i] for i in idx[first:] if D.trainable[i]]
            k = 0
            for j in range(len(seq)):
                tr = statistics.mean(seq[max(0, j - 2):j + 1])
                if (tr > prior) == (eff_p[-1] > 0):
                    k += 1
                else:
                    break
            dur.append(k)
        if not fires:
            return {"fires": 0, "rows_on": rows_on}
        se = lambda v: statistics.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else None  # noqa: E731
        return {"rows_on": rows_on, "fires": fires, "hit_vs_prior": round(hits_p / fires, 3),
                "hit_vs_model": round(hits_m / fires, 3),
                "beats_prior_by": round(statistics.mean(eff_p), 2), "beats_prior_se": round(se(eff_p) or 0, 2),
                "model_resid": round(statistics.mean(eff_m), 2), "model_resid_se": round(se(eff_m) or 0, 2),
                "lasts_games_median": statistics.median(dur)}

    def baseline_resid(self, pos):
        """The control's mean residual over all graded rows of the position (the median model runs
        about 1 point under the mean, so this is the comparison for model_resid)."""
        D, b = self.D, self.R.base
        m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(b)
        return round(float((D.actual[m] - b[m]).mean()), 2)


# ---------------------------------------------------------------------------
HYP = {
    # name: (positions, trigger, extra inputs, why it should matter)
    "usage step-up": (SKILL, "usage_up", ["b_step"], "share of team targets (RB: carries) over the last 3 games above his "
                      "earlier share: a new role (JSN 2025 from Week 1, Walker at KC)"),
    "usage step-down": (SKILL, "usage_down", ["b_step"], "the reverse: a lost role"),
    "air-yards share step-up": (("WR", "TE"), "ays_up", ["b_ays_step"], "deep targets carry more points; JSN's air-yards "
                                "share went 0.2-0.3 to 0.5+"),
    "WOPR step-up": (("WR", "TE"), "wopr_up", ["b_wopr_step"], "WOPR = 1.5 target share + 0.7 air-yards share"),
    "efficiency above prior": (SKILL, "eff_up", ["b_eff"], "PPR per opportunity 25%+ over his prior for 4 games"),
    "efficiency below prior": (SKILL, "eff_down", ["b_eff"], "the reverse"),
    "snap share step-up": (SKILL, "snap_up", ["b_snap_step"], "snaps lead usage"),
    "new role after a change": (SKILL, "new_role", ["b_step"], "a usage step-up with a new team, a new QB or a teammate out"),
    "bell cow emerges (RB)": (("RB",), "bell_cow", ["b_l3_sh"], "60%+ of RB carries over the last 3, under 50% before"),
    "broken tackles (RB talent)": (("RB",), "brk_top", ["b_brk", "b_yaco"], "broken tackles and yards after contact per "
                                   "carry, shrunk by 60 carries: 'every good RB has it'"),
    "pass-rate shift (play caller, WR/TE)": (("WR", "TE"), "pass_rate_up", ["b_pr_shift"], "team pass rate last 4 vs last "
                                             "season: a play-caller change (no free OC data; head-coach PROE is `coach`)"),
    "form hot": (SKILL, "form_hot", ["b_form"], "last 3 games' points 30%+ (3+) over his level"),
    "form cold": (SKILL, "form_cold", ["b_form"], "the reverse"),
}


def run_hypotheses(L: BLab, out: dict):
    out["hypotheses"] = {}
    for name, (positions, trig, inputs, why) in HYP.items():
        tm = L.tmask(trig)
        ov = {n: L.col(n) for n in inputs}
        ov[f"T_{trig}"] = tm.astype(float)
        ov[f"T_{trig}_x"] = tm.astype(float) * L.col(inputs[0])
        L.cols.cache.update(ov)   # the new columns are read by name (no field of the rows)
        res = {"why": why, "trigger": trig, "positions": {}}
        for pos in positions:
            st = L.trigger_stats(trig, pos)
            st["all_rows_resid"] = L.baseline_resid(pos)
            res["positions"][pos] = {"stats": st}
        # (a) the continuous signal as an input; (b) the trigger and trigger x signal
        for tag, add in (("signal", inputs), ("trigger", [f"T_{trig}", f"T_{trig}_x"])):
            pred = L.walk(X2.names_with(X2.BASE, add=add, positions=positions), positions=positions)
            j = L.judge(f"{name}: {tag}", pred, None, why, extra_mask=tm)
            for pos in positions:
                d = j["positions"][pos]
                res["positions"][pos][tag] = {"pooled": d["pooled"], "seasons": d["seasons"], "subset": d["subset"],
                                              "adopt": d["adopt"], "path": d["path"], "reasons": d["reasons"]}
            res[f"player_season_{tag}"] = j["player_season"]
        out["hypotheses"][name] = res
        for pos in positions:
            st = res["positions"][pos]["stats"]
            L.log(f"   {pos} {name}: fires {st.get('fires')} (rows {st.get('rows_on')}), beats prior "
                  f"{st.get('hit_vs_prior')} by {st.get('beats_prior_by')}, beats model {st.get('hit_vs_model')} "
                  f"(resid {st.get('model_resid')} vs all {st['all_rows_resid']}), lasts {st.get('lasts_games_median')}")


def run_levels(L: BLab, out: dict):
    """Adaptive levels: a Kalman local level of points (and of opportunities), with change-point
    boosts, beside or in place of the season-long level (om_shr)."""
    out["levels"] = {}
    for n in [f"b_kal{r}" for r in KAL_RATIOS] + ["b_kal_ad", "b_kalo", "b_kalo_ad"]:
        L.cols.cache[n] = L.col(n)
    variants = {f"+ kalman points (q/r {r})": {"add": [f"b_kal{r}"]} for r in KAL_RATIOS}
    variants["+ kalman points, change-point boost"] = {"add": ["b_kal_ad"]}
    variants["om_shr -> kalman points (q/r 0.05)"] = {"replace": {"om_shr": "b_kal0.05"}}
    variants["om_shr -> kalman, change-point boost"] = {"replace": {"om_shr": "b_kal_ad"}}
    variants["+ kalman opportunities (+ boost)"] = {"add": ["b_kalo", "b_kalo_ad"]}
    why = "players change within a season: a level that moves with the evidence (Kalman, variance by position)"
    for name, v in variants.items():
        pred = L.walk(X2.names_with(X2.BASE, replace=v.get("replace"), add=v.get("add")))
        j = L.judge(f"level: {name}", pred, None, why)
        out["levels"][name] = {p: {k: j["positions"][p][k] for k in ("pooled", "seasons", "adopt", "path", "reasons")}
                               for p in SKILL}
        out["levels"][name]["player_season"] = j["player_season"]


def run_acclimation(L: BLab, out: dict):
    """Do rookies and players on a new team / with a new QB improve over their first games?
    Curve: by game number (1-2, 3-4, 5-8, 9+), targets a game, catch rate and PPR per target from
    his game lines, and the control's residual; then a games-with-team input."""
    D, base = L.D, L.R.base
    hist = E.history_from_cache()
    gwt, gnfl = L.col("b_gwt"), L.col("b_gnfl")
    rook = L.cols.col("om_rookie")
    curves = {}
    for grp, m0 in (("rookie", (rook == 1) & (gnfl < 17)), ("new team (veteran)", (gwt < 17) & (gnfl > gwt + 3) & (rook == 0))):
        for pos in SKILL:
            m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base) & m0
            bins = {"1-2": (0, 2), "3-4": (2, 4), "5-8": (4, 8), "9-16": (8, 16)}
            c = {}
            for b, (lo, hi) in bins.items():
                k = m & (gwt >= lo) & (gwt < hi) if grp != "rookie" else m & (gnfl >= lo) & (gnfl < hi)
                if k.sum() < 30:
                    continue
                c[b] = {"n": int(k.sum()), "resid": round(float((D.actual[k] - base[k]).mean()), 2),
                        "resid_se": round(float((D.actual[k] - base[k]).std() / math.sqrt(k.sum())), 2)}
            curves[f"{grp}|{pos}"] = c
    # game lines by game number with the team (all veterans who changed teams; rookies)
    raw = defaultdict(lambda: defaultdict(list))
    for g, games in hist.games.items():
        team_n = defaultdict(int)
        for i, ((s, w), gm) in enumerate(games):
            if gm["pos"] not in SKILL or s < 2020:
                continue
            team_n[(gm["team"])] += 1
            n = team_n[gm["team"]]
            new = i >= 8 and n <= 16 and n < i   # a veteran with 8+ earlier games, new to this team
            if not new:
                continue
            b = "1-2" if n <= 2 else "3-4" if n <= 4 else "5-8" if n <= 8 else "9-16"
            raw[gm["pos"]][b].append((gm["tgt"], gm["recs"], gm["rec"], gm["pts"]))
    lines = {}
    for pos, bb in raw.items():
        lines[pos] = {}
        for b in ("1-2", "3-4", "5-8", "9-16"):
            xs = bb.get(b, [])
            if not xs:
                continue
            t = sum(x[0] for x in xs)
            lines[pos][b] = {"n": len(xs), "tgt_g": round(t / len(xs), 2), "catch": round(sum(x[1] for x in xs) / t, 3) if t else None,
                             "ppt": round(sum(x[2] for x in xs) / t, 3) if t else None,
                             "ppr_g": round(statistics.mean(x[3] for x in xs), 2)}
    out["acclimation"] = {"residual_curves": curves, "new_team_game_lines": lines}
    # the input: early games with the team / in the league (log), for rookies and new-team veterans
    # 2020 rows: history starts that season, so "new team" can't be seen; the ramp is left flat there
    # (an almost constant training column made the 2021 Week 2 fit explode).
    ok = D.season >= 2021
    newt = ok & (gwt < 8) & (gnfl > gwt + 3)
    rk = ok & (rook == 1) & (gnfl < 8)
    # as a deficit, exactly 0 once settled (a near-constant column standardised by a tiny SD explodes)
    L.cols.cache["b_new_ramp"] = np.where(newt, np.log1p(8.0) - np.log1p(gwt), 0.0)
    L.cols.cache["b_rook_ramp"] = np.where(rk, np.log1p(8.0) - np.log1p(gnfl), 0.0)
    pred = L.walk(X2.names_with(X2.BASE, add=["b_new_ramp", "b_rook_ramp"]))
    mask = newt | rk
    j = L.judge("acclimation ramp (new team, rookies)", pred, None,
                "players new to a team or the league settle in over their first games", extra_mask=mask)
    out["acclimation"]["test"] = {p: {k: j["positions"][p][k] for k in ("pooled", "seasons", "subset", "adopt", "path",
                                                                        "reasons")} for p in SKILL}


def run_script(L: BLab, out: dict):
    """Roles x game script: a bell cow when favoured (RB), a usage step-up or a WR1 in a high total."""
    D = L.D
    sp, tot = L.cols.col("spread"), L.cols.col("total")
    bell = L.tmask("bell_cow").astype(float)
    lead = L.cols.col("om_lead")
    L.cols.cache["x_bell_spread"] = bell * sp
    L.cols.cache["x_lead_spread"] = lead * sp
    L.cols.cache["x_lead_total"] = lead * tot
    L.cols.cache["x_usage_total"] = L.tmask("usage_up").astype(float) * tot
    out["script"] = {}
    for name, add, pos in (("RB lead back x spread", ["x_lead_spread", "x_bell_spread"], ("RB",)),
                           ("lead receiver x total", ["x_lead_total"], ("WR", "TE")),
                           ("usage step-up x total", ["x_usage_total"], SKILL)):
        pred = L.walk(X2.names_with(X2.BASE, add=add, positions=pos), positions=pos)
        j = L.judge(f"script: {name}", pred, None, "game script shapes a lead role's volume")
        out["script"][name] = {p: {k: j["positions"][p][k] for k in ("pooled", "seasons", "adopt", "path", "reasons")}
                               for p in pos}


def cases(L: BLab, out: dict, preds: dict):
    """The case studies as illustrations: week-by-week projection vs actual."""
    items = L.items(preds)
    want = {"Kenneth Walker": None, "Jaxon Smith-Njigba": None}
    for it in items:
        for n in want:
            if it["name"] and it["name"].startswith(n):
                want[n] = it["key"]
    out["cases"] = {}
    for n, k in want.items():
        for s in (2024, 2025, 2026):
            tr = V.player_track(items, k, s, list(preds))
            if tr:
                out["cases"][f"{n} {s}"] = tr


def columns(L: BLab):
    """Every input the hypotheses use, as columns."""
    for name, (positions, trig, inputs, why) in HYP.items():
        tm = L.tmask(trig)
        for n in inputs:
            L.cols.cache[n] = L.col(n)
        L.cols.cache[f"T_{trig}"] = tm.astype(float)
        L.cols.cache[f"T_{trig}_x"] = tm.astype(float) * L.col(inputs[0])
    for n in [f"b_kal{r}" for r in KAL_RATIOS] + ["b_kal_ad", "b_kalo", "b_kalo_ad"]:
        L.cols.cache[n] = L.col(n)


LEVEL_INPUTS = {"+ kalman points (q/r 0.02)": ["b_kal0.02"], "+ kalman points (q/r 0.05)": ["b_kal0.05"],
                "+ kalman points (q/r 0.15)": ["b_kal0.15"], "+ kalman points, change-point boost": ["b_kal_ad"],
                "+ kalman opportunities (+ boost)": ["b_kalo", "b_kalo_ad"]}


def greedy(L: BLab, out: dict):
    """Per position, as Part A: every variant adopted alone with a positive pooled gain, in order of
    gain; each kept only if the running set still passes adopt_verdict against the control (subset:
    rows where any kept trigger is on) and the step itself isn't worse beyond noise."""
    cands = {p: [] for p in SKILL}
    for name, h in out["hypotheses"].items():
        trig, inputs = HYP[name][1], HYP[name][2]
        for pos, d in h["positions"].items():
            for tag, add in (("signal", inputs), ("trigger", [f"T_{trig}", f"T_{trig}_x"])):
                v = d.get(tag)
                if v and v["adopt"] and (v["pooled"]["gain"] or 0) > 0:
                    cands[pos].append((v["pooled"]["gain"], f"{name}: {tag}", add, trig))
    for name, d in out["levels"].items():
        if name in LEVEL_INPUTS:
            for pos in SKILL:
                v = d[pos]
                if v["adopt"] and (v["pooled"]["gain"] or 0) > 0:
                    cands[pos].append((v["pooled"]["gain"], f"level: {name}", LEVEL_INPUTS[name], None))
    acc = out.get("acclimation", {}).get("test", {})
    for pos, v in acc.items():
        if v["adopt"] and (v["pooled"]["gain"] or 0) > 0:
            cands[pos].append((v["pooled"]["gain"], "acclimation ramp", ["b_new_ramp", "b_rook_ramp"], None))
    # One encoding per idea: hypotheses that read the same signal (usage up / down / new role: b_step;
    # efficiency up / down; form hot / cold), and each Kalman family, keep only their best variant.
    def family(label, add):
        if label.startswith("level: + kalman points"):
            return "kalman points"
        if label.startswith("level: + kalman opp"):
            return "kalman opportunities"
        name = label.split(": ")[0]
        return HYP[name][2][0] if name in HYP else label
    for pos in SKILL:
        best = {}
        for c in cands[pos]:
            f = family(c[1], c[2])
            if f not in best or c[0] > best[f][0]:
                best[f] = c
        cands[pos] = list(best.values())
    final, steps = {}, {}
    pred_all = L.R.base.copy()
    for pos in SKILL:
        cs = sorted(cands[pos], key=lambda c: -c[0])
        cur, cur_in, cur_pred, log = [], [], L.R.base, []
        seen = set()
        for gain, label, add, trig in cs:
            new = [n for n in add if n not in cur_in]
            if not new or tuple(new) in seen:
                continue
            seen.add(tuple(new))
            trial = cur_in + new
            pred = L.walk(X2.names_with(X2.BASE, add=trial, positions=(pos,)), positions=(pos,))
            tab = L.tab(L.R.base, pred, positions=(pos,))
            step = L.tab(cur_pred, pred, positions=(pos,))[pos]["pooled"]
            mask = np.zeros(L.D.n, bool)
            for t in {c[3] for c in cs if c[1] in cur + [label] and c[3]}:
                mask |= L.tmask(t)
            sp = L.subset(L.R.base, pred, mask, pos) if mask.any() else None
            v = OM.adopt_verdict(tab[pos]["seasons"], sp, "each piece is sound (see its own entry)")
            ok = v["adopt"] and (step["z"] is None or step["z"] >= OM.SOUND_Z)
            log.append({"add": label, "inputs": new, "kept": ok, "vs_control": tab[pos]["pooled"], "step": step,
                        "2026_z": v["seasons"].get(2026, {}).get("z"), "reasons": v["reasons"]})
            L.log(f"  {pos} + {label:44s} -> {100 * (tab[pos]['pooled']['pct'] or 0):+.2f}% z {tab[pos]['pooled']['z']} "
                  f"2026 z {v['seasons'].get(2026, {}).get('z')} step z {step['z']} {'KEEP' if ok else 'drop'} {v['reasons']}")
            if ok:
                cur, cur_in, cur_pred = cur + [label], trial, pred
        final[pos] = {"kept": cur, "inputs": cur_in}
        steps[pos] = log
        k = L.D.pos == pos
        pred_all[k] = cur_pred[k]
    out["greedy"] = {"choice": final, "steps": steps}
    j = L.judge("PART B FINAL (greedy per position)", pred_all, None, "every kept change is sound")
    out["final"] = {p: {k: j["positions"][p][k] for k in ("pooled", "seasons", "adopt", "path", "reasons")} for p in SKILL}
    out["final"]["events"] = j["events"]
    out["final"]["player_season"] = j["player_season"]
    return pred_all


def main_greedy():
    """Re-run the acclimation test and the greedy combination on the saved hypothesis results."""
    t = time.time()
    L = BLab()
    out = json.loads(OUT.read_text())
    columns(L)
    run_acclimation(L, out)
    print(f"-- acclimation ({time.time() - t:.0f}s)", flush=True)
    pred = greedy(L, out)
    base = E.baselines(L.D, L.log)["preds"]
    preds = {"own_model": L.R.base, "partB": pred, "live": base["live"], "sleeper": base["raw_sleeper"]}
    cases(L, out, preds)
    out["player_season_reference"] = {
        "own_model vs live": V.player_season_view(L.items({"live": base["live"], "own_model": L.R.base}), "live", "own_model"),
        "own_model vs sleeper": V.player_season_view(L.items({"sleeper": base["raw_sleeper"], "own_model": L.R.base}),
                                                     "sleeper", "own_model"),
        "partB vs own_model": V.player_season_view(L.items({"own_model": L.R.base, "partB": pred}), "own_model", "partB")}
    out["judged"] = {**out.get("judged", {}), **L.results}
    OUT.write_text(json.dumps(E._clean(out), indent=1, default=str))
    print(f"wrote {OUT} ({time.time() - t:.0f}s)")


def main():
    if "--greedy" in sys.argv:
        main_greedy()
        return
    t = time.time()
    L = BLab()
    out = {"control": "own_model as adopted 27 Nov 2026 (Part A)", "thresholds": THR, "brk_top": BRK_TOP}
    run_hypotheses(L, out)
    print(f"-- hypotheses ({time.time() - t:.0f}s)", flush=True)
    run_levels(L, out)
    print(f"-- levels ({time.time() - t:.0f}s)", flush=True)
    run_acclimation(L, out)
    run_script(L, out)
    print(f"-- acclimation, script ({time.time() - t:.0f}s)", flush=True)
    base = E.baselines(L.D, L.log)["preds"]
    preds = {"own_model": L.R.base, "live": base["live"], "sleeper": base["raw_sleeper"]}
    cases(L, out, preds)
    # the player-season view of the control against the live designs and Sleeper (reference)
    out["player_season_reference"] = {
        "own_model vs live": V.player_season_view(L.items({"live": base["live"], "own_model": L.R.base}), "live", "own_model"),
        "own_model vs sleeper": V.player_season_view(L.items({"sleeper": base["raw_sleeper"], "own_model": L.R.base}),
                                                     "sleeper", "own_model")}
    out["judged"] = L.results
    OUT.write_text(json.dumps(E._clean(out), indent=1, default=str))
    print(f"wrote {OUT} ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
