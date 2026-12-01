"""Point-in-time backtest of the league odds (scripts/league_sim.py) on 2023-2025.

For each past season of this league and each "as of" week 1-14: rosters as they
stood that week, results only from earlier weeks, player projections only from
rows known before that week (the walk-forward matrix projections of
sim_fit.py; week 1 uses Sleeper's week-1 projections), distributions fitted on
earlier weeks. Then playoff / bye / title odds are scored against what happened
(Sleeper's winners bracket) with the Brier score, against naive odds (6/12,
2/12, 1/12).

TAU (season-long strength uncertainty) is chosen on 2023-2024 and confirmed on
2025; nothing else is tuned here.

    python scripts/league_backtest.py        # writes reports/league_odds.md, data/league_backtest.json
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import league_sim as LS  # noqa: E402
import lineup as LU  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SEASONS = [2023, 2024, 2025]
SELECT, CONFIRM = [2023, 2024], [2025]
AS_OF = list(range(1, 15))
TAUS = [0.0, 8.0, 16.0, 24.0, 48.0]
BLENDS = [0.0, 0.25, 0.5, 0.75, 1.0]
COMBOS = [(t, b) for t in TAUS for b in BLENDS]
N = 3000
REPORT = ROOT / "reports" / "league_odds.md"


def season_data(season: int) -> dict:
    lid = SF.LEAGUES[season]
    league = SF.sleeper_json(f"/league/{lid}", f"league_{lid}")
    mw = {w: SF.sleeper_json(f"/league/{lid}/matchups/{w}", f"matchups_{season}_{w}") for w in range(1, 18)}
    bracket = SF.sleeper_json(f"/league/{lid}/winners_bracket", f"winners_bracket_{season}")
    made = {t for m in bracket for t in (m.get("t1"), m.get("t2")) if isinstance(t, int)}
    r1 = {t for m in bracket if m["r"] == 1 for t in (m.get("t1"), m.get("t2")) if isinstance(t, int)}
    champ = next(m["w"] for m in bracket if m.get("p") == 1)
    return {"league": league, "matchups": mw, "made": made, "bye": made - r1, "champ": champ}


def schedule_info(season: int) -> tuple[dict, dict]:
    """Bye weeks per team and {week: {team: opponent}} from the nflverse schedule."""
    played = defaultdict(set)
    opp = defaultdict(dict)
    with (SF.CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG" or int(g["season"]) != season:
                continue
            w = int(g["week"])
            played[g["home_team"]].add(w)
            played[g["away_team"]].add(w)
            opp[w][g["home_team"]] = g["away_team"]
            opp[w][g["away_team"]] = g["home_team"]
    byes = {t: {w for w in range(1, 19) if w not in ws} for t, ws in played.items()}
    return byes, opp


def player_index(raw: list[dict], proj: dict, season: int) -> dict:
    """week -> Sleeper id -> {pos, team, proj, p_play, status}: the board's view before that week."""
    out = defaultdict(dict)
    for r in raw:
        if r["season"] != season or not r.get("sleeper_id"):
            continue
        v = proj.get(SF.row_key(r))
        if v is None:
            continue
        out[r["week"]][r["sleeper_id"]] = {"pos": r["pos"], "team": r["team"], "proj": v,
                                           "p_play": r.get("p_play", 1.0), "status": r.get("status")}
    return out


def sleeper_week(season: int, week: int, scoring: dict) -> dict:
    out = {}
    for pos in sim.POSITIONS:
        f = SF.CACHE / f"sleeper_root_projections_nfl_{season}_{week}_season_type_regular_position_5B_5D_{pos}.json"
        if not f.exists():
            continue
        for r in json.loads(f.read_text()):
            st = r.get("stats") or {}
            pts = sum(v * scoring[k] for k, v in st.items() if k in scoring and isinstance(v, (int, float)))
            if r.get("player_id") and pts > 0 and r.get("team"):
                out[r["player_id"]] = {"pos": pos, "team": sim.nflverse_team(r["team"]), "proj": pts,
                                       "p_play": 1.0, "status": None}
    return out


def roster_players(pids: list, week: int, idx: dict, sl_week: dict) -> list[dict]:
    """Each rostered player's latest projection known before `week`."""
    out = []
    for pid in pids or []:
        p = idx.get(week, {}).get(pid)
        if p is None:
            prev = next((idx[w][pid] for w in range(week - 1, 1, -1) if pid in idx.get(w, {})), None)
            if prev is not None:
                p = {**prev, "p_play": 0.0, "status": "Out"}  # no row this week: hurt or inactive
            elif pid in sl_week:
                p = sl_week[pid]
        if p is not None and p["pos"] in sim.POSITIONS:
            out.append({"id": pid, **p})
    return out


