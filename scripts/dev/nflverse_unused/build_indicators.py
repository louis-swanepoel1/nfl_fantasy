"""Build the six registered nflverse indicator columns, aligned to the rolling-origin frame's row order.

Offline research (numpy allowed); nothing live reads this. Formulas, windows and target positions are the ones
registered in reports/registry/nflverse_unused_20270102.jsonl (ideas nfu_<c>__add / __replace) and are not
tuned here. From the frame this script reads ONLY the row facts in FRAME_COLS: no points column of any kind,
so no formula can have been chosen against a miss. Task 3 does the scoring.

    OPENBLAS_NUM_THREADS=1 python3 -I scripts/dev/nflverse_unused/build_indicators.py

Play by play: read-only copies under .cache for 2020-25, the project's download for 2026 (newer).
Output: <scratch>/indicators.pkl {'key', 'season', 'week', 'pos', 'team', 'x_<c>': float arrays, nan = unknown},
reports/nflverse_unused_coverage.json.
"""
import csv
import gzip
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad/nflverse_unused")
FRAMES = [Path("/tmp/claude-0/s/411218860976/scratchpad/starterbias/out/frame.pkl"),
          Path("/tmp/claude-0/s/411218860976/scratchpad/chk_sb/out/frame.pkl")]
FRAME_COLS = ("key", "season", "week", "pos", "team", "name")     # the only frame columns this script may read
SEASONS = range(2020, 2027)
TARGET = {"xyac_te": "TE", "neutral_tsh_wr": "WR", "tdprob_rb": "RB", "k_stall": "K", "def_havoc": "DEF",
          "qb_air_epa": "QB"}
TEAM_FIX = {"LAR": "LA", "OAK": "LV", "SD": "LAC", "STL": "LA", "JAC": "JAX", "WSH": "WAS"}
COLS = ("game_id season week posteam defteam play_type pass_attempt rush_attempt complete_pass receiver_player_id "
        "rusher_player_id passer_player_id yards_after_catch xyac_mean_yardage td_prob vegas_wp air_epa fixed_drive "
        "fixed_drive_result drive_inside20 tackled_for_loss qb_hit sack fumble_forced interception "
        "pass_defense_1_player_id two_point_attempt qb_kneel qb_spike").split()


def pbp_path(season):
    if season == 2026:
        return SCRATCH / "dl" / "play_by_play_2026.csv.gz"
    return ROOT / ".cache" / ("play_by_play_%d.csv.gz" % season)


def plays(season):
    """Yield one dict per play with only COLS (strings as in the file)."""
    with gzip.open(pbp_path(season), "rt", newline="") as f:
        r = csv.reader(f)
        head = next(r)
        ix = [head.index(c) for c in COLS]
        for row in r:
            yield {c: row[i] for c, i in zip(COLS, ix)}


def one(v):
    return v in ("1", "1.0")


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def aggregate():
    """Per player-game and team-game sums. t = season * 100 + week orders games."""
    pg = defaultdict(lambda: defaultdict(float))      # (pid, game) -> sums
    pmeta = {}                                        # (pid, game) -> (t, team)
    tg_nt = defaultdict(float)                        # (game, team) -> neutral targets
    tg_w = defaultdict(float)                         # (game, team) -> td_prob over touches
    stall = defaultdict(set)                          # (game, team) -> stalled inside-20 drives
    in20 = defaultdict(dict)                          # (game, team) -> drive -> result
    dfn = defaultdict(lambda: [0, 0])                 # (game, defteam) -> [plays, havoc]
    games = defaultdict(dict)                         # team -> game -> t
    for s in SEASONS:
        n = 0
        for p in plays(s):
            n += 1
            g, off, de = p["game_id"], p["posteam"], p["defteam"]
            if not off or not de:
                continue
            t = int(p["season"]) * 100 + int(p["week"])
            games[off][g] = t
            games[de][g] = t
            tp, kn, sp = one(p["two_point_attempt"]), one(p["qb_kneel"]), one(p["qb_spike"])
            if one(p["drive_inside20"]) and p["fixed_drive"]:
                in20[(g, off)][p["fixed_drive"]] = p["fixed_drive_result"]
            if p["play_type"] in ("pass", "run") and not (tp or kn or sp):
                d = dfn[(g, de)]
                d[0] += 1
                if (one(p["tackled_for_loss"]) or one(p["qb_hit"]) or one(p["sack"]) or one(p["fumble_forced"])
                        or one(p["interception"]) or p["pass_defense_1_player_id"]):
                    d[1] += 1
            pa, ra = one(p["pass_attempt"]), one(p["rush_attempt"])
            rec, rus, qb = p["receiver_player_id"], p["rusher_player_id"], p["passer_player_id"]
            if pa and rec and one(p["complete_pass"]):
                xy, yac = num(p["xyac_mean_yardage"]), num(p["yards_after_catch"])
                if xy is not None and yac is not None:
                    a = pg[(rec, g)]
                    a["xy_s"] += yac - xy
                    a["xy_n"] += 1
                    pmeta[(rec, g)] = (t, off)
            if pa and qb and not (tp or sp):
                ae = num(p["air_epa"])
                if ae is not None:
                    a = pg[(qb, g)]
                    a["ae_s"] += ae
                    a["ae_n"] += 1
                    pmeta[(qb, g)] = (t, off)
            if not tp:
                who = rec if (pa and rec) else (rus if (ra and rus) else "")
                if pa and rec:
                    wp = num(p["vegas_wp"])
                    if wp is not None and 0.20 <= wp <= 0.80:
                        pg[(rec, g)]["nt"] += 1
                        tg_nt[(g, off)] += 1
                if who and not (kn or sp):
                    a = pg[(who, g)]
                    a["touch"] += 1
                    pmeta[(who, g)] = (t, off)
                    w = num(p["td_prob"])
                    if w is not None:
                        a["w"] += w
                        tg_w[(g, off)] += w
        print("pbp", s, n, "plays", file=sys.stderr)
    for k, d in in20.items():
        stall[k] = {dr for dr, res in d.items() if res != "Touchdown"}
    by_player = defaultdict(list)                     # pid -> [(t, game, team, sums)], by time
    for (pid, g), a in pg.items():
        if (pid, g) in pmeta:
            t, team = pmeta[(pid, g)]
            by_player[pid].append((t, g, team, dict(a)))
    for v in by_player.values():
        v.sort(key=lambda r: r[0])
    team_games = {tm: sorted((t, g) for g, t in d.items()) for tm, d in games.items()}
    return by_player, team_games, tg_nt, tg_w, stall, dfn


