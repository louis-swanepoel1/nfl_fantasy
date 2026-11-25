"""Past trades in this league, valued the way the trade chart values players
(offline; standard library only). Writes reports/trades.json and the tables in
reports/trades.md.

    python scripts/trades_fit.py

For every completed trade since 2023 (Sleeper transactions of type "trade":
players, draft_picks, waiver_budget):
- "then": each side's value at the start of that week, point in time: a player's
  rest-of-season points a week = half his points a game so far (shrunk toward
  replacement by two games) and half Sleeper's projection for that week (made
  before kickoff), over a starter-level replacement, for his team's remaining
  games (playoff weeks 1.5x); plus his keeper value next season under the rules
  of that season (keepers.py, the old drop-reset cost rule for 2023-2025, today's
  for 2026), and draft picks at the pick curve's value.
- "since": what each side actually got: points over replacement in the games
  after the trade, plus next season's Weeks 1-14 points over the pick he cost if
  the receiving team kept him.
- How the league priced next season: the exchange rate delta (a next-season
  point in today's points) that makes the league's trades fairest, against the
  simulation's delta the chart uses.
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as KP  # noqa: E402
import trades as TR  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "reports" / "trades.json"
REPL_RANK = {"QB": 14, "RB": 30, "WR": 42, "TE": 14, "K": 13, "DEF": 13}   # starters + flex share, 12 teams
SHRINK_GAMES = 2
AVAIL = 0.9          # share of remaining team games a player plays (byes counted separately)
EVEN = 5.0


def week_points(f, season: int, scoring: dict, weeks=range(1, 18)) -> tuple[dict, dict, dict]:
    """({pid: {week: points}} for games played, {pid: {week: team}}, {pid: position})."""
    import actuals
    pts, team, pos = {}, {}, {}
    for w in weeks:
        try:
            rows = f.sleeper_root_cached(f"/stats/nfl/{season}/{w}?season_type=regular", 30 * 86400)
        except Exception:  # noqa: BLE001
            continue
        for r in rows:
            pid = r.get("player_id")
            st = r.get("stats") or {}
            if not pid:
                continue
            p = (r.get("player") or {}).get("position") or ("DEF" if pid.isalpha() else None)
            if p not in KP.POSITIONS:
                continue
            pos[pid] = p
            if r.get("team"):
                team.setdefault(pid, {})[w] = r["team"]
            on = actuals.played(st) or (p in ("DEF", "K") and (st.get("gp") or st.get("fga") or st.get("xpa")))
            if on:
                pts.setdefault(pid, {})[w] = actuals.score(st, scoring)
    return pts, team, pos


def projections(f, season: int, week: int, scoring: dict) -> dict:
    import actuals
    try:
        return {pid: actuals.score(st, scoring) for pid, st in actuals.week_projections(f, season, week).items()}
    except Exception:  # noqa: BLE001
        return {}


def replacement(pts: dict, pos: dict, before: int) -> dict:
    """Points a game of the REPL_RANK-th best player at each position (3+ games before `before`)."""
    by = {}
    for pid, wk in pts.items():
        g = [v for w, v in wk.items() if w < before]
        if len(g) >= 3:
            by.setdefault(pos.get(pid), []).append(sum(g) / len(g))
    out = {}
    for p, k in REPL_RANK.items():
        v = sorted(by.get(p, []), reverse=True)
        out[p] = v[k - 1] if len(v) >= k else (v[-1] if v else 0.0)
    return out


def team_weeks(schedule: list[dict], season: int) -> dict:
    out = {}
    for g in schedule:
        if g.get("season") == str(season) and g.get("game_type", "REG") == "REG":
            for t in (g["home_team"], g["away_team"]):
                out.setdefault(t, set()).add(int(g["week"]))
    return out


def then_value(pid: str, T: int, season: int, S: dict, repl: dict, proj: dict, tw: dict, delta_rule: bool,
               kept: dict, sps: dict, params: dict, teams: int, roster_id: int) -> dict:
    """A player's value at the start of week T (only data from before T)."""
    p = S["pos"].get(pid) or (sps.get(pid) or {}).get("position")
    games = {w: v for w, v in (S["pts"].get(pid) or {}).items() if w < T}
    r = repl.get(p, 0.0)
    ppg = (sum(games.values()) + SHRINK_GAMES * r) / (len(games) + SHRINK_GAMES)
    est = 0.5 * ppg + 0.5 * proj[pid] if pid in proj else ppg
    teams_by_w = S["team"].get(pid) or {}
    last_team = teams_by_w[max(w for w in teams_by_w if w < T)] if any(w < T for w in teams_by_w) else None
    plays = tw.get(TR_team(last_team), set()) if last_team else set(range(1, 18))
    span = sum(TR.week_weight(w) for w in range(T, 18) if w in plays) * AVAIL
    ros = span * max(0.0, est - r)
    # Keeper value next season, by that season's rules.
    tx = [t for t in S["tx"] if (t.get("leg") or 0) < T or (t.get("leg") or 0) == T and t.get("type") == "trade"]
    rnd, _ = KP.keeper_cost(pid, roster_id, S["picks"], tx, drop_resets=delta_rule)
    keep = 0.0
    if rnd is not None and KP.kept_seasons(pid, kept, season) < KP.MAX_CONSECUTIVE and p in KP.POSITIONS and len(games):
        age = KP.age_next(sps.get(pid) or {}, season + 1)
        mu, sd = KP.project(p, sum(games.values()) / len(games), len(games), age, params)
        par = KP.expected_par(mu - (params.get("replacement") or {}).get(p, 0.0), sd)
        keep = max(0.0, par - KP.round_value(rnd, teams, params))
    return {"pid": pid, "pos": p, "ros": ros, "keep": keep, "est": est, "keep_round": rnd}