def as_of(season: int, week: int, data: dict, idx: dict, rows: list[dict], corr: dict, params0: dict,
          byes: dict, opp: dict, scoring: dict, taus: list[float]) -> dict:
    league = data["league"]
    st = league["settings"]
    slots = LU.starting_slots(league["roster_positions"])
    params = sim.fit(rows, season, week)
    params.update(spread=params0.get("spread", {}), lineup_dnp_factor=params0.get("lineup_dnp_factor", 1.0),
                  corr=corr)
    mw = data["matchups"]
    results, remaining = LS.schedule_from_matchups({w: mw[w] for w in range(1, 15)}, week, 14)
    sl = sleeper_week(season, week, scoring)
    dists = {}
    teams = [m["roster_id"] for m in mw[week]]
    for m in mw[week]:
        players = roster_players(m.get("players"), week, idx, sl)
        for w in [x["week"] for x in remaining] + [15, 16, 17]:
            dists.setdefault(w, {})[m["roster_id"]] = LS.team_dist(players, slots, w, byes, week, params,
                                                                   opp.get(w) if w == week else None)
    out = {}
    for tau, blend in taus:
        out[(tau, blend)] = LS.simulate(teams, remaining, results, dists, st, n=N, seed=7, tau=tau, blend=blend)
    return out


def brier_rows(res: dict, data: dict, season: int, week: int) -> list[dict]:
    final = {r: 0 for r in res["teams"]}
    rows = []
    for t, x in res["teams"].items():
        rows.append({"season": season, "week": week, "team": t,
                     "playoff": (x["playoff_prob"], 1.0 if t in data["made"] else 0.0),
                     "bye": (x["bye_prob"], 1.0 if t in data["bye"] else 0.0),
                     "title": (x["title_prob"], 1.0 if t == data["champ"] else 0.0),
                     "wins": x["wins"]})
    return rows


NAIVE = {"playoff": 6 / 12, "bye": 2 / 12, "title": 1 / 12}


def score(rows: list[dict]) -> dict:
    out = {}
    for k, base in NAIVE.items():
        d = [(r[k][0] - r[k][1]) ** 2 - (base - r[k][1]) ** 2 for r in rows]
        b = statistics.mean((r[k][0] - r[k][1]) ** 2 for r in rows)
        bn = statistics.mean((base - r[k][1]) ** 2 for r in rows)
        se = statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
        out[k] = {"brier": round(b, 4), "naive": round(bn, 4), "skill": round(1 - b / bn, 3),
                  "skill_se": round(se / bn, 3), "n": len(rows)}
    return out


