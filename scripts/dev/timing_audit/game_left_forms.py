"""Which simple form of "share of a game left" (sim.game_left) tracks the share of a player's points
still to come, by time since kickoff? Week timing audit, J2 (reports/week_timing_audit.md).

Offline, on finished games' nflverse play-by-play (`time_of_day` of each play against the schedule's
kickoff). Points per play: PPR offense (pass yd 0.04, pass TD 4, INT -2, rush/rec yd 0.1, TD 6,
reception 1) and kickers (FG 3/4/5 by distance, XP 1); DEF is left out (its score isn't cumulative).
A player-game counts when the player has 4+ games that season and a leave-one-out season mean of 3+
points: that mean is his projection. At every 5 minutes from kickoff to 4 h the live estimate is
points so far + left(t) x projection, as sim.board_player builds it.

Reported per form (linear, 0 at L hours):
  - point MAE of the final-points estimate, and the change vs 3 h 30 with a z clustered by game;
  - pooled predicted / actual remaining points (1 = unbiased), overall and by time;
  - the live range (sim._sim_input: so far + left x the fitted quantile table, positions from the
    nflverse weekly rosters): share of actual remaining points below its 10th and above its 90th
    percentile (0.10 each if calibrated), and the mean quantile score (lower is better).

    python3 scripts/dev/timing_audit/game_left_forms.py PBP.csv.gz [PBP.csv.gz ...]

The schedule (games.csv) and weekly rosters come from CACHE_DIR (default: the repo's .cache).
"""
from __future__ import annotations

import csv
import gzip
import math
import os
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402
from sources import kickoff_utc  # noqa: E402

FORMS = (3.0, 37 / 12, 3.25, 3.5, 3.75, 4.0)
BASE = 3.5
CACHE = Path(os.environ.get("CACHE_DIR") or ROOT / ".cache")
TIMES = [m / 60 for m in range(0, 241, 5)]


