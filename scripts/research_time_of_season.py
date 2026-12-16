"""Time of season research (offline; numpy). reports/research_time_of_season.md.

    PY scripts/research_time_of_season.py phase         # served residual by phase of the season, experience, team state
    PY scripts/research_time_of_season.py reliability   # a player's late-minus-early residual, season on season
    PY scripts/research_time_of_season.py register      # the ideas and their one primary each, before scoring
    PY scripts/research_time_of_season.py score         # the registered variants (protocol.Registry, protocol.verdict)
    PY scripts/research_time_of_season.py register-base # the Base-input forms of the DEF idea (after score, before score-base)
    PY scripts/research_time_of_season.py score-base    # ... scored: the Base walked with the flag as an input

Served numbers: research_strong_wind.measure's file (SW_OUT/measure.pkl: the Blend's shipped walk-forward series at
RB, WR and TE, the Base walk at QB, K and DEF; rolling origin 2021-26). Row facts (rookie, years in the league, the
team's playoff odds before the week) from the own_model rows cache, same order. Everything a variant reads is from
weeks before the row. Nothing here names a player; `check` prints one name's rows for the report only.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import protocol as P  # noqa: E402
import research_strong_wind as SW  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

T = SW.T
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
SKILL = ("QB", "RB", "WR", "TE")
LEAD = {"RB": 24, "WR": 36, "TE": 12, "QB": 12, "K": 12, "DEF": 12}
REG = ROOT / "reports" / "registry" / "research_time_of_season.jsonl"
EARLY, MID, LATE = (1, 4), (5, 12), (13, 17)          # the owner's three phases; Week 18 apart (rested starters)
OUT_P, IN_P = 0.02, 0.98                              # team playoff odds before the week: out of it / in
MIN_EVENTS = 100
SOUND = ("Roles and effort change through a season (rookies develop, teams out of the race or locked in change "
         "who plays), the week is known before kickoff, and the served number has no week-of-season term.")


def load() -> dict:
    S = SW.load()
    rows = json.loads(gzip.decompress((CACHE / "own_model_rows.json.gz").read_bytes()))["rows"]
    assert len(rows) == len(S["key"]) and all(
        k.startswith(f"{r['season']}|{r['week']}|") for r, k in zip(rows, S["key"])), "rows and served out of step"
    S["pid"] = np.array([k.split("|", 2)[2] if p not in ("DEF",) else f"DEF:{r.get('team')}"
                         for k, p, r in zip(S["key"], S["pos"], rows)])
    S["name"] = np.array([r.get("name") or "" for r in rows])
    S["rookie"] = np.array([r.get("om_rookie") == 1.0 for r in rows])
    S["yrs"] = np.array([r["om_yrs"] if r.get("om_yrs") is not None else np.nan for r in rows], float)
    S["pp"] = np.array([r["playoff_prob"] if r.get("playoff_prob") is not None else np.nan for r in rows], float)
    S["res"] = S["actual"] - S["served"]
    w = S["week"]
    S["phase"] = np.where(w <= EARLY[1], "early", np.where(w <= MID[1], "mid", np.where(w <= LATE[1], "late", "w18")))
    return S


def keep(S, pos) -> np.ndarray:
    return S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"])


def leftover(S, k, flags: dict) -> dict:
    """Points regressed on the number and the flags (SEs clustered by team-game): each flag's (coef, z, rows)."""
    names = [n for n, f in flags.items() if (k & f).sum() >= 20]
    X = np.column_stack([np.ones(k.sum()), S["served"][k]] + [flags[n][k].astype(float) for n in names])
    b, se = SW.ols_cl(X, S["actual"][k], S["cluster"][k])
    return {n: (float(b[2 + i]), float(b[2 + i] / se[2 + i]) if se[2 + i] > 0 else float("nan"), int((k & flags[n]).sum()))
            for i, n in enumerate(names)}


def cell(x) -> str:
    return "–" if x is None else f"{x[0]:+.2f} (z {x[1]:+.1f}), n {x[2]:,}"


