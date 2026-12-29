"""K/DEF priors, task 3: scripts/team_state.py's settings (HFA, SIGMA, LAMBDA, PRIOR_KEEP, MARGIN_CAP, TAU_EARLY),
each derived on the quantity it decides (reports/research_kdef_priors.md, "Team state").

    python scripts/dev/kdefpriors/ts_priors.py register     # one idea per constant, grid in the spec (before a score)
    python scripts/dev/kdefpriors/ts_priors.py sims         # TAU_EARLY's simulations (3 processes, cached)
    python scripts/dev/kdefpriors/ts_priors.py refine       # round-2 grid points registered (then sims again)
    python scripts/dev/kdefpriors/ts_priors.py score        # every variant recorded, json key team_state
    python scripts/dev/kdefpriors/ts_priors.py flips        # step 3: DEF team-weeks whose elim_late flips, 2021-26

Research only (numpy offline); no build loads this. NO NEW EVALUATOR: ratings come from team_state.fit_ratings and
preseason_prior with the setting passed in (as team_state_eval.tune does), playoff odds from team_state.simulate.

ROWS
- Margin constants (HFA, LAMBDA, PRIOR_KEEP, MARGIN_CAP) and SIGMA: one row per played regular-season game, week 1
  on, predicted from ratings fitted on the games before its week (the next game). Cluster = the game week
  (season-week). Seasons 2021-26 read today's chain (ratings start in 2020, sources.FIRST_SEASON, as the live build);
  2013-2020 are pooled only and read a chain that starts in 2012 (team codes OAK, SD, STL mapped to LV, LAC, LA).
- TAU_EARLY: one row per team and week, weeks 1-9 (the mean games played is under 8, so the setting is read; from
  Week 10 it is not read at all and every value is identical). Outcome: the team played a postseason game. Cluster =
  the team's season. 2013-2025 (2026's playoff field is not known yet: no 2026 rows). Six playoff spots a conference
  before 2020 (team_state.PLAYOFF_SPOTS set to 6 for those seasons in this harness only), 1,000 simulations a week
  (the live build draws 2,000), seeds season*100+week + 1000*k for k = 0, 1, 2 (three seeds; a row's probability is
  the mean of the three, 3,000 draws).
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import kd_walk as KD  # noqa: E402
import mod_score as MS  # noqa: E402
import team_state as TS  # noqa: E402

P = KD.P
OUT = KD.OUT
RES = MS.RES
OLD = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
WIDE, LIVE = list(range(2013, 2021)), list(range(2021, 2027))
TAU_WEEKS = range(1, 10)
SEEDS = (0, 1, 2)
SIMS = 1000
SOUND = "a prior, window or shrinkage read from the data it governs, chosen only on earlier seasons"
TODAY = {c: getattr(TS, c) for c in ("HFA", "SIGMA", "LAMBDA", "PRIOR_KEEP", "MARGIN_CAP", "TAU_EARLY")}
KW = {"HFA": "hfa", "LAMBDA": "lam", "MARGIN_CAP": "cap"}
CONSTS = {
    "HFA": {"grid": [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5], "kind": "lin", "lo": 0.0, "hi": None,
            "what": "home-field points"},
    "LAMBDA": {"grid": [0.1875, 0.375, 0.75, 1.5, 3.0, 6.0, 12.0, 24.0], "kind": "geo", "lo": None, "hi": None,
               "what": "ridge: games of average-team (prior) evidence per team"},
    "PRIOR_KEEP": {"grid": [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], "kind": "lin", "lo": 0.0, "hi": 1.0,
                   "what": "share of last season's final rating carried into the new one"},
    "MARGIN_CAP": {"grid": [7.0, 10.0, 14.0, 17.0, 21.0, 24.0, 28.0, 35.0, 99.0], "kind": "lin", "lo": 1.0, "hi": 99.0,
                   "what": "the cap on a game's margin in the rating target (99 = no cap)"},
    "SIGMA": {"grid": [10.0, 11.0, 12.0, 12.5, 13.0, 13.5, 14.0, 15.0, 16.0], "kind": "lin", "lo": 1.0, "hi": None,
              "what": "single-game margin standard deviation in the simulation"},
    "TAU_EARLY": {"grid": [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0], "kind": "lin", "lo": 0.0, "hi": None,
                  "what": "per-team rating shock (sd) before any game, shrinking to TAU by 8 games"},
}
OBJ = {
    "HFA": "next-game margin MAE of the rating-implied spread (hfa + home rating - away rating)",
    "LAMBDA": "next-game margin MAE of the rating-implied spread",
    "PRIOR_KEEP": "next-game margin MAE of the rating-implied spread",
    "MARGIN_CAP": "next-game margin MAE of the rating-implied spread",
    "SIGMA": ("log loss of the home team's win probability as team_state.simulate draws this week's game: "
              "Phi(posted spread / sqrt(SIGMA^2 + 2 tau^2)), tau = today's TAU and TAU_EARLY at the games played "
              "(simulate adds both teams' rating shock to every game); a tie counts half"),
    "TAU_EARLY": "Brier score of the simulated playoff odds against making the playoffs, weeks 1-9",
}


def idea(c):
    return f"kdef_priors.team_state.{c}"


def spec(c):
    k = CONSTS[c]
    rows = ("ROWS: every played regular-season game, predicted from ratings fitted on the games before its week; "
            "2021-26 on today's chain (ratings from 2020), each a season in the season check (2026 one among them); "
            "2013-2020 pooled only, on a chain from 2012. SE clustered by game week (season-week). "
            if c != "TAU_EARLY" else
            "ROWS: team-weeks, weeks 1-9 (the only weeks the setting is read), seasons 2013-2025 (2026's playoff "
            "field is not known: no 2026 rows, said in the verdict); 2021-25 in the season check, 2013-2020 pooled "
            "only (six spots a conference before 2020, set in the harness). 1,000 simulations, three seeds, a row's "
            "probability the mean of the three. SE clustered by team-season (32 a season, minimum cell 30). ")
    second = {"SIGMA": "Reported beside it, not deciding: Brier of the same probability; the same two for the "
                       "rating-implied spread; the calibration of margins (the sd of margin minus posted spread, and "
                       "of margin minus the rating's spread, against the sd the simulation uses). ",
              "TAU_EARLY": "Reported beside it: log loss (clipped at 0.001), by week band 1-3, 4-6, 7-9 (cells). "
              }.get(c, "Reported beside it, not deciding: win-probability Brier and log loss at today's SIGMA, RMSE, "
                       "and the closing line's own MAE as a reference (never an input). ")
    tgt = {"SIGMA": "all rows", "TAU_EARLY": "rows whose playoff odds move 0.005 or more"}.get(
        c, "games whose rating-implied spread moves 0.05 points or more")
    return (f"team_state.{c} ({k['what']}), today {TODAY[c]:g}. Grid round 1: {k['grid']}; round 2 (registered when "
            "added): the half step either side of the round-1 optimum and one step past an edge it lands on (unless "
            f"the stated bound). READERS: team_state.team_state -> matrix.py's row fields playoff_prob and elim_late "
            "(Week 13+ and 'eliminated'; own_model.ELIM_LATE_POS = DEF reads elim_late) and model.py's display. No "
            "served K number; a served DEF number only where a DEF row's elim_late flips (counted in step 3 for a "
            "derived value; if rows flip, the served DEF number is scored through kd_walk as a registered follow-up). "
            f"OBJECTIVE (the registered rule for team_state): {OBJ[c]}. {second}{rows}"
            "PRIMARY nested_wf: season Y reads the grid value with the lowest loss, seasons at equal weight, over the "
            "scored seasons before Y; the first reads today's; ties nearest today's, then the lower. Today's value is "
            "the control and scores exactly 0. Verdict: protocol.verdict, sound path with protocol.season_check "
            f"(pooled z >= -1, targeted z >= -1; targeted rows = {tgt}). Pick-right does not apply (no players are "
            "ranked). Three readings: nested pick for 2027, pooled optimum with a cluster bootstrap 95% interval "
            "(1,000, seed 20261228), plateau centre. Diagnostics: every grid value fixed; cells (week bands); "
            "six_season_only; predict_only not applicable. A pass is wired behind scripts/derived_kdef.py, off.")


# ---------------------------------------------------------------------- games
def schedules():
    rows = []
    with (KD.E.CACHE / "games.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if int(r["season"]) >= 2012:
                r["home_team"], r["away_team"] = OLD.get(r["home_team"], r["home_team"]), OLD.get(r["away_team"], r["away_team"])
                rows.append(r)
    reg = [r for r in rows if r["game_type"] == "REG"]
    live = [r for r in reg if int(r["season"]) >= TS.FIRST_SEASON]
    wide = [r for r in reg if int(r["season"]) <= 2020]
    po = {}
    for r in rows:
        if r["game_type"] != "REG":
            po.setdefault(int(r["season"]), set()).update((r["home_team"], r["away_team"]))
    return live, wide, po


class Chain:
    """Ratings before each week under one setting, on today's chain (2021-26) and the wide one (2013-2020)."""

    def __init__(self):
        self.live, self.wide, self.po = schedules()
        self.games = {s: TS.season_games(self.wide if s <= 2020 else self.live, s) for s in WIDE + LIVE}

    def ratings(self, s, w, wide=None, **kw):
        keep = kw.pop("keep", TS.PRIOR_KEEP)
        kw = {"lam": TS.LAMBDA, "blend": TS.BLEND, "hfa": TS.HFA, "cap": TS.MARGIN_CAP, **kw}
        wide = s <= 2020 if wide is None else wide
        first = TS.FIRST_SEASON
        try:
            if wide:
                TS.FIRST_SEASON = 2012
            prior = TS.preseason_prior(self.wide if wide else self.live, s, keep, **kw)
        finally:
            TS.FIRST_SEASON = first
        games = self.games[s] if wide == (s <= 2020) else TS.season_games(self.wide if wide else self.live, s)
        return TS.fit_ratings([g for g in games if g["week"] < w], prior, **kw)

    def game_rows(self):
        if not hasattr(self, "_g"):
            self._g = [(s, g) for s in WIDE + LIVE for g in sorted(self.games[s], key=lambda g: g["week"]) if g["hs"] is not None]
        return self._g

    def spreads(self, **kw):
        """Rating-implied spread of every played game under a setting."""
        hfa = kw.get("hfa", TS.HFA)
        out, cur, r = [], None, None
        for s, g in self.game_rows():
            if (s, g["week"]) != cur:
                cur, r = (s, g["week"]), self.ratings(s, g["week"], **dict(kw))
            out.append(hfa + r[g["home"]] - r[g["away"]])
        return np.array(out)

    def frame(self):
        gr = self.game_rows()
        season = np.array([s for s, _ in gr])
        week = np.array([g["week"] for _, g in gr])
        margin = np.array([g["hs"] - g["as"] for _, g in gr])
        line = np.array([np.nan if g["spread"] is None else g["spread"] for _, g in gr])
        cl = np.array([f"{s}-{w}" for s, w in zip(season, week)])
        played = {}
        for s in WIDE + LIVE:                      # mean games played before each week
            n = {t: 0 for t in TS.TEAMS}
            for w in range(1, 23):
                played[(s, w)] = sum(n.values()) / len(n)
                for g in self.games[s]:
                    if g["week"] == w and g["hs"] is not None:
                        n[g["home"]] += 1
                        n[g["away"]] += 1
        gp = np.array([played[(s, w)] for s, w in zip(season, week)])
        return season, week, margin, line, cl, gp