def num(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def events(files: list[str], games: dict) -> dict:
    """{(game_id, player): [(hours since kickoff, points)]}."""
    ev = defaultdict(list)
    for fn in files:
        with gzip.open(fn, "rt") as fh:
            for r in csv.DictReader(fh):
                g = games.get(r["game_id"])
                if not g or r["time_of_day"] in ("", "NA"):
                    continue
                t = (datetime.fromisoformat(r["time_of_day"].replace("Z", "+00:00")) - kickoff_utc(g)).total_seconds() / 3600
                y, add = num(r["yards_gained"]), []
                if r["play_type"] == "pass" and r["passer_player_id"] not in ("", "NA"):
                    if r["complete_pass"] == "1":
                        add.append((r["passer_player_id"], 0.04 * y + 4 * num(r["pass_touchdown"])))
                        if r["receiver_player_id"] not in ("", "NA"):
                            add.append((r["receiver_player_id"], 1 + 0.1 * y + 6 * num(r["pass_touchdown"])))
                    if r["interception"] == "1":
                        add.append((r["passer_player_id"], -2.0))
                if r["play_type"] == "run" and r["rusher_player_id"] not in ("", "NA"):
                    add.append((r["rusher_player_id"], 0.1 * y + 6 * num(r["rush_touchdown"])))
                if r["play_type"] == "field_goal" and r["field_goal_result"] == "made":
                    d = num(r["kick_distance"])
                    add.append(("K_" + r["posteam"], 3.0 if d < 40 else 4.0 if d < 50 else 5.0))
                if r["play_type"] == "extra_point" and r["extra_point_result"] == "good":
                    add.append(("K_" + r["posteam"], 1.0))
                for pid, p in add:
                    if p:
                        ev[(r["game_id"], pid)].append((t, p))
    return ev


def main(files: list[str]) -> None:
    seasons = {Path(f).name.split("_")[-1][:4] for f in files}
    games = {g["game_id"]: g for g in csv.DictReader(open(CACHE / "games.csv"))
             if g["season"] in seasons and g["gametime"]}
    pos = {}
    for y in seasons:
        p = CACHE / f"roster_weekly_{y}.csv"
        if p.exists():
            pos.update({r["gsis_id"]: r["position"] for r in csv.DictReader(open(p)) if r["gsis_id"]})
    ev = events(files, games)
    final = {k: sum(p for _, p in v) for k, v in ev.items()}
    by_season = defaultdict(list)
    for (gid, pid), v in final.items():
        by_season[(gid[:4], pid)].append(v)
    rows = []
    for (gid, pid), v in final.items():
        xs = by_season[(gid[:4], pid)]
        if len(xs) < 4:
            continue
        proj = (sum(xs) - v) / (len(xs) - 1)
        if proj >= 3:
            ps = "K" if pid.startswith("K_") else pos.get(pid)
            rows.append((gid, ps if ps in ("QB", "RB", "WR", "TE", "K") else None, proj, sorted(ev[(gid, pid)])))
    print(f"{len(rows)} player-games, {len({r[0] for r in rows})} games")
    params, tables = sim._params(None), {}
    err = defaultdict(lambda: defaultdict(float))
    score = defaultdict(lambda: defaultdict(float))
    stats = {}
    for L in FORMS:
        n = nq = lo = hi = 0
        pred = act = 0.0
        by_t = defaultdict(lambda: [0.0, 0.0])
        for gid, ps, proj, evs in rows:
            fin = sum(p for _, p in evs)
            key = (ps, round(proj, 1))
            if ps and key not in tables:
                m = sim._marginal(ps, params)
                tables[key] = sorted(sim._table(m.healthy(proj))) if m else None
            tab = tables.get(key) if ps else None
            for t in TIMES:
                so_far = sum(p for tt, p in evs if tt <= t)
                left, rem = min(1.0, max(0.0, 1 - t / L)), fin - so_far
                err[L][gid] += abs(so_far + left * proj - fin)
                n += 1
                pred += left * proj
                act += rem
                by_t[round(t * 60)][0] += left * proj
                by_t[round(t * 60)][1] += rem
                if tab is None or t == 0:
                    continue
                vals = [left * x for x in tab]
                k = len(vals)
                nq += 1
                lo += rem < vals[int(0.1 * (k - 1))]
                hi += rem > vals[int(0.9 * (k - 1))]
                score[L][gid] += sum(((i + 0.5) / k - (rem < v)) * (rem - v) for i, v in enumerate(vals)) / k
        stats[L] = (sum(err[L].values()) / n, pred / act, lo / nq, hi / nq, sum(score[L].values()) / nq,
                    {m: by_t[m][0] / by_t[m][1] for m in (60, 120, 150, 180) if by_t[m][1]})

    def z(d: dict, L: float) -> tuple[float, float]:
        g = sorted(d[BASE])
        diff = [d[L][x] - d[BASE][x] for x in g]
        mean = sum(diff) / len(diff)
        sd = math.sqrt(sum((x - mean) ** 2 for x in diff) / (len(diff) - 1)) or 1e-9
        return sum(diff) / sum(d[BASE].values()), mean / (sd / math.sqrt(len(diff)))

    print("| left = 0 at | point MAE | vs 3 h 30 (z) | pred/actual remaining | at 1 h / 2 h / 2 h 30 / 3 h "
          "| below 10th | above 90th | quantile score | vs 3 h 30 (z) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for L, (mae, ratio, lo, hi, qs, bt) in stats.items():
        h, m = divmod(round(L * 60), 60)
        de, ze = z(err, L)
        dq, zq = z(score, L)
        times = " / ".join(f"{bt[k]:.2f}" if k in bt else "-" for k in (60, 120, 150, 180))
        print(f"| {h} h {m:02d} | {mae:.3f} | {de:+.1%} ({ze:+.1f}) | {ratio:.3f} | {times} | {lo:.3f} | {hi:.3f} "
              f"| {qs:.3f} | {dq:+.1%} ({zq:+.1f}) |")


if __name__ == "__main__":
    main(sys.argv[1:])
