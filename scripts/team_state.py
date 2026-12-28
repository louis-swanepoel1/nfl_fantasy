"""Team situation before each week: standings, playoff odds, draft race, form.

Everything is point-in-time: `team_state(U, season, week)` only reads games
played before `week` (plus earlier seasons, for the preseason prior), that
week's posted point spreads, and that week's scheduled head coach.

    rating      ridge power rating (points vs an average team on a neutral
                field), fitted on this season's games so far. Each game's
                target blends the final margin with the pre-game market spread
                (BLEND), so a fluke result moves it less. Last season's final
                rating, shrunk (PRIOR_KEEP), is the prior.
    simulation  the rest of the regular season, SIMS times: each game is
                normal(home field + rating gap, SIGMA), plus a per-simulation
                rating shock per team (rating uncertainty). This week's games
                use the posted spread. NFL format: 7 per conference, four
                division winners seeded 1-4, three wild cards; tiebreakers
                simplified (head-to-head, division, conference, point
                differential, then a coin flip).
    draft       non-playoff teams pick 1-18 by record (worst first), playoff
                teams 19-32 by record.
    form        last three games' point differential a game minus the season's
                (all games so far); form_adj is the last three games' margin
                over what the rating expected; form_epa the same as form for
                net EPA a play (offense minus defense), when play-by-play is
                available.

    python scripts/team_state.py [--season S] [--week W]   # prints a table
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import random
import statistics
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sources import FIRST_SEASON, NFLVERSE, UA, num  # noqa: E402
import derived_kdef as DK  # noqa: E402

# Conference and division of every nflverse team code (stable since 2002;
# LV/LA/LAC are the current codes, which nflverse uses for all of 2020+).
DIVISIONS = {
    "AFC East": ["BUF", "MIA", "NE", "NYJ"], "AFC North": ["BAL", "CIN", "CLE", "PIT"],
    "AFC South": ["HOU", "IND", "JAX", "TEN"], "AFC West": ["DEN", "KC", "LAC", "LV"],
    "NFC East": ["DAL", "NYG", "PHI", "WAS"], "NFC North": ["CHI", "DET", "GB", "MIN"],
    "NFC South": ["ATL", "CAR", "NO", "TB"], "NFC West": ["ARI", "LA", "SEA", "SF"],
}
DIV_OF = {t: d for d, ts in DIVISIONS.items() for t in ts}
CONF_OF = {t: d[:3] for t, d in DIV_OF.items()}
TEAMS = sorted(DIV_OF)
# Home time zone (hours from UTC in the season), for travel factors.
TZ = {t: -5 for t in TEAMS}
TZ.update({t: -6 for t in ("CHI", "DAL", "GB", "HOU", "KC", "MIN", "NO", "TEN")})
TZ.update({"DEN": -7, "ARI": -7})
TZ.update({t: -8 for t in ("LA", "LAC", "LV", "SEA", "SF")})

# Model settings (chosen on 2021-2023 next-game margins; see reports/team_state.md).
HFA = 2.0            # home-field points
SIGMA = 13.0         # single-game margin standard deviation
LAMBDA = 1.5         # ridge: games of "average team" evidence per team
PRIOR_KEEP = 0.7     # share of last season's final rating carried into the new one
BLEND = 0.7          # weight of the pre-game spread (vs the final margin) in each game's target
MARGIN_CAP = 21.0    # blowouts count as three-score games
TAU = 3.5            # per-team rating shock (sd) in each simulation, late season ...
TAU_EARLY = 4.0      # ... and before any game (shrinks with games played)
SIMS = 2000
PLAYOFF_SPOTS = 7


# ---------------------------------------------------------------------------
# Games
# ---------------------------------------------------------------------------
def season_games(schedule: list[dict], season: int) -> list[dict]:
    """Regular-season games of one season, compact. Scores are None until played."""
    out = []
    for g in schedule:
        if str(g.get("season")) != str(season) or g.get("game_type", "REG") != "REG":
            continue
        hs, as_ = g.get("home_score"), g.get("away_score")
        done = hs not in (None, "", "NA") and as_ not in (None, "", "NA")
        sp = g.get("spread_line")
        out.append({
            "week": int(g["week"]), "home": g["home_team"], "away": g["away_team"],
            "hs": float(hs) if done else None, "as": float(as_) if done else None,
            "spread": float(sp) if sp not in (None, "", "NA") else None,   # + = home favoured
            "total": num(g.get("total_line"), None),
            "home_coach": g.get("home_coach") or None, "away_coach": g.get("away_coach") or None,
            "home_qb": g.get("home_qb_id") or None, "away_qb": g.get("away_qb_id") or None,
            "ot": str(g.get("overtime")) == "1", "home_rest": num(g.get("home_rest"), None),
            "away_rest": num(g.get("away_rest"), None), "gameday": g.get("gameday"),
            "gametime": g.get("gametime"), "div": CONF_OF.get(g["home_team"]) and DIV_OF.get(g["home_team"]) == DIV_OF.get(g["away_team"]),
        })
    return out


def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting (small dense systems)."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        piv = m[c][c] or 1e-12
        for r in range(c + 1, n):
            f = m[r][c] / piv
            if f:
                for k in range(c, n + 1):
                    m[r][k] -= f * m[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][k] * x[k] for k in range(r + 1, n))) / (m[r][r] or 1e-12)
    return x


def fit_ratings(games: list[dict], prior: dict | None = None, lam: float = LAMBDA, blend: float = BLEND,
                hfa: float = HFA, cap: float = MARGIN_CAP) -> dict[str, float]:
    """Ridge power ratings from played games: target = blend x spread + (1-blend)
    x capped margin, home field removed, shrunk toward `prior`."""
    idx = {t: i for i, t in enumerate(TEAMS)}
    n = len(TEAMS)
    a = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    prior = prior or {}
    for t, i in idx.items():
        a[i][i] += lam
        b[i] += lam * prior.get(t, 0.0)
    for g in games:
        if g["hs"] is None or g["home"] not in idx or g["away"] not in idx:
            continue
        m = max(-cap, min(cap, g["hs"] - g["as"]))
        y = (blend * g["spread"] + (1 - blend) * m) if g["spread"] is not None else m
        y -= hfa
        h, w = idx[g["home"]], idx[g["away"]]
        a[h][h] += 1; a[w][w] += 1; a[h][w] -= 1; a[w][h] -= 1
        b[h] += y; b[w] -= y
    # Ratings are only defined up to a constant: pin their mean to the prior's.
    pm = statistics.mean(prior.get(t, 0.0) for t in TEAMS)
    for i in range(n):
        for j in range(n):
            a[i][j] += 1e-3
        b[i] += 1e-3 * n * pm
    r = _solve(a, b)
    return {t: r[i] for t, i in idx.items()}


_PRIOR_CACHE: dict = {}


def preseason_prior(schedule: list[dict], season: int, keep: float = PRIOR_KEEP, **kw) -> dict[str, float]:
    """Last season's final rating x keep (no prior before FIRST_SEASON)."""
    key = (id(schedule), len(schedule), season, keep, tuple(sorted(kw.items())))
    if key in _PRIOR_CACHE:
        return _PRIOR_CACHE[key]
    if season <= FIRST_SEASON or not any(str(g.get("season")) == str(season - 1) for g in schedule):
        out = {t: 0.0 for t in TEAMS}
    else:
        prev = fit_ratings(season_games(schedule, season - 1), preseason_prior(schedule, season - 1, keep, **kw), **kw)
        out = {t: keep * v for t, v in prev.items()}
    import obj_cache   # tied to the schedule's life: a reused id never reads a freed schedule's prior
    return obj_cache.remember(_PRIOR_CACHE, schedule, out, key=key)


