"""This week's own_model values for a list of players, fresh from Sleeper and nflverse (offline
check; network). Used for the before/after tables in reports/own_model.md.

    python scripts/own_week.py --week 12 --out reports/own_week12.json
    python scripts/own_week.py --week 12 --names "Tyler Warren" "Chig Okonkwo"

Prints, per player: the board's value (healthy, i.e. if he plays), own_model's value, Sleeper's
projection, the QB-specific volume and catch-rate ratios, and every input's points.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import own_model as OM  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int, required=True)
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--names", nargs="*", default=None, help="default: my roster")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, a.season, league)
    players = f.sleeper_players()
    rosters = f.sleeper(f"/league/{cfg['league_id']}/rosters")
    mine = next(r for r in rosters if r["roster_id"] == cfg["roster_id"])
    want = set(mine.get("players") or [])
    if a.names:   # added to my roster's
        want |= {sid for sid, p in players.items() if p.get("full_name") in set(a.names)}
    rows = {r["sleeper_id"]: r for r in M.week_rows(U, a.season, a.week, sleeper_players=players, live=True)
            if r.get("sleeper_id") in want}
    vals, meta = M.live(U, a.season, a.week, sleeper_players=players)
    out = []
    for sid in sorted(want, key=lambda s: -(vals.get(s, {}).get("healthy") or 0)):
        v, r = vals.get(sid), rows.get(sid, {})
        if not v:
            continue
        d = {"name": players[sid].get("full_name") or sid, "pos": r.get("pos"), "team": r.get("team"),
             "board": v["healthy"], "own": v["own"], "sleeper": v["sleeper"], "design": v["design"],
             "p_play": v["p_play"], "status": v.get("status"),
             **{k: (round(r[k], 3) if isinstance(r.get(k), float) else r.get(k))
                for k in ("om_qvol", "om_qcr", "om_qcar", "om_qchg", "om_newqb", "om_mate_out", "om_tsh", "om_tsh_c",
                          "om_xtgt", "om_xtgt_cq", "om_xtgt_q", "om_xpts", "om_xpts_q", "om_xpts_cq", "vol", "qb_good_delta")},
             "factors": [c for c in v["factors"] if abs(c["points"]) >= 0.2]}
        out.append(d)
        print(f"{d['name']:22s} {d['pos']} {d['team']}  board {d['board']}  own {d['own']}  sleeper {d['sleeper']}  "
              f"qvol {d['om_qvol']} qcr {d['om_qcr']} xpts {d['om_xpts']} -> {d['om_xpts_cq'] or d['om_xpts_q']}")
    if a.out:
        Path(a.out).write_text(json.dumps({"week": a.week, "players": out, "own_switch": meta.get("own_switch")},
                                          indent=1, default=str))


if __name__ == "__main__":
    main()
