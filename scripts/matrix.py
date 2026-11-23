"""Decision matrix: every free signal, weighted by what has actually worked.

For each player-week from 2020 on, record each factor as it stood before
kickoff (features.py) and what he actually scored (Sleeper's own stat lines,
league scoring). Then, per position group, fit weights by ridge regression,
season-weighted so the current season counts most (model.SEASON_SHARE).

A player's value = chance he plays x (intercept + sum of weight x factor),
and the board shows each factor's contribution, so every ranking can be read.

    python scripts/matrix.py build 2020-2026        # cache training rows
    python scripts/matrix.py evaluate --weeks 2-10  # walk-forward on this season
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import features as F  # noqa: E402
import kdef  # noqa: E402
from actuals import played, score, week_stats  # noqa: E402
from model import SKILL, Ctx, Inputs, season_share  # noqa: E402
from sources import FIRST_SEASON, ROOT, SLEEPER_TO_NFLVERSE_TEAM, Fetcher, kickoff_utc, num  # noqa: E402

NFLVERSE_TO_SLEEPER_TEAM = {v: k for k, v in SLEEPER_TO_NFLVERSE_TEAM.items() if k in ("LAR",)}

# Factors per position group. Each is "known before kickoff".
FACTORS = {
    "skill": ["vol", "sleeper", "recent", "xfp", "rz", "gl", "implied", "coach", "depth1", "depth3p",
              "short_rest", "wind", "cold", "committee"],
    "QB": ["recent", "sleeper", "xfp", "implied", "coach", "wind", "short_rest"],
    "K": ["model", "sleeper", "implied", "dome", "wind", "cold"],
    "DEF": ["model", "sleeper", "opp_implied", "wind"],
}
LABELS = {
    "vol": "Volume model (targets/carries x team plays)", "sleeper": "Sleeper projection",
    "recent": "Last 4 healthy games", "xfp": "Expected fantasy points (usage)", "rz": "Red-zone touches/game",
    "gl": "Goal-line touches/game", "implied": "Team implied points", "coach": "Coach pass lean",
    "depth1": "Depth chart: starter", "depth3p": "Depth chart: 3rd or lower", "short_rest": "Short week",
    "wind": "Wind (mph)", "cold": "Freezing", "committee": "RB committee (1A/1B)", "model": "Our K/DEF model",
    "dome": "Dome", "opp_implied": "Opponent implied points",
}
RIDGE = 1.0
GROUPS = {"RB": "skill", "WR": "skill", "TE": "skill", "QB": "QB", "K": "K", "DEF": "DEF"}


def group_of(pos: str) -> str | None:
    return GROUPS.get(pos)


# ---------------------------------------------------------------------------
# Loading everything once
# ---------------------------------------------------------------------------
class Universe:
    def __init__(self, f: Fetcher, current: int, league: dict):
        self.f, self.current, self.league = f, current, league
        self.scoring = league["scoring_settings"]
        self.schedule = f.schedule_all()
        self.id_map = f.id_map()
        self.to_sleeper = {g: s for s, g in self.id_map.items()}
        self.raw = {}
        for s in range(FIRST_SEASON, current + 1):
            self.raw[s] = {"player_weeks": f.player_weeks(s, current), "team_weeks": f.team_weeks(s, current),
                           "snaps": f.snaps(s, current), "injuries": f.injuries(s, current)}
        self.pbp = {s: F.pbp_aggregates(f, s, current) for s in self.raw}
        self.xfp = {s: F.xfp(f, s, current) for s in self.raw}
        self.cache = {}
        self._depth, self._pplay = {}, {}

    def depth(self, s):
        if s not in self._depth:
            self._depth[s] = F.DepthCharts(self.f, s, self.current)
        return self._depth[s]

    def pplay(self, season: int) -> F.PlayProbability:
        """Learned from seasons before `season` (and that season's earlier weeks
        don't matter much): point-in-time."""
        if season not in self._pplay:
            data = {}
            for s in range(FIRST_SEASON, season):
                snaps = {(r["player"], r["team"], int(r["week"])) for r in self.raw[s]["snaps"] if num(r["offense_pct"]) > 0}
                names = {(r["player_id"], int(r["week"])) for r in self.raw[s]["player_weeks"]}
                played_keys = set(names)
                for r in self.raw[s]["injuries"]:
                    if (r["full_name"], r["team"], int(r["week"])) in snaps:
                        played_keys.add((r["gsis_id"], int(r["week"])))
                data[s] = (self.raw[s]["injuries"], played_keys)
            self._pplay[season] = F.PlayProbability(data, self.current)
        return self._pplay[season]

    def inputs(self, s: int, w: int) -> Inputs:
        r = self.raw[s]
        return Inputs(season=s, week=w, league=self.league, roster_name="", roster_id=0, roster_players=[],
                      starters=[], reserve=[], sleeper_players={}, player_weeks=r["player_weeks"],
                      team_weeks=r["team_weeks"], snaps=r["snaps"], injuries=r["injuries"], schedule=self.schedule,
                      injury_source="nflverse", history={y: self.raw[y] for y in self.raw if y < s},
                      id_map={})


# ---------------------------------------------------------------------------
# Factor rows for one week
# ---------------------------------------------------------------------------
def _window_mean(table: dict, gsis: str, window: list[dict], season: int, prev: dict | None) -> float | None:
    vals = []
    for g in window:
        src = table if g["season"] == season else (prev or {})
        v = src.get(f"{gsis}|{g['week']}")
        if v is not None:
            vals.append(v)
    return statistics.mean(vals) if vals else None


def committee(ctx: Ctx, team: str, week: int) -> float:
    """1 when the team's top RB has under 55% of RB carries over its last four games."""
    d = ctx.cur
    tot = defaultdict(float)
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:4]
    for w in weeks:
        for r in d.by_team_week.get((team, w), []):
            if r["position"] == "RB":
                tot[r["player_id"]] += num(r["carries"])
    allc = sum(tot.values())
    return 1.0 if allc and max(tot.values()) / allc < 0.55 else 0.0


