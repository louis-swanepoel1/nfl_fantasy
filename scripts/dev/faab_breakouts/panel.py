"""Point-in-time panel: every RB/WR/TE own-model row 2021-26 with what we knew before the week
(our value, the Waivers page's gamble signs, last-game role), a dated free-agent proxy, and what
happened afterwards.

    python3 scripts/dev/faab_breakouts/panel.py        # -> out/panel.json.gz   (offline, ~1 min)

Before week w (features), only games strictly before (season, w):
  own        our own model's value if he plays, rolling origin (own_walk.py); val = own x p_play
  trig       scripts/spikes.triggers on his games this season (snap step-up, usage step-up, a core
             teammate out, new QB); mates out = group teammates with spikes.MATE_SHARE of the last four
             team games whose row this week is expected out (status.expected_out), who have no row, or
             who are on a reserve list on that week's nflverse roster (mate_long)
  lg_*       his last game: points, snap share, target share, share of RB carries, opportunities
  pre_*      the mean of the (up to 3) games before it, this season
  lg_role    his last game was a starter's workload (as n4_role below); pre_role_n of the 3 before it
  fa_rank    rank on val among the free-agent proxy at his position that week; tm_rank / tm_fa_rank
             rank on own among his team's group (backs; WR+TE) expected to play / the free agents of them
  rank_*     FantasyPros rest-of-season / preseason rank within position on the row (scrape dated
             before the game); prev_ros = the rank on his row the week BEFORE (None without a row)
  fa         free-agent proxy, dated a week back so the news itself can't move it: prev_ros (or the
             preseason rank in Week 2 / with no earlier row) outside FA_RANK, or no rank at all
After (outcomes), his team's games from week w on:
  n4_start   of the next 4 team games, how many he scored a startable game (that week's RB24 /
             WR36 / TE12 score on league scoring)
  n4_role    ... how many with a starter's workload (RB 12+ carries+targets or 50%+ snaps; WR 6+
             targets or 75%+ snaps; TE 5+ targets or 70%+ snaps)
  ros_start, ros_games, ros_par   startable games / team games / points over the cut, w..17
"""
from __future__ import annotations
import csv, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import own_model_eval as E  # noqa: E402
import spikes as SP  # noqa: E402
import status as AV  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
SKILL = ("RB", "WR", "TE")
USABLE = {"RB": 24, "WR": 36, "TE": 12}
FA_RANK = {"RB": 45, "WR": 60, "TE": 16}
LAST = 17


def workload(pos, gm, snap):
    opp = gm["car"] + gm["tgt"]
    s = snap or 0.0
    if pos == "RB":
        return opp >= 12 or s >= 0.50
    if pos == "WR":
        return gm["tgt"] >= 6 or s >= 0.75
    return gm["tgt"] >= 5 or s >= 0.70