def window(rows, season, week, n, ok):
    """The last n rows (time-ordered tuples starting with t) before (season, week), this season or the one
    before, that pass ok()."""
    t_row = season * 100 + week
    out = []
    for r in reversed(rows):
        if r[0] >= t_row:
            continue
        if r[0] // 100 < season - 1:
            break
        if ok(r):
            out.append(r)
            if len(out) == n:
                break
    return out


def main():
    fp = next((p for p in FRAMES if p.exists()), None)
    if fp is None:
        sys.exit("blocked: the rolling-origin frame is missing")
    with open(fp, "rb") as f:
        fr = pickle.load(f)
    fr = {c: fr[c] for c in FRAME_COLS}               # everything else is dropped here, unread
    n = len(fr["key"])
    by_player, team_games, tg_nt, tg_w, stall, dfn = aggregate()
    x = {c: np.full(n, np.nan) for c in TARGET}
    nan = float("nan")
    for i in range(n):
        s, w = int(fr["season"][i]), int(fr["week"][i])
        pid = str(fr["key"][i]).split("|")[2]
        team = TEAM_FIX.get(str(fr["team"][i]), str(fr["team"][i]))
        pr = by_player.get(pid)
        if pr:
            g = window(pr, s, w, 8, lambda r: r[3].get("xy_n", 0) > 0)
            if g:
                x["xyac_te"][i] = sum(r[3]["xy_s"] for r in g) / (sum(r[3]["xy_n"] for r in g) + 10.0)
            g = window(pr, s, w, 6, lambda r: r[3].get("touch", 0) > 0)
            if g:
                tt = sum(tg_nt.get((r[1], r[2]), 0.0) for r in g)
                x["neutral_tsh_wr"][i] = sum(r[3].get("nt", 0.0) for r in g) / tt if tt >= 20 else nan
            g = window(pr, s, w, 4, lambda r: r[3].get("touch", 0) > 0)
            if g:
                tw = sum(tg_w.get((r[1], r[2]), 0.0) for r in g)
                x["tdprob_rb"][i] = sum(r[3].get("w", 0.0) for r in g) / tw if tw > 0 else nan
            g = window(pr, s, w, 8, lambda r: r[3].get("ae_n", 0) > 0)
            if g:
                x["qb_air_epa"][i] = sum(r[3]["ae_s"] for r in g) / (sum(r[3]["ae_n"] for r in g) + 100.0)
        tgm = team_games.get(team)
        if tgm:
            g = window(tgm, s, w, 8, lambda r: True)
            if len(g) >= 4:
                x["k_stall"][i] = sum(len(stall.get((r[1], team), ())) for r in g) / len(g)
                pl = sum(dfn[(r[1], team)][0] for r in g if (r[1], team) in dfn)
                hv = sum(dfn[(r[1], team)][1] for r in g if (r[1], team) in dfn)
                x["def_havoc"][i] = hv / pl if pl > 0 else nan
    out = {c: fr[c] for c in ("key", "season", "week", "pos", "team")}
    out.update({"x_" + c: v for c, v in x.items()})
    with open(SCRATCH / "indicators.pkl", "wb") as f:
        pickle.dump(out, f)
    cov = {"note": ("rows known / all frame rows at the target position. The frame's graded mask is not read "
                    "here (only key, season, week, pos, team, name are), so the denominator is every frame row "
                    "at that position; task 3 applies the graded mask."),
           "frame": str(fp), "drop_below": 0.5, "candidates": {}}
    for c, pos in TARGET.items():
        per, drop = {}, False
        for s in range(2021, 2027):
            m = (fr["pos"] == pos) & (fr["season"] == s)
            k, tot = int(np.isfinite(x[c][m]).sum()), int(m.sum())
            per[str(s)] = {"known": k, "rows": tot, "share": round(k / tot, 4) if tot else None}
            drop = drop or not tot or k / tot < 0.5
        v = x[c][(fr["pos"] == pos) & (fr["season"] >= 2021) & np.isfinite(x[c])]
        cov["candidates"][c] = {"target_pos": pos, "by_season": per, "dropped_from_screen": drop,
                                "mean": round(float(v.mean()), 5), "sd": round(float(v.std()), 5),
                                "p05": round(float(np.percentile(v, 5)), 5),
                                "p95": round(float(np.percentile(v, 95)), 5)}
    (ROOT / "reports" / "nflverse_unused_coverage.json").write_text(json.dumps(cov, indent=1) + "\n")
    for c, d in cov["candidates"].items():
        print(c, d["target_pos"], " ".join("%s %.3f" % (s, v["share"]) for s, v in d["by_season"].items()),
              "DROPPED" if d["dropped_from_screen"] else "kept", d["mean"], d["sd"])


if __name__ == "__main__":
    main()