def phi(x):
    return 0.5 * (1 + np.vectorize(math.erf)(x / math.sqrt(2)))


def prob_losses(p, margin):
    y = np.where(margin > 0, 1.0, np.where(margin < 0, 0.0, 0.5))
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return (p - y) ** 2, -(y * np.log(p) + (1 - y) * np.log(1 - p))


def eq_mean(x, season):
    return float(np.mean([np.nanmean(x[season == s]) for s in np.unique(season)]))


# ---------------------------------------------------------------------- TAU_EARLY simulations
def _sim(job):
    s, w, v, k = job
    f = OUT / "ts" / f"tau_{s}_{w}_{v:g}_{k}.json"
    if f.exists():
        return
    ch = _sim.ch
    saved = (TS.TAU_EARLY, TS.PLAYOFF_SPOTS)
    try:
        TS.TAU_EARLY, TS.PLAYOFF_SPOTS = v, (6 if s < 2020 else 7)
        got = TS.simulate(ch.games[s], w, ch.ratings(s, w), sims=SIMS, seed=s * 100 + w + 1000 * k)["teams"]
    finally:
        TS.TAU_EARLY, TS.PLAYOFF_SPOTS = saved
    f.write_text(json.dumps({t: got[t]["playoff_prob"] for t in TS.TEAMS}))


