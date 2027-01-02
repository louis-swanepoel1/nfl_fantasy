"""Lag check for the six nflverse indicator columns: for 3 rows per candidate, recompute x from the raw
play-by-play rows of EARLIER WEEKS ONLY (plays of the row's own week and later are thrown away before anything
is computed) with a separate, brute-force implementation, and compare with <scratch>/indicators.pkl.

    OPENBLAS_NUM_THREADS=1 python3 -I scripts/dev/nflverse_unused/check_lag.py

Reads no frame file at all (row facts come from indicators.pkl). Exit code 1 on any mismatch.
"""
import csv
import gzip
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad/nflverse_unused")
TARGET = {"xyac_te": "TE", "neutral_tsh_wr": "WR", "tdprob_rb": "RB", "k_stall": "K", "def_havoc": "DEF",
          "qb_air_epa": "QB"}
TEAM_FIX = {"LAR": "LA", "OAK": "LV", "SD": "LAC", "STL": "LA", "JAC": "JAX", "WSH": "WAS"}
TOL = 1e-9


def raw(season):
    p = (SCRATCH / "dl" / "play_by_play_2026.csv.gz" if season == 2026
         else ROOT / ".cache" / ("play_by_play_%d.csv.gz" % season))
    with gzip.open(p, "rt", newline="") as f:
        yield from csv.DictReader(f)


def f1(v):
    return v != "" and float(v) == 1.0


def earlier(cache, season, week):
    """Raw plays of this season and the one before whose (season, week) is strictly before the row's."""
    out = []
    for s in (season - 1, season):
        if s not in cache:
            cache[s] = [r for r in raw(s) if r["posteam"] and r["defteam"]]
        for r in cache[s]:
            if (int(r["season"]), int(r["week"])) < (season, week):
                out.append(r)
    assert all((int(r["season"]), int(r["week"])) < (season, week) for r in out)
    return out


def last_games(pl, n):
    """Game ids of the n latest games among plays pl."""
    order = sorted({(int(r["season"]), int(r["week"]), r["game_id"]) for r in pl}, reverse=True)[:n]
    return {g for _, _, g in order}


def is_touch(r, pid):
    if f1(r["two_point_attempt"]) or f1(r["qb_kneel"]) or f1(r["qb_spike"]):
        return False
    if f1(r["pass_attempt"]) and r["receiver_player_id"]:
        return r["receiver_player_id"] == pid
    return f1(r["rush_attempt"]) and r["rusher_player_id"] == pid


def is_team_touch(r):
    if f1(r["two_point_attempt"]) or f1(r["qb_kneel"]) or f1(r["qb_spike"]):
        return False
    return bool((f1(r["pass_attempt"]) and r["receiver_player_id"]) or (f1(r["rush_attempt"]) and r["rusher_player_id"]))


def recompute(c, pl, pid, team):
    if c == "xyac_te":
        mine = [r for r in pl if r["receiver_player_id"] == pid and f1(r["pass_attempt"]) and f1(r["complete_pass"])
                and r["xyac_mean_yardage"] != "" and r["yards_after_catch"] != ""]
        gs = last_games(mine, 8)
        mine = [r for r in mine if r["game_id"] in gs]
        return sum(float(r["yards_after_catch"]) - float(r["xyac_mean_yardage"]) for r in mine) / (len(mine) + 10.0)
    if c == "qb_air_epa":
        mine = [r for r in pl if r["passer_player_id"] == pid and f1(r["pass_attempt"]) and r["air_epa"] != ""
                and not f1(r["two_point_attempt"]) and not f1(r["qb_spike"])]
        gs = last_games(mine, 8)
        mine = [r for r in mine if r["game_id"] in gs]
        return sum(float(r["air_epa"]) for r in mine) / (len(mine) + 100.0)
    if c in ("neutral_tsh_wr", "tdprob_rb"):
        touches = [r for r in pl if is_touch(r, pid)]
        gs = last_games(touches, 6 if c == "neutral_tsh_wr" else 4)
        side = {r["game_id"]: r["posteam"] for r in touches if r["game_id"] in gs}
        teamp = [r for r in pl if r["game_id"] in gs and r["posteam"] == side[r["game_id"]]]
        if c == "tdprob_rb":
            den = sum(float(r["td_prob"]) for r in teamp if is_team_touch(r) and r["td_prob"] != "")
            numer = sum(float(r["td_prob"]) for r in teamp if is_touch(r, pid) and r["td_prob"] != "")
            return numer / den if den > 0 else float("nan")
        neutral = [r for r in teamp if f1(r["pass_attempt"]) and r["receiver_player_id"]
                   and not f1(r["two_point_attempt"]) and r["vegas_wp"] != "" and 0.20 <= float(r["vegas_wp"]) <= 0.80]
        if len(neutral) < 20:
            return float("nan")
        return sum(1 for r in neutral if r["receiver_player_id"] == pid) / len(neutral)
    tp = [r for r in pl if team in (r["posteam"], r["defteam"])]
    gs = last_games(tp, 8)
    if len(gs) < 4:
        return float("nan")
    if c == "k_stall":
        drives = {(r["game_id"], r["fixed_drive"]) for r in tp if r["game_id"] in gs and r["posteam"] == team
                  and r["fixed_drive"] and f1(r["drive_inside20"]) and r["fixed_drive_result"] != "Touchdown"}
        return len(drives) / len(gs)
    snaps = [r for r in tp if r["game_id"] in gs and r["defteam"] == team and r["play_type"] in ("pass", "run")
             and not (f1(r["two_point_attempt"]) or f1(r["qb_kneel"]) or f1(r["qb_spike"]))]
    hav = [r for r in snaps if f1(r["tackled_for_loss"]) or f1(r["qb_hit"]) or f1(r["sack"]) or f1(r["fumble_forced"])
           or f1(r["interception"]) or r["pass_defense_1_player_id"]]
    return len(hav) / len(snaps)


def main():
    with open(SCRATCH / "indicators.pkl", "rb") as f:
        ind = pickle.load(f)
    picks = []
    for c, pos in TARGET.items():
        x = ind["x_" + c]
        idx = np.where((ind["pos"] == pos) & (ind["season"] >= 2021) & np.isfinite(x))[0]
        for q in (0.1, 0.5, 0.9):
            picks.append((c, int(idx[int(q * (len(idx) - 1))])))
    cache, bad = {}, 0
    for c, i in sorted(picks, key=lambda p: (int(ind["season"][p[1]]), p[0])):
        s, w = int(ind["season"][i]), int(ind["week"][i])
        for old in [k for k in cache if k < s - 1]:
            del cache[old]
        pid = str(ind["key"][i]).split("|")[2]
        team = TEAM_FIX.get(str(ind["team"][i]), str(ind["team"][i]))
        pl = earlier(cache, s, w)
        got, want = recompute(c, pl, pid, team), float(ind["x_" + c][i])
        ok = abs(got - want) <= TOL
        bad += not ok
        print("%-15s %s week %2d %-10s %-3s stored %.6f raw %.6f latest play used: %d week %d  %s" % (
            c, s, w, pid, team, want, got, max(int(r["season"]) for r in pl),
            max(int(r["week"]) for r in pl if int(r["season"]) == max(int(q["season"]) for q in pl[-1:])),
            "match" if ok else "MISMATCH"))
    print("lag check: %d of %d rows match" % (len(picks) - bad, len(picks)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