def main():
    rows = [r for r in E.augmented_rows() if r["pos"] in SKILL and r["season"] >= 2020]
    own = json.loads(gzip.decompress((OUT / "own_walk.json.gz").read_bytes()))
    hist = E.history_from_cache()
    s2g = E.sleeper_to_gsis()
    # weekly startable cut
    wk_pts = defaultdict(list)
    for g, gs in hist.games.items():
        for (s, w), gm in gs:
            if gm["pos"] in SKILL:
                wk_pts[(s, w, gm["pos"])].append(gm["pts"])
    cut = {}
    for k, v in wk_pts.items():
        v.sort(reverse=True)
        cut[k] = v[USABLE[k[2]] - 1] if len(v) >= USABLE[k[2]] else 0.0
    game_at = {g: dict(gs) for g, gs in hist.games.items()}
    # nflverse weekly rosters: on a reserve list that week (IR, PUP, NFI, suspended). A placement is public
    # when it is made, before the game, like the week's injury report; game-day inactives (INA) are not read.
    reserve = set()
    for s_ in range(2021, 2027):
        fp = ROOT / ".cache" / f"roster_weekly_{s_}.csv"
        if fp.exists():
            with fp.open(newline="") as fh:
                for r_ in csv.DictReader(fh):
                    if r_.get("game_type", "REG") == "REG" and r_.get("status") not in ("ACT", "INA", "DEV", "CUT", "", None):
                        reserve.add((s_, int(r_["week"]), r_.get("gsis_id")))
    by_sw = defaultdict(list)
    by_key = {}
    for r in rows:
        r["g"] = r.get("gsis") or s2g.get(r.get("sleeper_id") or "")
        by_sw[(r["season"], r["week"])].append(r)
        by_key[(r["season"], r["week"], r["g"])] = r

    def rk(r, k):
        v = r.get(k)
        return None if v is None or r.get(k[:-1] + "na") == 1.0 else round(math.exp(v), 1)

    out = []
    for (s, w), rs in sorted(by_sw.items()):
        if s < 2021:
            continue
        team_rows = defaultdict(list)
        for r in rs:
            team_rows[r["team"]].append(r)
        shares_cache = {}
        for r in rs:
            g, pos, team = r["g"], r["pos"], r["team"]
            if not g:
                continue
            past = [(k, gm) for k, gm in hist.before(g, s, w) if k[0] == s]
            games = []
            for k, gm in reversed(past):
                tw = hist.team_week.get((gm["team"], k[0], k[1]), {})
                games.append({"played": True, "healthy": True, "week": k[1],
                              "snap": (hist.extra.get((g, k[0], k[1])) or {}).get("snap"),
                              "share": gm["tgt"] / tw["tgt"] if tw.get("tgt") else 0.0,
                              "carry_share": gm["car"] / tw["rb_car"] if tw.get("rb_car") else 0.0,
                              "pts": gm["pts"], "opp": gm["car"] + gm["tgt"], "team": gm["team"],
                              "role": workload(pos, gm, (hist.extra.get((g, k[0], k[1])) or {}).get("snap"))})
            # teammates out
            if team not in shares_cache:
                weeks = [x for x in hist.team_games.get((team, s), []) if x < w][-4:]
                tt = sum(hist.team_week.get((team, s, x), {}).get("tgt", 0.0) for x in weeks) or 1.0
                tc = sum(hist.team_week.get((team, s, x), {}).get("rb_car", 0.0) for x in weeks) or 1.0
                sh = {}
                for x in weeks:
                    for pg in hist.team_players.get((team, s, x), ()):
                        gm = game_at[pg].get((s, x))
                        if gm and gm["team"] == team and gm["pos"] in SKILL:
                            a = sh.setdefault(pg, {"pos": gm["pos"], "tgt": 0.0, "car": 0.0})
                            a["tgt"] += gm["tgt"] / tt
                            a["car"] += gm["car"] / tc
                shares_cache[team] = sh
            grp = ("RB",) if pos == "RB" else ("WR", "TE")
            key = "car" if pos == "RB" else "tgt"
            mates = []
            for pg, a in shares_cache[team].items():
                if pg == g or a["pos"] not in grp:
                    continue
                mr = by_key.get((s, w, pg))
                if mr is not None and mr["team"] != team:
                    continue        # moved team: not this group's absence in our rows
                res = (s, w, pg) in reserve
                gone = mr is None or res or AV.expected_out(mr.get("status")) or (mr.get("p_play") or 0) < 0.5
                if gone:
                    mates.append({"g": pg, "name": (mr or {}).get("name") or pg, "share": round(a[key], 3), "long": res,
                                  "status": "reserve list" if res else ((mr or {}).get("status") or "no row")})
            c = {"pos": pos, "games": games, "mates_out": mates, "new_qb": "x" if (r.get("om_newqb") or 0) > 0 else None}
            trig = [t["code"] for t in SP.triggers(c)]
            lg = games[0] if games else None
            pre = games[1:4]
            mean = lambda k: (sum(x[k] for x in pre if x[k] is not None) / max(1, sum(1 for x in pre if x[k] is not None))) if pre else None  # noqa: E731
            prev = next((by_key[(s, x, g)] for x in range(w - 1, 1, -1) if (s, x, g) in by_key), None)   # his latest earlier row (a bye has none)
            prev_ros = rk(prev, "ecr_ros_l") if prev else None
            pre_rank = rk(r, "ecr_pre_l")
            ref = prev_ros if prev is not None else pre_rank
            if prev is not None and prev_ros is None:
                ref = None
            fa = ref is None or ref > FA_RANK[pos]
            # outcomes
            tg = [x for x in hist.team_games.get((team, s), []) if w <= x <= LAST]
            def startable(x):
                gm = game_at.get(g, {}).get((s, x))
                return bool(gm) and gm["pts"] >= cut.get((s, x, pos), 99) and gm["pts"] > 0
            def role(x):
                gm = game_at.get(g, {}).get((s, x))
                return bool(gm) and workload(pos, gm, (hist.extra.get((g, s, x)) or {}).get("snap"))
            def par(x):
                gm = game_at.get(g, {}).get((s, x))
                return (gm["pts"] - cut.get((s, x, pos), 0.0)) if gm else 0.0
            n4 = tg[:4]
            v = own.get(f"{s}|{w}|{r.get('sleeper_id')}")
            out.append({
                "s": s, "w": w, "sid": r.get("sleeper_id"), "g": g, "name": r.get("name"), "pos": pos, "team": team,
                "own": v, "p_play": r.get("p_play"), "val": None if v is None else round(v * (r.get("p_play") or 0), 2),
                "sleeper": r.get("sleeper"), "recent": r.get("recent"), "status": r.get("status"),
                "depth_rank": r.get("depth_rank"), "rookie": r.get("om_rookie"), "pick": r.get("om_pick"), "yrs": r.get("om_yrs"),
                "esh": r.get("om_rb_esh"), "trig": trig,
                "mate_share": max((m["share"] for m in mates), default=0.0),
                "kickoff": r.get("kickoff"),
                "mate": max(mates, key=lambda m: m["share"])["name"] if mates else None,
                "mate_long": bool(mates) and max(mates, key=lambda m: m["share"])["long"],
                "n_games": len(games),
                "lg_week": lg and lg["week"], "lg_pts": lg and round(lg["pts"], 1), "lg_snap": lg and lg["snap"],
                "lg_tsh": lg and round(lg["share"], 3), "lg_csh": lg and round(lg["carry_share"], 3), "lg_opp": lg and lg["opp"],
                "lg_role": bool(lg and lg["role"]), "pre_role_n": sum(1 for x in pre if x["role"]), "pre_n": len(pre),
                "lg_cut": lg and round(lg["pts"] - cut.get((s, lg["week"], pos), 0.0), 1),
                "pre_snap": mean("snap"), "pre_tsh": mean("share"), "pre_csh": mean("carry_share"), "pre_pts": mean("pts"),
                "rank_ros": rk(r, "ecr_ros_l"), "rank_wk": rk(r, "ecr_wk_l"), "rank_pre": pre_rank, "prev_ros": prev_ros,
                "had_prev": prev is not None, "fa": fa,
                "n4": len(n4), "n4_start": sum(startable(x) for x in n4), "n4_role": sum(role(x) for x in n4),
                "n4_par": round(sum(par(x) for x in n4), 1),
                "ros_games": len(tg), "ros_start": sum(startable(x) for x in tg), "ros_role": sum(role(x) for x in tg),
                "ros_par": round(sum(max(par(x), 0.0) for x in tg), 1),
                "actual": r.get("actual"), "played": r.get("played"),
                # added for gobig.py (the Go big tier): every absent teammate, and the row's game and depth inputs
                "mates": mates, "implied": r.get("implied"), "spread": r.get("spread"), "committee": r.get("committee"),
                "depth1": r.get("depth1"), "rz": r.get("rz"), "playoff_prob": r.get("playoff_prob"),
                "csh": r.get("om_csh"), "tsh": r.get("om_tsh"), "snap4": r.get("snap4"),
            })
    # ranks within the week: among the free-agent proxy at his position, and within his team's group
    grp = defaultdict(list)
    for x in out:
        grp[("fa", x["s"], x["w"], x["pos"])].append(x) if x["fa"] else None
        grp[("tm", x["s"], x["w"], x["team"], "RB" if x["pos"] == "RB" else "REC")].append(x)
    for k, v in grp.items():
        if k[0] == "fa":
            for i, x in enumerate(sorted(v, key=lambda x: -(x["val"] or 0))):
                x["fa_rank"] = i + 1
        else:
            live = sorted((x for x in v if (x["p_play"] or 0) >= 0.5), key=lambda x: -(x["own"] or 0))
            for i, x in enumerate(live):
                x["tm_rank"] = i + 1
            fa = [x for x in live if x["fa"]]
            for i, x in enumerate(fa):
                x["tm_fa_rank"] = i + 1
    (OUT / "panel.json.gz").write_bytes(gzip.compress(json.dumps(out).encode()))
    print(len(out), "rows;", sum(1 for x in out if x["fa"]), "free-agent-proxy rows;", sum(1 for x in out if x["own"] is None), "without our value")


if __name__ == "__main__":
    main()