def main():
    t0 = time.time()
    raw = SF.load_rows()
    proj = SF.board_projections(raw)
    rows = SF.attach(raw, proj)
    opp_all = SF.opponents()
    pr = SF.pairs(SF.normal_scores(rows), opp_all)
    params0 = sim.load_params()
    scoring = SF.sim_scoring()
    by_key = {c: [] for c in COMBOS}
    seeding_check = {}
    final_wins = {}
    for season in SEASONS:
        data = season_data(season)
        idx = player_index(raw, proj, season)
        byes, opp = schedule_info(season)
        # Sanity: with every result known, our standings must reproduce Sleeper's bracket.
        mw = data["matchups"]
        results, _ = LS.schedule_from_matchups({w: mw[w] for w in range(1, 15)}, 15, 14)
        teams = [m["roster_id"] for m in mw[1]]
        w_, pf_ = LS.standings(results, teams, bool(data["league"]["settings"].get("league_average_match")))
        top = set(sorted(teams, key=lambda t: (-w_[t], -pf_[t]))[:6])
        seeding_check[season] = {"agree": len(top & data["made"]), "of": 6,
                                 "ours_not_sleeper": sorted(top - data["made"]),
                                 "sleeper_not_ours": sorted(data["made"] - top)}
        final_wins[season] = w_
        for week in AS_OF:
            corr = {k: v for k, v in SF.corr_fit(pr, season, week).items()}
            res = as_of(season, week, data, idx, rows, corr, params0, byes, opp, scoring, COMBOS)
            for key, r in res.items():
                by_key[key].extend(brier_rows(r, data, season, week))
            print(f"{season} as of W{week} ({time.time() - t0:.0f}s)", flush=True)
    # Choose on 2023-2024: mean skill over playoffs, bye and title (each against its own naive odds).
    sel = {key: score([r for r in rs if r["season"] in SELECT]) for key, rs in by_key.items()}
    best = max(COMBOS, key=lambda c: (sum(sel[c][k]["skill"] for k in NAIVE), -c[0], -c[1]))
    rs = by_key[best]
    base = by_key[(0.0, 0.0)]

    def wins_mae(rows_):
        out = defaultdict(list)
        for x in rows_:
            out[x["week"]].append(abs(x["wins"] - final_wins[x["season"]][x["team"]]))
        return {str(w): round(statistics.mean(v), 2) for w, v in sorted(out.items())}

    summary = {
        "tau": best[0], "blend": best[1], "seasons": SEASONS, "select": SELECT, "confirm": CONFIRM, "n_sims": N,
        "select_grid": {f"{t:g}/{b:g}": {k: v["skill"] for k, v in s.items()} for (t, b), s in sel.items()},
        "all_weeks": {"all": score(rs), "confirm": score([r for r in rs if r["season"] in CONFIRM]),
                      "projections_only": score(base),
                      "projections_only_confirm": score([r for r in base if r["season"] in CONFIRM])},
        "by_week": {str(w): score([r for r in rs if r["week"] == w]) for w in AS_OF},
        "seeding_check": seeding_check,
        "wins_mae": wins_mae(rs),
    }
    (ROOT / "data" / "league_backtest.json").write_text(json.dumps(
        {"tau": best[0], "blend": best[1], "seasons": "2023-2025",
         "skill": {w: {k: summary["by_week"][w][k]["skill"] for k in NAIVE} for w in ("1", "5", "10")},
         "skill_all_weeks": {k: summary["all_weeks"]["all"][k]["skill"] for k in NAIVE}}, indent=1))
    (SF.CACHE / "sim_league_backtest.json").write_text(json.dumps(summary, indent=1))
    write_report(summary)
    print("chosen", best, json.dumps(summary["all_weeks"]["all"], indent=1))


