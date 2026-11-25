"""Role prototypes under the rolling-origin protocol (offline; numpy; not in CI).

Two of the owner's concerns about a player's role, tested on every season
2021-2026 walk-forward (scripts/protocol.py):

  a. "A split backfield so far this season should mean it continues."
     model.role() uses the last four healthy, clean games (weighted 4-3-2-1).
     Variants use this season's healthy, clean games (the same exclusions):
       std        season to date, equal weights
       blend a    a x season-to-date + (1 - a) x last-4
       hl h       every game this season, weight 0.5^(games back / h)
     Each recomputes the role-window factors that come from shares: the volume
     model (share x team targets x matchup x points per target, carry share x
     team carries x points per carry), opportunity share x implied points and
     expected points from usage (xfp). Until a player has 4 such games this
     season the variant equals the current window.
     "+std factors" keeps the current factors and adds the season-to-date ones
     beside them, so the ridge learns the blend.

  b. Players back from an absence (reports/own_gap.md: we under-rate them by
     ~1.35, Sleeper doesn't). Candidate factors: back (first game after missing
     his team's latest game(s)), games missed (capped at 4), back x volume, and
     back x Sleeper. And the role variants above restricted to returners.

Every variant is compared with the champion on identical rows, per season,
and judged by protocol.adopt. The control (the current window, recomputed
here) must score exactly 0 +- 0.

    python scripts/role_eval.py
Writes the "role" and "returner" sections of reports/protocol.json.
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import matrix as M  # noqa: E402
import protocol as P  # noqa: E402
from model import SKILL, Ctx  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402

TARGETS = list(range(P.FIRST_SCORED, P.CURRENT + 1))
MIN_GAMES = 4
# name -> (kind, parameter)
VARIANTS = {"std": ("blend", 1.0), "blend25": ("blend", 0.25), "blend50": ("blend", 0.5), "blend75": ("blend", 0.75),
            "hl2": ("hl", 2.0), "hl4": ("hl", 4.0), "hl8": ("hl", 8.0)}
SWAPPED = ("vol", "opp_x_imp", "xfp")


def _wmean(vals, wts):
    pairs = [(v, w) for v, w in zip(vals, wts) if v is not None]
    tw = sum(w for _, w in pairs)
    return sum(v * w for v, w in pairs) / tw if tw else None


def variant_features(ctx: Ctx, prof: dict, x: dict, row: dict, xfp_table: dict, gsis: str, w: int) -> dict:
    """{variant: {"vol":, "opp_x_imp":, "xfp":}} plus "returner" fields, for one row.
    The control ("l4") recomputes the board's own numbers from the same window."""
    r = prof["role"]
    s = ctx.cur.season
    games = r["games"]
    healthy = [g for g in games if g["healthy"] and g["season"] == s]
    clean = [g for g in healthy if not g["noise"]] or healthy
    proj = ctx.tm.project(prof["team"], w)
    T, Cc = proj.get("tgt") or 0.0, proj.get("car") or 0.0
    mf = x.get("matchup", 1.0)
    cur_share, cur_c = r["share"], r["carry_share"]
    win = r["window"]
    cur_opp = sum(g["targets"] + g["carries"] for g in win)
    cur_team = sum(g["team_tgt"] + g["team_car"] for g in win)
    cur_os = cur_opp / cur_team if cur_team else 0.0
    xfp_cur = row.get("xfp")

    def build(share, cshare, os_, xf):
        vol = x["exp_pts"] + (share - cur_share) * T * mf * prof["ppt"] + (cshare - cur_c) * Cc * prof["ppc"]
        oxi = row.get("opp_x_imp") if (row.get("opp_x_imp") is not None and cur_os) else None
        oxi = (row["opp_x_imp"] * os_ / cur_os) if oxi is not None else os_ * (row.get("implied") or 22.0)
        return {"vol": vol, "opp_x_imp": oxi, "xfp": xf if xf is not None else xfp_cur}

    out = {"l4": build(cur_share, cur_c, cur_os, xfp_cur), "_n_season": len(clean),
           "_check_vol": x["exp_pts"]}
    xf_games = [xfp_table.get(f"{gsis}|{g['week']}") for g in clean]

    def agg(wts):
        sh = _wmean([g["share"] for g in clean], wts)
        cs = _wmean([g["carry_share"] for g in clean], wts)
        o = sum(wt * (g["targets"] + g["carries"]) for g, wt in zip(clean, wts))
        t = sum(wt * (g["team_tgt"] + g["team_car"]) for g, wt in zip(clean, wts))
        return sh, cs, (o / t if t else 0.0), _wmean(xf_games, wts)

    std = agg([1.0] * len(clean)) if clean else None
    for name, (kind, a) in VARIANTS.items():
        if len(clean) < MIN_GAMES:
            out[name] = out["l4"]
            continue
        if kind == "blend":
            sh, cs, os_, xf = std
            xf = None if xf is None or xfp_cur is None else a * xf + (1 - a) * xfp_cur
            out[name] = build(a * sh + (1 - a) * cur_share, a * cs + (1 - a) * cur_c, a * os_ + (1 - a) * cur_os, xf)
        else:
            wts = [0.5 ** (k / a) for k in range(len(clean))]
            out[name] = build(*agg(wts))
    # Back from an absence: he missed his team's latest game(s) this season.
    played = [g for g in games if g["season"] == s]
    missed = 0
    for g in played:          # most recent first
        if g["played"]:
            break
        missed += 1
    has_before = any(g["played"] for g in played)
    out["_back"] = 1.0 if (missed >= 1 and has_before) else 0.0
    out["_missed"] = float(min(missed, 4)) if out["_back"] else 0.0
    return out


