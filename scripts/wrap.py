"""Weekly wrap: the gameweek just finished, from a fantasy point of view.

  1. Projected vs actual: the projections the board would have shown before
     kickoff (point-in-time), against Sleeper's actual league points.
  2. Lessons per player: why each projection missed, read from the box score
     (inactive, touchdowns, role change, game script, efficiency).
  3. Scenarios: bench/start swaps, whether another lineup flips the matchup,
     the best free agents, late swaps that came into play.
  4. Model suggestions: candidate training changes re-run walk-forward on the
     last four weeks and the season so far; the predicted improvement is the
     accuracy change they would have produced. Recommended only if they help
     in both windows.
"""
from __future__ import annotations

import json
import statistics
import time
from collections import defaultdict

import matrix as M
from actuals import played, score, week_stats
from model import SKILL, SLOT_ELIGIBLE, Ctx, player_name
from sources import nflverse_team, num

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")


# ---------------------------------------------------------------------------
# Lessons: pure functions, so they can be tested without the network
# ---------------------------------------------------------------------------
def lesson(row: dict, proj: float, actual: float, box: dict | None, team_box: dict | None,
           team_att_proj: float | None) -> dict:
    """Why a player's week went the way it did, in fantasy terms."""
    err = actual - proj
    pos = row["pos"]
    out = {"miss": round(err, 1), "reason": "close to projection", "text": "", "watch": ""}
    if not row.get("played"):
        pp = row.get("p_play", 1.0)
        out.update(reason="inactive",
                   text=f"Didn't play. Before kickoff he was {('listed ' + row['status'].lower()) if row.get('status') else 'not on the injury report'}"
                        f"{practice_words(row.get('practice'))}; "
                        f"we gave him {round(pp * 100)}% to play.",
                   watch="Check his practice reports midweek before trusting him again.")
        return out
    if abs(err) < 3:
        out["text"] = f"Within 3 points of the {proj:.1f} projected if he played."
        return out
    if pos in SKILL and box:
        tds = num(box.get("receiving_tds")) + num(box.get("rushing_tds"))
        tgts, share = num(box.get("targets")), num(box.get("target_share"))
        exp_t = row.get("exp_targets")
        win_share = row.get("share")
        team_att = num(team_box.get("attempts")) if team_box else None
        if tds and abs(err) <= tds * 6 + 2 and (err > 0):
            out.update(reason="touchdowns",
                       text=f"{int(tds)} TD{'s' if tds > 1 else ''} supplied {int(tds) * 6} of his {actual:.1f}. "
                            + (f"Volume was {int(tgts)} targets vs {exp_t:.1f} expected." if exp_t is not None else ""),
                       watch="Don't chase it: touchdowns rarely repeat week to week unless his red-zone role grew.")
            return out
        if win_share is not None and pos in ("WR", "TE") and abs(share - win_share) >= 0.08:
            up = share > win_share
            out.update(reason="role change",
                       text=f"Target share {share:.0%} vs {win_share:.0%} over his last four healthy games "
                            f"({int(tgts)} targets).",
                       watch=("His role grew: if it holds another week, he moves up." if up else
                              "His role shrank: check the depth chart and who returned from injury."))
            return out
        if team_att is not None and team_att_proj and abs(team_att - team_att_proj) >= 8:
            more = team_att > team_att_proj
            out.update(reason="game script",
                       text=f"His team threw {int(team_att)} passes vs {team_att_proj:.0f} projected "
                            f"({'chasing the game' if more else 'leaning on the run'}).",
                       watch="One game's script; the role is what to judge him on.")
            return out
        carries = num(box.get("carries"))
        if pos == "RB":
            touches = tgts + carries
            yds = num(box.get("receiving_yards")) + num(box.get("rushing_yards"))
            rate = f"{yds / touches:.1f} yards per touch" if touches else "no touches"
        else:
            rate = f"{num(box.get('receiving_yards')) / tgts:.1f} yards per target" if tgts else "no targets"
        out.update(reason="efficiency",
                   text=f"Volume roughly as expected ({int(tgts)} targets, {int(carries)} carries) "
                        f"but {'big plays' if err > 0 else 'little came of it'} ({rate}).",
                   watch="Efficiency swings week to week; keep ranking him on volume.")
        return out
    if pos == "QB" and box:
        ptd, yds = num(box.get("passing_tds")), num(box.get("passing_yards"))
        rush = num(box.get("rushing_yards")) + 6 * num(box.get("rushing_tds"))
        ints = num(box.get("passing_interceptions"))
        bits = [f"{int(yds)} passing yards", f"{int(ptd)} TD{'s' if ptd != 1 else ''}"]
        if ints:
            bits.append(f"{int(ints)} INT{'s' if ints > 1 else ''}")
        if rush >= 6:
            bits.append(f"{round(num(box.get('rushing_yards')))} rushing yards"
                        + (f" and {int(num(box.get('rushing_tds')))} rushing TD" if num(box.get("rushing_tds")) else ""))
        reason = "touchdowns" if ptd >= 3 and err > 0 or ptd == 0 and err < 0 else "efficiency"
        out.update(reason=reason, text=f"{', '.join(bits)}: {'above' if err > 0 else 'below'} projection by {abs(err):.1f}.",
                   watch="QB weeks swing on touchdowns; keep ranking on Sleeper's projection and the matchup.")
        return out
    if pos in ("K", "DEF"):
        out.update(reason="variance", text=f"{'Above' if err > 0 else 'Below'} projection by {abs(err):.1f}: "
                                            f"{'kickers' if pos == 'K' else 'defenses'} swing on a few plays.",
                   watch="Judge on matchup and implied points, not last week.")
        return out
    out.update(reason="variance", text=f"{'Beat' if err > 0 else 'Missed'} projection by {abs(err):.1f}.")
    return out