def phase(log=print) -> dict:
    S = load()
    ph = S["phase"]
    out = {}
    log("### Residual by phase, against Weeks 5-12 given the number\n")
    log("| Group | Weeks 1-4 | Weeks 13-17 | Week 18 | Over the number: 1-4 / 5-12 / 13-17 | Slope a week (1-17) |\n|---|---|---|---|---|---|")
    for pos in POS:
        k = keep(S, pos)
        for label, kk in ((f"{pos} all", k), (f"{pos} top {LEAD[pos]}", k & SW.top_n(S, k, LEAD[pos]))):
            r = leftover(S, kk, {"early": ph == "early", "late": ph == "late", "w18": ph == "w18"})
            over = [np.mean(S["res"][kk & (ph == p)] > 0) for p in ("early", "mid", "late")]
            k17 = kk & (S["week"] <= 17)
            X = np.column_stack([np.ones(k17.sum()), S["served"][k17], S["week"][k17]])
            b, se = SW.ols_cl(X, S["actual"][k17], S["cluster"][k17])
            out[label] = r | {"over": over, "slope": (float(b[2]), float(b[2] / se[2]))}
            log(f"| {label} | {cell(r.get('early'))} | {cell(r.get('late'))} | {cell(r.get('w18'))} | "
                + " / ".join(f"{100 * o:.0f}%" for o in over) + f" | {b[2]:+.3f} (z {b[2] / se[2]:+.1f}) |")
    log("\n### By season: late (13-17) leftover against Weeks 5-12\n")
    log("| Group | " + " | ".join(str(s) for s in T) + " |\n|---|" + "---|" * len(T))
    for pos in POS:
        k = keep(S, pos)
        for label, kk in ((f"{pos} all", k), (f"{pos} top {LEAD[pos]}", k & SW.top_n(S, k, LEAD[pos]))):
            cs = []
            for s in T:
                ks = kk & (S["season"] == s)
                r = leftover(S, ks, {"early": ph == "early", "late": ph == "late", "w18": ph == "w18"}) if (ks & (ph == "late")).sum() >= 20 else {}
                cs.append(f"{r['late'][0]:+.2f} (z {r['late'][1]:+.1f})" if "late" in r else "–")
            log(f"| {label} | " + " | ".join(cs) + " |")
    log("\n### Experience: each group's own early and late leftover (against its own Weeks 5-12), and against veterans\n")
    log("| Group | Weeks 1-4 | Weeks 13-17 | Late, against veterans' late | Weeks 10-17 against 1-9 |\n|---|---|---|---|---|")
    for pos in SKILL:
        k = keep(S, pos) & ~np.isnan(S["yrs"]) & (ph != "w18")
        g = {"rookie": S["rookie"], "second year": ~S["rookie"] & (S["yrs"] == 1), "third year": S["yrs"] == 2,
             "veteran (4th year on)": S["yrs"] >= 3}
        allr = leftover(S, k, {"early": ph == "early", "late": ph == "late"} | {
            f"{n}|{p}": g[n] & (ph == p) for n in list(g)[:3] for p in ("early", "mid", "late")})
        for n, gm in g.items():
            for label, kk in ((f"{pos} {n}", k & gm), (f"{pos} {n}, top {LEAD[pos]}", k & gm & SW.top_n(S, keep(S, pos), LEAD[pos]))):
                r = leftover(S, kk, {"early": ph == "early", "late": ph == "late"})
                h = leftover(S, kk, {"h2": S["week"] >= 10})
                inter = None
                if "top" not in label and f"{n}|late" in allr and f"{n}|mid" in allr:
                    inter = allr[f"{n}|late"]
                out[label] = r | {"vs_vets_late": inter, "h2": h.get("h2")}
                log(f"| {label} | {cell(r.get('early'))} | {cell(r.get('late'))} | {cell(inter)} | {cell(h.get('h2'))} |")
    log("\n### Team state in Weeks 13-17 (playoff odds before the week), against teams still in the race\n")
    log(f"| Group | Out of it (odds under {OUT_P:.0%}) | In (odds over {IN_P:.0%}) | Week 18: out | Week 18: in |\n|---|---|---|---|---|")
    for pos in POS:
        k0 = keep(S, pos) & ~np.isnan(S["pp"])
        for label, kk in ((f"{pos} all", k0), (f"{pos} top {LEAD[pos]}", k0 & SW.top_n(S, keep(S, pos), LEAD[pos]))):
            r = leftover(S, kk & (ph == "late"), {"out": S["pp"] < OUT_P, "in": S["pp"] > IN_P})
            r18 = leftover(S, kk & (ph == "w18"), {"out": S["pp"] < OUT_P, "in": S["pp"] > IN_P}) if (kk & (ph == "w18")).sum() > 60 else {}
            out["state " + label] = {"late": r, "w18": r18}
            log(f"| {label} | {cell(r.get('out'))} | {cell(r.get('in'))} | {cell(r18.get('out'))} | {cell(r18.get('in'))} |")
    log("\n### Together: phase, experience and team state in one regression (skill positions)\n")
    log("| Position | Late | Rookie × late | Second year × late | Out, late | In, late | Rookie × early |\n|---|---|---|---|---|---|---|")
    for pos in SKILL:
        k = keep(S, pos) & ~np.isnan(S["yrs"]) & ~np.isnan(S["pp"]) & (ph != "w18")
        y2 = ~S["rookie"] & (S["yrs"] == 1)
        late = ph == "late"
        r = leftover(S, k, {"early": ph == "early", "late": late, "rookie": S["rookie"], "y2": y2,
                            "rookie_late": S["rookie"] & late, "y2_late": y2 & late, "out_late": late & (S["pp"] < OUT_P),
                            "in_late": late & (S["pp"] > IN_P), "rookie_early": S["rookie"] & (ph == "early")})
        out["joint " + pos] = r
        log(f"| {pos} | " + " | ".join(cell(r.get(n)) for n in ("late", "rookie_late", "y2_late", "out_late", "in_late", "rookie_early")) + " |")
    (SW.OUT / "tos_phase.json").write_text(json.dumps(out, default=str))
    return out


