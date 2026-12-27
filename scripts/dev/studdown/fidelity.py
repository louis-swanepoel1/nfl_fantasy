"""Diagnostic history_fidelity (reports/registry/stud_down_heir_20261226.jsonl; never adoptable, report only).

Runs the live trigger's pure functions (go_for_it.rb_ranks, lead_share, backs_shares, earlier_ruled, stud_down;
spikes.games_missed) point-in-time on the game history for every Weeks 1-10 team-week of 2021-26 and compares
the hits with the research's primary cases (reports/research_all_in_heir.md, 'only one' = yes, 2021 on).

History form of the live inputs (the live build reads Sleeper's statuses and teams; history has none):
- game history: own_model.History on nflverse weekly stats (nflverse PPR points; the live build uses the league's
  scoring when it has the league file);
- the team's backs at week w: the dated weekly roster's RBs on that team (live: Sleeper's team now);
- long_term: the weekly roster status is a reserve one (RES, PUP, SUS, NWT, RSN, EXE: the research's set; live:
  status.is_long_term on Sleeper's status); out / doubtful: week w's injury report (live: the more serious of
  Sleeper and the report); pending (hurt-pending) is a live-only state: False here;
- gone: a back who played for the team in its last 4 games and whose week-w weekly roster team is another one;
- earlier: go_for_it.earlier_ruled on the dated weekly rosters (reserve) and the injury reports.

Usage: python3 scripts/dev/studdown/fidelity.py  (writes scripts/dev/studdown/out/fidelity.json)
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import go_for_it  # noqa: E402
import own_model  # noqa: E402
import spikes  # noqa: E402
from news import News  # noqa: E402

CACHE = ROOT / ".cache"
OUT = Path(__file__).resolve().parent / "out"
SEASONS = range(2020, 2027)
SCORED = range(2021, 2027)
RESERVE = {"RES", "PUP", "SUS", "NWT", "RSN", "EXE"}
TEAM = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}

# research_all_in_heir.md, every case with 'Only one' = yes, 2021 on: (season, week, lead, heir, route)
RESEARCH = [
    (2021, 6, "Christian McCaffrey", "Chuba Hubbard", "reserve"),
    (2021, 7, "Kareem Hunt", "D'Ernest Johnson", "reserve"),
    (2021, 9, "Derrick Henry", "Jeremy McNichols", "reserve"),
    (2021, 10, "Nick Chubb", "D'Ernest Johnson", "reserve"),
    (2022, 2, "Elijah Mitchell", "Jeff Wilson", "reserve"),
    (2022, 8, "Breece Hall", "Michael Carter", "reserve"),
    (2024, 3, "Isiah Pacheco", "Carson Steele", "reserve"),
    (2024, 7, "Jonathan Taylor", "Trey Sermon", "out3"),
    (2025, 7, "Bucky Irving", "Rachaad White", "out3"),
    (2026, 6, "Breece Hall", "Braelon Allen", "out3"),
]


def T(t):
    return TEAM.get(t, t)


def rows(kind, s):
    p = CACHE / f"{kind}_{s}.csv"
    if not p.exists():
        return []
    with p.open(newline="") as fh:
        return list(csv.DictReader(fh))


class Cur:
    """The two fields of ctx.cur that backs_shares and spikes.games_missed read, for one season."""

    def __init__(self, stat_rows):
        self.team, self.by_team_week = {}, defaultdict(list)
        for r in stat_rows:
            if r.get("season_type", "REG") != "REG":
                continue
            k = (T(r["team"]), int(r["week"]))
            self.team[k] = True
            self.by_team_week[k].append({"player_id": r["player_id"], "position": r["position"],
                                         "carries": r.get("carries"), "targets": r.get("targets")})


def main():
    stats = {s: rows("stats_player_week", s) for s in SEASONS}
    for s in stats:
        for r in stats[s]:
            r["team"] = T(r["team"])
    sched = list(csv.DictReader((CACHE / "games.csv").open(newline="")))
    for g in sched:
        g["home_team"], g["away_team"] = T(g["home_team"]), T(g["away_team"])
    hist = own_model.History(stats, sched)
    news = News.from_cache(CACHE, list(SEASONS))
    G = go_for_it._Games(hist)
    name = {r["player_id"]: r["player_display_name"] for s in stats for r in stats[s]}
    hits = []
    for s in SCORED:
        d = Cur(stats[s])
        roster = defaultdict(dict)       # w -> gsis -> (team, status)
        for r in rows("roster_weekly", s):
            if (r.get("game_type") or "REG") != "REG" or r.get("position") != "RB" or not r.get("gsis_id"):
                continue
            roster[int(r["week"])][r["gsis_id"]] = (T(r["team"]), (r.get("status") or "").strip())
            name.setdefault(r["gsis_id"], r.get("full_name") or r["gsis_id"])
        teams = sorted({t for (t, _) in d.team})
        for w in range(1, go_for_it.STUD_LAST_WEEK + 1):
            if not roster.get(w):
                continue
            ranks = go_for_it.rb_ranks(G, s, w)
            for team in teams:
                if (team, w) not in d.team:
                    continue        # no game for the team this week (a bye): no build would name a heir
                shares = go_for_it.backs_shares(d, team, w)
                ids = {g for g, (t, _) in roster[w].items() if t == team} | set(shares)
                tw = [x for x in hist.team_games.get((team, s), []) if hist.played(team, s, x)]
                backs = []
                for g in sorted(ids):
                    t_now, st = roster[w].get(g, (None, ""))
                    rep = (news.report(s, w, g) or (None,))[0]
                    rank = ranks.get(g)
                    played = {k[1] for k, gm in G.at.get(g, {}).items() if k[0] == s and gm.get("team") == team}
                    earlier = bool(rank is not None and rank <= go_for_it.STUD_RANK and go_for_it.earlier_ruled(
                        tw, played, w, lambda x, g=g: ((roster.get(x) or {}).get(g, (None, ""))[1] in RESERVE),
                        lambda x, g=g: (news.report(s, x, g) or (None,))[0]))
                    sh = shares.get(g) or (0.0, 0.0)
                    backs.append({"id": g, "name": name.get(g, g), "rank": rank, "car": sh[0], "tgt": sh[1],
                                  "lead_car": go_for_it.lead_share(G, g, s, w),
                                  "long_term": st in RESERVE, "out": rep == "Out", "doubtful": rep == "Doubtful",
                                  "pending": False, "gone": t_now is not None and t_now != team,
                                  "missed": spikes.games_missed(d, team, w, g),
                                  "games": go_for_it.team_games(d, team, w), "earlier": earlier})
                hit = go_for_it.stud_down(backs, w)
                if hit:
                    hits.append({"season": s, "week": w, "team": team, "lead": name.get(hit["lead"]),
                                 "heir": name.get(hit["heir"]), "route": hit["route"],
                                 "lead_share": round(hit["lead_share"], 2), "heir_share": round(hit["heir_share"], 2),
                                 "lead_rank": ranks.get(hit["lead"])})
    res = {(c[0], c[1], c[2]): c for c in RESEARCH}
    live = {(h["season"], h["week"], h["lead"]): h for h in hits}
    table = []
    for k in sorted(set(res) | set(live)):
        r, h = res.get(k), live.get(k)
        table.append({"case": f"{k[0]} W{k[1]} {k[2]}", "research": f"{r[3]} ({r[4]})" if r else "-",
                      "live": f"{h['heir']} ({h['route']}, lead RB{h['lead_rank']} {h['lead_share']:.0%}, "
                              f"heir {h['heir_share']:.0%})" if h else "-"})
    OUT.mkdir(exist_ok=True)
    (OUT / "fidelity.json").write_text(json.dumps({"hits": hits, "table": table}, indent=1))
    for t in table:
        print(f"{t['case']:<34} | {t['research']:<30} | {t['live']}")
    print(f"live hits {len(hits)}, research cases {len(RESEARCH)}, both {len(set(res) & set(live))}")


if __name__ == "__main__":
    main()