def _init():
    _sim.ch = Chain()


def tau_grid():
    return MS.full_grid(idea("TAU_EARLY"), CONSTS["TAU_EARLY"]["grid"])


def tau_seasons():
    return [s for s in WIDE + LIVE if s <= 2025]


def sims():
    from multiprocessing import Pool
    (OUT / "ts").mkdir(parents=True, exist_ok=True)
    jobs = [(s, w, v, k) for s in tau_seasons() for w in TAU_WEEKS for v in tau_grid() for k in SEEDS]
    jobs = [j for j in jobs if not (OUT / "ts" / f"tau_{j[0]}_{j[1]}_{j[2]:g}_{j[3]}.json").exists()]
    KD.log("tau sims to run", len(jobs))
    with Pool(3, initializer=_init) as pool:
        for i, _ in enumerate(pool.imap_unordered(_sim, jobs, chunksize=4)):
            if i % 200 == 0:
                KD.log("sims", i)


def tau_frame(ch):
    keys = [(s, w, t) for s in tau_seasons() for w in TAU_WEEKS for t in TS.TEAMS]
    season = np.array([k[0] for k in keys])
    week = np.array([k[1] for k in keys])
    cl = np.array([f"{k[0]}-{k[2]}" for k in keys])
    y = np.array([1.0 if k[2] in ch.po[k[0]] else 0.0 for k in keys])
    probs = {}
    for v in tau_grid():
        per = []
        for k in SEEDS:
            got = {(s, w): json.loads((OUT / "ts" / f"tau_{s}_{w}_{v:g}_{k}.json").read_text()) for s in tau_seasons() for w in TAU_WEEKS}
            per.append(np.array([got[(s, w)][t] for s, w, t in keys]))
        probs[v] = np.stack(per)
    return season, week, cl, y, probs