# ---------------------------------------------------------------------------
# A player's own late-minus-early residual, season on season
# ---------------------------------------------------------------------------
DEFS = {"late 13-18 minus 1-12": (lambda w: w >= 13, lambda w: w <= 12, 2, 4),
        "halves 10-18 minus 1-9": (lambda w: w >= 10, lambda w: w <= 9, 3, 3),
        "13-17 minus 1-4": (lambda w: (w >= 13) & (w <= 17), lambda w: w <= 4, 2, 2)}


def player_seasons(S, pos, name, seasons=None, rel=False) -> dict:
    """{(pid, season): (late mean residual - early mean residual, late games, early games, mean number)}; the
    position-season mean is taken out (the league-wide phase effect is section 1's)."""
    late_f, early_f, nl, ne = DEFS[name]
    k = keep(S, pos) if seasons is None else keep(S, pos) & np.isin(S["season"], seasons)
    res = S["res"] / np.maximum(S["served"], 3.0) if rel else S["res"]
    acc = {}
    for i in np.where(k)[0]:
        a = acc.setdefault((S["pid"][i], int(S["season"][i])), [[], [], []])
        w = S["week"][i]
        if late_f(w):
            a[0].append(res[i])
        elif early_f(w):
            a[1].append(res[i])
        a[2].append(S["served"][i])
    out = {key: (float(np.mean(a[0]) - np.mean(a[1])), len(a[0]), len(a[1]), float(np.mean(a[2])))
           for key, a in acc.items() if len(a[0]) >= nl and len(a[1]) >= ne}
    for s in {key[1] for key in out}:
        m = np.mean([v[0] for key, v in out.items() if key[1] == s])
        for key in [key for key in out if key[1] == s]:
            out[key] = (out[key][0] - m,) + out[key][1:]
    return out


def pairs(d: dict, prior="mean", lead_cut=None):
    """(this season's d, his earlier seasons' d, player) for every player-season with an earlier one."""
    x, y, who = [], [], []
    for (pid, s), v in sorted(d.items()):
        if lead_cut is not None and v[3] < lead_cut:
            continue
        prev = [d[(pid, t)][0] for t in range(2021, s) if (pid, t) in d] if prior == "mean" else (
            [d[(pid, s - 1)][0]] if (pid, s - 1) in d else [])
        if prev:
            x.append(float(np.mean(prev)))
            y.append(v[0])
            who.append(pid)
    return np.array(x), np.array(y), np.array(who)