def week_rows(U: Universe, s: int, w: int, sleeper_players: dict | None = None,
              only: set[str] | None = None, live: bool = False) -> list[dict]:
    """One row per projectable player for (season, week): factors + actual."""
    inp = U.inputs(s, w)
    inp.id_map = U.id_map
    ctx = Ctx(inp, cache=U.cache)
    km, dm = kdef.KickerModel(ctx), kdef.DefenseModel(ctx)
    d = ctx.cur
    games = {k[0]: g for k, g in d.games.items() if k[1] == w}
    if not games:
        return []
    sl_proj = F.sleeper_week_proj(U.f, s, w)
    stats = {} if live else week_stats(U.f, s, w, final=s < U.current)
    lean = F.coach_lean(U.pbp, U.schedule, s, w, U.current)
    depth = U.depth(s)
    pplay = U.pplay(s)
    sched = {(g["home_team"] if True else None): g for g in U.schedule if int(g["season"]) == s and int(g["week"]) == w}
    game_row = {}
    for g in U.schedule:
        if int(g["season"]) == s and int(g["week"]) == w:
            game_row[g["home_team"]] = (g, True)
            game_row[g["away_team"]] = (g, False)
    report = {}
    for r in U.raw[s]["injuries"]:
        if int(r["week"]) == w:
            report[r["gsis_id"]] = (r["report_status"] or None, r["practice_status"] or None)
    prev_xfp = U.xfp.get(s - 1)

    def common(team, row):
        g, home = game_row[team]
        x = games[team]
        spread, total, _ = d.lines(team, w)
        wx = F.game_weather(g, live)
        rest = F.rest_days(g, home)
        return {"implied": (total or 44) / 2 + (spread or 0) / 2, "opp_implied": (total or 44) / 2 - (spread or 0) / 2,
                "wind": wx["wind"], "cold": 1.0 if wx["temp_f"] < 32 else 0.0, "dome": 1.0 if x["dome"] else 0.0,
                "short_rest": 1.0 if rest is not None and rest < 6 else 0.0, "coach": lean.get(team, 0.0),
                "kickoff": kickoff_utc(g).strftime("%Y-%m-%dT%H:%M:%SZ"), **row}

    rows = []
    # Skill players and QBs: everyone with a game in the last four team weeks.
    recent_players = {}
    for gsis, by_wk in d.rows.items():
        wks = [k for k in by_wk if k >= w - 4]
        if not wks:
            continue
        last = by_wk[max(by_wk)]
        if last["position"] in SKILL + ("QB",):
            recent_players[gsis] = last
    for gsis, last in recent_players.items():
        team, pos = last["team"], last["position"]
        if team not in games:
            continue
        spid = U.to_sleeper.get(gsis)
        if only is not None and spid not in only:
            continue
        sp = {"player_id": "gsis:" + gsis, "gsis_id": gsis, "full_name": last["player_display_name"],
              "position": pos, "team": team}
        prof = ctx.profile("gsis:" + gsis, sp)
        if not prof or not prof["role"]["window"]:
            continue
        win = prof["role"]["window"]
        st_proj = sl_proj.get(spid) if spid else None
        status, practice = report.get(gsis, (None, None))
        row = {"season": s, "week": w, "gsis": gsis, "sleeper_id": spid, "name": last["player_display_name"],
               "pos": pos, "team": team,
               "sleeper": score(st_proj, U.scoring) if st_proj else None,
               "recent": prof["recent_pts"],
               "xfp": _window_mean(U.xfp[s], gsis, win, s, prev_xfp),
               "rz": _window_mean({f"{k}": v for k, v in U.pbp[s]["rz"].items()}, gsis, win, s,
                                  U.pbp.get(s - 1, {}).get("rz")) or 0.0,
               "gl": _window_mean(U.pbp[s]["gl"], gsis, win, s, U.pbp.get(s - 1, {}).get("gl")) or 0.0,
               "status": status, "practice": practice, "p_play": pplay.p(status, practice)}
        if pos in SKILL:
            x = ctx.skill_week(prof, w)
            if not x:
                continue
            rk = depth.rank(gsis, w, kickoff_utc(game_row[team][0]))
            row.update(vol=x["exp_pts"], depth1=1.0 if rk == 1 else 0.0, depth3p=1.0 if (rk or 2) >= 3 else 0.0,
                       committee=committee(ctx, team, w) if pos == "RB" else 0.0, depth_rank=rk,
                       exp_targets=x["exp_targets"], share=prof["role"]["share"])
        if row["recent"] is None and pos == "QB":
            continue
        rows.append(common(team, row))

    # Kickers and defenses
    kickers = {}
    for gsis, by_wk in d.rows.items():
        last = by_wk[max(by_wk)]
        if last["position"] == "K" and max(by_wk) >= w - 3:
            kickers[gsis] = last
    for gsis, last in kickers.items():
        team = last["team"]
        if team not in games:
            continue
        spid = U.to_sleeper.get(gsis)
        if only is not None and spid not in only:
            continue
        sp = {"player_id": "gsis:" + gsis, "gsis_id": gsis, "full_name": last["player_display_name"], "position": "K", "team": team}
        m = km.project("gsis:" + gsis, sp, team, w)
        st_proj = sl_proj.get(spid) if spid else None
        rows.append(common(team, {"season": s, "week": w, "gsis": gsis, "sleeper_id": spid, "name": last["player_display_name"],
                                  "pos": "K", "team": team, "model": m,
                                  "sleeper": score(st_proj, U.scoring) if st_proj else None, "p_play": 1.0}))
    for team in games:
        spid = NFLVERSE_TO_SLEEPER_TEAM.get(team, team)
        if only is not None and spid not in only:
            continue
        st_proj = sl_proj.get(spid)
        rows.append(common(team, {"season": s, "week": w, "gsis": None, "sleeper_id": spid, "name": f"{team} DEF",
                                  "pos": "DEF", "team": team, "model": dm.project(team, w),
                                  "sleeper": score(st_proj, U.scoring) if st_proj else None, "p_play": 1.0}))

    for r in rows:
        st = stats.get(r["sleeper_id"] or "", {})
        r["actual"] = score(st, U.scoring) if st else None
        r["played"] = played(st) if st else (False if not live else None)
    return rows


