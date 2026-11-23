"""Walk-forward backtest: what would the board have said before each week,
and how did it turn out?

For each week W of the season:
  1. Rebuild the board with only what was known before W kicked off: stats
     from earlier weeks, the Week W injury report, the betting lines, the
     rosters, waiver history and FAAB as they stood.
  2. Record every suggestion: projections for all fantasy-relevant players,
     the lineup, late swaps, waiver targets and bids, K/DEF streams.
  3. Score them against Week W (and later weeks for waivers) using Sleeper's
     own stat lines, which reproduce league scoring exactly.

    python scripts/backtest.py                 # this season, Week 2 to the last finished week
    python scripts/backtest.py --weeks 2-6     # a range
Writes reports/backtest_<season>.json and .md.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kdef  # noqa: E402
from actuals import played, score, week_projections, week_stats  # noqa: E402
from build_board import league_claims  # noqa: E402
from model import (SKILL, SLOT_ELIGIBLE, Ctx, Inputs, build_board, player_name)  # noqa: E402
from sources import FIRST_SEASON, ROOT, Fetcher, kickoff_utc, nflverse_team, num  # noqa: E402

RELEVANT = 3.0   # evaluate players projected (by us or Sleeper) for at least this many points


class Season:
    """Everything loaded once, then cut point-in-time for each week."""

    def __init__(self, f: Fetcher, cfg: dict):
        self.f = f
        self.league_id, self.roster_id = cfg["league_id"], int(cfg["roster_id"])
        self.league = f.sleeper(f"/league/{self.league_id}")
        self.season = int(self.league["season"])
        self.scoring = self.league["scoring_settings"]
        self.users = f.sleeper(f"/league/{self.league_id}/users")
        self.sp = f.sleeper_players()
        self.id_map = f.id_map()
        self.schedule = f.schedule_all()
        self.pw = f.player_weeks(self.season)
        self.tw = f.team_weeks(self.season)
        self.snaps = f.snaps(self.season)
        self.injuries = f.injuries(self.season)
        self.history = {yr: {"player_weeks": f.player_weeks(yr, self.season), "team_weeks": f.team_weeks(yr, self.season),
                             "snaps": f.snaps(yr, self.season), "injuries": f.injuries(yr, self.season)}
                        for yr in range(FIRST_SEASON, self.season)}
        self.claims, self.tx = league_claims(f, self.league_id, self.season)
        import matrix
        self.universe = matrix.Universe(f, self.season, self.league)
        self.cache = {}
        self._matchups = {}

    def matchups(self, w: int) -> list[dict]:
        if w not in self._matchups:
            self._matchups[w] = self.f.sleeper_cached(f"/league/{self.league_id}/matchups/{w}", 3600)
        return self._matchups[w]

    def kickoffs(self, w: int) -> list[datetime]:
        return [kickoff_utc(g) for g in self.schedule if g["season"] == str(self.season) and int(g["week"]) == w]

    def finished_weeks(self, now: datetime) -> list[int]:
        weeks = sorted({int(g["week"]) for g in self.schedule if g["season"] == str(self.season)})
        return [w for w in weeks if self.kickoffs(w) and max(self.kickoffs(w)) + timedelta(hours=4) < now]

    def inputs(self, w: int) -> Inputs:
        mine = next(m for m in self.matchups(w) if m["roster_id"] == self.roster_id)
        prev = self.matchups(w - 1) if w > 1 else self.matchups(w)
        # Rosters as they stood going into W's waiver run, FAAB spent before W.
        spent = defaultdict(float)
        for c in self.claims:
            if c["season"] == self.season and c["leg"] < w:
                spent[c["roster_id"]] += c["bid"]
        rosters = [{"roster_id": m["roster_id"], "owner_id": self._owner(m["roster_id"]),
                    "players": m["players"] or [], "reserve": [], "taxi": [],
                    "settings": {"waiver_budget_used": spent[m["roster_id"]], "waiver_position": None}}
                   for m in prev]
        now = min(self.kickoffs(w)) - timedelta(hours=1)
        inp = Inputs(
            season=self.season, week=w, league=self.league, roster_name="Questionable at Best",
            roster_id=self.roster_id, roster_players=list(mine["players"] or []), starters=list(mine["starters"] or []),
            reserve=[], sleeper_players=self.sp, player_weeks=self.pw, team_weeks=self.tw, snaps=self.snaps,
            injuries=self.injuries, schedule=self.schedule, injury_source="nflverse", history=self.history,
            now=now, id_map=self.id_map,
        )
        inp.matrix = self.universe
        inp.waiver = {
            "rosters": rosters, "users": self.users,
            "transactions": [t for t in self.tx if (t.get("leg") or 0) < w],
            "history": [c for c in self.claims if c["season"] < self.season or c["leg"] < w],
        }
        return inp

    def _owner(self, rid: int) -> str | None:
        return getattr(self, "_owners", {}).get(rid)


def all_projections(ctx: Ctx, km, dm, w: int) -> dict[str, dict]:
    """Our projection for every Sleeper player we can project in week W."""
    out = {}
    for pid, sp in ctx.inp.sleeper_players.items():
        pos = sp.get("position")
        team = nflverse_team(sp.get("team") if pos != "DEF" else pid)
        if not team or (team, w) not in ctx.cur.games:
            continue
        if pos in SKILL:
            gsis = ctx.cur.gsis_for(sp)
            if not gsis or not any(k >= w - 4 for k in ctx.cur.rows.get(gsis, {})):
                continue
            prof = ctx.profile(pid, sp)
            if not prof or not prof["role"]["window"]:
                continue
            x = ctx.skill_week(prof, w)
            if x:
                out[pid] = {"proj": x["exp_pts"], "recent": prof["recent_pts"], "pos": pos, "team": team,
                            "share": prof["role"]["share"], "carry_share": prof["role"]["carry_share"],
                            "exp_targets": x["exp_targets"], "exp_carries": x["exp_carries"],
                            "team_pass_att": x.get("team_pass_att"), "gsis": gsis}
        elif pos == "QB":
            gsis = ctx.cur.gsis_for(sp)
            if not gsis or not any(k >= w - 3 for k in ctx.cur.rows.get(gsis, {})):
                continue
            prof = ctx.profile(pid, sp)
            if prof and prof["recent_pts"] is not None:
                out[pid] = {"proj": prof["recent_pts"], "recent": prof["recent_pts"], "pos": "QB", "team": team,
                            "gsis": gsis}
        elif pos == "K" and sp.get("status") == "Active":
            gsis = km._gsis(sp)
            if not gsis or not any(k >= w - 3 for k in ctx.cur.rows.get(gsis, {})):
                continue
            x = km.project(pid, sp, team, w)
            if x is not None:
                out[pid] = {"proj": x, "recent": None, "pos": "K", "team": team}
        elif pos == "DEF":
            x = dm.project(team, w)
            if x is not None:
                out[pid] = {"proj": x, "recent": None, "pos": "DEF", "team": team}
    return out


def lineup_points(slots: list[str], pool: list[str], value: dict[str, float], pos: dict[str, str]) -> tuple[float, list]:
    """Best lineup from `pool` by `value` (greedy, restrictive slots first)."""
    order = sorted(range(len(slots)), key=lambda i: len(SLOT_ELIGIBLE.get(slots[i], ())))
    used, picks = set(), {}
    for i in order:
        el = SLOT_ELIGIBLE.get(slots[i], set())
        cands = sorted([p for p in pool if pos.get(p) in el and p not in used], key=lambda p: -value.get(p, 0))
        if cands:
            picks[i] = cands[0]
            used.add(cands[0])
    return sum(value.get(p, 0) for p in picks.values()), [picks.get(i) for i in range(len(slots))]


def classify_miss(row: dict, nv: dict | None, prof_share: float | None) -> str:
    """Why a projection missed, from the week's actual box score."""
    if not row["played"]:
        return "did not play"
    if nv is None:
        return "no box score"
    td = (num(nv.get("receiving_tds")) + num(nv.get("rushing_tds"))) * 6
    err = row["actual"] - row["proj"]
    if abs(td) >= 6 and abs(err) > 0 and (err > 0) == (td > 0) and td >= 0.5 * abs(err):
        return "touchdowns"
    tgt_share = num(nv.get("target_share"))
    if prof_share is not None and row["pos"] in ("WR", "TE") and abs(tgt_share - prof_share) >= 0.08:
        return "role change (target share)"
    return "efficiency / yards"


