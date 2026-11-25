"""Role prototypes under the rolling-origin protocol (offline; numpy; not in CI).

Each season 2021-2026 is predicted walk-forward with the role-window factors
recomputed under a variant, then compared with the champion on identical rows,
season by season, and judged by protocol.adopt.

  0. Rule 3 settings (model.role / _mark_noise): NOISE_WEIGHT (a noisy game's
     weight in the 4-game window: 0 = left out, as before) x RANK_RATIO (an
     absent teammate inflates a role only if his usual share is at least this x
     the player's; 0 = any core teammate, as before). Plus "stored": the
     training rows as packed (built before the RB carry-share noise change).
  a. "A split backfield so far this season should mean it continues."
     Season-to-date shares (this season's healthy games, noisy ones at
     NOISE_WEIGHT) instead of / blended with the last-4 window:
       std        season to date, equal weights
       blend a    a x season-to-date + (1 - a) x last-4
       hl h       every game this season, weight 0.5^(games back / h)
       +std       the last-4 factors kept, the season-to-date ones added beside them
     Until a player has 4 such games this season a variant equals the window.
  b. Players back from an absence (reports/own_gap.md: we under-rate them by
     ~1.35, Sleeper doesn't): back (played none of his team's latest game(s)
     this season, but earlier ones), games missed (cap 4), back x volume, back
     x Sleeper; and the season-to-date role only for returners.

Window factors recomputed exactly as matrix.week_rows builds them: vol
(model.Ctx.skill_week), xfp, recent, opp_x_imp, snap4, snap_x_imp. A variant
column = the stored value + (variant - reference), the reference being the
window recomputed under NOISE_WEIGHT 0, RANK_RATIO 0; other factors untouched.
A control (the champion's own columns) must score exactly 0 +- 0.

    python scripts/role_eval.py
Writes the "role", "rule3" and "returner" sections of reports/protocol.json.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import matrix as M  # noqa: E402
import model  # noqa: E402
import protocol as P  # noqa: E402
from model import SKILL, Ctx, total_points  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402

TARGETS = list(range(P.FIRST_SCORED, P.CURRENT + 1))
MIN_GAMES = 4
QUANTS = ("vol", "xfp", "recent", "opp_x_imp", "snap4", "snap_x_imp")
# Role rules as patches of model's settings; "rb<b>" also blends a back's carry and target
# shares with season to date, as model.role does for WR/TE targets (SEASON_SHARE_BLEND).
RULES = {"live": {},
         "nw0": {"NOISE_WEIGHT": 0.0}, "nw0.25": {"NOISE_WEIGHT": 0.25}, "nw1": {"NOISE_WEIGHT": 1.0},
         "rr0": {"RANK_RATIO": 0.0},
         "ssb0": {"SEASON_SHARE_BLEND": 0.0}, "ssb0.5": {"SEASON_SHARE_BLEND": 0.5}, "ssb1": {"SEASON_SHARE_BLEND": 1.0},
         "rb0.25": {"rb_blend": 0.25}, "rb0.5": {"rb_blend": 0.5}, "rb0.75": {"rb_blend": 0.75}, "rb1": {"rb_blend": 1.0}}
FAMILIES = {"rule3": ["nw0", "nw0.25", "nw1", "rr0"], "WR/TE season blend": ["ssb0", "ssb0.5", "ssb1"],
            "RB season blend": ["rb0.25", "rb0.5", "rb0.75", "rb1"]}
REF = LIVE_RULE = "live"         # model as merged: NOISE_WEIGHT 0.5, RANK_RATIO 0.9, SEASON_SHARE_BLEND 0.75
_ROLE = model.role


def rb_blend_role(b: float):
    """model.role, plus the WR/TE season-to-date blend applied to a back's shares."""
    def role(d, gsis, name, team, before=None, prev=None):
        r = _ROLE(d, gsis, name, team, before, prev)
        pos = next((g["row"].get("position") for g in r["games"] if g.get("row")), None)
        sg = [g for g in r["games"] if g["healthy"] and g["season"] == d.season]
        if pos != "RB" or not sg or b <= 0:
            return r
        sw = [model.NOISE_WEIGHT if g["noise"] else 1.0 for g in sg]
        tw = sum(sw) or 1
        cs = sum(w * g["carry_share"] for w, g in zip(sw, sg)) / tw
        ts = sum(w * g["share"] for w, g in zip(sw, sg)) / tw
        return dict(r, carry_share=(1 - b) * r["carry_share"] + b * cs, share=(1 - b) * r["share"] + b * ts)
    return role