# ---------------------------------------------------------------------------
# Standings, tiebreakers and seeding
# ---------------------------------------------------------------------------
class Table:
    """Win/loss tallies for one (possibly simulated) final standings."""

    def __init__(self):
        self.w = defaultdict(float); self.g = defaultdict(int)
        self.dw = defaultdict(float); self.dg = defaultdict(int)
        self.cw = defaultdict(float); self.cg = defaultdict(int)
        self.pd = defaultdict(float)
        self.results = []   # (home, away, home share of the win: 1, 0.5 or 0)

    def add(self, home: str, away: str, margin: float):
        hw = 1.0 if margin > 0 else 0.0 if margin < 0 else 0.5
        for t, o, s in ((home, away, hw), (away, home, 1 - hw)):
            self.w[t] += s; self.g[t] += 1
            self.pd[t] += margin if t == home else -margin
            if DIV_OF.get(t) == DIV_OF.get(o):
                self.dw[t] += s; self.dg[t] += 1
            if CONF_OF.get(t) == CONF_OF.get(o):
                self.cw[t] += s; self.cg[t] += 1
        self.results.append((home, away, hw))

    def copy(self) -> "Table":
        c = Table()
        for k in ("w", "g", "dw", "dg", "cw", "cg", "pd"):
            setattr(c, k, defaultdict(type(next(iter(getattr(self, k).values()), 0.0)), getattr(self, k)))
        c.results = list(self.results)
        return c

    def pct(self, t):
        return self.w[t] / self.g[t] if self.g[t] else 0.5

    def h2h(self, group: set) -> dict:
        w, g = defaultdict(float), defaultdict(int)
        for h, a, s in self.results:
            if h in group and a in group:
                w[h] += s; w[a] += 1 - s; g[h] += 1; g[a] += 1
        return {t: (w[t] / g[t] if g[t] else 0.5) for t in group}

    def order(self, teams: list[str], rng: random.Random) -> list[str]:
        """Best first: win percentage, then (within each tied group) head-to-head,
        division record (same division only), conference record, point
        differential, coin flip."""
        teams = sorted(teams, key=lambda t: -self.pct(t))
        out, i = [], 0
        while i < len(teams):
            j = i
            while j + 1 < len(teams) and abs(self.pct(teams[j + 1]) - self.pct(teams[i])) < 1e-9:
                j += 1
            grp = teams[i:j + 1]
            if len(grp) > 1:
                hh = self.h2h(set(grp))
                same_div = len({DIV_OF.get(t) for t in grp}) == 1
                key = {t: (hh[t], (self.dw[t] / self.dg[t] if self.dg[t] else 0.5) if same_div else 0.0,
                           self.cw[t] / self.cg[t] if self.cg[t] else 0.5, self.pd[t], rng.random()) for t in grp}
                grp = sorted(grp, key=lambda t: key[t], reverse=True)
            out.extend(grp)
            i = j + 1
        return out

    def seeds(self, rng: random.Random) -> dict[str, int]:
        """Seed (1-7) of every playoff team; division winners 1-4."""
        out = {}
        for conf in ("AFC", "NFC"):
            winners = [self.order(ts, rng)[0] for d, ts in DIVISIONS.items() if d.startswith(conf)]
            rest = [t for t in TEAMS if CONF_OF[t] == conf and t not in winners]
            ranked = self.order(winners, rng) + self.order(rest, rng)[:PLAYOFF_SPOTS - 4]
            out.update({t: k + 1 for k, t in enumerate(ranked)})
        return out

    def draft(self, playoff: set, rng: random.Random) -> dict[str, int]:
        """Projected draft slot: non-playoff teams by record (worst first), then playoff teams."""
        key = lambda t: (self.pct(t), rng.random())  # noqa: E731 (strength of schedule is the real tiebreak)
        out_ = sorted([t for t in TEAMS if t not in playoff], key=key)
        in_ = sorted([t for t in TEAMS if t in playoff], key=key)
        return {t: k + 1 for k, t in enumerate(out_ + in_)}


