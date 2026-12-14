"""The live check: the latest in-season play-caller change (2026: LAC, Week 14) as the display trigger would read it.
python scripts/dev/coach_change/cc_lac.py [TEAM SEASON]   (no team- or player-specific code: any team works)"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict

import cc_common as CC


def main(team=None, season=CC.LAST):
    R = CC.Regimes()
    season = int(season)
    if team is None:
        ev = [e for e in R.events("opc") if e["season"] == season]
        team = max(ev, key=lambda e: e["week"])["team"]
    seq = R.seq[(season, team)]
    nxt = seq[-1][0] + 1
    st = R.state(team, season, nxt)
    print(f"{team} {season}: state before its next game: {st}")
    print("callers:", [(w, r['opc_name']) for w, r in seq if w in (st['weeks_pre'][-1:] + st['weeks_post'])])
    pw = CC.player_weeks([season])
    snaps = defaultdict(dict)
    with (CC.CACHE / f"snap_counts_{season}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["team"] == team and r["game_type"] == "REG":
                snaps[int(r["week"])][r["player"]] = float(r["offense_pct"] or 0)
    print("\nweek caller           pts  QB                 dropbacks runs pass%  targets")
    for w, rec in seq:
        rows = pw.get((season, w, team), [])
        g = R.played[(season, w, team)]
        qb = max((r for r in rows if r["attempts"] > 0), key=lambda r: r["attempts"], default=None)
        db = sum(r["attempts"] + r["sacks_suffered"] for r in rows)
        run = sum(r["carries"] for r in rows)
        pts = g["home_score"] if g["side"] == "home" else g["away_score"]
        tg = sum(r["targets"] for r in rows if r["pos"] in ("RB", "WR", "TE"))
        print(f"{w:4d} {rec['opc_name']:16s} {pts:>3s}  {(qb or {}).get('name', '-'):18s} {db:6.0f} {run:5.0f} {100 * db / max(db + run, 1):5.1f} {tg:5.0f}")
    pre, post = set(st["weeks_pre"]), set(st["weeks_post"])
    tot = {"pre": defaultdict(float), "post": defaultdict(float)}
    team_t = {"pre": 0.0, "post": 0.0}
    pts = {"pre": defaultdict(list), "post": defaultdict(list)}
    sn = {"pre": defaultdict(list), "post": defaultdict(list)}
    last4 = defaultdict(float)
    t4 = 0.0
    for w, _ in seq:
        k = "pre" if w in pre else "post" if w in post else None
        for r in pw.get((season, w, team), []):
            if r["pos"] not in ("RB", "WR", "TE") or not k:
                continue
            tot[k][(r["name"], r["pos"])] += r["targets"]
            team_t[k] += r["targets"]
            pts[k][(r["name"], r["pos"])].append(r["fantasy_points_ppr"])
            if r["name"] in snaps.get(w, {}):
                sn[k][(r["name"], r["pos"])].append(snaps[w][r["name"]])
            if w in sorted(pre)[-4:]:
                last4[(r["name"], r["pos"])] += r["targets"]
                t4 += r["targets"]
    print(f"\n{'player':24s} pos  tgt share pre (last 4 pre) -> post   snaps pre -> post   PPR pre -> post (games)")
    names = sorted(set(tot["pre"]) | set(tot["post"]), key=lambda n: -(tot["post"].get(n, 0) / max(team_t["post"], 1) + tot["pre"].get(n, 0) / max(team_t["pre"], 1)))
    m = lambda xs: sum(xs) / len(xs) if xs else float("nan")  # noqa: E731
    for n in names[:9]:
        print(f"{n[0]:24s} {n[1]:3s}  {100 * tot['pre'].get(n, 0) / max(team_t['pre'], 1):5.1f}% ({100 * last4.get(n, 0) / max(t4, 1):5.1f}%) -> "
              f"{100 * tot['post'].get(n, 0) / max(team_t['post'], 1):5.1f}%   {100 * m(sn['pre'][n]):5.1f}% -> {100 * m(sn['post'][n]):5.1f}%   "
              f"{m(pts['pre'][n]):5.1f} -> {m(pts['post'][n]):5.1f} ({len(pts['pre'][n])}, {len(pts['post'][n])})")


if __name__ == "__main__":
    main(*sys.argv[1:3])