def cached_rows(U: Universe, s: int, w: int) -> list[dict]:
    path = U.f.cache_dir / f"matrix_rows_{s}_{w:02d}.json"
    age = 30 * 86400 if s < U.current else 6 * 3600
    if path.exists() and time.time() - path.stat().st_mtime < age:
        return json.loads(path.read_text())
    rows = week_rows(U, s, w)
    path.write_text(json.dumps(rows))
    return rows


# ---------------------------------------------------------------------------
# Fitting
# ---------------------------------------------------------------------------
def _vector(r: dict, names: list[str]) -> list[float] | None:
    x = []
    for n in names:
        v = r.get(n)
        if v is None:
            if n == "sleeper":
                v = r.get("vol") if r.get("vol") is not None else (r.get("model") if r.get("model") is not None else r.get("recent"))
            elif n in ("xfp", "recent"):
                v = r.get("vol") if r.get("vol") is not None else r.get("recent") or r.get("sleeper")
            if v is None:
                v = 0.0
        x.append(float(v))
    return x


def fit(rows: list[dict], group: str, current: int, names: list[str] | None = None) -> dict:
    """Ridge on standardised factors, rows weighted so each season gets its
    SEASON_SHARE of the total (current season most). Healthy model: only
    rows where the player played."""
    from model import wls
    names = names or FACTORS[group]
    data = [(r, _vector(r, names)) for r in rows
            if group_of(r["pos"]) == group and r.get("played") and r.get("actual") is not None]
    if len(data) < 30:
        return {}
    count = defaultdict(int)
    for r, _ in data:
        count[r["season"]] += 1
    wts = [season_share(r["season"], current) / count[r["season"]] for r, _ in data]
    tw = sum(wts)
    mu = [sum(w * x[i] for (_, x), w in zip(data, wts)) / tw for i in range(len(names))]
    sd = [math.sqrt(sum(w * (x[i] - mu[i]) ** 2 for (_, x), w in zip(data, wts)) / tw) or 1.0 for i in range(len(names))]
    X = [[1.0] + [(x[i] - mu[i]) / sd[i] for i in range(len(names))] for _, x in data]
    y = [r["actual"] for r, _ in data]
    # Ridge: append sqrt(lambda) * I rows (no penalty on the intercept).
    lam = RIDGE * tw / len(data)
    for i in range(len(names)):
        row = [0.0] * (len(names) + 1)
        row[i + 1] = 1.0
        X.append(row); y.append(0.0); wts.append(lam)
    beta = wls(X, y, wts)
    if beta is None:
        return {}
    return {"names": names, "mu": mu, "sd": sd, "beta": beta, "n": len(data)}