def simulate(games: list[dict], week: int, ratings: dict[str, float], sims: int = SIMS, seed: int = 0,
             sigma: float = SIGMA, hfa: float = HFA, tau: float | None = None, use_lines: bool = True) -> dict:
    """Playoff, division, bye and draft odds after simulating every game from `week` on."""
    base = Table()
    remaining = []
    played_n = defaultdict(int)
    for g in games:
        if g["week"] < week and g["hs"] is not None:
            base.add(g["home"], g["away"], g["hs"] - g["as"])
            played_n[g["home"]] += 1; played_n[g["away"]] += 1
        elif g["week"] >= week - 1:
            # Includes last week's games still to finish (Monday night, when
            # the board runs on Tuesday). Older unscored games were cancelled
            # (BUF-CIN 2022) and are skipped.
            mu = hfa + ratings.get(g["home"], 0.0) - ratings.get(g["away"], 0.0)
            if use_lines and g["week"] in (week, week - 1) and g["spread"] is not None:
                mu = g["spread"]
            remaining.append((g["home"], g["away"], mu))
    rng = random.Random(seed)
    n_games = statistics.mean(played_n[t] for t in TEAMS) if played_n else 0.0
    if tau is None:
        tau = TAU + (TAU_EARLY - TAU) * max(0.0, 1 - n_games / 8)
    acc = {t: defaultdict(float) for t in TEAMS}
    for _ in range(sims):
        tab = base.copy()
        shock = {t: rng.gauss(0.0, tau) for t in TEAMS}
        for h, a, mu in remaining:
            m = rng.gauss(mu + shock[h] - shock[a], sigma)
            tab.add(h, a, m if abs(m) >= 0.5 else (0.5 if m >= 0 else -0.5))
        seeds = tab.seeds(rng)
        draft = tab.draft(set(seeds), rng)
        for t in TEAMS:
            s = seeds.get(t)
            x = acc[t]
            x["wins"] += tab.w[t]
            x["playoff"] += 1 if s else 0
            x["division"] += 1 if s and s <= 4 else 0
            x["bye"] += 1 if s == 1 else 0
            x["draft"] += draft[t]
            x["top5"] += 1 if draft[t] <= 5 else 0
            x["top10"] += 1 if draft[t] <= 10 else 0
            if s:
                x[f"seed{s}"] += 1
    out = {}
    for t in TEAMS:
        x = acc[t]
        seed_probs = [x[f"seed{k}"] / sims for k in range(1, PLAYOFF_SPOTS + 1)]
        out[t] = {"exp_wins": x["wins"] / sims, "playoff_prob": x["playoff"] / sims,
                  "division_prob": x["division"] / sims, "bye_prob": x["bye"] / sims,
                  "draft_slot_proj": x["draft"] / sims, "top5_pick_prob": x["top5"] / sims,
                  "top10_pick_prob": x["top10"] / sims, "seed_probs": seed_probs,
                  "seed_locked": max(seed_probs) >= 0.95}
    return {"teams": out, "base": base, "remaining": remaining}