def corr_ci(x, y, who, draws=2000, seed=7):
    """Pearson r and the regression slope of y on x, with a 95% interval from resampling players."""
    if len(x) < 20:
        return None
    r = float(np.corrcoef(x, y)[0, 1])
    slope = float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))
    rng = np.random.default_rng(seed)
    ids, inv = np.unique(who, return_inverse=True)
    idx = [np.where(inv == j)[0] for j in range(len(ids))]
    rs, ss = [], []
    for _ in range(draws):
        take = np.concatenate([idx[j] for j in rng.integers(0, len(ids), len(ids))])
        xx, yy = x[take], y[take]
        if np.std(xx) > 0 and np.std(yy) > 0:
            rs.append(np.corrcoef(xx, yy)[0, 1])
            ss.append(np.cov(xx, yy)[0, 1] / np.var(xx, ddof=1))
    return {"n": len(x), "players": len(ids), "r": r, "r_ci": [float(np.percentile(rs, 2.5)), float(np.percentile(rs, 97.5))],
            "slope": slope, "slope_ci": [float(np.percentile(ss, 2.5)), float(np.percentile(ss, 97.5))],
            "z": float(r / np.std(rs)) if np.std(rs) > 0 else None}


def reliability(log=print) -> dict:
    S = load()
    out = {}
    f = lambda c: "–" if c is None else (f"r {c['r']:+.3f} [{c['r_ci'][0]:+.2f}, {c['r_ci'][1]:+.2f}], z {c['z']:+.1f}; "  # noqa: E731
                                         f"slope {c['slope']:+.3f} [{c['slope_ci'][0]:+.2f}, {c['slope_ci'][1]:+.2f}]; n {c['n']} ({c['players']} players)")
    for name in DEFS:
        log(f"\n### {name}\n\n| Position | This season on the season before | This season on the mean of all earlier seasons | Lead players (top third by number), all earlier | As a share of the number, all earlier |\n|---|---|---|---|---|")
        for pos in POS:
            d = player_seasons(S, pos, name)
            cut = float(np.percentile([v[3] for v in d.values()], 66.7)) if d else None
            cells = [corr_ci(*pairs(d, "adjacent")), corr_ci(*pairs(d, "mean")), corr_ci(*pairs(d, "mean", cut)),
                     corr_ci(*pairs(player_seasons(S, pos, name, rel=True), "mean"))]
            out[f"{name}|{pos}"] = {"sd": float(np.std([v[0] for v in d.values()])), "player_seasons": len(d), "cells": cells}
            log(f"| {pos} (SD {out[f'{name}|{pos}']['sd']:.1f}, {len(d)} player-seasons) | " + " | ".join(f(c) for c in cells) + " |")
    (SW.OUT / "tos_reliability.json").write_text(json.dumps(out))
    return out


def check(substr: str, log=print) -> None:
    """One player's seasons, for the report only (never code): late-minus-early by definition."""
    S = load()
    m = np.array([substr.lower() in n.lower() for n in S["name"]])
    for pid in np.unique(S["pid"][m & S["graded"]]):
        pos = S["pos"][S["pid"] == pid][0]
        log(pid, S["name"][S["pid"] == pid][0], pos)
        for name in DEFS:
            d = player_seasons(S, pos, name)
            log("  ", name, {s: tuple(round(float(x), 2) for x in d[(pid, s)]) for s in T if (pid, s) in d})
        for s in T:
            k = keep(S, pos) & (S["pid"] == pid) & (S["season"] == s)
            if k.any():
                log("  ", s, {p: (round(float(S["res"][k & (S["phase"] == p)].mean()), 2), int((k & (S["phase"] == p)).sum()))
                              for p in ("early", "mid", "late") if (k & (S["phase"] == p)).any()})

