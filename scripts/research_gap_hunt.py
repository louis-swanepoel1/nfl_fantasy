"""Gap hunt (offline; numpy): where today's served error sits, by segment. reports/research_gap_hunt.md.

    PY scripts/research_gap_hunt.py segments          # every position x segment: rows, bias, above-rate, MAE share
    PY scripts/research_gap_hunt.py segments rosterable   # the same on rows a manager could start
    PY scripts/research_gap_hunt.py seasons NAME POS  # one segment by season
    PY scripts/research_gap_hunt.py carry             # does last game's miss carry into this one, by position
    PY scripts/research_gap_hunt.py register          # one primary per idea, before scoring
    PY scripts/research_gap_hunt.py score             # protocol.verdict on the registered primaries

Served numbers, rolling origin 2021-26: RB/WR/TE from research_starters_over.py's frame.pkl (GH_FRAME; today's
Blend recipe, shifts and leans), QB/K/DEF from the strong-wind job's measure.pkl (GH_MEASURE; the Base model).
Row facts from .cache/own_model_rows.json.gz (same order), schedule facts from nflverse games.csv. Every segment
is known before kickoff. Nothing here is read by a build.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import ROOT  # noqa: E402

CACHE = Path(os.environ.get("GH_CACHE") or ROOT / ".cache")
FRAME = Path(os.environ.get("GH_FRAME") or ROOT / ".startwork" / "frame.pkl")
MEASURE = Path(os.environ.get("GH_MEASURE") or CACHE / "rainwork" / "measure.pkl")
T = list(range(2021, 2027))
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
MEDIAN_POS = ("QB", "RB", "WR", "TE")
TOP = {"QB": 12, "RB": 24, "WR": 36, "TE": 12, "K": 12, "DEF": 12}
MIN_N = 150


def cse(v, cl):
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=v - v.mean())
    return math.sqrt(float((sums ** 2).sum())) / len(v) * math.sqrt(len(u) / max(len(u) - 1, 1))


def load():
    S = pickle.loads(MEASURE.read_bytes())
    F = pickle.loads(FRAME.read_bytes())
    rows = json.load(gzip.open(CACHE / "own_model_rows.json.gz"))["rows"]
    n = len(rows)
    assert n == len(S["pos"]) == len(F["pos"])
    A = {k: S[k] for k in ("season", "week", "pos", "actual", "graded", "cluster", "key")}
    A["served"] = np.where(np.isin(S["pos"], ("RB", "WR", "TE")), F["served"], S["served"])
    num = lambda c: np.array([r[c] if isinstance(r.get(c), (int, float)) else np.nan for r in rows], float)  # noqa: E731
    for c in ("implied", "opp_implied", "spread", "wind", "cold", "dome", "short_rest", "sleeper", "recent", "p_play",
              "om_g", "om_ppg", "om_ppg_prev", "om_rookie", "om_yrs", "om_newteam", "om_back", "om_miss", "om_td",
              "om_mate_out", "om_newqb", "om_qchg", "om_qstarts", "qb_start", "qb_ps", "opp_allowed", "committee",
              "depth_rank", "snap_slope", "tgt_slope", "om_k_ppa", "def_nq", "def_nq_late", "elim_late", "om_ret",
              "om_hot", "om_lead", "vacated", "snap4", "om_tsh", "om_csh", "playoff_prob", "om_pick", "rz", "om_qbdown"):
        A[c] = num(c)
    age, na = num("ecr_wk_age"), num("ecr_wk_na")
    A["rank_fresh"] = (age <= 3) & (na == 0)      # own_model's 3-day gate on the weekly expert rank
    A["team"] = np.array([r.get("team") or "" for r in rows])
    A["name"] = np.array([r.get("name") or "" for r in rows])
    # schedule facts
    G = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG" or int(g["season"]) < 2020:
                continue
            for side, opp in (("home", "away"), ("away", "home")):
                G[(int(g["season"]), int(g["week"]), g[f"{side}_team"])] = dict(
                    home=side == "home", day=g["weekday"], time=g["gametime"], rest=float(g[f"{side}_rest"] or 7),
                    div=g["div_game"] == "1", roof=g["roof"], total=float(g["total_line"] or "nan"),
                    surface=g["surface"])
    fix = {"LA": "LAR", "OAK": "LV", "SD": "LAC", "STL": "LAR"}
    alt = {v: k for k, v in fix.items()}
    def game(s, w, t):
        return G.get((s, w, t)) or G.get((s, w, fix.get(t, t))) or G.get((s, w, alt.get(t, t))) or {}
    gs = [game(int(s), int(w), t) for s, w, t in zip(A["season"], A["week"], A["team"])]
    A["has_game"] = np.array([bool(g) for g in gs])
    A["home"] = np.array([bool(g.get("home")) for g in gs])
    A["day"] = np.array([g.get("day", "") for g in gs])
    A["hour"] = np.array([int((g.get("time") or "0:0").split(":")[0]) for g in gs])
    A["rest"] = np.array([g.get("rest", np.nan) for g in gs], float)
    A["div"] = np.array([bool(g.get("div")) for g in gs])
    A["gtotal"] = np.array([g.get("total", np.nan) for g in gs], float)
    A["turf"] = np.array([("turf" in (g.get("surface") or "")) for g in gs])
    # the player's previous graded row this season: how he did against our number then
    A["k"] = A["graded"] & np.isin(A["season"], T) & ~np.isnan(A["served"]) & A["has_game"]
    prev = np.full(n, np.nan)
    gap = np.full(n, np.nan)
    last = {}
    order = np.lexsort((A["week"], A["season"]))
    for i in order:
        if not A["k"][i]:
            continue
        gid = A["key"][i].split("|")[2]      # a defence has no player id in the key: its team is its id
        pid = (A["team"][i] if A["pos"][i] == "DEF" else gid, A["pos"][i], int(A["season"][i]))
        if pid in last:
            j = last[pid]
            assert A["week"][i] > A["week"][j], "two rows for one player in a week"
            prev[i] = A["actual"][j] - A["served"][j]
            gap[i] = A["week"][i] - A["week"][j]
        last[pid] = i
    A["prev_miss"], A["prev_gap"] = prev, gap
    # each week's rank by the served number within the position
    rank = np.full(n, 999)
    o = A["season"] * 100 + A["week"]
    for pos in POS:
        base = A["k"] & (A["pos"] == pos)
        for w in np.unique(o[base]):
            i = np.where(base & (o == w))[0]
            rank[i[np.argsort(-A["served"][i], kind="stable")]] = np.arange(1, len(i) + 1)
    A["rank"] = rank
    return A


def segments(A):
    g = lambda c: np.nan_to_num(A[c], nan=0.0)   # noqa: E731
    d_sl = A["sleeper"] - A["served"]
    S = [
        ("all", np.ones(len(A["pos"]), bool)),
        ("top half of starters", np.array([r <= TOP[p] // 2 for r, p in zip(A["rank"], A["pos"])])),
        ("starters", np.array([r <= TOP[p] for r, p in zip(A["rank"], A["pos"])])),
        ("next group (bench/streamers)", np.array([TOP[p] < r <= 2 * TOP[p] for r, p in zip(A["rank"], A["pos"])])),
        ("the rest", np.array([r > 2 * TOP[p] for r, p in zip(A["rank"], A["pos"])])),
        ("home", A["home"]), ("away", ~A["home"]),
        ("favoured by 7+", g("spread") >= 7), ("favoured by under 7", (g("spread") > 0) & (g("spread") < 7)),
        ("underdog by under 7", (g("spread") < 0) & (g("spread") > -7)), ("underdog by 7+", g("spread") <= -7),
        ("implied under 18", A["implied"] < 18), ("implied 18-21", (A["implied"] >= 18) & (A["implied"] < 21)),
        ("implied 21-24", (A["implied"] >= 21) & (A["implied"] < 24)),
        ("implied 24-27", (A["implied"] >= 24) & (A["implied"] < 27)), ("implied 27+", A["implied"] >= 27),
        ("game total 49+", A["gtotal"] >= 49), ("game total under 40", A["gtotal"] < 40),
        ("Thursday", A["day"] == "Thursday"), ("Monday", A["day"] == "Monday"),
        ("night game (19:00+ ET)", A["hour"] >= 19),
        ("short rest (under 6 days)", A["rest"] < 6), ("after a bye (13+ days)", A["rest"] >= 13),
        ("long rest (9-12 days)", (A["rest"] >= 9) & (A["rest"] < 13)),
        ("divisional", A["div"]), ("dome or closed roof", g("dome") > 0), ("turf", A["turf"]),
        ("cold flag", g("cold") > 0), ("wind 15+", A["wind"] >= 15),
        ("rookie", g("om_rookie") > 0), ("8+ seasons", A["om_yrs"] >= 8),
        ("new team this season", g("om_newteam") > 0),
        ("first game back from absence", g("om_back") > 0), ("missed a game recently", g("om_miss") > 0),
        ("under 4 games this season", A["om_g"] < 4),
        ("beat our number by 8+ last game", (A["prev_miss"] >= 8) & (A["prev_gap"] <= 2)),
        ("under our number by 6+ last game", (A["prev_miss"] <= -6) & (A["prev_gap"] <= 2)),
        ("hot: last 3 over season by 4+", (A["recent"] - A["om_ppg"]) >= 4),
        ("cold: last 3 under season by 4+", (A["recent"] - A["om_ppg"]) <= -4),
        ("key teammate out", g("om_mate_out") > 0), ("new QB (team)", g("om_newqb") > 0),
        ("listed (under 90% to play)", A["p_play"] < 0.9),
        ("weeks 1-3", A["week"] <= 3), ("weeks 4-9", (A["week"] >= 4) & (A["week"] <= 9)),
        ("weeks 10-14", (A["week"] >= 10) & (A["week"] <= 14)), ("weeks 15-18", A["week"] >= 15),
        ("team eliminated late", g("elim_late") > 0),
        ("easy matchup (opp allows 10%+ more)", A["opp_allowed"] >= 1.10),
        ("hard matchup (opp allows 10%+ less)", A["opp_allowed"] <= 0.90),
        ("Sleeper 3+ above us", d_sl >= 3), ("Sleeper 3+ below us", d_sl <= -3),
        ("return man (0.5+ return pts a game)", g("om_ret") >= 0.5),
        ("skill: weekly rank fresh", np.isin(A["pos"], ("RB", "WR", "TE")) & A["rank_fresh"]),
        ("skill: weekly rank stale or missing", np.isin(A["pos"], ("RB", "WR", "TE")) & ~A["rank_fresh"]),
        ("RB committee", g("committee") > 0), ("role rising (snap slope up)", A["snap_slope"] >= 0.04),
        ("role falling (snap slope down)", A["snap_slope"] <= -0.04),
        ("QB: starter under 8 career starts", (A["pos"] == "QB") & (A["om_qstarts"] < 8)),
        ("QB: not sure starter (under 80%)", (A["pos"] == "QB") & (A["qb_ps"] < 0.8)),
        ("skill: team QB under 8 starts", (A["pos"] != "QB") & (A["om_qstarts"] < 8)),
        ("skill: QB downgrade", g("om_qbdown") >= 0.3),
        ("K: long-range profile (top third)", (A["pos"] == "K") & (A["om_k_ppa"] >= 3.2)),
        ("K: short profile (bottom third)", (A["pos"] == "K") & (A["om_k_ppa"] <= 2.8)),
        ("DEF: vs new/backup QB", g("def_nq") > 0), ("DEF: vs career backup or late pick", g("def_nq_late") > 0),
        ("DEF/K: opponent implied under 18", np.isin(A["pos"], ("DEF", "K")) & (A["opp_implied"] < 18)),
        ("DEF/K: opponent implied 26+", np.isin(A["pos"], ("DEF", "K")) & (A["opp_implied"] >= 26)),
    ]
    return S


def stat(A, m, pos, rosterable=False):
    base = A["k"] & (A["pos"] == pos)
    if rosterable:                      # rows a manager could start: within twice the starter count
        base = base & (A["rank"] <= 2 * TOP[pos])
    m = m & base
    n = int(m.sum())
    if n < MIN_N:
        return None
    d = (A["actual"] - A["served"])
    ab = (d[m] > 0).astype(float)
    cl = A["cluster"][m]
    ex = d[m] - d[base].mean()          # the position's own mean miss is the skew a median leaves
    out = dict(n=n, served=float(A["served"][m].mean()), med=float(np.median(d[m])), above=float(ab.mean()),
               za=float((ab.mean() - 0.5) / max(cse(ab, cl), 1e-12)), mean=float(d[m].mean()),
               ex=float(ex.mean()), zx=float(ex.mean() / max(cse(ex, cl), 1e-12)),
               zmean=float(d[m].mean() / max(cse(d[m], cl), 1e-12)),
               share=float(np.abs(d[m]).sum() / np.abs(d[base]).sum()), mae=float(np.abs(d[m]).mean()))
    sl = m & ~np.isnan(A["sleeper"])    # the benchmark only: where Sleeper's line is closer than ours
    if sl.sum() >= MIN_N:
        g = np.abs(d[sl]) - np.abs((A["actual"] - A["sleeper"])[sl])
        out["sl_pct"] = float(g.mean() / np.abs(d[sl]).mean())
        out["sl_z"] = float(g.mean() / max(cse(g, A["cluster"][sl]), 1e-12))
    return out


def run_segments(log=print, rosterable=False):
    A = load()
    out = {}
    for pos in POS:
        log(f"\n### {pos}{' (rosterable rows)' if rosterable else ''}\n")
        log("| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |")
        log("|---|---|---|---|---|---|---|---|---|")
        for name, m in segments(A):
            b = stat(A, m, pos, rosterable)
            if b is None:
                continue
            out[f"{pos}|{name}"] = b
            flag = " **" if (abs(b["za"]) >= 2 or abs(b["zx"]) >= 2) and name != "all" else ""
            sl = f"{-100 * b['sl_pct']:+.1f}% (z {-b['sl_z']:+.1f})" if "sl_pct" in b else "n/a"
            log(f"| {name}{flag} | {b['n']} | {b['served']:.1f} | {b['mae']:.2f} | {100 * b['share']:.0f}% | {b['med']:+.2f} | "
                f"{100 * b['above']:.1f}% (z {b['za']:+.1f}) | {b['ex']:+.2f} (z {b['zx']:+.1f}) | {sl} |")
    return out


def run_seasons(name, pos, log=print):
    A = load()
    m = dict(segments(A))[name]
    for s in T + [None]:
        b = stat(dict(A, k=A["k"] & ((A["season"] == s) if s else True)), m, pos) if True else None
        if b:
            log(f"{s or 'all'}: n {b['n']}, median miss {b['med']:+.2f}, above {100 * b['above']:.1f}% (z {b['za']:+.1f}), "
                f"mean miss {b['mean']:+.2f} (z {b['zmean']:+.1f}), v position {b['ex']:+.2f} (z {b['zx']:+.1f})")


# ------------------------------------------------------------------------------------------------ quick tests
REG = ROOT / "reports" / "registry" / "research_gap_hunt.jsonl"
IDEAS = {
    "DEF last game": ("def_last_game", "DEF: served + b x clip(last game's miss, -12, 12) where his last graded game "
                      "was 1-2 weeks ago; b = least-squares slope of the miss on the clipped last miss, earlier rows "
                      "only (200+), clipped to [-0.3, 0.3]. Targeted rows: |last miss| >= 6.",
                      "A defence's score is mostly turnovers and touchdowns, which do not repeat; the Base model reads "
                      "recent points, so after a big game it runs high (40% above our number, z -3.4)."),
    "RB teammate out": ("rb_mate_out", "RB: served x (1 + g) on rows with om_mate_out > 0; g = served-weighted median "
                        "of actual/served - 1 on earlier event rows minus earlier other rows (100+ each, served >= 1), "
                        "clipped to [-0.3, 0.3]. Targeted rows: top 48 with the event.",
                        "A back whose key teammate is out takes work the season shares do not show; those rows score "
                        "above our number 53.6% of the time (z 2.7)."),
    "RB return points": ("rb_return_add", "RB: served + g x om_ret (return points a game, earlier weeks); g = "
                         "least-squares slope of the miss on om_ret, earlier rows only (200+), clipped to [0, 1]. "
                         "Targeted rows: om_ret >= 0.5.",
                         "Return yards score in this league and RB's Blend has no return input; returners score above "
                         "the served number 54.6% of the time (z 4.1)."),
    "K short rest": ("k_short_rest", "K: served + c on rows with under 6 days' rest; c = median miss of earlier event "
                     "rows minus earlier other rows (60+ events), clipped to [-2, 2]. Targeted rows: the event.",
                     "Short-week offences score less; kickers on short rest are above our number 40% of the time."),
    "DEF short rest": ("def_short_rest", "DEF: served + c on rows with under 6 days' rest; c = median miss of earlier "
                       "event rows minus earlier other rows (60+ events), clipped to [-2, 2]. Targeted rows: the event.",
                       "A defence on a short week has less time to prepare for its opponent; those rows are above our "
                       "number 42.9% of the time (z -2.3)."),
}


def wf(A, pos, fn):
    """Walk-forward: fn(past mask) -> a function of the row index array giving the new number."""
    order = A["season"] * 100 + A["week"]
    m = A["k"] & (A["pos"] == pos)
    out, par = A["served"].copy(), {}
    for o in np.unique(order[m]):
        rows = np.where(m & (order == o))[0]
        new, g = fn(m & (order < o), rows)
        out[rows] = np.maximum(new, 0.0)
        par[int(o)] = round(float(g), 4)
    return out, par


def slope(x, y):
    x = x - x.mean()
    return float((x * (y - y.mean())).sum() / max((x * x).sum(), 1e-9))


def wmedian(x, w):
    o = np.argsort(x, kind="stable")
    c = np.cumsum(w[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def variants(A):
    d = A["actual"] - A["served"]
    sv = A["served"]
    last = np.where((A["prev_gap"] <= 2) & ~np.isnan(A["prev_miss"]), np.clip(A["prev_miss"], -12, 12), 0.0)
    has = (A["prev_gap"] <= 2) & ~np.isnan(A["prev_miss"])

    def def_last(past, rows):
        p = past & has
        b = float(np.clip(slope(last[p], d[p]), -0.3, 0.3)) if p.sum() >= 200 else 0.0
        return sv[rows] + b * last[rows], b

    mate = np.nan_to_num(A["om_mate_out"]) > 0

    def rb_mate(past, rows):
        ok = past & (sv >= 1.0)
        pe, po = ok & mate, ok & ~mate
        g = 0.0
        if pe.sum() >= 100 and po.sum() >= 100:
            r = A["actual"] / np.maximum(sv, 1.0) - 1.0
            g = float(np.clip(wmedian(r[pe], sv[pe]) - wmedian(r[po], sv[po]), -0.3, 0.3))
        return np.where(mate[rows], sv[rows] * (1 + g), sv[rows]), g

    ret = np.nan_to_num(A["om_ret"])

    def rb_ret(past, rows):
        g = float(np.clip(slope(ret[past], d[past]), 0.0, 1.0)) if past.sum() >= 200 else 0.0
        return sv[rows] + g * ret[rows], g

    short = A["rest"] < 6

    def k_short(past, rows):
        pe, po = past & short, past & ~short
        c = float(np.clip(np.median(d[pe]) - np.median(d[po]), -2, 2)) if pe.sum() >= 60 else 0.0
        return np.where(short[rows], sv[rows] + c, sv[rows]), c

    def def_short(past, rows):
        pe, po = past & short, past & ~short
        c = float(np.clip(np.median(d[pe]) - np.median(d[po]), -2, 2)) if pe.sum() >= 60 else 0.0
        return np.where(short[rows], sv[rows] + c, sv[rows]), c

    return {
        "def_short_rest": ("DEF", def_short, short),
        "def_last_game": ("DEF", def_last, has & (np.abs(A["prev_miss"]) >= 6)),
        "rb_mate_out": ("RB", rb_mate, mate & (A["rank"] <= 48)),
        "rb_return_add": ("RB", rb_ret, ret >= 0.5),
        "k_short_rest": ("K", k_short, short),
    }


def register():
    import protocol as P
    reg = P.Registry(REG)
    for idea, (name, spec, _) in IDEAS.items():
        if reg.primary(idea) is None:
            reg.register(idea, name, spec, primary=True)
    print(P.registry_table(REG))


def score(log=print):
    import calibrate as C
    import protocol as P
    from types import SimpleNamespace
    A = load()
    reg = P.Registry(REG)
    D = SimpleNamespace(actual=A["actual"], cluster=A["cluster"])
    V = variants(A)
    res = {}
    log("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows | Targeted above our number | Latest fitted size | Verdict |")
    log("|---|---|---|---|---|---|---|---|---|")
    only = sys.argv[2:]
    for idea, (name, _, sound) in IDEAS.items():
        if only and name not in only:
            continue
        pos, fn, tgt = V[name]
        b, par = wf(A, pos, fn)
        a = A["served"]
        k = A["k"] & (A["pos"] == pos)
        per = {s: C.compare(D, a, b, k & (A["season"] == s)) for s in T}
        per = {s: x for s, x in per.items() if x.get("n")}
        sub = C.compare(D, a, b, k & tgt)
        v = P.verdict(per, subset=sub, sound=sound)
        reg.record(idea, name, {"summary": f"{pos} {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; targeted "
                                           f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')}"})
        v = P.verdict(per, subset=sub, sound=sound, registry_entry=reg.entry(idea, name))
        ab = lambda x: 100 * float(((A["actual"] - x)[k & tgt] > 0).mean())      # noqa: E731
        why = "" if v["adopt"] else " (not adopted: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]) + ")"
        log(f"| {name} | {100 * (v['pooled']['pct'] or 0):+.3f}% (z {v['pooled']['z']}) | {v['wins_or_ties']}/{len(per)} | "
            + " ".join(f"{100 * (x['pct'] or 0):+.2f}" for x in v["seasons"].values())
            + f" | z {v['seasons'][2026]['z']} | {100 * (sub.get('pct') or 0):+.2f}% (z {sub.get('z')}, n {sub.get('n')}) | "
            f"{ab(a):.1f}% -> {ab(b):.1f}% | {par[max(par)]:+.3f} | {v['path'] or 'fail'}{why} |")
        res[name] = dict(pooled=v["pooled"], seasons={s: [x["pct"], x["z"]] for s, x in v["seasons"].items()},
                         targeted=sub, path=v["path"], adopt=v["adopt"], expected_realised=v["expected_realised"],
                         size=par[max(par)])
    out = Path(os.environ.get("GH_OUT") or ROOT / ".gapwork")
    out.mkdir(parents=True, exist_ok=True)
    (out / "score.json").write_text(json.dumps(res, indent=1, default=float))


def carry(log=print):
    """Slope of this game's miss on last game's (1-2 weeks ago), per position: + we under-react, - we over-react."""
    A = load()
    d = A["actual"] - A["served"]
    log("| Position | Rows | Slope, all | Slope, rosterable | Rosterable by season 2021 .. 2026 |\n|---|---|---|---|---|")
    for pos in POS:
        m = A["k"] & (A["pos"] == pos) & (A["prev_gap"] <= 2) & ~np.isnan(A["prev_miss"])
        r = m & (A["rank"] <= 2 * TOP[pos])

        def sl(mm):
            x = np.clip(A["prev_miss"][mm], -12, 12)
            b = slope(x, d[mm])
            e = (x - x.mean()) * (d[mm] - d[mm].mean() - b * (x - x.mean())) / max(((x - x.mean()) ** 2).mean(), 1e-9)
            return b, b / max(cse(e, A["cluster"][mm]), 1e-12)
        b0, z0 = sl(m)
        b1, z1 = sl(r)
        log(f"| {pos} | {int(m.sum())} | {b0:+.3f} (z {z0:+.1f}) | {b1:+.3f} (z {z1:+.1f}) | "
            + " ".join(f"{sl(r & (A['season'] == s))[0]:+.2f}" for s in T) + " |")


def flex(log=print):
    """FLEX calls: two players at different positions, same week, served within a point: who scores more?"""
    A = load()
    o = A["season"] * 100 + A["week"]
    log("| Pair (served within 1.0, both 6+) | Pairs | First scored more | z v 50% (by week) | Mean scored gap |\n|---|---|---|---|---|")
    for p1, p2 in (("RB", "WR"), ("TE", "WR"), ("TE", "RB")):
        wins, gaps, wk = [], [], []
        for w in np.unique(o[A["k"]]):
            i = np.where(A["k"] & (o == w) & (A["pos"] == p1) & (A["served"] >= 6))[0]
            j = np.where(A["k"] & (o == w) & (A["pos"] == p2) & (A["served"] >= 6))[0]
            if not len(i) or not len(j):
                continue
            near = np.abs(A["served"][i][:, None] - A["served"][j][None, :]) <= 1.0
            da = (A["actual"][i][:, None] - A["actual"][j][None, :])[near]
            wins += ((da > 0) + 0.5 * (da == 0)).tolist()
            gaps += da.tolist()
            wk += [w] * int(near.sum())
        wins, gaps, wk = np.array(wins), np.array(gaps), np.array(wk)
        se = cse(wins, wk)
        log(f"| {p1} v {p2} | {len(wins)} | {100 * wins.mean():.1f}% | {(wins.mean() - 0.5) / se:+.1f} | {gaps.mean():+.2f} |")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "segments"
    if cmd == "segments":
        ros = len(sys.argv) > 2 and sys.argv[2] == "rosterable"
        res = run_segments(rosterable=ros)
        out = Path(os.environ.get("GH_OUT") or ROOT / ".gapwork")
        out.mkdir(parents=True, exist_ok=True)
        (out / "segments.json").write_text(json.dumps(res, indent=1))
    elif cmd == "seasons":
        run_seasons(sys.argv[2], sys.argv[3])
    else:
        {"register": register, "score": score, "carry": carry, "flex": flex}[cmd]()