def features(D: C.Data, log=print) -> dict:
    """Arrays over D's rows (NaN / control values outside skill rows)."""
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, P.CURRENT, league)
    names = ["l4"] + list(VARIANTS)
    arr = {f"{q}_{v}": np.array([np.nan] * D.n) for v in names for q in SWAPPED}
    arr.update({"back": np.zeros(D.n), "missed": np.zeros(D.n), "n_season": np.zeros(D.n),
                "check_vol": np.full(D.n, np.nan)})
    by_week = {}
    for i, r in enumerate(D.rows):
        if r["pos"] in SKILL:
            by_week.setdefault((r["season"], r["week"]), []).append(i)
    t = time.time()
    unmatched = 0
    for (s, w), idx in sorted(by_week.items()):
        ctx = Ctx(U.inputs(s, w), cache=U.cache)
        d = ctx.cur
        index = {}
        for g, by_wk in d.rows.items():
            last = by_wk[max(by_wk)]
            index[(last["player_display_name"], last["team"])] = g
        for i in idx:
            r = D.rows[i]
            g = r.get("gsis") or index.get((r.get("name"), r["team"]))
            if not g:
                unmatched += 1
                continue
            last = d.rows[g][max(d.rows[g])]
            sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": last["player_display_name"],
                  "position": last["position"], "team": last["team"]}
            prof = ctx.profile("gsis:" + g, sp)
            if not prof or not prof["role"]["window"]:
                unmatched += 1
                continue
            x = ctx.skill_week(prof, w)
            if not x or "matchup" not in x:
                unmatched += 1
                continue
            v = variant_features(ctx, prof, x, r, U.xfp.get(s, {}), g, w)
            for name in names:
                for q in SWAPPED:
                    val = v[name][q]
                    arr[f"{q}_{name}"][i] = np.nan if val is None else val
            arr["back"][i], arr["missed"][i], arr["n_season"][i] = v["_back"], v["_missed"], v["_n_season"]
            arr["check_vol"][i] = v["_check_vol"]
        if w == 2:
            log(f"features {s} ({time.time() - t:.0f}s)")
    log(f"features done: {unmatched} skill rows unmatched ({time.time() - t:.0f}s)")
    return arr


def attach(D: C.Data, arr: dict) -> None:
    """Variant columns into D.extra, as the row's stored value plus the variant's
    change from the recomputed current window. Rows the recomputation couldn't
    match, or with too few games, keep the stored value, so the control ("l4")
    equals the champion exactly."""
    for q in SWAPPED:
        own = D.col(q)
        ctrl = arr[f"{q}_l4"]
        for v in ["l4"] + list(VARIANTS):
            delta = arr[f"{q}_{v}"] - ctrl
            D.extra[f"{q}_{v}"] = np.where(np.isnan(delta), own, own + np.nan_to_num(delta))
        D.extra[f"{q}_l4"] = own
    for k in ("back", "missed", "n_season"):
        D.extra[k] = np.nan_to_num(arr[k])
    back = D.extra["back"]
    D.extra["back_x_vol"] = back * D.col("vol")
    D.extra["back_x_sleeper"] = back * D.col("sleeper")