def practice_words(practice: str | None) -> str:
    p = (practice or "").lower()
    if "did not" in p:
        return " and missed practice"
    if "limited" in p:
        return " and was limited in practice"
    if "full" in p:
        return " and practised fully"
    return ""


def best_lineup(slots: list[str], pool: list[str], value: dict, pos: dict) -> list[str | None]:
    order = sorted(range(len(slots)), key=lambda i: len(SLOT_ELIGIBLE.get(slots[i], ())))
    used, picks = set(), {}
    for i in order:
        el = SLOT_ELIGIBLE.get(slots[i], set())
        c = sorted([p for p in pool if pos.get(p) in el and p not in used], key=lambda p: -value.get(p, 0))
        if c:
            picks[i] = c[0]
            used.add(c[0])
    return [picks.get(i) for i in range(len(slots))]


def swaps(slots, starters, bench, actual, pos, names) -> list[dict]:
    """Bench players who would have scored more in a slot they were eligible for."""
    out = []
    for i, s in enumerate(starters):
        if not s:
            continue
        el = SLOT_ELIGIBLE.get(slots[i], set())
        for b in bench:
            if pos.get(b) in el and actual.get(b, 0) > actual.get(s, 0) + 0.05:
                out.append({"start": names[b], "instead_of": names[s], "slot": slots[i],
                            "gain": round(actual.get(b, 0) - actual.get(s, 0), 1)})
    best = {}
    for x in sorted(out, key=lambda x: -x["gain"]):
        best.setdefault(x["instead_of"], x)
    return sorted(best.values(), key=lambda x: -x["gain"])


def pct(new: float, old: float) -> float:
    return round(100 * (old - new) / old, 1) if old else 0.0


# ---------------------------------------------------------------------------
# Model experiments: predicted improvement = measured on recent past weeks
# ---------------------------------------------------------------------------
EXPERIMENTS = [
    # Control: changes nothing, so it must score exactly 0%. If it doesn't, the
    # comparison is broken and no suggestion is trusted.
    ("control", "No change (control)", lambda: None),
    ("recency_4", "Weight this season's recent weeks more (half-life 4 weeks)",
     lambda: setattr(M, "RECENCY_HALF_LIFE", 4.0)),
    ("recency_2", "Weight this season's recent weeks much more (half-life 2 weeks)",
     lambda: setattr(M, "RECENCY_HALF_LIFE", 2.0)),
    ("current_70", "Give this season 70% of the weight (now 50%)",
     lambda: setattr(M, "SEASON_SHARE_OVERRIDE", [0.70, 0.15, 0.06, 0.04, 0.03, 0.01, 0.01])),
    ("history_more", "Give past seasons more weight (this season 35%)",
     lambda: setattr(M, "SEASON_SHARE_OVERRIDE", [0.35, 0.22, 0.15, 0.11, 0.08, 0.05, 0.04])),
]


