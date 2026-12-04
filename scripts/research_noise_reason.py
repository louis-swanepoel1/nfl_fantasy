"""Rule 3 by reason (owner, 4 Dec 2026; offline, numpy). Pre-registered in
reports/registry/noise_reason_20261204.jsonl before any run.

A 45+ pass game that is noise only for that reason counts at 1 - k x s in model.role, s = the share
of the team's pass attempts thrown while trailing by 9+ (scripts/noise_reason.py). Primary k = 1,
diagnostic k = 0.5. For every skill row 2020-26 the role is recomputed with the switch on and the
volume model's points changed by the share deltas (as own_model_study.rule3_deltas); own_model is
walked rolling origin 2021-26 with vol (and vacated, pro rata) replaced, as own_model_exp's rule3.

    python scripts/research_noise_reason.py      # writes reports/research_noise_reason.json
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import model  # noqa: E402
import noise_reason as N  # noqa: E402
import own_model_exp as X  # noqa: E402
import own_views as OV  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

REG = ROOT / "reports" / "registry" / "noise_reason_20261204.jsonl"
OUT = ROOT / "reports" / "research_noise_reason.json"
DELTAS = CACHE / "noise_reason_deltas.json"
PRIMARY, DIAG = "45+ game weight = 1 - s", "diag: 45+ game weight = 1 - 0.5 s"
KS = {PRIMARY: 1.0, DIAG: 0.5}


def table() -> dict:
    return N.model_table({s: N.trail_shares(s, CACHE / "pbp_raw" / f"play_by_play_{s}.csv.gz", CACHE)
                          for s in range(P.FIRST_SEASON, P.CURRENT + 1)})


def big_only(g) -> bool:
    return g["healthy"] and len(g.get("noise") or []) == 1 and g["team_att"] >= model.BIG_PASS_GAME


TRAIL_SHARE: dict = {}   # {(season, team, week): s}, filled by deltas()


def by_reason(k: float):
    """model.noise_weight with the dropped switch on (every position, as run): a 45+ pass game that
    is noise for no other reason counts at 1 - k x s; otherwise the half-weight rule."""
    base = model.noise_weight

    def weight(g: dict, pos: str | None = None) -> float:
        if g.get("noise") and len(g["noise"]) == 1 and (g.get("team_att") or 0) >= model.BIG_PASS_GAME:
            s = TRAIL_SHARE.get((g.get("season"), g.get("team"), g.get("week")))
            if s is not None:
                return 1.0 - k * min(1.0, max(0.0, float(s)))
        return base(g, pos)
    return weight


def deltas(rows, log=print) -> dict:
    """{"season|week|gsis": {"targeted": bool, variant: dvol}} for every skill row with a role."""
    if DELTAS.exists():
        return json.loads(DELTAS.read_text())
    import matrix as M
    import own_model_eval as OE
    from model import Ctx, SKILL
    from sources import Fetcher
    ids = OE.sleeper_to_gsis()
    gs = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "")  # noqa: E731
    by_sw = defaultdict(list)
    for r in rows:
        if r.get("pos") in SKILL:
            by_sw[(r["season"], r["week"])].append(r)
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    U = M.Universe(f, P.CURRENT, f.sleeper(f"/league/{cfg['league_id']}"))
    TRAIL_SHARE.update(table())
    out, t = {}, time.time()
    for (s, w), rs in sorted(by_sw.items()):
        ctx = Ctx(U.inputs(s, w), cache=U.cache)
        d = ctx.cur
        for r in rs:
            g = gs(r)
            if not g or g not in d.rows:
                continue
            last = d.rows[g][max(d.rows[g])]
            sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": last["player_display_name"],
                  "position": last["position"], "team": last["team"]}
            prof = ctx.profile("gsis:" + g, sp)
            if not prof or not prof["role"]["window"]:
                continue
            a = prof["role"]
            pos = prof.get("pos")
            seas = [x for x in a["games"] if x["healthy"] and x["season"] == s] if pos in ("WR", "TE") else []
            tg = any(big_only(x) for x in a["window"] + seas)
            rec = {"targeted": tg}
            if tg:
                x = ctx.skill_week(prof, w)
                if not x or "matchup" not in x:
                    continue
                proj = ctx.tm.project(prof["team"], w)
                for v, k in KS.items():
                    old = model.noise_weight
                    model.noise_weight = by_reason(k)
                    try:
                        b = model.role(d, g, last["player_display_name"], prof["team"], prev=ctx.prev)
                    finally:
                        model.noise_weight = old
                    rec[v] = round((b["share"] - a["share"]) * (proj["tgt"] or 0.0) * x["matchup"] * prof["ppt"]
                                   + (b["carry_share"] - a["carry_share"]) * (proj["car"] or 0.0) * prof["ppc"], 5)
            out[f"{s}|{w}|{g}"] = rec
        log(f"{s} W{w}: {sum(1 for v in out.values() if v['targeted'])} targeted ({time.time() - t:.0f}s)")
    DELTAS.write_text(json.dumps(out))
    return out


def main():
    log = lambda m: print(m, flush=True)  # noqa: E731
    reg = P.Registry(REG)
    assert reg.primary("noise_reason") == PRIMARY
    R = X.Runner(log=log)                  # control walked; registry handled here (pre-registered)
    import own_model_eval as OE
    dl = deltas(R.rows, log)
    ids = OE.sleeper_to_gsis()
    n = R.D.n
    targeted = np.zeros(n, bool)
    dv = {v: np.zeros(n) for v in KS}
    for i, r in enumerate(R.rows):
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        e = dl.get(f"{r['season']}|{r['week']}|{g}")
        if e and e["targeted"] and r.get("vol") is not None:
            targeted[i] = True
            for v in KS:
                dv[v][i] = e.get(v, 0.0)
    res = {"rows_targeted": int(targeted.sum())}
    vol0, vac0 = R.cols.col("vol"), R.cols.col("vacated")
    # The control: the same override path with no change must score exactly 0.
    _, vc = R.run("control (override, no change)", override={"vol": vol0.copy(), "vacated": vac0.copy()})
    res["control"] = X.summary(vc)
    evs = [OV.events(r) for r in R.rows]
    for v in KS:
        vol = vol0 + dv[v]
        vac = vac0 * np.where(vol0 > 0, vol / np.maximum(vol0, 1e-9), 1.0)
        log(f"{v}: {int((dv[v] != 0).sum())} rows changed, mean {dv[v][dv[v] != 0].mean():+.3f} pts of vol")
        pred, verd = R.run(v, override={"vol": vol, "vacated": vac})
        out = {"verdict": verd, "rows_changed": int((dv[v] != 0).sum()),
               "mean_dvol": round(float(dv[v][dv[v] != 0].mean()), 4),
               "targeted": R.slice(f"{v} | targeted rows", pred, targeted)}
        for ev in ("qb_change", "teammate_out", "returner", "new_team"):
            out[ev] = R.slice(f"{v} | {ev}", pred, np.array([e[ev] for e in evs]))
        res[v] = out
        reg.record("noise_reason", v, {**X.summary(verd), "targeted": X.summary(out["targeted"])["summary"]})
    OUT.write_text(json.dumps(X._clean(res), indent=1, default=str))
    print(P.registry_table(REG))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