SEASON_VARIANTS = {"std": ("blend", 1.0), "blend25": ("blend", 0.25), "blend50": ("blend", 0.5),
                   "blend75": ("blend", 0.75), "hl2": ("hl", 2.0), "hl4": ("hl", 4.0), "hl8": ("hl", 8.0)}


def _wmean(vals, wts):
    pairs = [(v, w) for v, w in zip(vals, wts) if v is not None]
    tw = sum(w for _, w in pairs)
    return sum(v * w for v, w in pairs) / tw if tw else None


def window_quants(U, ctx, prof, x, row, gsis, s) -> dict:
    """The role-window factors exactly as matrix.week_rows computes them."""
    win = prof["role"]["window"]
    uf = M.usage_form(U, prof, gsis, s, U.scoring)
    imp = row.get("implied") or 22.0
    return {"vol": x["exp_pts"], "xfp": M._window_mean(U.xfp.get(s, {}), gsis, win, s, U.xfp.get(s - 1)),
            "recent": prof["recent_pts"], "opp_x_imp": uf["opp_share"] * imp, "snap4": uf["snap4"],
            "snap_x_imp": uf["snap4"] * imp}


def season_quants(U, ctx, prof, x, row, gsis, s, cur: dict, w: int) -> dict:
    """{variant: quantities} from this season's healthy games (noisy ones at NOISE_WEIGHT)."""
    r = prof["role"]
    games = [g for g in r["games"] if g["healthy"] and g["season"] == s]
    if model.NOISE_WEIGHT <= 0:
        games = [g for g in games if not g["noise"]] or games
    if len(games) < MIN_GAMES:
        return {v: cur for v in SEASON_VARIANTS}
    nw = [model.NOISE_WEIGHT if (g["noise"] and model.NOISE_WEIGHT > 0) else 1.0 for g in games]
    proj = ctx.tm.project(prof["team"], w)
    T, Cc, mf = proj.get("tgt") or 0.0, proj.get("car") or 0.0, x.get("matchup", 1.0)
    xt = U.xfp.get(s, {})
    imp = row.get("implied") or 22.0

    def agg(wts):
        sh = _wmean([g["share"] for g in games], wts)
        cs = _wmean([g["carry_share"] for g in games], wts)
        o = sum(k * (g["targets"] + g["carries"]) for g, k in zip(games, wts))
        t = sum(k * (g["team_tgt"] + g["team_car"]) for g, k in zip(games, wts))
        sn = _wmean([g.get("snap") for g in games], wts)
        sn = model_snap(sn)
        return {"vol": cur["vol"] + (sh - r["share"]) * T * mf * prof["ppt"] + (cs - r["carry_share"]) * Cc * prof["ppc"],
                "xfp": _wmean([xt.get(f"{gsis}|{g['week']}") for g in games], wts),
                "recent": _wmean([total_points(g["row"], U.scoring, prof["pos"]) if g.get("row") else None
                                  for g in games], wts),
                "opp_x_imp": (o / t if t else 0.0) * imp, "snap4": sn, "snap_x_imp": sn * imp}

    std = agg(nw)
    out = {}
    for v, (kind, a) in SEASON_VARIANTS.items():
        if kind == "blend":
            out[v] = {q: (None if std[q] is None or cur[q] is None else a * std[q] + (1 - a) * cur[q]) for q in QUANTS}
        else:
            out[v] = agg([k * 0.5 ** (i / a) for i, k in enumerate(nw)])
    return out


