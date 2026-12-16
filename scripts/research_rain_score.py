"""Rain research: the measurement and scoring half (numpy). See scripts/research_rain.py."""
from __future__ import annotations

import csv
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import research_rain as R  # noqa: E402

os.environ.setdefault("SW_OUT", str(R.OUT))
import research_strong_wind as SW  # noqa: E402
import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE  # noqa: E402

T = R.T
BANDS = R.BANDS
LEAD = SW.LEAD


def catches() -> dict:
    """{(season, week, gsis): (targets, receptions)} for regular-season games."""
    out = {}
    for s in R.SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type", "REG") != "REG":
                    continue
                out[(s, int(r["week"]), r["player_id"])] = (float(r.get("targets") or 0), float(r.get("receptions") or 0))
    return out


def measure(log=print) -> dict:
    S = SW.load() if (SW.OUT / "measure.pkl").exists() else SW.measure(log)
    rows = E.augmented_rows(log)
    games, st = SW.games_by_team(), R.store()
    band, rain, k0, gid = [], np.full(len(rows), np.nan), np.full(len(rows), np.nan), []
    for i, r in enumerate(rows):
        g = games.get((r["season"], r["week"], r.get("team")))
        if g is None:
            band.append("unread")
            gid.append("")
            continue
        b = R.band_of_game(g, st)
        band.append(b)
        gid.append(g["game_id"])
        raw = st.get(g["game_id"])
        if b == "indoor":
            rain[i] = k0[i] = 0.0
        elif raw is not None and b != "unread":
            rain[i] = R.rate(raw)
            gr = R.game_rate(raw)
            k0[i] = np.nan if gr is None else gr
    ct = catches()
    tg, rc = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
    for i, key in enumerate(S["key"]):
        s, w, g = key.split("|", 2)
        v = ct.get((int(s), int(w), g))
        if v:
            tg[i], rc[i] = v
    S.update(band=np.array(band, dtype=object), rain=rain, rain_k0=k0, gid=np.array(gid), targets=tg, rec=rc)
    R.OUT.mkdir(parents=True, exist_ok=True)
    (R.OUT / "measure_rain.pkl").write_bytes(pickle.dumps(S))
    log(f"rows {len(rows)}; bands " + ", ".join(f"{b} {int((S['band'] == b).sum())}" for b in BANDS + ("unread",)))
    return S


def load() -> dict:
    return pickle.loads((R.OUT / "measure_rain.pkl").read_bytes())


# ------------------------------------------------------------------------------------------------ bands
WET = ("moderate", "heavy")
ANY = ("light", "moderate", "heavy")


def flag_table(S, k, y, x, weights=None) -> dict:
    """Per band: n, the mean of (y - x), and the leftover against dry outdoor games given x (OLS of y on x and
    band flags, SEs clustered by team-game); then pooled flags: any rain, moderate or heavy."""
    b = S["band"]
    k = k & (b != "unread") & ~np.isnan(y) & ~np.isnan(x)
    cl = S["cluster"][k]
    w = np.ones(k.sum()) if weights is None else np.sqrt(weights[k])
    out = {}

    def fit(groups):
        X = np.column_stack([np.ones(k.sum()), x[k]] + [np.isin(b[k], g).astype(float) for g in groups])
        co, se = SW.ols_cl(X * w[:, None], y[k] * w, cl)
        return [(float(co[2 + j]), float(co[2 + j] / se[2 + j]) if se[2 + j] > 0 else None) for j in range(len(groups))]
    flags = [x_ for x_ in BANDS if x_ != "none"]
    each = fit([(f,) for f in flags])
    for x_ in BANDS:
        m = k & (b == x_)
        out[x_] = {"n": int(m.sum())}
        if not m.any():
            continue
        ww = None if weights is None else weights[m]
        out[x_]["resid"] = float(np.average(y[m] - x[m], weights=ww))
        if x_ in flags:
            out[x_]["left"], out[x_]["z"] = each[flags.index(x_)]
    for name, grp, rest in (("any rain", ANY, [("indoor",), ("snow",)]), ("moderate+", WET, [("indoor",), ("light",), ("snow",)])):
        m = k & np.isin(b, grp)
        left, z = fit([grp] + rest)[0]
        out[name] = {"n": int(m.sum()), "left": left, "z": z,
                     "resid": float(np.average(y[m] - x[m], weights=None if weights is None else weights[m])) if m.any() else None}
    return out