# ---------------------------------------------------------------------- losses
def losses(ch, c):
    """{value: loss per row}, the frame (season, week, cluster), {value: targeted rows}, notes."""
    g = MS.full_grid(idea(c), CONSTS[c]["grid"])
    if c == "TAU_EARLY":
        season, week, cl, y, probs = tau_frame(ch)
        mean = {v: probs[v].mean(0) for v in g}
        L = {v: (mean[v] - y) ** 2 for v in g}
        tgt = {v: np.abs(mean[v] - mean[TODAY[c]]) >= 0.005 for v in g}
        ll = {v: -(y * np.log(np.clip(mean[v], 1e-3, 1)) + (1 - y) * np.log(np.clip(1 - mean[v], 1e-3, 1))) for v in g}
        notes = {"log_loss": {MS.lab_of(v): eq_mean(ll[v], season) for v in g},
                 "brier_by_seed": {MS.lab_of(v): [eq_mean((probs[v][k] - y) ** 2, season) for k in range(len(SEEDS))] for v in g},
                 "best_by_seed": [MS.lab_of(min(g, key=lambda v: (eq_mean((probs[v][k] - y) ** 2, season), abs(v - TODAY[c]))))
                                  for k in range(len(SEEDS))],
                 "seeds": len(SEEDS), "sims_per_seed": SIMS, "team_seasons": int(len(np.unique(cl))),
                 "naive_brier": eq_mean((np.where(season < 2020, 12 / 32, 14 / 32) - y) ** 2, season)}
        cells = {"weeks 1-3": week <= 3, "weeks 4-6": (week >= 4) & (week <= 6), "weeks 7-9": week >= 7}
        return L, (season, week, cl), tgt, notes, cells
    season, week, margin, line, cl, gp = ch.frame()
    if c == "SIGMA":
        tau = TS.TAU + (TS.TAU_EARLY - TS.TAU) * np.maximum(0.0, 1 - gp / 8)
        rate = ch.spreads()
        mu = np.where(np.isnan(line), rate, line)
        L, notes = {}, {"brier_line": {}, "logloss_rating": {}, "brier_rating": {}}
        for v in g:
            sd = np.sqrt(v * v + 2 * tau * tau)
            b, ll = prob_losses(phi(mu / sd), margin)
            br, lr = prob_losses(phi(rate / sd), margin)
            L[v] = ll
            notes["brier_line"][MS.lab_of(v)] = eq_mean(b, season)
            notes["logloss_rating"][MS.lab_of(v)] = eq_mean(lr, season)
            notes["brier_rating"][MS.lab_of(v)] = eq_mean(br, season)
        ok = ~np.isnan(line)
        notes["calibration"] = {
            "sd_margin_minus_line": float(np.std(margin[ok] - line[ok])),
            "sd_margin_minus_rating_spread": float(np.std(margin - rate)),
            "sim_sd_today_week1": float(math.sqrt(TS.SIGMA ** 2 + 2 * TS.TAU_EARLY ** 2)),
            "sim_sd_today_late": float(math.sqrt(TS.SIGMA ** 2 + 2 * TS.TAU ** 2)),
            "sigma_that_matches_line_sd_late": float(math.sqrt(max(0.0, np.var(margin[ok] - line[ok]) - 2 * TS.TAU ** 2))),
            "by_season_sd_margin_minus_line": {int(s): float(np.std((margin - line)[ok & (season == s)])) for s in np.unique(season)}}
        return L, (season, week, cl), {v: np.ones(len(season), bool) for v in g}, notes, None
    kw = "keep" if c == "PRIOR_KEEP" else KW[c]
    base = ch.spreads()
    L, tgt = {}, {}
    notes = {"brier": {}, "log_loss": {}, "rmse": {}}
    for v in g:
        sp = base if v == TODAY[c] else ch.spreads(**{kw: v})
        L[v] = np.abs(margin - sp)
        tgt[v] = np.abs(sp - base) >= 0.05
        b, ll = prob_losses(phi(sp / TS.SIGMA), margin)
        notes["brier"][MS.lab_of(v)], notes["log_loss"][MS.lab_of(v)] = eq_mean(b, season), eq_mean(ll, season)
        notes["rmse"][MS.lab_of(v)] = math.sqrt(eq_mean((margin - sp) ** 2, season))
    ok = ~np.isnan(line)
    notes["closing_line_mae"] = eq_mean(np.where(ok, np.abs(margin - line), np.nan), season)
    notes["home_field_only_mae"] = eq_mean(np.abs(margin - TS.HFA), season)
    notes["mean_home_margin_by_season"] = {int(s): float(margin[season == s].mean()) for s in np.unique(season)}
    return L, (season, week, cl), tgt, notes, None