def _reset():
    M.RECENCY_HALF_LIFE = None
    M.SEASON_SHARE_OVERRIDE = None


def _pooled(res: dict, key: str, positions=POSITIONS) -> tuple[float, int]:
    pairs = [(res[key][p]["mae"], res[key][p]["n"]) for p in positions if p in res.get(key, {})]
    n = sum(k for _, k in pairs)
    return (sum(m * k for m, k in pairs) / n if n else 0.0), n


def experiments(U: M.Universe, season: int, done: int) -> list[dict]:
    choice, _ = M.load_selection()
    windows = {"last 4 weeks": list(range(max(2, done - 3), done + 1)), "season so far": list(range(2, done + 1))}
    base, base_chosen = {}, {}
    for name, weeks in windows.items():
        # Design switches are compared within one run (same players for every design).
        base[name] = M.evaluate(U, weeks, season=season, designs=M.DESIGNS, choice=choice, verbose=False)
        # Training switches are compared against a run scored on exactly the same rows.
        base_chosen[name] = M.evaluate(U, weeks, season=season, designs=[], choice=choice, verbose=False)
    out = []

    # Design switches per position
    for pos in POSITIONS:
        cur = choice.get(pos, "all")
        for d in M.DESIGNS:
            if d == cur:
                continue
            gains = {w: pct(base[w][d][pos]["mae"], base[w]["chosen"][pos]["mae"]) for w in windows if pos in base[w].get(d, {})}
            if len(gains) == 2:
                out.append({"id": f"design_{pos}_{d}", "kind": "design",
                            "change": f"{pos}: switch from '{M.DESIGN_NOTES[cur]}' to '{M.DESIGN_NOTES[d]}'",
                            "gain_pct": gains, "positions": [pos]})
    # Training switches
    for key, text, apply in EXPERIMENTS:
        apply()
        try:
            gains = {}
            for name, weeks in windows.items():
                r = M.evaluate(U, weeks, season=season, designs=[], choice=choice, verbose=False)
                new, _ = _pooled(r, "chosen")
                old, _ = _pooled(base_chosen[name], "chosen")
                gains[name] = pct(new, old)
        finally:
            _reset()
        out.append({"id": key, "kind": "training", "change": text, "gain_pct": gains, "positions": list(POSITIONS)})
    control = next(x for x in out if x["id"] == "control")
    valid = all(abs(v) < 0.05 for v in control["gain_pct"].values())
    out = [x for x in out if x["id"] != "control"]
    for x in out:
        g = list(x["gain_pct"].values())
        x["recommend"] = valid and all(v >= 1.0 for v in g)
        x["score"] = min(g)
        x["valid"] = valid
    out.sort(key=lambda x: -x["score"])
    return out