def swap_for(variant: str) -> dict:
    return {q: f"{q}_{variant}" for q in SWAPPED}


def run(D: C.Data, choice: dict, roll: dict, log=print) -> dict:
    """Role variants and returner factors vs the champion, per position, per season."""
    skill = ("RB", "WR", "TE")
    bases = {"champion": None, "all": "all", "own": "own"}
    res = {"role": {}, "returner": {}}
    variants = ["l4"] + list(VARIANTS) + ["+std factors"]
    ret_sets = {"back, games missed": ["back", "missed"], "back x volume": ["back", "back_x_vol"],
                "back x Sleeper": ["back", "back_x_sleeper"], "all four": ["back", "missed", "back_x_vol", "back_x_sleeper"]}

    def fn_for(base_design, variant=None, extra=None):
        def models(s):
            def f(pos):
                if pos not in skill:
                    return None
                design = base_design or choice.get(pos, "all")
                if variant == "+std factors":
                    sp = C.design_fn(design, roll.get(s, {}), extra={"skill": [f"{q}_std" for q in SWAPPED]})(pos)
                elif variant:
                    sp = C.design_fn(design, roll.get(s, {}), swap=swap_for(variant))(pos)
                else:
                    sp = C.design_fn(design, roll.get(s, {}), extra={"skill": extra or []})(pos)
                return sp if sp[0] != "raw" else None
            return {"m": f}
        return models

    for bname, bdesign in bases.items():
        t = time.time()
        champ = C.walk_seasons(D, fn_for(bdesign, "l4"), TARGETS)["m"]
        plain = C.walk_seasons(D, fn_for(bdesign), TARGETS)["m"]
        ctrl_gap = float(np.nanmax(np.abs(champ - plain))) if np.any(~np.isnan(champ)) else None
        preds = {"l4": champ}
        for v in variants[1:]:
            preds[v] = C.walk_seasons(D, fn_for(bdesign, v), TARGETS)["m"]
        for lab, ex in ret_sets.items():
            preds["ret: " + lab] = C.walk_seasons(D, fn_for(bdesign, extra=ex), TARGETS)["m"]
        for v in ("std", "blend50", "hl4"):   # a role variant only for players back from an absence
            preds["ret: role " + v] = np.where(D.extra["back"] == 1, preds[v], champ)
        log(f"role walks {bname} ({time.time() - t:.0f}s), control max |diff| {ctrl_gap}")
        # Rolling choice of the variant: chosen on seasons before Y, scored on Y.
        for p in skill + ("SKILL",):
            pm = np.isin(D.pos, skill) if p == "SKILL" else (D.pos == p)
            m = D.graded & pm & ~np.isnan(champ)
            for k in preds:
                m &= ~np.isnan(preds[k])
            table = {}
            for v, pr in preds.items():
                per = C.by_season(D, champ, pr, m, TARGETS)
                table[v] = P.adopt({Y: d for Y, d in per.items() if d.get("n")})
            # Rolling: for each Y the role variant with the best pooled gain on seasons before Y.
            roll_pred = champ.copy()
            picks = {}
            for Y in TARGETS:
                sel = P.selection_seasons(Y, TARGETS)
                if not sel:
                    picks[Y] = "l4"
                    continue
                pool = {v: float(np.mean([table[v]["seasons"][x]["gain"] for x in sel if x in table[v]["seasons"]]))
                        for v in variants}
                picks[Y] = max(pool, key=pool.get) if max(pool.values()) > 0 else "l4"
                k = D.season == Y
                roll_pred[k] = preds[picks[Y]][k]
            per = C.by_season(D, champ, roll_pred, m, TARGETS)
            table["rolling pick"] = {**P.adopt({Y: d for Y, d in per.items() if d.get("n")}), "picks": picks}
            res["role"][f"{bname}|{p}"] = {v: table[v] for v in variants + ["rolling pick"]}
            res["returner"][f"{bname}|{p}"] = {v: table[v] for v in table if v.startswith("ret: ")}
            # Bias on returners: actual - prediction (+ = under-rated), champion and Sleeper.
            back = m & (D.extra["back"] == 1)
            bias = {}
            for Y in TARGETS:
                k = back & (D.season == Y)
                if k.sum() >= 10:
                    bias[Y] = {"n": int(k.sum()), "champion": round(float((D.actual[k] - champ[k]).mean()), 2),
                               "sleeper": round(float((D.actual[k] - D.raw("sleeper")[k]).mean()), 2),
                               "back_x_vol": round(float((D.actual[k] - preds["ret: back x volume"][k]).mean()), 2)}
            k = back & np.isin(D.season, TARGETS)
            bias["all"] = {"n": int(k.sum()), "champion": round(float((D.actual[k] - champ[k]).mean()), 2),
                           "sleeper": round(float((D.actual[k] - D.raw("sleeper")[k]).mean()), 2)}
            res["returner"][f"{bname}|{p}"]["bias"] = bias
        res.setdefault("control_max_abs_diff", {})[bname] = ctrl_gap
        if bname == "champion":
            res["_preds"] = preds
    return res