def register(only=None):
    for c, k in CONSTS.items():
        if only is None or c in only:
            MS.register(idea(c), spec(c), MS.full_grid(idea(c), k["grid"]), TODAY[c])


def refine(ch, only=None):
    for c, k in CONSTS.items():
        if only and c not in only:
            continue
        L, (season, week, cl), _, _, _ = losses(ch, c)
        ok = np.ones(len(season), bool)
        b = MS.best(L, season, sorted(int(s) for s in np.unique(season)), TODAY[c], ok)
        KD.log(c, "optimum so far", b, "adds", MS.round2(idea(c), list(L), b, k["kind"], k["lo"], k["hi"]))
    register(only)


def score(ch, only=None, record=True):
    out = {}
    for c in CONSTS:
        if only and c not in only:
            continue
        L, (season, week, cl), tgt, notes, cells = losses(ch, c)
        out[c] = MS.derive(idea(c), L, TODAY[c], season, week, cl, tgt, SOUND, cells=cells, record=record, notes=notes)
    if record:
        allres = json.loads(RES.read_text())
        allres.setdefault("team_state", {}).setdefault("constants", {}).update(out)
        RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    return out


def elim(ch, s, w, over: dict, sims=TS.SIMS):
    """{team: eliminated} as team_state.team_state decides it, under team_state settings `over` (live chain)."""
    kw = {KW[c]: v for c, v in over.items() if c in KW}
    if "PRIOR_KEEP" in over:
        kw["keep"] = over["PRIOR_KEEP"]
    r = ch.ratings(s, w, wide=False, **kw)
    games = ch.games[s] if s > 2020 else TS.season_games(ch.live, s)
    saved = TS.TAU_EARLY
    try:
        TS.TAU_EARLY = over.get("TAU_EARLY", saved)
        sim = TS.simulate(games, w, r, sims=sims, seed=s * 100 + w, sigma=over.get("SIGMA", TS.SIGMA),
                          hfa=over.get("HFA", TS.HFA))
    finally:
        TS.TAU_EARLY = saved
    fl = TS.math_flags(sim["base"], sim["remaining"])
    return {t: bool(fl[t]["elim_math"] or sim["teams"][t]["playoff_prob"] < 0.005) for t in TS.TEAMS}