# ---------------------------------------------------------------------------
# The wrap
# ---------------------------------------------------------------------------
def build(U: M.Universe, f, league_id: str, roster_id: int, sleeper_players: dict, scoring: dict,
          season: int, week: int, run_experiments: bool = True) -> dict:
    cache = f.cache_dir / f"wrap_{season}_{week:02d}.json"
    if cache.exists() and time.time() - cache.stat().st_mtime < 24 * 3600:
        return json.loads(cache.read_text())

    choice, helped = M.load_selection()
    models = M.Models(M.training_rows(U, season, week), U.current, helped)
    rows = M.week_rows(U, season, week)  # fresh: includes final actuals
    (f.cache_dir / f"matrix_rows_{season}_{week:02d}.json").write_text(json.dumps(rows))
    by_sid = {r["sleeper_id"]: r for r in rows if r.get("sleeper_id")}
    ctx = Ctx(U.inputs(season, week), cache=U.cache)
    stats = week_stats(f, season, week, final=False)
    actual_all = {pid: score(st, scoring) for pid, st in stats.items()}
    box = {r["player_id"]: r for r in U.raw[season]["player_weeks"] if int(r["week"]) == week}
    team_box = {r["team"]: r for r in U.raw[season]["team_weeks"] if int(r["week"]) == week}

    def proj_of(r):
        v, contrib, _ = models.predict(r, choice.get(r["pos"], "all"))
        return v, contrib

    # ---- my matchup -----------------------------------------------------------
    mus = f.sleeper(f"/league/{league_id}/matchups/{week}")
    mine = next(m for m in mus if m["roster_id"] == roster_id)
    opp = next((m for m in mus if m.get("matchup_id") == mine.get("matchup_id") and m["roster_id"] != roster_id), None)
    pts = mine.get("players_points") or {}
    slots = [x for x in U.league["roster_positions"] if x not in ("BN", "IR")]
    pos = {p: (sleeper_players.get(p, {}).get("position") or ("DEF" if p.isalpha() else None)) for p in mine["players"]}
    names = {p: player_name(p, sleeper_players.get(p, {})) for p in mine["players"]}
    proj = {}
    players = []
    for p in mine["players"]:
        r = by_sid.get(p)
        v, contrib = proj_of(r) if r else (None, [])
        healthy = v
        value = v * r["p_play"] if (r and v is not None) else None
        proj[p] = value or 0.0
        a = pts.get(p, actual_all.get(p, 0.0))
        team = nflverse_team(sleeper_players.get(p, {}).get("team") or (p if p.isalpha() else None))
        tp = ctx.tm.project(team, week).get("att") if team else None
        les = lesson({**(r or {"pos": pos.get(p), "played": played(stats.get(p, {}))}),
                      "played": played(stats.get(p, {}))},
                     healthy or 0.0, a, box.get(r.get("gsis")) if r else None, team_box.get(team), tp) \
            if healthy is not None else {"miss": None, "reason": "bye" if team and (team, week) not in ctx.cur.games else "no projection",
                                         "text": "Bye week." if team and (team, week) not in ctx.cur.games
                                         else "No projection: no recent games (injured or inactive).", "watch": ""}
        players.append({"id": p, "name": names[p], "pos": pos.get(p), "started": p in (mine["starters"] or []),
                        "projected": round(value, 1) if value is not None else None,
                        "if_active": round(healthy, 1) if healthy is not None else None,
                        "actual": round(a, 1), "lesson": les,
                        "top_factors": [c for c in contrib[:3]]})
    started = [p for p in (mine["starters"] or []) if p and p != "0"]
    bench = [p for p in mine["players"] if p not in started]
    board_lu = [p for p in best_lineup(slots, mine["players"], proj, pos) if p]
    best_lu = [p for p in best_lineup(slots, mine["players"], pts, pos) if p]
    my_pts = round(sum(pts.get(p, 0) for p in started), 2)
    opp_pts = round(opp.get("points") or 0, 2) if opp else None
    board_pts = round(sum(pts.get(p, 0) for p in board_lu), 2)
    best_pts = round(sum(pts.get(p, 0) for p in best_lu), 2)
    lineup = {
        "started_points": my_pts, "started_projected": round(sum(proj.get(p, 0) for p in started), 1),
        "board_points": board_pts, "board_projected": round(sum(proj.get(p, 0) for p in board_lu), 1),
        "best_points": best_pts, "left_on_bench": round(best_pts - my_pts, 1),
        "board_lineup": [names[p] for p in board_lu], "best_lineup": [names[p] for p in best_lu],
        "opponent_points": opp_pts,
        "opponent": None,
        "result": None if opp_pts is None else ("won" if my_pts > opp_pts else "lost" if my_pts < opp_pts else "tied"),
    }
    if opp:
        users = {u["user_id"]: u for u in f.sleeper(f"/league/{league_id}/users")}
        rosters = {r["roster_id"]: r for r in f.sleeper(f"/league/{league_id}/rosters")}
        o = users.get(rosters.get(opp["roster_id"], {}).get("owner_id"), {})
        lineup["opponent"] = (o.get("metadata") or {}).get("team_name") or o.get("display_name")
    scen = []
    for s in swaps(slots, [mine["starters"][i] if i < len(mine["starters"] or []) else None for i in range(len(slots))],
                   bench, pts, pos, names)[:4]:
        scen.append(f"Starting {s['start']} instead of {s['instead_of']} ({s['slot']}) would have added {s['gain']} points.")
    if opp_pts is not None:
        if lineup["result"] == "lost" and best_pts > opp_pts:
            scen.append(f"The best lineup from your roster ({best_pts}) would have beaten {lineup['opponent']} ({opp_pts}).")
        if lineup["result"] == "lost" and board_pts > opp_pts:
            scen.append(f"The board's lineup ({board_pts}) would have won the matchup.")
        if lineup["result"] == "won" and board_pts < opp_pts:
            scen.append(f"The board's lineup ({board_pts}) would have lost; your call won it.")
    for p in players:
        if p["started"] and p["lesson"]["reason"] == "inactive":
            scen.append(f"{p['name']} was inactive in your lineup: a later-kickoff backup in that slot would have saved the week.")

    # ---- the whole league: biggest misses and accuracy ---------------------------
    league_rows = []
    for r in rows:
        if not r.get("played") or r.get("actual") is None:
            continue
        v, _ = proj_of(r)
        if v is None or max(v, r.get("sleeper") or 0) < 5:
            continue
        league_rows.append((r, v))
    errs = {pos_: [(abs(v - r["actual"]), abs((r["sleeper"] if r.get("sleeper") is not None else v) - r["actual"]))
                   for r, v in league_rows if r["pos"] == pos_] for pos_ in POSITIONS}
    accuracy = {p_: {"n": len(e), "board_mae": round(statistics.mean(a for a, _ in e), 2),
                     "sleeper_mae": round(statistics.mean(b for _, b in e), 2)} for p_, e in errs.items() if e}
    misses = sorted(league_rows, key=lambda rv: -abs(rv[0]["actual"] - rv[1]))[:8]
    biggest = []
    for r, v in misses:
        team = r["team"]
        tp = ctx.tm.project(team, week).get("att")
        les = lesson(r, v, r["actual"], box.get(r.get("gsis")), team_box.get(team), tp)
        biggest.append({"name": r["name"], "pos": r["pos"], "team": team, "projected": round(v, 1),
                        "actual": r["actual"], "lesson": les})
    reasons = defaultdict(float)
    tot_err = 0.0
    for r, v in league_rows:
        e = abs(r["actual"] - v)
        tot_err += e
        if e >= 3:
            team = r["team"]
            reasons[lesson(r, v, r["actual"], box.get(r.get("gsis")), team_box.get(team),
                           ctx.tm.project(team, week).get("att"))["reason"]] += e
    share = {k: round(100 * v / tot_err, 1) for k, v in sorted(reasons.items(), key=lambda kv: -kv[1])} if tot_err else {}

    # Free agents who'd have helped: best actual scorers nobody rostered.
    owned = {p for m in mus for p in (m.get("players") or [])}
    fas = sorted([(actual_all.get(r["sleeper_id"], 0), r) for r in rows if r.get("sleeper_id") and r["sleeper_id"] not in owned
                  and r["pos"] in SKILL], key=lambda x: -x[0])[:3]
    for a, r in fas:
        v, _ = proj_of(r)
        scen.append(f"Free agent {r['name']} ({r['pos']} {r['team']}) scored {a}; we projected {v:.1f}.")

    # ---- suggestions -------------------------------------------------------------
    upper = []
    for reason, pct_err in share.items():
        idea = {"role change": "Model teammates returning or leaving (vacated targets) and daily depth-chart moves",
                "touchdowns": "Nothing reliable: touchdowns are mostly noise week to week",
                "inactive": "Weight late-week practice and news; already priced as chance of playing",
                "game script": "Project pass volume from live line moves closer to kickoff",
                "efficiency": "Efficiency is mostly noise; tested PFR stats add little",
                "variance": "Kicker/defense outcomes hinge on a few plays"}.get(reason, "")
        upper.append({"reason": reason, "share_of_error_pct": pct_err, "idea": idea,
                      "ceiling_pct": round(pct_err / 2, 1),
                      "note": "Ceiling if half of this error were removed; not measured."})
    exp = experiments(U, season, week) if run_experiments else []

    out = {"season": season, "week": week, "lineup": lineup, "players": players, "scenarios": scen,
           "accuracy": accuracy, "biggest_misses": biggest, "error_by_reason_pct": share,
           "experiments": exp, "ideas": upper}
    cache.write_text(json.dumps(out))
    return out
