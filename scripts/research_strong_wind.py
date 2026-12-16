"""Strong wind research (offline; numpy). reports/research_strong_wind.md.

    PY scripts/research_strong_wind.py measure     # the served numbers and the filled wind, saved to SW_OUT
    PY scripts/research_strong_wind.py bands       # residual by wind band, each position and its lead group
    PY scripts/research_strong_wind.py register    # the ideas and their one primary each, before scoring
    PY scripts/research_strong_wind.py score       # the registered primaries (protocol.Registry, protocol.verdict)

Served numbers, rolling origin 2021-26: the Blend's shipped walk-forward series at RB, WR and TE (SW_WF, a
blend-train checkout's wf/ and bakeoff/champ.json.gz, read only: shifted, rank member where served, leaned to the
Base as blend_model.lean_weight_for), the Base walk (own_model_eval.walk) at QB, K and DEF. Wind: the filled
history, features.game_weather(game, live=False): dome/closed roof, the schedule's as-played value, else the
Open-Meteo archive fill; an open retractable roof still on the default is left out of the bands.
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blend_model as BM  # noqa: E402
import calibrate as C  # noqa: E402
import features as F  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = Path(os.environ.get("SW_OUT") or ROOT / ".windwork")
WF = Path(os.environ.get("SW_WF") or ROOT.parent / "rzbt")
T = list(range(2021, 2027))
BLEND_POS = ("RB", "WR", "TE")
ALT = {"WR": "E4", "TE": "E6", "RB": "E3"}
SHIFT_MIN_ROWS = 200
LEAD = {"RB": (24, 12), "WR": (36, 12), "TE": (12,), "QB": (12,), "K": (12,), "DEF": (12,)}
BANDS = ("indoor", "0-10", "10-15", "15-20", "20+")
REG = ROOT / "reports" / "registry" / "research_strong_wind.jsonl"


def games_by_team() -> dict:
    out = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG":
                continue
            s, w = int(g["season"]), int(g["week"])
            out[(s, w, g["home_team"])] = g
            out[(s, w, g["away_team"])] = g
    return out


def shift(p, y, season, week, k, min_rows=SHIFT_MIN_ROWS):
    """champcheck.shift: each week + the median residual of every earlier graded target-season row, floored at 0."""
    out = p.copy()
    res = y - p
    order = season * 100 + week
    for o in sorted(set(order[k].tolist())):
        rows = (order == o) & ~np.isnan(p)
        past = k & (order < o)
        if past.sum() > min_rows:
            out[rows] = np.maximum(p[rows] + float(np.median(res[past])), 0.0)
    return out


def measure(log=print) -> dict:
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    base = E.walk(D, cols, lambda p: OM.FEATURES[p])
    log("Base walked")
    ids = E.sleeper_to_gsis()
    gid = [r.get("gsis") or ids.get(r.get("sleeper_id") or "") for r in rows]
    key = [f"{r['season']}|{r['week']}|{g}" for r, g in zip(rows, gid)]
    served = np.full(D.n, np.nan)
    champ = np.full(D.n, np.nan)
    unleaned = np.full(D.n, np.nan)
    cst = json.loads(gzip.decompress((WF / "bakeoff" / "champ.json.gz").read_bytes()))["preds"]
    for pos in BLEND_POS:
        st = json.loads(gzip.decompress((WF / "wf" / f"{pos}.json.gz").read_bytes()))["series"]
        m = D.pos == pos
        get = lambda n: np.array([st[n].get(k, np.nan) if mm else np.nan for k, mm in zip(key, m)], float)  # noqa: E731
        alt, r3 = get(ALT[pos]), get("R3")
        has = np.array([mm and (k in st["R3m"]) for k, mm in zip(key, m)], bool)
        if pos in ("RB", "WR"):     # the freshness gate (own_model.rank_fresh): WR in training, RB in the live build
            has &= np.array([bool(OM.rank_fresh(r)) for r in cols.clean], bool)
        k = D.graded & np.isin(D.season, T) & m
        ship = np.where(has, shift(r3, D.actual, D.season, D.week, k & ~np.isnan(r3)),
                        shift(alt, D.actual, D.season, D.week, k & ~np.isnan(alt)))
        ch = np.array([(st.get("champ", {}).get(kk) if "champ" in st else None) for kk in key], dtype=object)
        ch = np.array([c if c is not None else (cst.get(kk) or [np.nan])[0] for c, kk in zip(ch, key)], float)
        for i in np.where(m & ~np.isnan(ship))[0]:
            r = rows[i]
            w = BM.lean_weight_for(r.get("implied"), pos, r)
            c = None if np.isnan(ch[i]) else float(ch[i])
            served[i] = BM.lean(float(ship[i]), None, c, None, w)[0]
        unleaned[m], champ[m] = ship[m], ch[m]
        kk = k & ~np.isnan(served) & ~np.isnan(base)
        log(f"{pos}: served rows {int(kk.sum())}, rank member on {int((has & kk).sum())}, MAE served "
            f"{np.mean(np.abs(D.actual[kk] - served[kk])):.4f} store champ {np.mean(np.abs(D.actual[kk] - champ[kk])):.4f}"
            f" Base walk {np.mean(np.abs(D.actual[kk] - base[kk])):.4f}")
    for pos in ("QB", "K", "DEF"):
        served[D.pos == pos] = base[D.pos == pos]
    games = games_by_team()
    wind = np.full(D.n, np.nan)
    outdoor = np.zeros(D.n, bool)
    src = []
    memo = {}
    for i, r in enumerate(rows):
        k3 = (r["season"], r["week"], r.get("team"))
        if k3 not in memo:
            g = games.get(k3)
            if g is None:
                memo[k3] = None
            else:
                wx = F.game_weather(g, False)
                memo[k3] = (wx["wind"], g.get("roof") not in ("dome", "closed"), wx.get("source") or "",
                            bool(wx.get("wind_missing")))
        f = memo[k3]
        if f is None:
            src.append("none")
            continue
        wind[i], outdoor[i] = f[0], f[1]
        src.append("default" if f[3] else f[2])
    S = {"season": D.season, "week": D.week, "pos": D.pos, "actual": D.actual, "graded": D.graded,
         "cluster": D.cluster, "base": base, "served": served, "unleaned": unleaned, "champ": champ, "wind": wind,
         "outdoor": outdoor, "src": np.array(src), "row_wind": np.array([float(r.get("wind") or 0.0) for r in rows]),
         "implied": np.array([r["implied"] if r.get("implied") is not None else np.nan for r in rows], float),
         "key": np.array(key)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "measure.pkl").write_bytes(pickle.dumps(S))
    return S


def load() -> dict:
    return pickle.loads((OUT / "measure.pkl").read_bytes())


def band_of(S) -> np.ndarray:
    w, o = S["wind"], S["outdoor"]
    b = np.where(~o, "indoor", np.where(w <= 10, "0-10", np.where(w < 15, "10-15", np.where(w < 20, "15-20", "20+"))))
    b = b.astype(object)
    b[np.isnan(w) | (S["src"] == "default") | (S["src"] == "none")] = "unread"
    return b


def top_n(S, k, n, number=None) -> np.ndarray:
    p = S["served"] if number is None else number
    out = np.zeros(len(p), bool)
    order = S["season"] * 100 + S["week"]
    for o in np.unique(order[k]):
        r = np.where(k & (order == o))[0]
        r = r[np.lexsort((S["key"][r], -p[r]))]       # ties on the stable key
        out[r[:n]] = True
    return out


def ols_cl(X, y, cl):
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    sc = np.zeros((G, X.shape[1]))
    np.add.at(sc, inv, X * e[:, None])
    B = np.linalg.pinv(X.T @ X)
    V = B @ (sc.T @ sc) @ B * G / max(G - 1, 1)
    return b, np.sqrt(np.maximum(np.diag(V), 0))


def mean_cl(x, cl):
    b, s = ols_cl(np.ones((len(x), 1)), x, cl)
    return float(b[0]), float(b[0] / s[0]) if s[0] > 0 else float("nan")


def band_table(S, k) -> dict:
    """Per band: n, mean (points - number), and the leftover given the number against outdoor 0-10 (OLS of points
    on the number and band flags, SEs clustered by team-game); plus 15+ pooled."""
    b = band_of(S)
    k = k & (b != "unread")
    res = S["actual"] - S["served"]
    out = {}
    flags = [x for x in BANDS if x != "0-10"]
    X = np.column_stack([np.ones(k.sum()), S["served"][k]] + [(b[k] == x).astype(float) for x in flags])
    co, se = ols_cl(X, S["actual"][k], S["cluster"][k])
    for x in BANDS:
        m = k & (b == x)
        if not m.any():
            out[x] = {"n": 0}
            continue
        mu, _ = mean_cl(res[m], S["cluster"][m])
        out[x] = {"n": int(m.sum()), "resid": mu}
        if x in flags:
            j = 2 + flags.index(x)
            out[x].update(left=float(co[j]), z=float(co[j] / se[j]) if se[j] > 0 else None)
    hi = np.isin(b[k], ("15-20", "20+")).astype(float)
    X = np.column_stack([np.ones(k.sum()), S["served"][k], (b[k] == "indoor").astype(float),
                         (b[k] == "10-15").astype(float), hi])
    co, se = ols_cl(X, S["actual"][k], S["cluster"][k])
    m = k & np.isin(b, ("15-20", "20+"))
    out["15+"] = {"n": int(m.sum()), "resid": mean_cl(res[m], S["cluster"][m])[0] if m.any() else None,
                  "left": float(co[4]), "z": float(co[4] / se[4]) if se[4] > 0 else None}
    return out


def groups(S):
    base = S["graded"] & np.isin(S["season"], T) & ~np.isnan(S["served"])
    for pos in ("RB", "WR", "TE", "QB", "K", "DEF"):
        k = base & (S["pos"] == pos)
        yield f"{pos} all", k
        for n in LEAD[pos]:
            yield f"{pos} top {n}", top_n(S, k, n)


def bands(log=print) -> dict:
    S = load()
    res = {}
    log("| Group | " + " | ".join(BANDS) + " | 15+ |\n|---|" + "---|" * (len(BANDS) + 1))
    for name, k in groups(S):
        t = band_table(S, k)
        res[name] = t

        def cell(x):
            d = t[x]
            if not d.get("n"):
                return "n 0"
            s = f"{d['resid']:+.2f}"
            if "left" in d:
                s += f"; {d['left']:+.2f} (z {d['z']:+.1f})"
            return s + f", n {d['n']}"
        log(f"| {name} | " + " | ".join(cell(x) for x in BANDS + ("15+",)) + " |")
    (OUT / "bands.json").write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------------------------------------ primaries
W15 = 15.0
MIN_EVENTS = 100            # earlier 15+ rows at the position before a layer applies (else the number is unchanged)
CLIP = 0.30
SOUND = ("strong wind (15+ mph outdoors) cuts passing and scoring; the game's wind is known before kickoff and the "
         "served number does not carry its full effect")
# idea -> [(variant, primary, spec)]; one primary per idea, registered before any of them is scored
IDEAS = {
    "RB wind layer": [
        ("rb_prop", True, "served x (1 + g) on outdoor wind 15+ rows; g = weighted median of points/served - 1 "
                          "(weights served) on earlier 15+ rows minus the same on earlier other rows, walk-forward, "
                          f"0 until {MIN_EVENTS} earlier 15+ rows, clipped +-{CLIP}"),
        ("rb_step", False, "served + d on 15+ rows; d = median residual on earlier 15+ rows minus on other rows"),
        ("rb_prop_top24", False, "rb_prop, only on each week's top 24 by the served number")],
    "WR wind layer": [("wr_prop", True, "as rb_prop, WR"), ("wr_step", False, "as rb_step, WR")],
    "TE wind layer": [("te_prop", False, "as rb_prop, TE; diagnostic only (the 15+ gap is under |z| 2)")],
    "QB wind 15+": [("qb_w15", True, "Base QB + om_w15 (1 when the row's wind is 15+), every week refitted"),
                    ("qb_w15_filled", False, "the same on the filled wind history")],
    "DEF wind 15+": [("def_w15", True, "Base DEF + om_w15 (1 when the row's wind is 15+), every week refitted"),
                     ("def_w15_filled", False, "the same on the filled wind history")],
}


def register() -> None:
    reg = P.Registry(REG)
    for idea, vs in IDEAS.items():
        for name, primary, spec in vs:
            reg.register(idea, name, spec, primary=primary)
    print(P.registry_table(REG))


def wmedian(x, w):
    o = np.argsort(x, kind="stable")
    c = np.cumsum(w[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def layer_params(served, actual, ev, k, form):
    """(g or d, events) from the rows of k: the 15+ rows' level against the other rows'."""
    a, b = k & ev & (served > 0), k & ~ev & (served > 0)
    if form == "prop":
        f = lambda m: wmedian(actual[m] / served[m] - 1.0, served[m])     # noqa: E731
        return float(np.clip(f(a) - f(b), -CLIP, CLIP)) if a.any() and b.any() else 0.0, int(a.sum())
    f = lambda m: float(np.median(actual[m] - served[m]))                 # noqa: E731
    return (f(a) - f(b)) if a.any() and b.any() else 0.0, int(a.sum())


def layer(S, pos, form, only=None):
    """The served number with the walk-forward wind layer; (numbers, {(season, week): parameter})."""
    b = band_of(S)
    ev = np.isin(b, ("15-20", "20+"))
    k = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"]) & (b != "unread")
    out, par = S["served"].copy(), {}
    order = S["season"] * 100 + S["week"]
    for o in sorted(set(order[k].tolist())):
        g, n = layer_params(S["served"], S["actual"], ev, k & (order < o), form)
        if n < MIN_EVENTS:
            continue
        rows = k & (order == o) & ev
        if only is not None:
            rows &= only
        out[rows] = np.maximum(S["served"][rows] * (1 + g) if form == "prop" else S["served"][rows] + g, 0.0)
        par[int(o)] = round(g, 4)
    return out, par


def per_season(S, a, b, mask):
    from types import SimpleNamespace
    D = SimpleNamespace(actual=S["actual"], cluster=S["cluster"])
    return {s: C.compare(D, a, b, mask & (S["season"] == s)) for s in T}, D


def judge(S, reg, idea, name, a, b, pos, log=print) -> dict:
    k = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(a) & ~np.isnan(b)
    bands_ = band_of(S)
    ev = np.isin(bands_, ("15-20", "20+"))
    per, D = per_season(S, a, b, k)
    per = {s: d for s, d in per.items() if d.get("n")}
    sub = C.compare(D, a, b, k & ev)
    v = P.verdict(per, subset=sub, sound=SOUND)
    lead = top_n(S, k, LEAD[pos][0], number=a)
    res = {"pooled": v["pooled"], "wins_or_ties": v["wins_or_ties"],
           "seasons": {s: [d["pct"], d["z"]] for s, d in v["seasons"].items()},
           "wind15": sub, "wind15_lead": C.compare(D, a, b, k & ev & lead), "lead": C.compare(D, a, b, k & lead),
           "calm": C.compare(D, a, b, k & ~ev), "path_unregistered": v["path"], "two_se": v["two_se"],
           "small_win": v["small_win"], "sound_fails": v["reasons"], "watch": v["watch"],
           "expected_realised": v["expected_realised"]}
    reg.record(idea, name, {"summary": f"{pos} {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; 15+ "
                                       f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')} n {sub.get('n')}"})
    v = P.verdict(per, subset=sub, sound=SOUND, registry_entry=reg.entry(idea, name))
    res.update(adopt=v["adopt"], path=v["path"], registry=v["registry"])
    f = lambda c: f"{100 * (c.get('pct') or 0):+.2f}% (z {c.get('z')}, n {c.get('n')})"       # noqa: E731
    log(f"| {name} | {100 * (res['pooled']['pct'] or 0):+.3f}% (z {res['pooled']['z']}) | {res['wins_or_ties']}/"
        f"{len(per)} | " + " ".join(f"{100 * (d[0] or 0):+.2f}" for d in res["seasons"].values())
        + f" | z {res['seasons'].get(2026, [0, 0])[1]} | {f(sub)} | {f(res['wind15_lead'])} | {f(res['calm'])} | "
        f"{res['path'] or ('fail' if not res['path_unregistered'] else 'diagnostic: ' + res['path_unregistered'])} |")
    return res


def score(log=print) -> dict:
    S = load()
    reg = P.Registry(REG)
    out = {}
    log("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Wind 15+ rows | Wind 15+ lead | Other rows | Verdict |\n"
        "|---|---|---|---|---|---|---|---|---|")
    for pos, idea in (("RB", "RB wind layer"), ("WR", "WR wind layer"), ("TE", "TE wind layer")):
        for name, _, _ in IDEAS[idea]:
            form = "prop" if "prop" in name else "step"
            only = None
            if name.endswith("top24"):
                kk = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"])
                only = top_n(S, kk, 24)
            b, par = layer(S, pos, form, only)
            out[name] = judge(S, reg, idea, name, S["served"], b, pos, log)
            out[name]["params"] = par
            k = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"]) \
                & (band_of(S) != "unread")
            out[name]["now"] = layer_params(S["served"], S["actual"], np.isin(band_of(S), ("15-20", "20+")), k, form)
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    assert D.n == len(S["actual"])
    cols = E.Cols(D)
    filled = np.where(np.isin(band_of(S), ("15-20", "20+")), 1.0, 0.0)
    for pos, idea in (("QB", "QB wind 15+"), ("DEF", "DEF wind 15+")):
        for name, _, _ in IDEAS[idea]:
            c2 = E.Cols.__new__(E.Cols)
            c2.D, c2.clean, c2.cache = cols.D, cols.clean, dict(cols.cache)
            c2.cache["om_w15"] = filled if name.endswith("filled") else (S["row_wind"] >= W15).astype(float)
            got = E.walk(D, c2, lambda p: OM.FEATURES[p] + ["om_w15"], positions=(pos,))
            out[name] = judge(S, reg, idea, name, S["base"], got, pos, log)
    ctl = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=("QB", "DEF"))
    m = np.isin(S["pos"], ("QB", "DEF")) & ~np.isnan(ctl)
    out["control_max_abs"] = float(np.max(np.abs(ctl[m] - S["base"][m])))
    log(f"control (Base walked again) max |difference| {out['control_max_abs']}")
    (OUT / "score.json").write_text(json.dumps(out, indent=1, default=str))
    return out


def bias(log=print) -> dict:
    """What the primaries do to the level on 15+ rows: mean (points - number), the share of rows over the number,
    before -> after; and the same share on the other outdoor rows (is the gap in the median or only in the mean?)."""
    S = load()
    b = band_of(S)
    ev, calm = np.isin(b, ("15-20", "20+")), np.isin(b, ("0-10", "10-15"))
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    after = {"RB": layer(S, "RB", "prop")[0], "WR": layer(S, "WR", "prop")[0]}
    for pos in ("QB", "DEF"):
        c2 = E.Cols.__new__(E.Cols)
        c2.D, c2.clean, c2.cache = cols.D, cols.clean, dict(cols.cache)
        c2.cache["om_w15"] = (S["row_wind"] >= W15).astype(float)
        after[pos] = E.walk(D, c2, lambda q: OM.FEATURES[q] + ["om_w15"], positions=(pos,))
    out = {}
    log("| Group | 15+ rows | Mean points - number, before -> after | Over the number, before -> after | "
        "Other outdoor rows over the number |\n|---|---|---|---|---|")
    for pos in ("RB", "WR", "TE", "QB", "K", "DEF"):
        k0 = S["graded"] & np.isin(S["season"], T) & (S["pos"] == pos) & ~np.isnan(S["served"])
        for label, k in [(f"{pos} all", k0)] + [(f"{pos} top {n}", top_n(S, k0, n)) for n in LEAD[pos]]:
            a, new = S["served"], after.get(pos)
            m = k & ev
            r = {"n": int(m.sum()), "mean": float(np.mean(S["actual"][m] - a[m])),
                 "over": float(np.mean(S["actual"][m] > a[m])), "calm_over": float(np.mean(S["actual"][k & calm] > a[k & calm]))}
            if new is not None:
                m2 = m & ~np.isnan(new)
                r.update(mean_after=float(np.mean(S["actual"][m2] - new[m2])), over_after=float(np.mean(S["actual"][m2] > new[m2])))
            out[label] = r
            log(f"| {label} | {r['n']} | {r['mean']:+.2f}" + (f" -> {r['mean_after']:+.2f}" if new is not None else "")
                + f" | {100 * r['over']:.0f}%" + (f" -> {100 * r['over_after']:.0f}%" if new is not None else "")
                + f" | {100 * r['calm_over']:.0f}% |")
    (OUT / "bias.json").write_text(json.dumps(out, indent=1))
    return out


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bands"
    if cmd == "measure":
        measure()
    elif cmd == "bands":
        bands()
    elif cmd == "register":
        register()
    elif cmd == "score":
        score()
    elif cmd == "bias":
        bias()


if __name__ == "__main__":
    main()