def groups(S):
    base = S["graded"] & np.isin(S["season"], T) & ~np.isnan(S["served"])
    for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
        k = base & (S["pos"] == pos)
        yield f"{pos} all", k
        for n in LEAD[pos]:
            yield f"{pos} top {n}", SW.top_n(S, k, n)


COLS = BANDS + ("any rain", "moderate+")


def _cell(d, fmt="{:+.2f}"):
    if not d.get("n"):
        return "n 0"
    s = fmt.format(d["resid"]) if d.get("resid") is not None else ""
    if d.get("left") is not None:
        s += ("; " if "resid" in d and d is not None and "left" in d and s else "") + fmt.format(d["left"]) + \
             (f" (z {d['z']:+.1f})" if d.get("z") is not None else "")
    return s + f", n {d['n']}"


def bands(log=print) -> dict:
    S = load()
    res = {}
    log("| Group | " + " | ".join(COLS) + " |\n|---|" + "---|" * len(COLS))
    for name, k in groups(S):
        t = flag_table(S, k, S["actual"], S["served"])
        res[name] = t
        log(f"| {name} | " + " | ".join(_cell(t[c]) for c in COLS) + " |")
    b = S["band"]
    base = S["graded"] & np.isin(S["season"], T) & ~np.isnan(S["served"])
    log("\nrows by season, moderate+ / any rain / snow: " + "; ".join(
        f"{s}: {int((base & np.isin(b, WET) & (S['season'] == s)).sum())} / "
        f"{int((base & np.isin(b, ANY) & (S['season'] == s)).sum())} / {int((base & (b == 'snow') & (S['season'] == s)).sum())}"
        for s in T))
    log("\n| Group | over the number: dry outdoor | light | moderate+ | snow |\n|---|---|---|---|---|")
    for name, k in groups(S):
        kk = k & (b != "unread")
        f = lambda m: f"{100 * np.mean(S['actual'][kk & m] > S['served'][kk & m]):.0f}%" if (kk & m).any() else ""  # noqa: E731
        log(f"| {name} | {f(b == 'none')} | {f(b == 'light')} | {f(np.isin(b, WET))} | {f(b == 'snow')} |")
    (R.OUT / "bands.json").write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------------------------------------ catch rate
PRIOR_K = 20.0


def prior_rates(S) -> np.ndarray:
    """Each row's catch rate before this game: the player's earlier targets since 2020 (every game, played in any
    weather), shrunk to his position's rate by PRIOR_K targets."""
    ct = catches()
    by_p = {}
    for (s, w, g), (t, r) in ct.items():
        by_p.setdefault(g, []).append((s * 100 + w, t, r))
    for v in by_p.values():
        v.sort()
    pos_rate = {}
    for pos in ("RB", "WR", "TE"):
        m = (S["pos"] == pos) & (S["targets"] > 0)
        pos_rate[pos] = float(np.nansum(S["rec"][m]) / np.nansum(S["targets"][m]))
    out = np.full(len(S["key"]), np.nan)
    for i, key in enumerate(S["key"]):
        pos = S["pos"][i]
        if pos not in pos_rate or not (S["targets"][i] > 0):
            continue
        s, w, g = key.split("|", 2)
        o = int(s) * 100 + int(w)
        t = r = 0.0
        for oo, tt, rr in by_p.get(g, ()):
            if oo >= o:
                break
            t += tt
            r += rr
        out[i] = (r + PRIOR_K * pos_rate[pos]) / (t + PRIOR_K)
    return out