def _flip(job):
    s, w, name, over = job
    return s, w, name, elim(_sim.ch, s, w, over)


FLIP_SEASONS = [2020] + LIVE          # 2020 too: the walk fits on its rows


def flips(arms: dict):
    """Step 3: per arm {name: settings}, the team-weeks (Week 13 on, 2020-26, the team plays) whose elim_late differs
    from today's. Returns (summary, {(season, week, arm): {team: eliminated}})."""
    from multiprocessing import Pool
    ch = Chain()
    live = {s: TS.season_games(ch.live, s) for s in FLIP_SEASONS}
    arms = {"today": {}, **arms}
    jobs = [(s, w, n, o) for s in FLIP_SEASONS for w in sorted({g["week"] for g in live[s] if g["week"] >= 13}) for n, o in arms.items()]
    with Pool(3, initializer=_init) as pool:
        got = {(s, w, n): e for s, w, n, e in pool.imap_unordered(_flip, jobs, chunksize=2)}
    out = {}
    for n in arms:
        rows, tot = [], 0
        for s in FLIP_SEASONS:
            for g in live[s]:
                w = g["week"]
                if w >= 13:
                    for t in (g["home"], g["away"]):
                        a, b = got[(s, w, "today")][t], got[(s, w, n)][t]
                        tot += a
                        if a != b:
                            rows.append([s, w, t, int(b)])
        out[n] = {"settings": arms[n], "flipped_team_weeks": len(rows), "flipped_2021_26": sum(r[0] >= 2021 for r in rows),
                  "rows": rows, "eliminated_team_weeks_today": int(tot)}
    return out, {f"{s}|{w}|{n}": e for (s, w, n), e in got.items()}


SIG_FLIPS = "elim_late_flips"
SIG_ODDS = "playoff_odds_brier"


def _odds(job):
    s, w, v, k = job
    f = OUT / "ts" / f"sig_{s}_{w}_{v:g}_{k}.json"
    if f.exists():
        return
    ch = _sim.ch
    saved = TS.PLAYOFF_SPOTS
    try:
        TS.PLAYOFF_SPOTS = 6 if s < 2020 else 7
        got = TS.simulate(ch.games[s], w, ch.ratings(s, w), sims=SIMS, seed=s * 100 + w + 1000 * k, sigma=v)["teams"]
    finally:
        TS.PLAYOFF_SPOTS = saved
    f.write_text(json.dumps({t: got[t]["playoff_prob"] for t in TS.TEAMS}))


def sigma_register():
    reg = P.Registry(MS.REG)
    if reg.entry(idea("SIGMA"), SIG_FLIPS) is None:
        reg.register(idea("SIGMA"), SIG_FLIPS, "Step 3, the served reach (diagnostic): team-weeks, Week 13 on, 2020-26, whose "
                     "elim_late (Week 13+ and team_state 'eliminated': mathematically out or playoff odds under 0.5% of "
                     "2,000 simulations, seed season*100+week) differs between SIGMA 13 and each value the nested walk "
                     "picked for 2021-27 (10, 10.25). If any 2021-26 DEF row flips, the served DEF number is scored through "
                     "kd_walk's row patch (elim_late re-made on today's rows, 2020-26; the wide rows 2013-2020 keep the "
                     "stored field), targeted rows = the flipped rows; under 300 flipped rows it is thin and cannot adopt "
                     "on the served number alone. SIGMA then joins the DEF half of the joint arm at its nested value.",
                     primary=False)
        reg.register(idea("SIGMA"), SIG_ODDS, "Diagnostic, never adoptable: the simulated playoff odds (what SIGMA feeds) at "
                     "SIGMA 10 (the 2027 pick, held for every season) against 13, every week from 1, seasons 2013-2025, "
                     "1,000 simulations, three seeds averaged; Brier against making the playoffs, paired by team-week, SE "
                     "clustered by team-season, per season and pooled at equal season weight; and how often a team called "
                     "eliminated (odds under 0.5%) made the playoffs.", primary=False)
    return reg