def model_snap(v):
    return M.SNAP_DEFAULT if v is None else v


def back_flags(prof, s) -> tuple[float, float]:
    """Back from an absence: missed his team's latest game(s) this season, played earlier."""
    games = [g for g in prof["role"]["games"] if g["season"] == s]
    missed = 0
    for g in games:            # most recent first
        if g["played"]:
            break
        missed += 1
    back = missed >= 1 and any(g["played"] for g in games)
    return (1.0, float(min(missed, 4))) if back else (0.0, 0.0)


def features(D: C.Data, log=print) -> dict:
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, P.CURRENT, league)
    cols = [f"{q}|{k}" for k in list(RULES) + list(SEASON_VARIANTS) for q in QUANTS]
    arr = {c: np.full(D.n, np.nan) for c in cols}
    arr.update({"back": np.zeros(D.n), "missed": np.zeros(D.n), "n_season": np.zeros(D.n)})
    by_week = {}
    for i, r in enumerate(D.rows):
        if r["pos"] in SKILL:
            by_week.setdefault((r["season"], r["week"]), []).append(i)
    t = time.time()
    for rule, patch in RULES.items():
        attrs = {k: v for k, v in patch.items() if k != "rb_blend"}
        if "rb_blend" in patch:
            attrs["role"] = rb_blend_role(patch["rb_blend"])
        with mock.patch.multiple(model, **attrs) if attrs else mock.patch.object(model, "role", _ROLE):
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
                    if not g or g not in d.rows:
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
                    cur = window_quants(U, ctx, prof, x, r, g, s)
                    for q in QUANTS:
                        arr[f"{q}|{rule}"][i] = np.nan if cur[q] is None else cur[q]
                    if rule == LIVE_RULE:
                        for v, qs in season_quants(U, ctx, prof, x, r, g, s, cur, w).items():
                            for q in QUANTS:
                                arr[f"{q}|{v}"][i] = np.nan if qs[q] is None else qs[q]
                        arr["back"][i], arr["missed"][i] = back_flags(prof, s)
                        arr["n_season"][i] = sum(1 for gg in prof["role"]["games"] if gg["healthy"] and gg["season"] == s)
        log(f"features {rule}: {unmatched} unmatched ({time.time() - t:.0f}s)")
    return arr


def attach(D: C.Data, arr: dict) -> dict:
    """Variant columns into D.extra: stored + (variant - reference). Returns the check."""
    keys = list(RULES) + list(SEASON_VARIANTS)
    for q in QUANTS:
        own = D.col(q)
        ref = arr[f"{q}|{REF}"]
        D.extra[f"{q}|stored"] = own
        for k in keys:
            delta = arr[f"{q}|{k}"] - ref
            D.extra[f"{q}|{k}"] = np.where(np.isnan(delta), own, own + np.nan_to_num(delta))
    for k in ("back", "missed", "n_season"):
        D.extra[k] = np.nan_to_num(arr[k])
    live_vol = D.extra[f"vol|{LIVE_RULE}"]
    D.extra["back_x_vol"] = D.extra["back"] * live_vol
    D.extra["back_x_sleeper"] = D.extra["back"] * D.col("sleeper")
    sk = np.isin(D.pos, SKILL) & ~np.isnan(arr[f"vol|{REF}"]) & ~np.isnan(D.col("vol"))
    gap = np.abs(arr[f"vol|{REF}"][sk] - D.col("vol")[sk])
    return {"matched": int(sk.sum()), "skill_rows": int(np.isin(D.pos, SKILL).sum()),
            "vol_ref_vs_stored_median_abs": round(float(np.median(gap)), 4),
            "vol_ref_vs_stored_share_over_0.05": round(float((gap > 0.05).mean()), 3)}