def predict(model: dict, r: dict) -> tuple[float, list[dict]] | tuple[None, list]:
    if not model:
        return None, []
    x = _vector(r, model["names"])
    contrib = []
    val = model["beta"][0]
    for i, n in enumerate(model["names"]):
        c = model["beta"][i + 1] * (x[i] - model["mu"][i]) / model["sd"][i]
        val += c
        contrib.append({"factor": n, "label": LABELS.get(n, n), "value": round(x[i], 2), "points": round(c, 2)})
    return max(val, 0.0), contrib


def fit_all(rows: list[dict], current: int, drop: dict[str, set] | None = None) -> dict:
    out = {}
    for g, names in FACTORS.items():
        keep = [n for n in names if n not in (drop or {}).get(g, set())]
        out[g] = fit(rows, g, current, keep)
    return out


# ---------------------------------------------------------------------------
# Walk-forward evaluation
# ---------------------------------------------------------------------------
def evaluate(U: Universe, weeks: list[int], drop: dict | None = None, verbose: bool = True) -> dict:
    s = U.current
    past = []
    for y in range(FIRST_SEASON, s):
        for w in range(2, 19):
            past.extend(cached_rows(U, y, w))
    res = defaultdict(lambda: defaultdict(list))
    for w in weeks:
        train = past + [r for x in range(2, w) for r in cached_rows(U, s, x)]
        models = fit_all(train, s, drop)
        for r in cached_rows(U, s, w):
            if not r.get("played") or r.get("actual") is None:
                continue
            g = group_of(r["pos"])
            pred, _ = predict(models.get(g, {}), r)
            if pred is None:
                continue
            base = r.get("vol") if g == "skill" else (r.get("model") if g in ("K", "DEF") else r.get("recent"))
            if max(pred, r.get("sleeper") or 0, base or 0) < 3:
                continue
            res[r["pos"]]["matrix"].append((pred, r["actual"]))
            if r.get("sleeper") is not None:
                res[r["pos"]]["sleeper"].append((r["sleeper"], r["actual"]))
                res[r["pos"]]["matrix_same"].append((pred, r["actual"]))
            if base is not None:
                res[r["pos"]]["old"].append((base, r["actual"]))
    out = {}
    for pos, d in res.items():
        out[pos] = {k: {"n": len(v), "mae": round(statistics.mean(abs(a - b) for a, b in v), 3)} for k, v in d.items()}
    if verbose:
        for pos, d in sorted(out.items()):
            print(pos, {k: v["mae"] for k, v in d.items()}, "n", d["matrix"]["n"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "evaluate", "ablate"])
    ap.add_argument("seasons", nargs="?", default=None)
    ap.add_argument("--weeks", default="2-10")
    args = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = Universe(f, int(league["season"]), league)
    if args.cmd == "build":
        a, _, b = (args.seasons or f"{FIRST_SEASON}-{U.current}").partition("-")
        for s in range(int(a), int(b or a) + 1):
            last = 18 if s < U.current else max(int(g["week"]) for g in U.schedule if int(g["season"]) == s
                                                 and kickoff_utc(g).timestamp() < time.time() - 4 * 3600)
            for w in range(2, last + 1):
                t = time.time()
                rows = cached_rows(U, s, w)
                print(f"{s} W{w}: {len(rows)} rows ({time.time() - t:.0f}s)", flush=True)
        return
    a, _, b = args.weeks.partition("-")
    weeks = list(range(int(a), int(b or a) + 1))
    if args.cmd == "evaluate":
        evaluate(U, weeks)
    else:
        base = evaluate(U, weeks, verbose=False)
        print("all factors:", {p: v["matrix"]["mae"] for p, v in base.items()})
        for g, names in FACTORS.items():
            for n in names:
                r = evaluate(U, weeks, drop={g: {n}}, verbose=False)
                delta = {p: round(r[p]["matrix"]["mae"] - base[p]["matrix"]["mae"], 3)
                         for p in r if group_of(p) == g}
                print(f"without {g}.{n}: MAE change {delta}  (positive = the factor helps)", flush=True)


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Live use (the board)
# ---------------------------------------------------------------------------
PACKED = ROOT / "data" / "training"