def catch(log=print) -> dict:
    S = load()
    prior = prior_rates(S)
    rate = np.where(S["targets"] > 0, S["rec"] / np.where(S["targets"] > 0, S["targets"], 1), np.nan)
    res = {}
    log("Catch rate (receptions / targets), target-weighted: the band's rate; then the rate minus the player's own "
        "earlier rate, against dry outdoor games (z, clustered by team-game); n = targets.\n")
    log("| Group | " + " | ".join(COLS) + " |\n|---|" + "---|" * len(COLS))
    base = np.isin(S["season"], T) & (S["targets"] > 0) & ~np.isnan(prior)
    sets = [(p, base & (S["pos"] == p)) for p in ("WR", "TE", "RB")] + [("WR+TE+RB", base & np.isin(S["pos"], ("WR", "TE", "RB")))]
    for name, k in sets:
        t = flag_table(S, k, rate, prior, weights=S["targets"])
        b = S["band"]
        for c in COLS:
            grp = ANY if c == "any rain" else WET if c == "moderate+" else (c,)
            m = k & np.isin(b, grp)
            t[c]["targets"] = int(np.nansum(S["targets"][m]))
            t[c]["rate"] = float(np.nansum(S["rec"][m]) / max(np.nansum(S["targets"][m]), 1))
        res[name] = t

        def cell(d):
            if not d.get("n"):
                return "n 0"
            s = f"{100 * d['rate']:.1f}%"
            if d.get("left") is not None:
                s += f"; {100 * d['left']:+.1f} pts (z {d['z']:+.1f})"
            return s + f", n {d['targets']}"
        log(f"| {name} | " + " | ".join(cell(t[c]) for c in COLS) + " |")
    # volume: targets and receptions against what the player averaged before (per game), skill rows that are graded
    (R.OUT / "catch.json").write_text(json.dumps(res, indent=1))
    return res