def swap(key: str) -> dict:
    return {q: f"{q}|{key}" for q in QUANTS}


def run(D: C.Data, choice: dict, roll: dict, bases=("champion", "own"), log=print) -> dict:
    skill = ("RB", "WR", "TE")
    ret_sets = {"back, games missed": ["back", "missed"], "back x volume": ["back", "back_x_vol"],
                "back x Sleeper": ["back", "back_x_sleeper"],
                "all four": ["back", "missed", "back_x_vol", "back_x_sleeper"]}

    def models(base, key=None, extra=None):
        def per_season(s):
            def f(pos):
                if pos not in skill:
                    return None
                design = choice.get(pos, "all") if base == "champion" else base
                sw = swap(key or LIVE_RULE)
                ex = {"skill": list(extra or [])}
                if key == "+std":
                    sw = swap(LIVE_RULE)
                    ex = {"skill": [f"{q}|std" for q in QUANTS]}
                sp = C.design_fn(design, roll.get(s, {}), extra=ex, swap=sw)(pos)
                return None if sp[0] == "raw" else sp
            return {"m": f}
        return per_season

    def verdicts(preds, champ, families):
        res = {}
        for p in skill + ("SKILL",):
            pm = np.isin(D.pos, skill) if p == "SKILL" else (D.pos == p)
            m = D.graded & pm & ~np.isnan(champ)
            for v in preds.values():
                m &= ~np.isnan(v)
            out = {}
            for fam, names in families.items():
                tab = {}
                for v in names:
                    per = C.by_season(D, champ, preds[v], m, TARGETS)
                    tab[v] = P.adopt({Y: d for Y, d in per.items() if d.get("n")})
                # Rolling pick within the family: chosen on the seasons before Y, scored on Y.
                pick_pred, picks = champ.copy(), {}
                for Y in TARGETS:
                    sel = P.selection_seasons(Y, TARGETS)
                    gains = {v: np.mean([tab[v]["seasons"][x]["gain"] for x in sel if x in tab[v]["seasons"]])
                             for v in names} if sel else {}
                    picks[Y] = max(gains, key=gains.get) if gains and max(gains.values()) > 0 else None
                    if picks[Y]:
                        k = D.season == Y
                        pick_pred[k] = preds[picks[Y]][k]
                per = C.by_season(D, champ, pick_pred, m, TARGETS)
                tab["rolling pick"] = {**P.adopt({Y: d for Y, d in per.items() if d.get("n")}), "picks": picks}
                out[fam] = tab
            back = m & (D.extra["back"] == 1)
            bias = {}
            for Y in TARGETS + ["all"]:
                k = back & ((D.season == Y) if Y != "all" else np.isin(D.season, TARGETS))
                if k.sum() >= 10:
                    bias[Y] = {"n": int(k.sum()), "champion": round(float((D.actual[k] - champ[k]).mean()), 2),
                               "sleeper": round(float((D.actual[k] - D.raw("sleeper")[k]).mean()), 2),
                               **{v: round(float((D.actual[k] - preds[v][k]).mean()), 2)
                                  for v in preds if v.startswith("ret:")}}
            out["returner_bias"] = bias
            res[p] = out
        return res

    out = {}
    for base in bases:
        t = time.time()
        preds = {}
        for rule in RULES:
            preds[rule] = C.walk_seasons(D, models(base, rule), TARGETS)["m"]
        champ = preds[LIVE_RULE]
        for v in list(SEASON_VARIANTS) + ["+std"]:
            preds[v] = C.walk_seasons(D, models(base, v), TARGETS)["m"]
        for lab, ex in ret_sets.items():
            preds["ret: " + lab] = C.walk_seasons(D, models(base, None, ex), TARGETS)["m"]
        for v in ("std", "blend50"):
            preds["ret: role " + v] = np.where(D.extra["back"] == 1, preds[v], champ)
        log(f"walks {base} ({time.time() - t:.0f}s)")
        fam_live = {**FAMILIES,
                    "season role": list(SEASON_VARIANTS) + ["+std"],
                    "returner": [k for k in preds if k.startswith("ret:")]}
        res = verdicts(preds, champ, fam_live)
        again = C.walk_seasons(D, models(base, LIVE_RULE), TARGETS)["m"]   # the control: refitted from scratch
        ctrl = C.by_season(D, champ, again, D.graded & np.isin(D.pos, skill) & ~np.isnan(champ),
                           TARGETS)
        out[base] = {"vs_live": res,
                     "control": {Y: (d.get("gain"), d.get("se")) for Y, d in ctrl.items()}}
        if base == "champion":
            out["_preds"] = preds
    return out