def math_flags(base: Table, remaining: list[tuple]) -> dict[str, dict]:
    """Sure-thing checks (sufficient, not necessary; ties count against the team).
    elim_math: at least 7 conference rivals already have more wins than the team can reach.
    clinch_math: at most 6 conference rivals can still reach the team's wins.
    div_clinch_math: no division rival can still reach the team's wins."""
    left = defaultdict(int)
    for h, a, _ in remaining:
        left[h] += 1; left[a] += 1
    out = {}
    for t in TEAMS:
        mx = base.w[t] + left[t]
        rivals = [o for o in TEAMS if CONF_OF[o] == CONF_OF[t] and o != t]
        above = sum(1 for o in rivals if base.w[o] > mx)
        reach = sum(1 for o in rivals if base.w[o] + left[o] >= base.w[t])
        div_reach = sum(1 for o in rivals if DIV_OF[o] == DIV_OF[t] and base.w[o] + left[o] >= base.w[t])
        out[t] = {"elim_math": above >= PLAYOFF_SPOTS, "clinch_math": reach <= PLAYOFF_SPOTS - 1,
                  "div_clinch_math": div_reach == 0}
    return out


# ---------------------------------------------------------------------------
# Form and motivation
# ---------------------------------------------------------------------------
def team_games(games: list[dict], team: str, week: int) -> list[dict]:
    """This team's played games before `week`, oldest first, from its side."""
    out = []
    for g in sorted(games, key=lambda g: g["week"]):
        if g["week"] >= week or g["hs"] is None or team not in (g["home"], g["away"]):
            continue
        home = g["home"] == team
        out.append({"week": g["week"], "opp": g["away"] if home else g["home"], "home": home,
                    "pd": (g["hs"] - g["as"]) * (1 if home else -1),
                    "spread": None if g["spread"] is None else g["spread"] * (1 if home else -1),
                    "coach": g["home_coach"] if home else g["away_coach"],
                    "qb": g["home_qb"] if home else g["away_qb"], "ot": g["ot"]})
    return out