def forecast(log=print) -> dict:
    """Logged pre-kickoff forecasts (.cache/wx_forecasts.json) against the archive, for games both hold."""
    import game_wx as GW
    try:
        fl = json.loads(GW.FORECAST_LOG.read_text())
    except (OSError, ValueError):
        fl = {}
    st = R.store()
    pairs = []
    for gid, rec in sorted(fl.items()):
        raw = st.get(gid)
        if raw is None or rec.get("rain_mm") is None or rec.get("fetched", "") >= rec.get("kickoff", ""):
            continue
        from datetime import datetime
        lead = (datetime.strptime(rec["kickoff"], "%Y-%m-%dT%H:%M:%SZ") - datetime.strptime(rec["fetched"], "%Y-%m-%dT%H:%M:%SZ")).total_seconds() / 3600
        pairs.append({"game": gid, "lead_h": round(lead, 1), "forecast": float(rec["rain_mm"]), "archive_k0": raw["precip"][0],
                      "archive_rate": -1.0 if R.game_rate(raw) is None else round(R.game_rate(raw), 2)})
    n = len(pairs)
    f = np.array([p["forecast"] for p in pairs])
    a = np.array([p["archive_k0"] for p in pairs])
    g = np.array([p["archive_rate"] for p in pairs])
    out = {"n": n, "pairs": pairs}
    if n:
        fw, aw, gw = f >= R.TRACE, a >= R.TRACE, g >= R.TRACE
        out.update(forecast_wet=int(fw.sum()), archive_wet_k0=int(aw.sum()), both_k0=int((fw & aw).sum()),
                   game_wet=int(gw.sum()), both_game=int((fw & gw).sum()),
                   mae=float(np.mean(np.abs(f - a))), r=float(np.corrcoef(f, a)[0, 1]) if f.std() > 0 and a.std() > 0 else None,
                   forecast_mod=int((f >= R.LIGHT).sum()), game_mod=int((g >= R.LIGHT).sum()), both_mod=int(((f >= R.LIGHT) & (g >= R.LIGHT)).sum()))
    log(json.dumps({k: v for k, v in out.items() if k != "pairs"}, indent=1))
    for p in pairs:
        log(f"{p['game']}: lead {p['lead_h']} h, forecast {p['forecast']}, archive kickoff hour {p['archive_k0']}, game rate {p['archive_rate']}")
    (R.OUT / "forecast.json").write_text(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------------------------------------ primaries
MIN_EVENTS = 100            # earlier event rows at the position before a layer applies (else the number is unchanged)
CLIP = 0.30
SOUND = ("rain makes the ball harder to catch (catch rate 4 points lower in 1+ mm an hour, z -3.8) and the served "
         "number reads no rain; the forecast is known before kickoff")
EVENTS = {"rain": R.BANDS[2:5], "wet": WET, "wetsnow": WET + ("snow",), "snow": ("snow",)}
# idea -> [(variant, primary, position, form, event, spec)]; one primary per idea, registered before any is scored
IDEAS = {
    "RB rain layer": [
        ("rb_rain_prop", True, "RB", "prop", "rain",
         "served x (1 + g) on outdoor rows with 0.1+ mm in the kickoff hour (not snow); g = weighted median of "
         "points/served - 1 (weights served) on earlier such rows minus the same on earlier other rows, walk-forward, "
         f"0 until {MIN_EVENTS} earlier event rows, clipped +-{CLIP}"),
        ("rb_rain_step", False, "RB", "step", "rain", "served + d on the same rows; d = median residual on earlier "
                                                      "event rows minus on other rows"),
        ("rb_wet_prop", False, "RB", "prop", "wet", "rb_rain_prop on 1+ mm rows only")],
    "TE rain layer": [
        ("te_rain_prop", True, "TE", "prop", "rain", "as rb_rain_prop, TE"),
        ("te_wet_prop", False, "TE", "prop", "wet", "as rb_wet_prop, TE")],
    "WR rain layer": [
        ("wr_wet_prop", True, "WR", "prop", "wet", "as rb_rain_prop, WR, on rows with 1+ mm in the kickoff hour "
                                                   "(the catch-rate gap; heavy rain is the |z| 2 points gap)"),
        ("wr_rain_prop", False, "WR", "prop", "rain", "as rb_rain_prop, WR (0.1+ mm)"),
        ("wr_wetsnow_prop", False, "WR", "prop", "wetsnow", "wr_wet_prop with the snow rows added"),
        ("wr_wet_step", False, "WR", "step", "wet", "the step form on 1+ mm rows")],
    "QB rain step": [
        ("qb_rain", False, "QB", "base", "rain", "Base QB + om_rain (1 on 0.1+ mm rows), every week refitted; "
                                                 "diagnostic only (no QB band reaches |z| 2)")],
    "DEF rain step": [
        ("def_wet", False, "DEF", "base", "wet", "Base DEF + om_rain (1 on 1+ mm rows); diagnostic only (z 1.4)")],
    "K rain step": [
        ("k_rain", False, "K", "base", "rain", "Base K + om_rain (1 on 0.1+ mm rows); diagnostic only (snow is the "
                                               "only |z| 2 band, on 14 rows: too few for any form)")],
}


def register() -> None:
    reg = P.Registry(R.REG)
    for idea, vs in IDEAS.items():
        for name, primary, _pos, _form, _ev, spec in vs:
            reg.register(idea, name, spec, primary=primary)
    print(P.registry_table(R.REG))


def layer(S, pos, form, ev):
    """The served number with the walk-forward rain layer; (numbers, {season*100+week: parameter})."""
    k = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"]) & (S["band"] != "unread")
    out, par = S["served"].copy(), {}
    order = S["season"] * 100 + S["week"]
    for o in sorted(set(order[k].tolist())):
        g, n = SW.layer_params(S["served"], S["actual"], ev, k & (order < o), form)
        if n < MIN_EVENTS:
            continue
        rows = k & (order == o) & ev
        out[rows] = np.maximum(S["served"][rows] * (1 + g) if form == "prop" else S["served"][rows] + g, 0.0)
        par[int(o)] = round(g, 4)
    return out, par


def judge(S, reg, idea, name, a, b, pos, ev, log=print) -> dict:
    k = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(a) & ~np.isnan(b)
    ev = ev & (S["band"] != "unread")
    per, D = SW.per_season(S, a, b, k)
    per = {s: d for s, d in per.items() if d.get("n")}
    sub = C.compare(D, a, b, k & ev)
    v = P.verdict(per, subset=sub, sound=SOUND)
    lead = SW.top_n(S, k, LEAD[pos][0], number=a)
    res = {"pooled": v["pooled"], "wins_or_ties": v["wins_or_ties"],
           "seasons": {s: [d["pct"], d["z"]] for s, d in v["seasons"].items()},
           "event": sub, "event_lead": C.compare(D, a, b, k & ev & lead), "other": C.compare(D, a, b, k & ~ev),
           "path_unregistered": v["path"], "two_se": v["two_se"], "small_win": v["small_win"],
           "sound_fails": v["reasons"], "watch": v["watch"], "expected_realised": v["expected_realised"]}
    reg.record(idea, name, {"summary": f"{pos} {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; event "
                                       f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')} n {sub.get('n')}"})
    v = P.verdict(per, subset=sub, sound=SOUND, registry_entry=reg.entry(idea, name))
    res.update(adopt=v["adopt"], path=v["path"], registry=v["registry"])
    f = lambda c: f"{100 * (c.get('pct') or 0):+.2f}% (z {c.get('z')}, n {c.get('n')})"       # noqa: E731
    log(f"| {name} | {100 * (res['pooled']['pct'] or 0):+.3f}% (z {res['pooled']['z']}) | {res['wins_or_ties']}/"
        f"{len(per)} | " + " ".join(f"{100 * (d[0] or 0):+.2f}" for d in res["seasons"].values())
        + f" | z {res['seasons'].get(2026, [0, 0])[1]} | {f(sub)} | {f(res['event_lead'])} | {f(res['other'])} | "
        f"{res['path'] or ('fail' if not res['path_unregistered'] else 'diagnostic: ' + res['path_unregistered'])} |")
    return res


def score(log=print) -> dict:
    S = load()
    reg = P.Registry(R.REG)
    out, after = {}, {}
    log("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Rain rows | Rain lead rows | Other rows | Verdict |\n"
        "|---|---|---|---|---|---|---|---|---|")
    base_jobs = []
    for idea, vs in IDEAS.items():
        for name, _primary, pos, form, evn, _spec in vs:
            ev = np.isin(S["band"], EVENTS[evn])
            if form == "base":
                base_jobs.append((idea, name, pos, ev))
                continue
            b, par = layer(S, pos, form, ev)
            out[name] = judge(S, reg, idea, name, S["served"], b, pos, ev, log)
            out[name]["params"] = par
            k = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"]) & (S["band"] != "unread")
            out[name]["now"] = SW.layer_params(S["served"], S["actual"], ev, k, form)
            after[name] = (pos, ev, b)
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    assert D.n == len(S["actual"])
    cols = E.Cols(D)
    for idea, name, pos, ev in base_jobs:
        c2 = E.Cols.__new__(E.Cols)
        c2.D, c2.clean, c2.cache = cols.D, cols.clean, dict(cols.cache)
        c2.cache["om_rain"] = ev.astype(float)
        got = E.walk(D, c2, lambda p: OM.FEATURES[p] + ["om_rain"], positions=(pos,))
        out[name] = judge(S, reg, idea, name, S["base"], got, pos, ev, log)
        after[name] = (pos, ev, got)
    ctl = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=("QB", "K", "DEF"))
    m = np.isin(S["pos"], ("QB", "K", "DEF")) & ~np.isnan(ctl)
    out["control_max_abs"] = float(np.max(np.abs(ctl[m] - S["base"][m])))
    log(f"control (Base walked again) max |difference| {out['control_max_abs']}")
    log("\n| Variant | Group | Rows | Mean points - number, before -> after | Over the number, before -> after |\n|---|---|---|---|---|")
    for name, (pos, ev, new) in after.items():
        k0 = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"]) & ~np.isnan(new) & (S["band"] != "unread")
        old = S["served"]
        for label, k in [(f"{pos} all", k0)] + [(f"{pos} top {n}", SW.top_n(S, k0, n)) for n in LEAD[pos]]:
            m = k & ev
            if not m.any():
                continue
            out.setdefault("bias", {})[f"{name}|{label}"] = r = {
                "n": int(m.sum()), "mean": float(np.mean(S["actual"][m] - old[m])), "mean_after": float(np.mean(S["actual"][m] - new[m])),
                "over": float(np.mean(S["actual"][m] > old[m])), "over_after": float(np.mean(S["actual"][m] > new[m]))}
            log(f"| {name} | {label} | {r['n']} | {r['mean']:+.2f} -> {r['mean_after']:+.2f} | {100 * r['over']:.0f}% -> {100 * r['over_after']:.0f}% |")
    (R.OUT / "score.json").write_text(json.dumps(out, indent=1, default=str))
    return out