def sigma_odds():
    from multiprocessing import Pool
    reg = sigma_register()
    ch = Chain()
    seasons = tau_seasons()
    weeks = {s: sorted({g["week"] for g in ch.games[s]}) for s in seasons}
    vals = (TODAY["SIGMA"], 10.0)
    jobs = [(s, w, v, k) for s in seasons for w in weeks[s] for v in vals for k in SEEDS]
    with Pool(3, initializer=_init) as pool:
        list(pool.imap_unordered(_odds, jobs, chunksize=4))
    keys = [(s, w, t) for s in seasons for w in weeks[s] for t in TS.TEAMS]
    season = np.array([k[0] for k in keys])
    week = np.array([k[1] for k in keys])
    cl = np.array([f"{k[0]}-{k[2]}" for k in keys])
    y = np.array([1.0 if k[2] in ch.po[k[0]] else 0.0 for k in keys])
    pr = {}
    for v in vals:
        got = {(s, w, k): json.loads((OUT / "ts" / f"sig_{s}_{w}_{v:g}_{k}.json").read_text()) for s in seasons for w in weeks[s] for k in SEEDS}
        pr[v] = np.mean([[got[(s, w, k)][t] for s, w, t in keys] for k in SEEDS], axis=0)
    la, lb = (pr[vals[0]] - y) ** 2, (pr[vals[1]] - y) ** 2
    ok = np.ones(len(y), bool)
    res = MS.compare(la, lb, season, cl, seasons, ok, np.abs(pr[vals[0]] - pr[vals[1]]) >= 0.005, SOUND)
    res["bands"] = {n: KD.pool({s: MS._cmp(la, lb, cl, f(week) & (season == s)) for s in seasons}) for n, f in MS.BANDS.items()}
    res["eliminated_call"] = {MS.lab_of(v): {"team_weeks_under_0.5pct": int((pr[v] < 0.005).sum()),
                                             "made_playoffs": int(((pr[v] < 0.005) & (y == 1)).sum())} for v in vals}
    res["clinched_call"] = {MS.lab_of(v): {"team_weeks_over_99.5pct": int((pr[v] > 0.995).sum()),
                                           "missed_playoffs": int(((pr[v] > 0.995) & (y == 0)).sum())} for v in vals}
    res = KD.clean(res)
    reg.record(idea("SIGMA"), SIG_ODDS, res)
    allres = json.loads(RES.read_text())
    allres["team_state"].setdefault("sigma", {})[SIG_ODDS] = res
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    KD.log("sigma odds", res["pooled"], res["eliminated_call"], res["clinched_call"], {s: round(d["z"], 2) for s, d in res["seasons"].items()})


def sigma_flips():
    reg = sigma_register()
    x = json.loads(RES.read_text())["team_state"]["constants"]["SIGMA"]
    vals = {10.0} | {float(v) for y, v in x["picks_by_season"].items() if int(y) >= 2021} \
        | {float(v) for v in x["six_season_only"]["picks"].values()}        # the six-season walk's picks too
    out, got = flips({f"SIGMA {v:g}": {"SIGMA": v} for v in sorted(vals - {TODAY["SIGMA"]})})
    (OUT / "ts").mkdir(parents=True, exist_ok=True)
    (OUT / "ts" / "elim.json").write_text(json.dumps(got))
    reg.record(idea("SIGMA"), SIG_FLIPS, out)
    allres = json.loads(RES.read_text())
    allres["team_state"].setdefault("sigma", {})[SIG_FLIPS] = out
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    KD.log({n: (x["flipped_team_weeks"], x["flipped_2021_26"], x["eliminated_team_weeks_today"]) for n, x in out.items()})


if __name__ == "__main__":
    cmd = sys.argv[1]
    only = sys.argv[2:] or None
    if cmd == "register":
        register(only)
    elif cmd == "sims":
        sims()
    elif cmd == "refine":
        refine(Chain(), only)
    elif cmd == "score":
        score(Chain(), only)
    elif cmd == "sigma-register":
        sigma_register()
    elif cmd == "sigma-odds":
        sigma_odds()
    elif cmd == "sigma-flips":
        sigma_flips()