def team_epa(f, season: int, current: int) -> dict[str, list[float]]:
    """Net EPA per team-game from nflverse play-by-play, cached compactly:
    "TEAM|week" -> [offense EPA sum, offense plays, defense EPA sum, defense plays]."""
    cache = f.cache_dir / f"team_pbp_{season}.json"
    age = 3 * 3600 if season >= current else 30 * 86400
    if cache.exists() and time.time() - cache.stat().st_mtime < age:
        return json.loads(cache.read_text())
    req = urllib.request.Request(f"{NFLVERSE}/pbp/play_by_play_{season}.csv", headers=UA)
    agg = defaultdict(lambda: [0.0, 0, 0.0, 0])
    with urllib.request.urlopen(req, timeout=300) as resp:
        reader = csv.reader(io.TextIOWrapper(resp, encoding="utf-8", newline=""))
        head = next(reader)
        ix = {k: head.index(k) for k in ("season_type", "week", "posteam", "defteam", "epa", "pass", "rush")}
        for row in reader:
            if row[ix["season_type"]] != "REG" or not row[ix["posteam"]] or row[ix["epa"]] in ("", "NA"):
                continue
            if row[ix["pass"]] != "1" and row[ix["rush"]] != "1":
                continue
            e, wk = float(row[ix["epa"]]), row[ix["week"]]
            o, d = agg[f"{row[ix['posteam']]}|{wk}"], agg[f"{row[ix['defteam']]}|{wk}"]
            o[0] += e; o[1] += 1; d[2] += e; d[3] += 1
    out = {k: [round(v[0], 3), v[1], round(v[2], 3), v[3]] for k, v in agg.items()}
    cache.write_text(json.dumps(out))
    return out


def _net_epa(epa: dict, team: str, week: int) -> float | None:
    v = epa.get(f"{team}|{week}")
    if not v or not v[1] or not v[3]:
        return None
    return v[0] / v[1] - v[2] / v[3]


def form_block(games: list[dict], team: str, week: int, ratings: dict, epa: dict | None,
               hfa: float = HFA) -> dict:
    tg = team_games(games, team, week)
    out = {"games": len(tg), "pd_pg": None, "form": 0.0, "form_adj": 0.0, "form_epa": None,
           "last3_pd": None, "epa_pg": None}
    if not tg:
        return out
    pds = [x["pd"] for x in tg]
    out["pd_pg"] = statistics.mean(pds)
    last = tg[-3:]
    out["last3_pd"] = statistics.mean(x["pd"] for x in last)
    if len(tg) >= 4:
        out["form"] = out["last3_pd"] - out["pd_pg"]
    r = ratings.get(team, 0.0)
    exp = [(hfa if x["home"] else -hfa) + r - ratings.get(x["opp"], 0.0) for x in last]
    out["form_adj"] = statistics.mean(x["pd"] - e for x, e in zip(last, exp)) if len(tg) >= 4 else 0.0
    if epa is not None:
        vals = [(x["week"], _net_epa(epa, team, x["week"])) for x in tg]
        vals = [v for _, v in vals if v is not None]
        if vals:
            out["epa_pg"] = statistics.mean(vals)
            out["form_epa"] = statistics.mean(vals[-3:]) - out["epa_pg"] if len(vals) >= 4 else 0.0
    return out