def write_report(s: dict) -> None:
    L = []
    w = L.append
    w("# League odds: playoffs, byes and the title\n")
    w(f"Built by `python scripts/league_backtest.py` ({time.strftime('%Y-%m-%d', time.gmtime())}). Runtime: "
      "`scripts/league_sim.py` (standard library, seeded).\n")
    w("## Method\n")
    w("- Each remaining regular-season week, every team fields its best lineup from its current roster (byes "
      "from the nflverse schedule). Player means and variances come from the player distributions in "
      "`scripts/sim.py`; teammates and opponents in the same game add covariance. The team total is drawn as a "
      "normal with that mean and variance.")
    w("- Form: each team's projected strength moves part of the way (blend b) toward how it has actually scored "
      "so far, relative to the league. Rosters frozen at today can't see who manages actively.")
    w("- Each simulated season also draws one strength offset per team, N(0, τ²) points a week, shared by all its "
      f"weeks: rosters change through injuries and waivers. τ = {s['tau']:g} and b = {s['blend']:g}, chosen on "
      f"2023–2024 from τ in {TAUS} and b in {BLENDS} (best mean skill over playoffs, bye and title), then "
      "scored on 2025.")
    w("- Head-to-head pairs from Sleeper's schedule; each week every team also plays the league median. Standings by "
      "wins (median wins included), then points for. Top 6 make the playoffs, top 2 get byes, re-seeded each round "
      "(the league's `playoff_seed_type`), Weeks 15–17.")
    w("- Backtest: for 2023, 2024 and 2025 and every \"as of\" week 1–14, rosters as they stood that week, results "
      "only from earlier weeks, projections only from rows known before that week (week 1: Sleeper's week-1 "
      f"projections). {s['n_sims']:,} simulated seasons each. Outcomes from Sleeper's winners bracket.\n")
    w("## Brier skill against naive odds\n")
    w("Skill = 1 − Brier / naive Brier (naive: 6/12 playoffs, 2/12 bye, 1/12 title); ± one standard error. "
      "Each row is 36 team-seasons, and teams in one season aren't independent (exactly six make it), so the "
      "standard errors flatter the precision.\n")
    w("| As of | Playoffs | Bye | Title |")
    w("|---|---:|---:|---:|")
    for wk in ("1", "5", "10"):
        x = s["by_week"][wk]
        w(f"| Week {wk} | {x['playoff']['skill']:+.0%} ± {x['playoff']['skill_se']:.0%} | "
          f"{x['bye']['skill']:+.0%} ± {x['bye']['skill_se']:.0%} | {x['title']['skill']:+.0%} ± {x['title']['skill_se']:.0%} |")
    a, c = s["all_weeks"]["all"], s["all_weeks"]["confirm"]
    w(f"| All weeks 1–14, 2023–25 | {a['playoff']['skill']:+.0%} ± {a['playoff']['skill_se']:.0%} | "
      f"{a['bye']['skill']:+.0%} ± {a['bye']['skill_se']:.0%} | {a['title']['skill']:+.0%} ± {a['title']['skill_se']:.0%} |")
    w(f"| All weeks, 2025 only (τ, b not chosen on it) | {c['playoff']['skill']:+.0%} ± {c['playoff']['skill_se']:.0%} | "
      f"{c['bye']['skill']:+.0%} ± {c['bye']['skill_se']:.0%} | {c['title']['skill']:+.0%} ± {c['title']['skill_se']:.0%} |")
    for label, key in (("Projections only (τ 0, b 0), all weeks 2023–25", "projections_only"),
                       ("Projections only, 2025", "projections_only_confirm")):
        p = s["all_weeks"][key]
        w(f"| {label} | {p['playoff']['skill']:+.0%} | {p['bye']['skill']:+.0%} | {p['title']['skill']:+.0%} |")
    po, poc = s["all_weeks"]["projections_only"], s["all_weeks"]["projections_only_confirm"]
    w(f"\nPlainly: the setting chosen on 2023–2024 (wide strength uncertainty, half-weight on form) did **not** "
      f"hold up on 2025, where projections alone scored better on all three (playoffs {poc['playoff']['skill']:+.0%} "
      f"vs {c['playoff']['skill']:+.0%}, bye {poc['bye']['skill']:+.0%} vs {c['bye']['skill']:+.0%}, title "
      f"{poc['title']['skill']:+.0%} vs {c['title']['skill']:+.0%}). Over all three seasons the two are close on "
      f"playoffs and bye and projections alone are better on the title ({po['title']['skill']:+.0%} vs "
      f"{a['title']['skill']:+.0%}). With three seasons no setting is clearly best; the protocol keeps the 2023–24 "
      "choice, and the grid will be re-run as 2026 finishes.")
    w("\nThe league mate's tool reports +21% (playoffs), +10% (bye) and +8% (title) against the same kind of naive "
      "baseline; its sample and as-of weeks aren't stated, so the comparison is loose.\n")
    w("| As of week | " + " | ".join(s["by_week"]) + " |")
    w("|---|" + "---:|" * len(s["by_week"]))
    for k in ("playoff", "bye", "title"):
        w(f"| {k.capitalize()} skill | " + " | ".join(f"{s['by_week'][wk][k]['skill']:+.0%}" for wk in s["by_week"]) + " |")
    w("| Projected wins, mean abs. error | " + " | ".join(str(s["wins_mae"][wk]) for wk in s["by_week"]) + " |")
    w("")
    w("## Choosing τ and b (2023–2024 only; skill vs naive)\n")
    w("| τ / b | Playoffs | Bye | Title | Mean |")
    w("|---|---:|---:|---:|---:|")
    for t, x in s["select_grid"].items():
        w(f"| {t} | {x['playoff']:+.1%} | {x['bye']:+.1%} | {x['title']:+.1%} | "
          f"{(x['playoff'] + x['bye'] + x['title']) / 3:+.1%} |")
    w("")
    w("## Checks and caveats\n")
    for season, ch in s["seeding_check"].items():
        extra = "" if ch["agree"] == 6 else (f" (ours: roster {ch['ours_not_sleeper']}; Sleeper's bracket: roster "
                                             f"{ch['sleeper_not_ours']}, with fewer wins: most likely a commissioner "
                                             f"edit, as the 2025 bracket's t2_original field shows)")
        w(f"- {season}: with every result known, our standings put {ch['agree']} of Sleeper's 6 playoff teams in the "
          f"bracket{extra}.")
    w("- Three seasons are 36 team-seasons: a title skill near zero cannot be told apart from a few points either way.")
    w("- Rosters are frozen at the as-of week: the simulation can't see future waiver pickups or trades, which τ "
      "only covers on average.")
    w("- Projections are in today's scoring; past outcomes are the league's own (2023–24 had a WR/TE flex and "
      "defensive return-yard points).")
    REPORT.write_text("\n".join(L) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:  # rewrite the report from the last run's cached summary
        write_report(json.loads((SF.CACHE / "sim_league_backtest.json").read_text()))
    else:
        main()
