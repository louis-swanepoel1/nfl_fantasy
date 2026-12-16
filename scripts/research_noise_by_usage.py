"""Rule 3 by the player's own usage (owner, 16 Dec 2026; offline, numpy). Pre-registered in
reports/registry/noise_by_usage_20261216.jsonl before any score.

Owner: "It can't be a flat rule. Big target game shows he gets used." Primary: a game that is noise
ONLY because his team threw 45+ passes counts fully in model.role when his own share in it (target
share; carry share for an RB) is at or above his usual share, the median of his other healthy games
in the same season (2+ of them); otherwise the half-weight rule. Secondary (not adoptable): the same
for any noise game, the teammate-absence reason included.

Harness as research_noise_reason.py: every skill row 2020-26 has its role recomputed with the
variant, the volume model's points move by the share deltas, and own_model is walked rolling origin
2021-26 with vol (and vacated, pro rata) replaced. The same pass stores a point-in-time "usage
spike" flag per row for the direct test (do players with a recent season-high share game beat our
number?).

    python scripts/research_noise_by_usage.py register   # the registry lines, before any score
    python scripts/research_noise_by_usage.py            # writes reports/research_noise_by_usage.json
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import model  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

REG = ROOT / "reports" / "registry" / "noise_by_usage_20261216.jsonl"
OUT = ROOT / "reports" / "research_noise_by_usage.json"
DELTAS = CACHE / "noise_by_usage_deltas.json"
IDEA = "noise_by_usage"
PRIMARY = "45+ game counts fully when his own share >= usual"
SECOND = "diag: any noise game counts fully when his own share >= usual"
VARIANTS = {PRIMARY: False, SECOND: True}     # {variant: every reason?}
SOUND = ("a share at or above his usual in a high-volume game is his own usage, not the team's "
         "volume, so it is evidence of his role (owner, 16 Dec 2026)")
SPEC = {
    PRIMARY: "Rule 3 by own usage. A game marked noise ONLY because his team threw 45+ passes "
             "(model.BIG_PASS_GAME) counts in model.role at weight 1 when his own share in that game "
             "(target share for WR/TE, carry share for RB: the key _mark_noise uses) is >= the median of "
             "his OTHER healthy games in the same games list (same season, before the projected week; "
             "needs 2+ others and a median > 0); else NOISE_WEIGHT 0.5. Teammate-absence noise and a game "
             "with both reasons stay 0.5. Same weight wherever NOISE_WEIGHT applies: the 4-game window, "
             "last season's fill (x PREV_SEASON_FACTOR, usual from last season's games) and the WR/TE "
             "season blend. Test: own_model (own_model_exp.Runner) rolling origin 2021-26, vol and vacated "
             "replaced by stored + (variant - live rule recomputed). Judged per position RB, WR, TE with "
             "protocol.verdict (2-SE, small win, or sound: pooled, 2026 and targeted-rows z >= -1). Targeted "
             "rows = rows whose vol the variant changes. Event subsets (own_views.events) reported. Control "
             "must be exactly 0.",
    SECOND: "Reported, never adopted: as the primary, but for any noise game (45+ passes, role inflated "
            "by an absent teammate, or both).",
}
JUMP = {"RB": 0.10}       # a spike's size over his earlier median (model.RB_INFLATED_JUMP; 0.06 for WR/TE)


def patched(every: bool):
    """(_mark_noise, noise_weight) replacements for one variant; restore the originals after."""
    mark0, weight0 = model._mark_noise, model.noise_weight

    def mark(d, games, gsis, team, before, out_now=None):
        mark0(d, games, gsis, team, before, out_now)
        pos = next((g["row"].get("position") for g in games if g.get("row")), None)
        key = "carry_share" if pos == "RB" else "share"
        healthy = [g for g in games if g["healthy"]]
        for g in healthy:
            g.pop("own_high", None)
            if not g["noise"]:
                continue
            others = [h[key] for h in healthy if h is not g]
            if len(others) >= 2:
                med = statistics.median(others)
                g["own_high"] = med > 0 and g[key] >= med

    def weight(g, pos=None):
        if g.get("noise") and g.get("own_high"):
            only_big = len(g["noise"]) == 1 and (g.get("team_att") or 0) >= model.BIG_PASS_GAME
            if every or only_big:
                return 1.0
        return weight0(g, pos)
    return mark, weight, mark0, weight0


def spike(games, pos, season):
    """Point-in-time usage-spike flag from his healthy games this season (newest first): the most
    recent of his last 3 games whose share was his season high at the time, 1.5x his earlier median and
    the jump over it, with 3+ earlier games. {"k": games ago (1-3), "noise": rule 3 marked it,
    "ratio": share / earlier median} or None."""
    key = "carry_share" if pos == "RB" else "share"
    h = [g for g in games if g["healthy"] and g["season"] == season]
    for k in range(min(3, len(h))):
        earlier = [x[key] for x in h[k + 1:]]
        if len(earlier) < 3:
            break
        med = statistics.median(earlier)
        if h[k][key] >= max(earlier) and h[k][key] > 1.5 * med and h[k][key] - med >= JUMP.get(pos, 0.06):
            return {"k": k + 1, "noise": bool(h[k]["noise"]), "ratio": round(h[k][key] / med, 2) if med else None}
    return None


def deltas(rows, log=print) -> dict:
    """{"season|week|gsis": {variant: dvol, "spike": {...}}} for every skill row with a role."""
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
            rec = {"spike": spike(a["games"], prof.get("pos"), s),
                   "noisy": sum(1 for x in a["games"] if x["healthy"] and x["noise"])}
            if rec["noisy"]:
                x = ctx.skill_week(prof, w)
                if x and "matchup" in x:
                    proj = ctx.tm.project(prof["team"], w)
                    for v, every in VARIANTS.items():
                        mark, weight, mark0, weight0 = patched(every)
                        model._mark_noise, model.noise_weight = mark, weight
                        try:
                            b = model.role(d, g, last["player_display_name"], prof["team"], prev=ctx.prev)
                        finally:
                            model._mark_noise, model.noise_weight = mark0, weight0
                        rec[v] = round((b["share"] - a["share"]) * (proj["tgt"] or 0.0) * x["matchup"] * prof["ppt"]
                                       + (b["carry_share"] - a["carry_share"]) * (proj["car"] or 0.0) * prof["ppc"], 5)
            out[f"{s}|{w}|{g}"] = rec
        log(f"{s} W{w}: {len(out)} rows ({time.time() - t:.0f}s)")
    DELTAS.write_text(json.dumps(out))
    return out


def register():
    reg = P.Registry(REG)
    for v in VARIANTS:
        reg.register(IDEA, v, SPEC[v], primary=v == PRIMARY)
    print(P.registry_table(REG))


def beat_table(D, base, mask, np):
    """Do the flagged rows beat our rolling-origin number? Per position: n, share above, mean and
    median of actual - ours, next to every graded row."""
    out = {}
    for p in ("RB", "WR", "TE"):
        cell = {}
        for name, m in (("flag", mask), ("all", np.ones(D.n, bool))):
            k = m & D.graded & (D.pos == p) & ~np.isnan(base) & (D.season >= P.FIRST_SEASON + 1)
            res = D.actual[k] - base[k]
            n = int(k.sum())
            if not n:
                cell[name] = {"n": 0}
                continue
            over = float((res > 0).mean())
            # team-game clusters for the SE of the beat rate
            cl = defaultdict(list)
            for c, x in zip(D.cluster[k], res > 0):
                cl[c].append(float(x))
            sums = np.array([sum(v) - over * len(v) for v in cl.values()])
            se = float(np.sqrt((sums ** 2).sum()) / n)
            cell[name] = {"n": n, "over": round(over, 4), "se": round(se, 4), "mean_res": round(float(res.mean()), 3),
                          "median_res": round(float(np.median(res)), 3)}
        f, a = cell["flag"], cell["all"]
        if f.get("n") and a.get("n"):
            f["z_vs_50"] = round((f["over"] - 0.5) / f["se"], 2) if f["se"] else None
            f["z_vs_all"] = round((f["over"] - a["over"]) / f["se"], 2) if f["se"] else None
        out[p] = cell
    return out


def main():
    import numpy as np
    import own_model_eval as E
    import own_model_exp as X
    import own_views as OV
    log = lambda m: print(m, flush=True)  # noqa: E731
    reg = P.Registry(REG)
    assert reg.primary(IDEA) == PRIMARY, "register first"
    R = X.Runner(log=log)
    dl = deltas(R.rows, log)
    ids = E.sleeper_to_gsis()
    n = R.D.n
    dv = {v: np.zeros(n) for v in VARIANTS}
    sp = [None] * n
    noisy = np.zeros(n, bool)
    for i, r in enumerate(R.rows):
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        e = dl.get(f"{r['season']}|{r['week']}|{g}")
        if not e:
            continue
        sp[i] = e.get("spike")
        if r.get("vol") is not None:
            noisy[i] = bool(e.get("noisy"))
            for v in VARIANTS:
                dv[v][i] = e.get(v, 0.0)
    res = {"rows_with_noise_game": int(noisy.sum())}
    vol0, vac0 = R.cols.col("vol"), R.cols.col("vacated")
    _, vc = R.run("control (override, no change)", override={"vol": vol0.copy(), "vacated": vac0.copy()})
    res["control"] = X.summary(vc)
    evs = [OV.events(r) for r in R.rows]
    for v in VARIANTS:
        ch = dv[v] != 0
        vol = vol0 + dv[v]
        vac = vac0 * np.where(vol0 > 0, vol / np.maximum(vol0, 1e-9), 1.0)
        log(f"{v}: {int(ch.sum())} rows changed, mean {dv[v][ch].mean():+.3f}, mean |d| {np.abs(dv[v][ch]).mean():.3f} pts of vol")
        pred, verd = R.run(v, override={"vol": vol, "vacated": vac})
        tab = E.by_pos_season(R.D, R.base, pred, positions=X.SKILL)
        tgt = E.by_pos_season(R.D, R.base, pred, positions=X.SKILL, mask=ch)
        out = {"walk": verd, "rows_changed": int(ch.sum()), "mean_dvol": round(float(dv[v][ch].mean()), 4),
               "mean_abs_dvol": round(float(np.abs(dv[v][ch]).mean()), 4),
               "mean_abs_dpred": {p: round(float(np.abs(pred - R.base)[ch & (R.D.pos == p) & ~np.isnan(pred)].mean()), 4)
                                  for p in X.SKILL},
               "targeted": R.slice(f"{v} | targeted rows", pred, ch), "protocol": {}}
        reg.record(IDEA, v, {**X.summary(verd), "targeted": X.summary(out["targeted"])["summary"]})
        for p in X.SKILL:
            sub = {"n": int(sum(d.get("n", 0) for d in tgt[p]["seasons"].values())), **tgt[p]["pooled"]}
            pv = P.verdict(tab[p]["seasons"], subset=sub, sound=SOUND, registry_entry=reg.entry(IDEA, v))
            out["protocol"][p] = {k: pv.get(k) for k in ("adopt", "path", "two_se", "small_win", "reasons", "watch",
                                                         "registry", "wins_or_ties", "pooled", "seasons", "subset")}
            log(f"  {p}: adopt {pv['adopt']} path {pv['path']} sound-fail {pv['reasons']} registry {pv.get('registry')}")
        for ev in ("qb_change", "teammate_out", "returner", "new_team"):
            out[ev] = R.slice(f"{v} | {ev}", pred, np.array([e[ev] for e in evs]))
        res[v] = out
    # The direct test: a recent season-high share game, and our number after it.
    beats = {}
    for name, fn in (("1 game ago", lambda s: s and s["k"] == 1), ("2 games ago", lambda s: s and s["k"] == 2),
                     ("3 games ago", lambda s: s and s["k"] == 3), ("within 3", lambda s: bool(s)),
                     ("within 3, marked noise", lambda s: bool(s) and s["noise"]),
                     ("within 3, not noise", lambda s: bool(s) and not s["noise"]),
                     ("within 3, share 2x+ usual", lambda s: bool(s) and (s.get("ratio") or 0) >= 2)):
        beats[name] = beat_table(R.D, R.base, np.array([bool(fn(s)) for s in sp]), np)
        log(f"{name}: " + " | ".join(f"{p} n {c['flag'].get('n')} over {c['flag'].get('over')} (all {c['all'].get('over')}) "
                                     f"res {c['flag'].get('mean_res')} z50 {c['flag'].get('z_vs_50')}"
                                     for p, c in beats[name].items()))
    res["beats"] = beats
    OUT.write_text(json.dumps(X._clean(res), indent=1, default=str))
    print(P.registry_table(REG))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    register() if sys.argv[1:] == ["register"] else main()