def case(D: C.Data, preds: dict, name: str, season: int, weeks) -> list[dict]:
    out = []
    for i, r in enumerate(D.rows):
        if r.get("name") == name and r["season"] == season and r["week"] in weeks:
            out.append({"week": r["week"], "actual": r.get("actual"), "played": r.get("played"),
                        "sleeper": r.get("sleeper"), "vol_stored": r.get("vol"),
                        "vol_live_rule": round(float(D.extra[f"vol|{LIVE_RULE}"][i]), 2),
                        "vol_std": round(float(D.extra["vol|std"][i]), 2),
                        "recent": r.get("recent"), "back": D.extra["back"][i], "missed": D.extra["missed"][i],
                        "n_season": D.extra["n_season"][i],
                        **{k: (None if np.isnan(v[i]) else round(float(v[i]), 2)) for k, v in preds.items()}})
    return out


def main():
    import select_design as SD
    import select_factors as SF
    t = time.time()
    D = C.Data(C.load_rows(), C.opponents())
    path = C.CACHE / "role_eval_features_v3.npz"
    arr = None
    if path.exists():
        z = np.load(path)
        arr = {k: z[k] for k in z.files}
        if len(arr["back"]) != D.n:
            arr = None
    if arr is None:
        arr = features(D, log=lambda m: print(m, flush=True))
        np.savez_compressed(path, **{k.replace("|", "__"): v for k, v in arr.items()})
    arr = {k.replace("__", "|"): v for k, v in arr.items()}
    check = attach(D, arr)
    print("check", check, flush=True)
    choice, _ = M.load_selection()
    fsel = SF.load()
    roll = {**{s: {} for s in range(P.FIRST_SEASON, P.CURRENT + 1)}, **fsel["rolling"]}
    res = run(D, choice, roll, log=lambda m: print(m, flush=True))
    preds = res.pop("_preds")
    res["check"] = check
    res["choice"] = choice
    res["case_croskey_merritt"] = case(D, {k: preds[k] for k in (LIVE_RULE, "std", "blend50", "ret: back x volume",
                                                                  "ret: back, games missed", "ret: all four")},
                                       "Jacory Croskey-Merritt", 2026, range(2, 12))
    SD.save_section("role", res)
    summary(res)
    print(f"done ({time.time() - t:.0f}s)")


def summary(res: dict) -> None:
    for base in ("champion", "all", "own"):
        if base not in res:
            continue
        for kind in ("vs_live",):
            for p, fams in res[base][kind].items():
                for fam, tab in fams.items():
                    if fam == "returner_bias":
                        print(base, p, "returner bias", tab.get("all"))
                        continue
                    print(base, kind, p, fam, {v: (d["pooled"]["pct"], d["pooled"]["z"], d["wins_or_ties"],
                                                   "ADOPT" if d["adopt"] else "-") for v, d in tab.items()})
    print(json.dumps(res.get("case_croskey_merritt"), indent=0)[:4000])


if __name__ == "__main__":
    main()
