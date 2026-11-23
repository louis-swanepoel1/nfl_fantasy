"""Compare ways of valuing a waiver claim for the bid model, walk-forward.

For every winning claim this season, predict the likely winning bid using
only claims processed before it, then compare with the real winning bid.
  - role:    the player's past usage (volume model), the original method
  - sleeper: Sleeper's projection for the claim week (sees opportunity that
             opens when a starter is hurt, which past usage can't)
    python scripts/bid_eval.py
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from actuals import score, week_projections  # noqa: E402
from backtest import Season  # noqa: E402
from model import Ctx  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402
import waivers  # noqa: E402


def main():
    f = Fetcher()
    S = Season(f, json.loads((ROOT / "config.json").read_text()))
    S._owners = {}
    proj = {}

    def sleeper_value(season, leg, pid):
        if (season, leg) not in proj:
            try:
                proj[(season, leg)] = week_projections(f, season, leg)
            except Exception:  # noqa: BLE001
                proj[(season, leg)] = {}
        st = proj[(season, leg)].get(pid)
        return score(st, S.scoring) if st else 0.0

    res = {"role": [], "sleeper": [], "role+replacement": []}
    claims = sorted([c for c in S.claims if c["season"] == S.season and c["leg"] >= 2], key=lambda c: c["processed"])
    by_leg = {}
    for c in claims:
        by_leg.setdefault(c["leg"], []).append(c)
    for leg, cs in sorted(by_leg.items()):
        inp = S.inputs(leg)
        ctx = Ctx(inp, cache=S.cache)
        hist = [c for c in S.claims if c["season"] < S.season or c["leg"] < leg]
        for method in res:
            vf = (lambda s, lg, pid, sp, pos: sleeper_value(s, lg, pid)) if method == "sleeper" else None
            bm = waivers.BidModel(ctx, hist, 250, 12, value_fn=vf)
            bm.use_replacement = method == "role+replacement"
            spent = {}
            for h in hist:
                if h["season"] == S.season:
                    spent[h["roster_id"]] = spent.get(h["roster_id"], 0) + h["bid"]
            avg_left = 250 - sum(spent.values()) / 12
            for c in cs:
                sp = S.sp.get(c["player_id"], {})
                pos = sp.get("position") or "DEF"
                v = sleeper_value(S.season, leg, c["player_id"]) if method == "sleeper" else \
                    waivers.volume_value(ctx, ctx.cur, sp, pos, leg) if pos in ("RB", "WR", "TE") else 0.0
                repl = waivers.replacement(ctx, S.season, leg, sp, pos)
                likely = bm.suggest(pos, v, 5.0, 250, avg_left, {}, repl=repl)["likely"]
                res[method].append((likely, c["bid"], sp.get("full_name", c["player_id"]), leg))
    for m, pairs in res.items():
        mae = statistics.mean(abs(a - b) for a, b, _, _ in pairs)
        big = [p for p in pairs if p[1] >= 20]
        print(f"{m}: MAE ${mae:.2f} over {len(pairs)} claims; on $20+ claims "
              f"${statistics.mean(abs(a - b) for a, b, _, _ in big):.2f} (n={len(big)})")
    out = ROOT / "reports" / "bid_eval.json"
    out.write_text(json.dumps({m: [{"likely": a, "won": b, "player": n, "week": w} for a, b, n, w in p]
                               for m, p in res.items()}, indent=1))


if __name__ == "__main__":
    main()
