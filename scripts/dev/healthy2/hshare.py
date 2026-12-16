#!/usr/bin/env python3
"""hshare.py: the evaluation behind reports/research_healthy_share.md (fully healthy games; offline, numpy for `walk`).

    python scripts/dev/healthy2/hshare.py side SEASON     # every row rebuilt from raw, switch off and on
    python scripts/dev/healthy2/hshare.py sideh SEASON    # diagnostic: listed-now players read their played-hurt games
    python scripts/dev/healthy2/hshare.py walk            # rolling origin 2021-26: the Base model on each reading
    python scripts/dev/healthy2/hshare.py case NAME ...   # a player's rows, off and on

`side` runs matrix.week_rows on every week of a season twice (healthy_share.FORCE off, then on at RB, WR and TE) and
keeps, for each row whose values differ, every changed field: .cache/healthy2/side_<season>.json,
{"season|week|gsis": {"meta": [sleeper id, name, team, pos, status, practice], "d": {field: [off, on]}}}.
`walk` puts the changes on own_model_eval's graded rows (each field moved by on - off, so the control, the rows with
no change written through the same path, scores exactly 0) and walks the Base model week by week."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sources import CACHE, ROOT, Fetcher  # noqa: E402

DIR = CACHE / "healthy2"
OUT = ROOT / "reports" / "research_healthy_share.json"
POS3 = ("RB", "WR", "TE")
IDEA, PRIMARY = "healthy_share", "healthy_k2"
SOUND = ("owner, 16 Dec 2026: a healthy player's usage should read his fully healthy games; a game played while "
         "listed on the injury report is a different role (usage share 5-7% lower, research_healthy_segments.md)")
SHARE_UP = 0.02     # "McConkey-like": his share (targets WR/TE, carries RB) rises by 2+ points of share


def universe():
    import matrix as M
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    M.use_numpy()
    return M, U


def hurt_now_patch():
    """Diagnostic only (the owner's second clause: "If they're playing hurt, when they also did that can be taken
    into account"): a player listed hurt now reads his usage over his played-hurt games, shrunk toward every game by
    SHRINK_K; everyone else reads every game (the healthy reading is not applied). Never live code."""
    import statistics
    import healthy_share as HS
    import own_model as OM
    real = OM.History.features

    def features(self, gsis, season, week, pos, team, listed=None):
        out = real(self, gsis, season, week, pos, team, listed=None)
        if listed and gsis and pos in POS3 and self.news is not None:
            past = self.before(gsis, season, week)
            hl = self.usage_hl if self.usage_hl is not None else OM.USAGE_HL.get(pos)
            src = [(k, g) for k, g in past if k[0] == season]
            src = src[-16:] if hl else src[-6:]
            hu = [g for (s_, w_), g in src if self.played_hurt(gsis, s_, w_)]
            if hu and len(hu) < len(src):
                for key, col in (("_car", "car"), ("_tgt", "tgt")):
                    v = OM._ew([g[col] for g in hu], hl) if hl else statistics.mean(g[col] for g in hu)
                    out[key] = HS.shrink(len(hu), v, out[key])
        return out
    OM.History.features = features


def side(season: int, weeks=None, hurt_now: bool = False) -> None:
    import healthy_share as HS
    M, U = universe()
    path = DIR / f"side{'h' if hurt_now else ''}_{season}.json"
    out = {}
    last = 18 if season < U.current else max(int(g["week"]) for g in U.schedule if int(g["season"]) == season
                                             and M.kickoff_utc(g).timestamp() < time.time() - 4 * 3600)
    for w in weeks or range(2, last + 1):
        t = time.time()
        HS.FORCE = {}
        off = {r["gsis"]: r for r in M.week_rows(U, season, w) if r.get("gsis") and r.get("pos") in POS3}
        HS.FORCE = {} if hurt_now else {p: True for p in POS3}
        if hurt_now:
            real = __import__("own_model").History.features
            hurt_now_patch()
        on = M.week_rows(U, season, w)
        if hurt_now:
            __import__("own_model").History.features = real
        HS.FORCE = {}
        n = 0
        for r in on:
            a = off.get(r.get("gsis"))
            if a is None or r.get("pos") not in POS3:
                continue
            d = {k: [a.get(k), v] for k, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)
                 and isinstance(a.get(k), (int, float)) and abs(v - a[k]) > 1e-9}
            if d:
                n += 1
                out[f"{season}|{w}|{r['gsis']}"] = {"meta": [r.get("sleeper_id"), r.get("name"), r.get("team"), r["pos"],
                                                             r.get("status"), r.get("practice")], "d": d}
        print(f"{season} W{w}: {len(on)} rows, {n} changed ({time.time() - t:.0f}s)", flush=True)
        path.write_text(json.dumps(out))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "side":
        DIR.mkdir(exist_ok=True)
        side(int(sys.argv[2]), [int(x) for x in sys.argv[3:]] or None)
    elif cmd == "sideh":
        side(int(sys.argv[2]), [int(x) for x in sys.argv[3:]] or None, hurt_now=True)
    elif cmd == "walk":
        import hshare_walk
        hshare_walk.walk()
    elif cmd == "walk2":
        import hshare_walk
        hshare_walk.walk2()
    elif cmd == "case":
        import hshare_walk
        hshare_walk.case(sys.argv[2:])
    else:
        sys.exit(__doc__)