def TR_team(t: str | None) -> str | None:
    from sources import nflverse_team
    return nflverse_team(t)


def since_value(pid: str, T: int, S: dict, nxt: dict | None, repl_end: dict, rid: int, params: dict, teams: int,
                last_week: int) -> tuple[float, bool]:
    """Points over replacement he actually scored from week T, plus next season's
    Weeks 1-14 points over the pick if the receiving team kept him."""
    p = S["pos"].get(pid)
    r = repl_end.get(p, 0.0)
    got = sum(TR.week_weight(w) * max(0.0, v - r) for w, v in (S["pts"].get(pid) or {}).items() if T <= w <= last_week)
    kept = False
    if nxt:
        kp = next((x for x in nxt["picks"] if x.get("player_id") == pid and x.get("is_keeper") and x.get("roster_id") == rid), None)
        if kp:
            kept = True
            rn = nxt["repl"].get(p, 0.0)
            nx = sum(max(0.0, v - rn) for w, v in (nxt["pts"].get(pid) or {}).items() if w <= 14)
            got += nx - KP.round_value(int(kp["round"]), teams, params)   # over the pick he cost
    return got, kept


def main() -> None:
    from sources import Fetcher
    f = Fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    current = int(league["season"])
    scoring = league["scoring_settings"]
    ti = TR.gather_inputs(f, cfg["league_id"], current)
    sps = f.sleeper_players()
    params = KP.load_params()
    teams = int((league.get("settings") or {}).get("num_teams") or 12)
    schedule = f.schedule_all()
    state = f.sleeper("/state/nfl")
    cur_week = int(state.get("week") or 1)
    seasons = {}
    for yr in sorted(ti["seasons"]):
        last = 17 if yr < current else cur_week - 1
        pts, team, pos = week_points(f, yr, scoring, range(1, last + 1))
        tx = []
        lid = ti["seasons"][yr]["league_id"]
        for w in range(1, 19):
            tx += f.sleeper_cached(f"/league/{lid}/transactions/{w}", 30 * 86400 if yr < current else 3600)
        seasons[yr] = {"pts": pts, "team": team, "pos": pos, "tx": tx, "picks": ti["seasons"][yr]["picks"],
                       "names": {int(k): v for k, v in ti["seasons"][yr]["names"].items()}, "last": last,
                       "trades": ti["seasons"][yr]["trades"]}
        seasons[yr]["repl_end"] = replacement(pts, pos, last + 1)
        seasons[yr]["repl"] = replacement({p: {w: v for w, v in x.items() if w <= 14} for p, x in pts.items()}, pos, 15)
    kept = KP.kept_by_season({yr: s["picks"] for yr, s in seasons.items()})
    rows = []
    for yr in sorted(seasons):
        S = seasons[yr]
        tw = team_weeks(schedule, yr)
        nxt = seasons.get(yr + 1)
        for t in sorted(S["trades"], key=lambda t: t.get("status_updated") or 0):
            T = int(t.get("leg") or 1)
            repl = replacement(S["pts"], S["pos"], T)
            if T <= 3:
                # Too few games this season: last season's end-of-season level.
                prev = seasons.get(yr - 1)
                repl = prev["repl_end"] if prev else S["repl_end"]
            proj = projections(f, yr, T, scoring) if T <= 17 else {}
            sides = {}
            for rid in t.get("roster_ids") or []:
                sides[rid] = {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0}
            for pid, rid in (t.get("adds") or {}).items():
                sides.setdefault(rid, {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0})["get"].append(pid)
            for pid, rid in (t.get("drops") or {}).items():
                if pid not in (t.get("adds") or {}):
                    continue  # a drop to make room, not part of the deal
                sides.setdefault(rid, {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0})["give"].append(pid)
            for dp in t.get("draft_picks") or []:
                sides.setdefault(dp["owner_id"], {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0})["picks_in"].append(dp)
                sides.setdefault(dp["previous_owner_id"], {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0})["picks_out"].append(dp)
            for wb in t.get("waiver_budget") or []:
                sides.setdefault(wb["receiver"], {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0})["faab"] += wb["amount"]
                sides.setdefault(wb["sender"], {"get": [], "give": [], "picks_in": [], "picks_out": [], "faab": 0.0})["faab"] -= wb["amount"]
            new_rule = yr >= 2026
            out = {}
            for rid, s in sides.items():
                g = [then_value(p, T, yr, S, repl, proj, tw, not new_rule, kept, sps, params, teams, rid) for p in s["get"]]
                v = [then_value(p, T, yr, S, repl, proj, tw, not new_rule, kept, sps, params, teams,
                                (t.get("adds") or {}).get(p)) for p in s["give"]]
                full = sum(TR.week_weight(w) for w in range(1, 18)) / 14  # this season's pick, before its draft

                def pick_val(dp):
                    v0 = KP.round_value(int(dp["round"]), teams, params)
                    return (v0 * full, 0.0) if str(dp["season"]) == str(yr) else (0.0, v0)
                pin = [pick_val(dp) for dp in s["picks_in"]]
                pout = [pick_val(dp) for dp in s["picks_out"]]
                ros = sum(x["ros"] for x in g) - sum(x["ros"] for x in v) + sum(a for a, _ in pin) - sum(a for a, _ in pout)
                nx = sum(x["keep"] for x in g) - sum(x["keep"] for x in v) + sum(b for _, b in pin) - sum(b for _, b in pout)
                gross = sum(x["ros"] + x["keep"] for x in g + v) + sum(a + b for a, b in pin + pout)
                sg = [since_value(p, T, S, nxt and {**nxt, "repl": nxt["repl"]}, S["repl_end"], rid, params, teams, S["last"])
                      for p in s["get"]]
                sv = [since_value(p, T, S, nxt and {**nxt, "repl": nxt["repl"]}, S["repl_end"], (t.get("adds") or {}).get(p),
                                  params, teams, S["last"]) for p in s["give"]]
                out[rid] = {"ros": ros, "next": nx, "gross": gross,
                            "since": sum(x for x, _ in sg) - sum(x for x, _ in sv),
                            "kept_after": [p for p, (_, k) in zip(s["get"], sg) if k],
                            "get": s["get"], "give": s["give"], "picks_in": s["picks_in"], "picks_out": s["picks_out"]}
            rows.append({"season": yr, "week": T, "transaction_id": t.get("transaction_id"),
                         "finished": yr < current, "sides": out,
                         "names": {rid: S["names"].get(rid, f"Roster {rid}") for rid in out}})
    # ---- calibration: the exchange rate that makes the league's trades fairest ----
    num = den = 0.0
    usable = []
    for r in rows:
        a = sorted(r["sides"])[0]
        s = r["sides"][a]
        if s["gross"] <= 0:
            continue
        w = 1.0 / (s["gross"] ** 2)
        num += w * s["ros"] * s["next"]
        den += w * s["next"] ** 2
        usable.append(r)
    implied = max(0.0, min(2.0, -num / den)) if den else None

    def imbalance(d):
        vals = []
        for r in usable:
            a = sorted(r["sides"])[0]
            s = r["sides"][a]
            vals.append(abs(s["ros"] + d * s["next"]) / max(s["gross"], 1e-9))
        return statistics.median(vals) if vals else None
    # ---- outcomes: did the side the chart favoured come out ahead? ----
    past, hits, calls = [], 0, 0
    for r in rows:
        ids = sorted(r["sides"])
        if len(ids) < 2:
            continue
        a, b = ids[0], ids[1]
        d = implied if implied is not None else TR.DEFAULT_DELTA
        then_a = r["sides"][a]["ros"] + d * r["sides"][a]["next"]
        since_a = r["sides"][a]["since"]
        fav = r["names"][a] if then_a > EVEN else r["names"][b] if then_a < -EVEN else None
        won = r["names"][a] if since_a > EVEN else r["names"][b] if since_a < -EVEN else None
        if fav and won and r["finished"]:
            calls += 1
            hits += fav == won

        def side_text(rid):
            s = r["sides"][rid]
            items = [player_name(p, sps) for p in s["get"]] + [f"a {dp['season']} round-{dp['round']} pick" for dp in s["picks_in"]]
            return ", ".join(items) or "nothing"
        summary = f"{r['names'][a]} got {side_text(a)}; {r['names'][b]} got {side_text(b)}."
        then_txt = (f"our chart then favoured {fav} by {abs(then_a):.0f}" if fav else "even by our chart then")
        since_txt = ("" if not (r["sides"][a]["get"] or r["sides"][b]["get"]) else
                     f"; since, {won}'s side has scored {abs(since_a):.0f} more points over replacement" if won
                     else "; since, about even")
        if not r["finished"] and since_txt:
            since_txt += " (so far)"
        past.append({"season": r["season"], "week": r["week"], "teams": [r["names"][a], r["names"][b]],
                     "summary": summary, "verdict": then_txt + since_txt,
                     "then": {r["names"][a]: round(then_a, 1)}, "since": {r["names"][a]: round(since_a, 1)}})
    past.sort(key=lambda x: (-x["season"], -x["week"]))
    cal = {"trades": len(rows), "usable": len(usable), "implied_delta": None if implied is None else round(implied, 3),
           "median_imbalance_implied": imbalance(implied) if implied is not None else None,
           "median_imbalance_default": imbalance(TR.DEFAULT_DELTA),
           "outcome_calls": calls, "outcome_hits": hits}
    cal["text"] = (f"Calibration on {len(rows)} past trades since 2023: the league's trades are fairest when a next-season "
                   f"keeper point is worth {implied:.2f} of a point now (half the trades are within "
                   f"{100 * cal['median_imbalance_implied']:.0f}% of even at that rate). "
                   + (f"On finished seasons the side our chart favoured outscored the other afterwards in {hits} of {calls} "
                      f"trades with a clear call." if calls else "")) if implied is not None else ""
    out = {"built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "calibration": cal,
           "past_trades": past, "rows": [{k: v for k, v in r.items() if k != "sides"} | {
               "sides": {str(k): {kk: (round(vv, 1) if isinstance(vv, float) else vv) for kk, vv in s.items()
                                  if kk not in ("picks_in", "picks_out")} for k, s in r["sides"].items()}} for r in rows]}
    OUT_JSON.write_text(json.dumps(out, indent=1))
    print(json.dumps(cal, indent=1))
    for p in past:
        print(p["season"], p["week"], p["summary"], "|", p["verdict"])


def player_name(pid: str, sps: dict) -> str:
    sp = sps.get(pid) or {}
    if pid.isalpha():
        return f"{sp.get('first_name', '')} {sp.get('last_name', '')}".strip() or pid
    return sp.get("full_name") or pid


if __name__ == "__main__":
    main()