# ---------------------------------------------------------------------------
# Registered variants: a walk-forward step on the served number
# ---------------------------------------------------------------------------
IDEAS = {
    "RB lead backs late": [
        ("rb_lead_late", True, "RB rows in Weeks 13-17 among the week's top 24 RB by served number: served + d; d = "
         "median residual on earlier such rows minus median residual on earlier top-24 rows of other weeks, "
         "walk-forward (rows before the row's week only), 0 until 100 earlier events."),
        ("rb_lead_late_prop", False, "The same rows, served x (1 + g); g = served-weighted median of points / served "
         "- 1 on earlier events minus the same on earlier other top-24 rows, clipped +-0.3."),
        ("rb_lead_late_w18", False, "rb_lead_late with Week 18 counted as late (13-18)."),
        ("rb_lead12_late", False, "rb_lead_late on the week's top 12."),
    ],
    "WR rookies late": [
        ("wr_rookie_late", True, "WR rookies (drafted this season) in Weeks 13-17: served + d; d = median residual on "
         "earlier rookie Week 13-17 rows minus median residual on every other earlier WR row, walk-forward, 0 until "
         "100 earlier events."),
        ("wr_rookie_h2", False, "wr_rookie_late with the event Weeks 10-17 (the matrix's rookie_late cut)."),
        ("wr_rookie_all", False, "Every rookie WR row, any week (is it the phase, or rookies all season?)."),
    ],
    "TE rookies second half": [
        ("te_rookie_h2", True, "TE rookies in Weeks 10-17: served + d, d as wr_rookie_late on TE rows. The cut was "
         "read off the phase table (Weeks 10-17 against 1-9), so a pass needs the season-end re-run."),
        ("te_rookie_late", False, "te_rookie_h2 with the event Weeks 13-17 (the registered phase)."),
    ],
    "DEF out of the race late": [
        ("def_out_late", True, "DEF in Weeks 13-17 whose team's playoff odds before the week are under 2%: served + "
         "d, d = median residual on earlier such rows minus median residual on other earlier DEF rows, 0 until 100 "
         "earlier events."),
    ],
    "Player's own late effect": [       # section 2 found no reliability (no |z| >= 2 on the named cell): no primary
        ("rb_player_late", False, "RB rows in Weeks 13-17 of a player with an earlier season's late-minus-early "
         "residual (13-18 minus 1-12, 2+ late and 4+ earlier games, position-season mean out): served + b x the mean "
         "of his earlier seasons' values; b = the slope of this-season on earlier-seasons values over player-seasons "
         "before the row's season, clipped to [0, 0.5], 0 under 30 pairs."),
        ("wr_player_late", False, "The same at WR."),
        ("te_player_late", False, "The same at TE."),
    ],
}
CLIP = 0.3


def register() -> None:
    reg = P.Registry(REG)
    for idea, vs in IDEAS.items():
        for name, primary, spec in vs:
            reg.register(idea, name, spec, primary=primary)
    print(P.registry_table(REG))


def step_layer(S, universe, event, form="step"):
    """served + the walk-forward step on event rows; (numbers, {season*100+week: step}). The step for a week reads
    only rows of earlier weeks: the events' median residual minus the other universe rows'."""
    out, par = S["served"].copy(), {}
    order = S["season"] * 100 + S["week"]
    ev = universe & event
    for o in sorted(set(order[ev].tolist())):
        past = universe & (order < o)
        d, n = SW.layer_params(S["served"], S["actual"], event, past, form)
        if n < MIN_EVENTS:
            continue
        rows = ev & (order == o)
        out[rows] = np.maximum(S["served"][rows] * (1 + d) if form == "prop" else S["served"][rows] + d, 0.0)
        par[int(o)] = round(d, 4)
    return out, par


def player_layer(S, pos):
    name = "late 13-18 minus 1-12"
    out, par = S["served"].copy(), {}
    k = keep(S, pos)
    ev = np.zeros(len(out), bool)
    for Y in T:
        d = player_seasons(S, pos, name, seasons=[t for t in T if t < Y])
        x, y, _ = pairs(d, "mean")
        b = float(np.clip(np.cov(x, y)[0, 1] / np.var(x, ddof=1), 0.0, 0.5)) if len(x) >= 30 else 0.0
        par[Y] = round(b, 4)
        prior = {}
        for (pid, s), v in d.items():
            prior.setdefault(pid, []).append(v[0])
        for i in np.where(k & (S["season"] == Y) & (S["phase"] == "late"))[0]:
            pv = prior.get(S["pid"][i])
            if pv:
                ev[i] = True
                out[i] = max(S["served"][i] + b * float(np.mean(pv)), 0.0)
    return out, par, ev