def coach_qb_block(games: list[dict], team: str, week: int) -> dict:
    """Head-coach change (this week's scheduled coach vs Week 1's: a firing is
    announced before the next game) and starting-QB changes in games so far."""
    tg = team_games(games, team, week)
    this = next((g for g in games if g["week"] == week and team in (g["home"], g["away"])), None)
    coach_now = (this["home_coach"] if this["home"] == team else this["away_coach"]) if this else None
    coach_now = coach_now or (tg[-1]["coach"] if tg else None)
    first = tg[0]["coach"] if tg else coach_now
    qbs = [x["qb"] for x in tg if x["qb"]]
    return {"coach": coach_now, "coach_change": bool(first and coach_now and first != coach_now),
            "qb_starters": len(set(qbs)), "qb_change": bool(len(qbs) >= 2 and qbs[-1] != qbs[0]),
            "qb_change_recent": bool(len(qbs) >= 2 and qbs[-1] != qbs[-2]),
            "last_ot": bool(tg and tg[-1]["ot"] and tg[-1]["week"] == week - 1)}


def tank_signal(playoff_prob: float, top5: float, week: int) -> float:
    """0-1: out of contention (playoff odds under 10%) and in the top-five pick
    race; half weight before Week 8, when 'tanking' is talk rather than math."""
    out = max(0.0, 1 - playoff_prob / 0.10) * top5
    return round(out * (0.5 if week < 8 else 1.0), 3)