def training_rows(U: Universe, season: int, week: int) -> list[dict]:
    """Every row known before (season, week): all earlier seasons, then this
    season's earlier weeks. Past seasons come from data/training when packed."""
    rows = []
    for y in range(FIRST_SEASON, season):
        packed = PACKED / f"rows_{y}.json.gz"
        if packed.exists():
            import gzip
            rows.extend(json.loads(gzip.decompress(packed.read_bytes())))
        else:
            for w in range(2, 19):
                rows.extend(cached_rows(U, y, w))
    for w in range(2, week):
        rows.extend(cached_rows(U, season, w))
    return rows


def importance(models: dict) -> dict:
    """Points moved by a one-standard-deviation change in each factor."""
    return {g: sorted([{"factor": n, "label": LABELS.get(n, n), "points_per_sd": round(m["beta"][i + 1], 2)}
                       for i, n in enumerate(m["names"])], key=lambda x: -abs(x["points_per_sd"]))
            for g, m in models.items() if m}


def live(U: Universe, season: int, week: int) -> tuple[dict, dict]:
    """Matrix values for every projectable player this week, keyed by Sleeper id."""
    models = fit_all(training_rows(U, season, week), U.current)
    out = {}
    for r in week_rows(U, season, week, live=True):
        g = group_of(r["pos"])
        v, contrib = predict(models.get(g, {}), r)
        if v is None or not r.get("sleeper_id"):
            continue
        base = r.get("vol") if g == "skill" else r.get("model") if g in ("K", "DEF") else r.get("recent")
        out[r["sleeper_id"]] = {
            "healthy": round(v, 2), "p_play": r["p_play"], "value": round(v * r["p_play"], 2),
            "base": base, "factors": sorted(contrib, key=lambda c: -abs(c["points"])),
            "intercept": round(models[g]["beta"][0], 2), "status": r.get("status"), "practice": r.get("practice"),
            "depth_rank": r.get("depth_rank"), "wind": r.get("wind"), "committee": r.get("committee"),
        }
    summary = {"rows": sum(m.get("n", 0) for m in models.values() if m), "importance": importance(models)}
    return out, summary


def scale(base: float | None, healthy: float) -> float:
    """How much the matrix trusts this player relative to the base model,
    bounded so one week can't swing rest-of-season values wildly."""
    if not base or base <= 0:
        return 1.0
    return max(0.5, min(1.5, healthy / base))