def variants(S) -> dict:
    """{variant: (idea, pos, numbers, event rows, parameters)}."""
    ph, wk = S["phase"], S["week"]
    out = {}
    k = keep(S, "RB")
    for name, n, late, form in (("rb_lead_late", 24, ph == "late", "step"), ("rb_lead_late_prop", 24, ph == "late", "prop"),
                                ("rb_lead_late_w18", 24, wk >= 13, "step"), ("rb_lead12_late", 12, ph == "late", "step")):
        u = k & SW.top_n(S, k, n)
        b, par = step_layer(S, u, late, form)
        out[name] = ("RB lead backs late", "RB", b, u & late, par)
    for pos, idea, vs in (("WR", "WR rookies late", (("wr_rookie_late", ph == "late"), ("wr_rookie_h2", (wk >= 10) & (wk <= 17)),
                                                     ("wr_rookie_all", wk > 0))),
                          ("TE", "TE rookies second half", (("te_rookie_h2", (wk >= 10) & (wk <= 17)), ("te_rookie_late", ph == "late")))):
        for name, when in vs:
            ev = S["rookie"] & when
            b, par = step_layer(S, keep(S, pos), ev)
            out[name] = (idea, pos, b, keep(S, pos) & ev, par)
    ev = (ph == "late") & (S["pp"] < OUT_P)
    b, par = step_layer(S, keep(S, "DEF"), ev)
    out["def_out_late"] = ("DEF out of the race late", "DEF", b, keep(S, "DEF") & ev, par)
    for pos in ("RB", "WR", "TE"):
        b, par, ev = player_layer(S, pos)
        out[f"{pos.lower()}_player_late"] = ("Player's own late effect", pos, b, ev, par)
    return out