def _cache_key(sims: int) -> str:
    """Cached states are only reused under the same settings."""
    key = "-".join(str(x) for x in (sims, HFA, SIGMA, LAMBDA, PRIOR_KEEP, BLEND, MARGIN_CAP, TAU, TAU_EARLY, 2))
    sigma = DK.get("team_state.SIGMA", SIGMA)          # today's very object unless SIGMA is in DERIVED with ON
    return key + ("" if sigma is SIGMA else f"-kdef:{sigma}")   # today's key while SIGMA stands (owner, 28 Dec 2026)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def team_state(U, season: int, week: int, sims: int = SIMS, cache: bool = True, epa: bool | dict = True) -> dict:
    """{team: {...}} before `week` of `season` kicks off. `U` needs `.schedule`
    (nflverse games rows) and, for caching and EPA, `.f` (a Fetcher).
    `epa` = False skips play-by-play, or pass a ready {"TEAM|week": [...]} table."""
    f = getattr(U, "f", None)
    current = getattr(U, "current", season)
    path = f.cache_dir / f"team_state_{season}_{week:02d}.json" if (f is not None and cache) else None
    if path is not None and path.exists():
        age = 30 * 86400 if season < current else 3 * 3600
        if time.time() - path.stat().st_mtime < age:
            got = json.loads(path.read_text())
            if got.get("_key") == _cache_key(sims):
                got.pop("_key", None)
                return got
    games = season_games(U.schedule, season)
    prior = preseason_prior(U.schedule, season)
    played = [g for g in games if g["week"] < week]
    ratings = fit_ratings(played, prior)
    sim = simulate(games, week, ratings, sims=sims, seed=season * 100 + week, sigma=DK.get("team_state.SIGMA", SIGMA))
    flags = math_flags(sim["base"], sim["remaining"])
    table = epa if isinstance(epa, dict) else None
    if table is None and epa is True and f is not None:
        try:
            table = team_epa(f, season, current)
        except Exception:  # noqa: BLE001 (EPA form is optional)
            table = None
    base = sim["base"]
    out = {}
    for t in TEAMS:
        s = sim["teams"][t]
        fm = form_block(games, t, week, ratings, table)
        cq = coach_qb_block(games, t, week)
        eliminated = flags[t]["elim_math"] or s["playoff_prob"] < 0.005
        clinched = flags[t]["clinch_math"] or s["playoff_prob"] > 0.995
        out[t] = {
            "conf": CONF_OF[t], "division": DIV_OF[t],
            "wins": base.w[t], "losses": base.g[t] - base.w[t], "games": base.g[t], "pd": base.pd[t],
            "rating": round(ratings[t], 2), "exp_wins": round(s["exp_wins"], 2),
            "playoff_prob": round(s["playoff_prob"], 4), "division_prob": round(s["division_prob"], 4),
            "bye_prob": round(s["bye_prob"], 4), "seed_probs": [round(p, 3) for p in s["seed_probs"]],
            "seed_locked": bool(clinched and s["seed_locked"]),
            "eliminated": bool(eliminated), "clinched": bool(clinched), **flags[t],
            "draft_slot_proj": round(s["draft_slot_proj"], 2), "top5_pick_prob": round(s["top5_pick_prob"], 4),
            "top10_pick_prob": round(s["top10_pick_prob"], 4),
            "tank_signal": tank_signal(s["playoff_prob"], s["top5_pick_prob"], week),
            **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in fm.items()},
            **cq,
        }
        # "In a world of bother": form collapsing against a team that was rated
        # better, or out of contention with a coach or QB change.
        out[t]["bother"] = bool((out[t]["form_adj"] <= -7 and fm["games"] >= 4)
                                or (out[t]["playoff_prob"] < 0.10 and (cq["coach_change"] or cq["qb_change_recent"])
                                    and week >= 6))
    if path is not None:
        path.write_text(json.dumps({**out, "_key": _cache_key(sims)}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int)
    ap.add_argument("--week", type=int)
    ap.add_argument("--sims", type=int, default=SIMS)
    args = ap.parse_args()
    from sources import Fetcher

    class _U:  # schedule-only universe: no league call needed
        pass
    U = _U()
    U.f = Fetcher()
    U.schedule = U.f.schedule_all()
    U.current = max(int(g["season"]) for g in U.schedule)
    season = args.season or U.current
    if args.week:
        week = args.week
    else:
        # The next week with no game played yet (a Monday-night game still to
        # finish is simulated from its spread).
        played = defaultdict(list)
        for g in U.schedule:
            if int(g["season"]) == season:
                played[int(g["week"])].append(g["home_score"] not in ("", "NA"))
        week = min((w for w, done in played.items() if not any(done)), default=19)
    st = team_state(U, season, week, sims=args.sims)
    print(f"{season} before Week {week}")
    print(f"{'team':5}{'W-L':>7}{'rating':>8}{'playoff':>9}{'div':>7}{'bye':>6}{'draft':>7}{'form':>7}{'epa':>7}  flags")
    for t, x in sorted(st.items(), key=lambda kv: (kv[1]["conf"], -kv[1]["playoff_prob"], kv[1]["draft_slot_proj"])):
        fl = [k for k in ("eliminated", "clinched", "coach_change", "qb_change_recent", "bother") if x[k]]
        epa = "" if x.get("form_epa") is None else f"{x['form_epa']:+.2f}"
        print(f"{t:5}{x['wins']:>4.0f}-{x['losses']:<2.0f}{x['rating']:>8.1f}{x['playoff_prob']:>9.1%}{x['division_prob']:>7.1%}"
              f"{x['bye_prob']:>6.1%}{x['draft_slot_proj']:>7.1f}{x['form']:>7.1f}{epa:>7}  {' '.join(fl)}")


if __name__ == "__main__":
    main()
