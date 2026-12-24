"""Recency research: one pass over every skill row 2020-26 that dumps the role primitives behind the volume
model's points (`vol`), so any season-vs-recent weight can be recomputed offline. reports/research_recency_weight.md.

    python3 scripts/dev/recency/dump_roles.py [--check]      # .cache/recency/roles.json.gz

Offline: the Fetcher reads the cache only (the clock inside sources is frozen at 0 so every cached file is fresh;
any network call raises). Per row (index into own_model_eval.augmented_rows):
  T, C      the team's projected targets and carries (ctx.tm.project); mf the matchup factor; ppt, ppc his points a
            target and a carry; share, cshare the served shares (model.role); exp the volume model's points
  rpos      the position model.role read (nflverse's, from his games): the WR/TE season blend follows it
  win       the role window as served: [share, carry_share, weight] most recent first (4 healthy games, 4-3-2-1,
            noisy games x NOISE_WEIGHT, last season's fill x 0.5)
  sea       this season's healthy games, most recent first: [share, carry_share, noise weight, week]
A variant's points: vol + (share' - share) x T x mf x ppt + (cshare' - cshare) x C x ppc (role_eval.season_quants,
own_model_study.rule3_deltas). --check recomputes a sample of weeks with model.SEASON_SHARE_BLEND patched and
compares the formula with the model's own number.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import sources  # noqa: E402


class _Frozen:
    """sources' clock: every cached file reads as fresh, nothing sleeps."""
    @staticmethod
    def time():
        return 0.0

    @staticmethod
    def sleep(_s):
        return None


def _no_net(url, *a, **k):
    raise RuntimeError(f"offline: {url}")


import matrix as M  # noqa: E402
import model  # noqa: E402
import own_model_eval as OE  # noqa: E402
from model import SKILL, Ctx  # noqa: E402
from sources import Fetcher  # noqa: E402

_CLOCK = time.perf_counter


def freeze():
    """Every project module that read the clock or the network now reads the frozen clock and no network."""
    scripts = str(ROOT / "scripts")
    for m in list(sys.modules.values()):
        if not str(getattr(m, "__file__", "") or "").startswith(scripts) or m.__name__ == "__main__":
            continue
        if getattr(m, "time", None) is time:
            m.time = _Frozen
        if hasattr(m, "_get"):
            m._get = _no_net


freeze()

OUT = Path(os.environ.get("RECENCY_OUT") or ROOT / ".cache" / "recency")
ALT_WINDOWS = (3, 6)      # reports/research_share_split.md: the recent window at N games, weights N..1


def universe():
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = json.loads((ROOT / ".cache" / f"sleeper_league_{cfg['league_id']}.json").read_text())
    return M.Universe(f, 2026, league)


def profiles(U, rows, weeks=None):
    by_week = {}
    for i, r in enumerate(rows):
        if r["pos"] in SKILL and (weeks is None or (r["season"], r["week"]) in weeks):
            by_week.setdefault((r["season"], r["week"]), []).append(i)
    for (s, w), idx in sorted(by_week.items()):
        ctx = Ctx(U.inputs(s, w), cache=U.cache)
        d = ctx.cur
        index = {}
        for g, by_wk in d.rows.items():
            last = by_wk[max(by_wk)]
            index[(last["player_display_name"], last["team"])] = g
        for i in idx:
            r = rows[i]
            g = r.get("gsis") or index.get((r.get("name"), r["team"]))
            if not g or g not in d.rows:
                continue
            last = d.rows[g][max(d.rows[g])]
            sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": last["player_display_name"],
                  "position": last["position"], "team": last["team"]}
            prof = ctx.profile("gsis:" + g, sp)
            if not prof or not prof["role"]["window"]:
                continue
            x = ctx.skill_week(prof, w)
            if not x or "matchup" not in x:
                continue
            alt = {}
            for n in ALT_WINDOWS:       # the same role under another window length (share-split research)
                with mock.patch.object(model, "SHARE_WINDOW", n), \
                        mock.patch.object(model, "SHARE_WEIGHTS", list(range(n, 0, -1))), \
                        mock.patch.object(model, "SEASON_SHARE_BLEND", 0.0):
                    ra = model.role(ctx.cur, g, last["player_display_name"], prof["team"], prev=ctx.prev)
                alt[n] = [[round(a["share"], 5), round(a["carry_share"], 5), round(k, 4)]
                          for a, k in zip(ra["window"], ra["weights"])]
            prof["_alt_windows"] = alt
            yield i, s, w, ctx, prof, x


def main():
    check = "--check" in sys.argv
    rows = OE.augmented_rows()
    U = universe()
    t = _CLOCK()
    if check:
        weeks = {(s, w) for s in (2022, 2025, 2026) for w in (5, 11)}
        base = {i: (prof, x, ctx.tm.project(prof["team"], w)) for i, s, w, ctx, prof, x in profiles(U, rows, weeks)}
        worst, n = 0.0, 0
        for b in (0.0, 1.0):
            U2 = universe()
            with mock.patch.object(model, "SEASON_SHARE_BLEND", b):
                for i, s, w, ctx, prof, x in profiles(U2, rows, weeks):
                    if i not in base or prof["pos"] not in ("WR", "TE"):
                        continue
                    p0, x0, proj = base[i]
                    pred = x0["exp_pts"] + (prof["role"]["share"] - p0["role"]["share"]) * (proj.get("tgt") or 0.0) \
                        * x0.get("matchup", 1.0) * p0["ppt"]
                    worst = max(worst, abs(pred - x["exp_pts"]))
                    n += 1
        print(f"check: {n} WR/TE rows, blend 0 and 1: max |formula - model| = {worst:.6f} points")
        return
    out, last = {}, None
    for i, s, w, ctx, prof, x in profiles(U, rows):
        if (s, w) != last and w == 2:
            print(f"{s} ({_CLOCK() - t:.0f}s)", flush=True)
        last = (s, w)
        r = prof["role"]
        proj = ctx.tm.project(prof["team"], w)
        sea = [g for g in r["games"] if g["healthy"] and g["season"] == s]
        out[i] = {"T": round(proj.get("tgt") or 0.0, 4), "C": round(proj.get("car") or 0.0, 4),
                  "mf": round(x.get("matchup", 1.0), 5), "ppt": round(prof["ppt"], 5), "ppc": round(prof["ppc"], 5),
                  "rpos": next((g["row"].get("position") for g in r["games"] if g.get("row")), None),
                  "share": round(r["share"], 6), "cshare": round(r["carry_share"], 6), "exp": round(x["exp_pts"], 4),
                  "win": [[round(g["share"], 5), round(g["carry_share"], 5), round(k, 4), g["season"] == s]
                          for g, k in zip(r["window"], r["weights"])],
                  **{f"win{n}": v for n, v in prof.get("_alt_windows", {}).items()},
                  "sea": [[round(g["share"], 5), round(g["carry_share"], 5), model.noise_weight(g, prof["pos"]),
                           g["week"]] for g in sea]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "roles.json.gz").write_bytes(gzip.compress(json.dumps(out).encode(), 6))
    print(f"{len(out)} rows ({_CLOCK() - t:.0f}s)")


if __name__ == "__main__":
    main()