def judge(S, reg, idea, name, pos, b, ev, log=print, a=None) -> dict:
    a = S["served"] if a is None else a
    k = keep(S, pos)
    D = SimpleNamespace(actual=S["actual"], cluster=S["cluster"])
    per = {s: C.compare(D, a, b, k & (S["season"] == s)) for s in T}
    per = {s: d for s, d in per.items() if d.get("n")}
    sub = C.compare(D, a, b, k & ev)
    lead = SW.top_n(S, k, LEAD[pos])
    cuts = {"lead": k & lead, "late": k & (S["phase"] == "late"), "late_lead": k & lead & (S["phase"] == "late"),
            "w15_17": k & (S["week"] >= 15) & (S["week"] <= 17), "event_lead": k & ev & lead}
    v = P.verdict(per, subset=sub, sound=SOUND)
    res = {"pooled": v["pooled"], "wins_or_ties": v["wins_or_ties"], "seasons": {s: [d["pct"], d["z"]] for s, d in v["seasons"].items()},
           "event": sub, "path_unregistered": v["path"], "two_se": v["two_se"], "small_win": v["small_win"],
           "sound_fails": v["reasons"], "watch": v["watch"], "expected_realised": v["expected_realised"]}
    res.update({n: C.compare(D, a, b, m) for n, m in cuts.items()})
    e = k & ev & (b != a)
    res["level"] = {"rows": int(e.sum()), "mean_before": float(np.mean(S["actual"][e] - a[e])) if e.any() else None,
                    "mean_after": float(np.mean(S["actual"][e] - b[e])) if e.any() else None,
                    "over_before": float(np.mean(S["actual"][e] > a[e])) if e.any() else None,
                    "over_after": float(np.mean(S["actual"][e] > b[e])) if e.any() else None}
    reg.record(idea, name, {"summary": f"{pos} {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; events "
                                       f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')} n {sub.get('n')}"})
    v = P.verdict(per, subset=sub, sound=SOUND, registry_entry=reg.entry(idea, name))
    res.update(adopt=v["adopt"], path=v["path"], registry=v["registry"])
    f = lambda c: f"{100 * (c.get('pct') or 0):+.2f}% (z {c.get('z')}, n {c.get('n')})"       # noqa: E731
    log(f"| {name} | {100 * (res['pooled']['pct'] or 0):+.3f}% (z {res['pooled']['z']}) | {res['wins_or_ties']}/{len(per)} | "
        + " ".join(f"{100 * (d[0] or 0):+.2f}" for d in res["seasons"].values())
        + f" | z {res['seasons'].get(2026, [0, None])[1]} | {f(sub)} | {f(res['event_lead'])} | {f(res['late'])} | "
        f"{f(res['late_lead'])} | {f(res['w15_17'])} | "
        f"{res['path'] or ('fail' if not res['path_unregistered'] else 'diagnostic: ' + res['path_unregistered'])} |")
    return res


def score(log=print) -> dict:
    S = load()
    reg = P.Registry(REG)
    out = {}
    log("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Event rows | Event rows, lead | Weeks 13-17 | Weeks 13-17, lead | "
        "Weeks 15-17 | Verdict |\n|---|---|---|---|---|---|---|---|---|---|---|")
    V = variants(S)
    for pos in POS:                                    # the no-change control scores exactly 0
        c = C.compare(SimpleNamespace(actual=S["actual"], cluster=S["cluster"]), S["served"], S["served"].copy(), keep(S, pos))
        assert c["gain"] == 0, (pos, c)
    for name, (idea, pos, b, ev, par) in V.items():
        out[name] = judge(S, reg, idea, name, pos, b, ev, log) | {"params": par}
    log("\n| Variant | Rows moved | Mean residual, before → after | Over the number, before → after | Step, first .. last |\n|---|---|---|---|---|")
    for name, r in out.items():
        lv, pv = r["level"], list(r["params"].values())
        if lv["rows"]:
            log(f"| {name} | {lv['rows']:,} | {lv['mean_before']:+.2f} → {lv['mean_after']:+.2f} | {100 * lv['over_before']:.0f}% → "
                f"{100 * lv['over_after']:.0f}% | {pv[0]:+.2f} .. {pv[-1]:+.2f} |")
        else:
            log(f"| {name} | 0 | – | – | {pv[:1]} .. {pv[-1:]} |")
    (SW.OUT / "tos_score.json").write_text(json.dumps(out, default=str))
    return out


BASE_IDEAS = {
    "DEF out of the race late": [       # registered after the served layer's result, before these were scored
        ("def_out_late_base", False, "Base input at DEF, every week refitted: om_out_late = 1 in Weeks 13-17 when the "
         "team's playoff odds before the week are under 2% (derived from the row's week and playoff_prob). The live "
         "form of def_out_late (a served layer needs the walk's residuals at build time)."),
        ("def_elim_late_base", False, "Base input at DEF: the stored elim_late (Week 13+, team eliminated by "
         "team_state: mathematically or odds under 0.5%)."),
    ],
}


def register_base() -> None:
    reg = P.Registry(REG)
    for idea, vs in BASE_IDEAS.items():
        for name, primary, spec in vs:
            reg.register(idea, name, spec, primary=primary)


def score_base(log=print) -> dict:
    import own_model as OM
    import own_model_eval as E
    S = load()
    reg = P.Registry(REG)
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    assert D.n == len(S["actual"])
    cols = E.Cols(D)
    ctl = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=("DEF",))
    m = (S["pos"] == "DEF") & ~np.isnan(ctl) & ~np.isnan(S["base"])
    out = {"control_max_abs": float(np.max(np.abs(ctl[m] - S["base"][m])))}
    log(f"control (Base walked again) max |difference| {out['control_max_abs']}")
    flag = {"def_out_late_base": ((S["phase"] == "late") & (S["pp"] < OUT_P)).astype(float),
            "def_elim_late_base": np.array([float(r.get("elim_late") or 0.0) for r in rows])}
    for name, _, _ in BASE_IDEAS["DEF out of the race late"]:
        c2 = E.Cols.__new__(E.Cols)
        c2.D, c2.clean, c2.cache = cols.D, cols.clean, dict(cols.cache)
        c2.cache["om_out_late"] = flag[name]
        got = E.walk(D, c2, lambda p: OM.FEATURES[p] + ["om_out_late"], positions=("DEF",))
        out[name] = judge(S, reg, "DEF out of the race late", name, "DEF", got, flag[name] > 0, log, a=ctl)
    (SW.OUT / "tos_score_base.json").write_text(json.dumps(out, default=str))
    return out


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "phase":
        phase()
    elif cmd == "reliability":
        reliability()
    elif cmd == "check":
        check(sys.argv[2])
    elif cmd == "register":
        register()
    elif cmd == "score":
        score()
    elif cmd == "register-base":
        register_base()
    elif cmd == "score-base":
        score_base()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