def run(weeks: list[int] | None = None) -> dict:
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    S = Season(f, cfg)
    S._owners = {}
    now = datetime.now(timezone.utc)
    weeks = weeks or [w for w in S.finished_weeks(now) if w >= 2]
    slots = [x for x in S.league["roster_positions"] if x not in ("BN", "IR")]
    nv_week = defaultdict(dict)
    for r in S.pw:
        if r["season_type"] == "REG":
            nv_week[int(r["week"])][r["player_id"]] = r

    out = {"season": S.season, "weeks": [], "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    for w in weeks:
        inp = S.inputs(w)
        ctx = Ctx(inp, cache=S.cache)
        board = build_board(inp, ctx=ctx)
        km, dm = kdef.KickerModel(ctx), kdef.DefenseModel(ctx)
        proj = all_projections(ctx, km, dm, w)
        stats = week_stats(f, S.season, w)
        sl_proj = week_projections(f, S.season, w)
        actual = {pid: score(st, S.scoring) for pid, st in stats.items()}

        # ---- projection accuracy -------------------------------------------
        # The board's projection is the decision matrix when it ran (value if
        # he plays); the volume/K/DEF models are kept as "old" for comparison.
        mv = getattr(ctx, "matrix_values", {}) or {}
        rows = []
        for pid, p in proj.items():
            p = dict(p)
            p["old"] = p["proj"]
            if pid in mv:
                p["proj"] = mv[pid]["healthy"]
            sl = score(sl_proj.get(pid, {}), S.scoring) if pid in sl_proj else None
            if max(p["proj"], sl or 0) < RELEVANT:
                continue
            st = stats.get(pid, {})
            row = {"pid": pid, "name": player_name(pid, S.sp.get(pid, {})), "pos": p["pos"], "team": p["team"],
                   "proj": round(p["proj"], 2), "old": round(p["old"], 2), "sleeper": sl, "recent": p["recent"],
                   "actual": actual.get(pid, 0.0), "played": played(st)}
            if p["pos"] in SKILL:
                nv = nv_week[w].get(p.get("gsis"))
                row["why"] = classify_miss(row, nv, p.get("share"))
                row["targets"] = num(nv.get("targets")) if nv else 0
                row["exp_targets"] = round(p["exp_targets"], 1)
            rows.append(row)

        # ---- my lineup: ours vs what was started vs hindsight-best ------------
        mine = next(m for m in S.matchups(w) if m["roster_id"] == S.roster_id)
        pts = mine.get("players_points") or {}
        pos = {pid: (S.sp.get(pid, {}).get("position") or ("DEF" if pid.isalpha() else None)) for pid in mine["players"]}
        ours = [x["player_id"] for x in board["lineup"] if x["player_id"]]
        started = [p for p in (mine["starters"] or []) if p and p != "0"]
        best, best_ids = lineup_points(slots, mine["players"], pts, pos)
        sl_vals = {pid: score(sl_proj.get(pid, {}), S.scoring) for pid in mine["players"]}
        _, sl_ids = lineup_points(slots, mine["players"], sl_vals, pos)
        # Follow the board's late-swap notes, as the user would: if a questionable
        # starter was inactive and the note named a later backup, the backup plays.
        swapped = []
        for s in board["late_swap"]:
            q, bk = s["player_id"], s.get("backup")
            if q in ours and bk and not played(stats.get(q, {})):
                ours = [bk["player_id"] if x == q else x for x in ours]
                swapped.append({"out": s["name"], "in": bk["name"], "in_pts": pts.get(bk["player_id"], 0)})
        decision = {
            "swapped": swapped,
            "ours": round(sum(pts.get(p, 0) for p in ours), 2),
            "started": round(sum(pts.get(p, 0) for p in started), 2),
            "sleeper_proj_lineup": round(sum(pts.get(p, 0) for p in sl_ids if p), 2),
            "best": round(best, 2),
            "ours_ids": ours, "started_ids": started, "best_ids": [p for p in best_ids if p],
            "changes": [{"in": player_name(a, S.sp.get(a, {})), "in_pts": pts.get(a, 0)}
                        for a in ours if a not in started],
            "benched": [{"out": player_name(b, S.sp.get(b, {})), "out_pts": pts.get(b, 0)}
                        for b in started if b not in ours],
        }

        # ---- late swaps --------------------------------------------------------
        swaps = []
        for s in board["late_swap"]:
            q = s["player_id"]
            swaps.append({"name": s["name"], "played": played(stats.get(q, {})), "actual": actual.get(q, 0),
                          "backup": s["backup"] and s["backup"]["name"],
                          "backup_actual": s["backup"] and actual.get(s["backup"]["player_id"], 0)})

        # ---- waivers: did the targets outscore their drops over the next 3 weeks?
        wv = board.get("waivers") or {}
        horizon = [x for x in range(w, w + 3) if x in S.finished_weeks(now)]
        later = {x: week_stats(f, S.season, x) for x in horizon}

        def avg_pts(pid):
            vals = [score(later[x].get(pid, {}), S.scoring) for x in horizon]
            return round(statistics.mean(vals), 2) if vals else None

        claimed = {}
        for c in S.claims:
            if c["season"] == S.season and c["leg"] == w:
                claimed[c["player_id"]] = c["bid"]
        # Benchmark: the five free agents Sleeper projected highest this week.
        owned = {p for m in (S.matchups(w - 1) if w > 1 else []) for p in (m["players"] or [])}
        fa = [(score(v, S.scoring), pid) for pid, v in sl_proj.items()
              if pid not in owned and (S.sp.get(pid, {}).get("position") in SKILL)]
        bench_fa = [pid for _, pid in sorted(fa, reverse=True)[:5]]
        bench_avg = [a for a in (avg_pts(pid) for pid in bench_fa) if a is not None]
        targets = [{"name": t["name"], "pos": t["pos"], "gain_proj": t["gain"], "drop": t["drop"]["name"],
                    "target_avg": avg_pts(t["player_id"]), "drop_avg": avg_pts(t["drop"]["player_id"]),
                    "bid": t["bid"]["suggested"], "likely": t["bid"]["likely"],
                    "actual_winning_bid": claimed.get(t["player_id"])}
                   for t in (wv.get("targets") or [])[:5]]
        kd = {}
        for block, key in (("kicker", "K"), ("defense", "DEF")):
            b = wv.get(block) or {}
            mine_id = next((p for p in mine["players"] if pos.get(p) == key), None)
            adv = [a for a in b.get("advice", []) if a["kind"] == "stream"]
            if adv:
                kd[block] = {"stream": player_name(adv[0]["player_id"], S.sp.get(adv[0]["player_id"], {})),
                             "stream_actual": actual.get(adv[0]["player_id"], 0),
                             "mine": player_name(mine_id, S.sp.get(mine_id, {})) if mine_id else None,
                             "mine_actual": pts.get(mine_id, 0) if mine_id else None}

        out["weeks"].append({"week": w, "projections": rows, "decision": decision, "late_swap": swaps,
                             "waivers": targets, "sleeper_top_fa_avg": round(statistics.mean(bench_avg), 2) if bench_avg else None,
                             "sleeper_top_fa": [player_name(x, S.sp.get(x, {})) for x in bench_fa],
                             "kdef": kd, "warnings": board["warnings"]})
        print(f"Week {w}: {len(rows)} players, lineup ours {decision['ours']} / started {decision['started']} "
              f"/ best {decision['best']}", flush=True)
    out["summary"] = summarise(out["weeks"])
    return out


def _mae(pairs):
    return round(statistics.mean(abs(a - b) for a, b in pairs), 2) if pairs else None


def _spearman(xs, ys):
    if len(xs) < 3:
        return None
    rx = {i: r for r, i in enumerate(sorted(range(len(xs)), key=lambda i: xs[i]))}
    ry = {i: r for r, i in enumerate(sorted(range(len(ys)), key=lambda i: ys[i]))}
    n = len(xs)
    d2 = sum((rx[i] - ry[i]) ** 2 for i in range(n))
    return round(1 - 6 * d2 / (n * (n * n - 1)), 3)


def summarise(weeks: list[dict]) -> dict:
    by_pos = defaultdict(list)
    for wk in weeks:
        for r in wk["projections"]:
            if r["played"] and r["sleeper"] is not None:
                by_pos[r["pos"]].append(r)
    acc = {}
    for pos, rs in sorted(by_pos.items()):
        acc[pos] = {
            "n": len(rs),
            "ours_mae": _mae([(r["proj"], r["actual"]) for r in rs]),
            "old_model_mae": _mae([(r["old"], r["actual"]) for r in rs if r.get("old") is not None]),
            "sleeper_mae": _mae([(r["sleeper"], r["actual"]) for r in rs]),
            "recent_mae": _mae([(r["recent"], r["actual"]) for r in rs if r["recent"] is not None]),
            "ours_bias": round(statistics.mean(r["proj"] - r["actual"] for r in rs), 2),
            "sleeper_bias": round(statistics.mean(r["sleeper"] - r["actual"] for r in rs), 2),
            "ours_rank": _spearman([r["proj"] for r in rs], [r["actual"] for r in rs]),
            "sleeper_rank": _spearman([r["sleeper"] for r in rs], [r["actual"] for r in rs]),
        }
    why = defaultdict(lambda: [0, 0.0])
    for wk in weeks:
        for r in wk["projections"]:
            if r.get("why"):
                why[r["why"]][0] += 1
                why[r["why"]][1] += abs(r["actual"] - r["proj"])
    dec = [wk["decision"] for wk in weeks]
    tg = [t for wk in weeks for t in wk["waivers"] if t["target_avg"] is not None and t["drop_avg"] is not None]
    bids = [(t["likely"], t["actual_winning_bid"]) for wk in weeks for t in wk["waivers"]
            if t["actual_winning_bid"] is not None]
    kd = [v for wk in weeks for v in wk["kdef"].values()]
    ours_t = [t["target_avg"] for wk in weeks for t in wk["waivers"] if t["target_avg"] is not None]
    bench = [wk["sleeper_top_fa_avg"] for wk in weeks if wk.get("sleeper_top_fa_avg") is not None]
    return {
        "accuracy": acc,
        "waiver_benchmark": {"our_targets_avg_next3": round(statistics.mean(ours_t), 2) if ours_t else None,
                             "sleeper_top5_fa_avg_next3": round(statistics.mean(bench), 2) if bench else None},
        "miss_reasons": {k: {"players": v[0], "abs_error": round(v[1], 1)} for k, v in
                         sorted(why.items(), key=lambda kv: -kv[1][1])},
        "lineup": {"ours": round(sum(d["ours"] for d in dec), 1), "started": round(sum(d["started"] for d in dec), 1),
                   "sleeper_proj_lineup": round(sum(d["sleeper_proj_lineup"] for d in dec), 1),
                   "best": round(sum(d["best"] for d in dec), 1),
                   "weeks_ours_beat_started": sum(d["ours"] > d["started"] for d in dec),
                   "weeks_started_beat_ours": sum(d["started"] > d["ours"] for d in dec), "weeks": len(dec)},
        "waivers": {"targets": len(tg), "beat_drop": sum(t["target_avg"] > t["drop_avg"] for t in tg),
                    "avg_gain_actual": round(statistics.mean(t["target_avg"] - t["drop_avg"] for t in tg), 2) if tg else None,
                    "bid_mae_vs_actual_winner": _mae(bids), "bids_compared": len(bids)},
        "kdef_streams": {"n": len(kd), "beat_mine": sum(v["stream_actual"] > (v["mine_actual"] or 0) for v in kd)},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", help="e.g. 2-6")
    ap.add_argument("--out", default=str(ROOT / "reports"))
    args = ap.parse_args()
    weeks = None
    if args.weeks:
        a, _, b = args.weeks.partition("-")
        weeks = list(range(int(a), int(b or a) + 1))
    res = run(weeks)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"backtest_{res['season']}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res["summary"], indent=1))


if __name__ == "__main__":
    main()