def case(D: C.Data, preds: dict, name: str, season: int, weeks) -> list[dict]:
    out = []
    for i, r in enumerate(D.rows):
        if r.get("name") == name and r["season"] == season and r["week"] in weeks:
            out.append({"week": r["week"], "actual": r.get("actual"), "sleeper": r.get("sleeper"), "vol": r.get("vol"),
                        "recent": r.get("recent"), "xfp": r.get("xfp"), "back": D.extra["back"][i],
                        "missed": D.extra["missed"][i], "n_season": D.extra["n_season"][i],
                        "vol_std": D.extra["vol_std"][i],
                        **{k: (None if np.isnan(v[i]) else round(float(v[i]), 2)) for k, v in preds.items()}})
    return out


def main():
    import select_factors as SF
    t = time.time()
    D = C.Data(C.load_rows(), C.opponents())
    cache = C.CACHE / "role_eval_features.npz"
    if cache.exists():
        z = np.load(cache)
        arr = {k: z[k] for k in z.files}
        if len(next(iter(arr.values()))) != D.n:
            arr = None
    else:
        arr = None
    if arr is None:
        arr = features(D, log=lambda m: print(m, flush=True))
        np.savez_compressed(cache, **arr)
    sk = np.isin(D.pos, SKILL) & ~np.isnan(arr["check_vol"]) & ~np.isnan(D.col("vol"))
    gap = np.abs(arr["check_vol"][sk] - D.col("vol")[sk])
    print(f"volume recomputation vs stored: median |diff| {np.median(gap):.4f}, 95th pct {np.percentile(gap, 95):.4f}, "
          f"matched {sk.sum()} of {np.isin(D.pos, SKILL).sum()}", flush=True)
    attach(D, arr)
    choice, _ = M.load_selection()
    fsel = SF.load()
    roll = {**{s: {} for s in range(P.FIRST_SEASON, P.CURRENT + 1)}, **fsel["rolling"]}
    res = run(D, choice, roll, log=lambda m: print(m, flush=True))
    preds = res.pop("_preds")
    res["check"] = {"vol_recompute_median_abs": round(float(np.median(gap)), 4),
                    "vol_recompute_p95_abs": round(float(np.percentile(gap, 95)), 4), "matched": int(sk.sum()),
                    "skill_rows": int(np.isin(D.pos, SKILL).sum())}
    res["case_croskey_merritt"] = case(D, {k: preds[k] for k in ("l4", "std", "blend50", "ret: back x volume",
                                                                  "ret: back, games missed")},
                                       "Jacory Croskey-Merritt", 2026, range(2, 12))
    res["choice"] = choice
    import select_design as SD
    SD.save_section("role", {k: v for k, v in res.items() if k != "returner"})
    SD.save_section("returner", res["returner"])
    for key, tab in res["role"].items():
        print(key, {v: (d["pooled"]["pct"], d["pooled"]["z"], d["wins_or_ties"], d["adopt"]) for v, d in tab.items()})
    for key, tab in res["returner"].items():
        print(key, {v: (d["pooled"]["pct"], d["pooled"]["z"], d["wins_or_ties"], d["adopt"]) for v, d in tab.items()
                    if v != "bias"}, tab["bias"].get("all"))
    print(json.dumps(res["case_croskey_merritt"], indent=1))
    print(f"done ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
