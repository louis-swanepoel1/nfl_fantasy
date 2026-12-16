"""Why starters run over our number (offline; numpy). reports/research_starters_over.md. BACKLOG "Next up" O8.

    PY scripts/research_starters_over.py frame      # today's served numbers + row facts -> SO_OUT/frame.pkl
    PY scripts/research_starters_over.py bias       # starters v the rest: median and mean miss, by season
    PY scripts/research_starters_over.py cause      # where it comes from: stat lines, role, lines, members
    PY scripts/research_starters_over.py decide     # how often the gap flips a call
    PY scripts/research_starters_over.py register   # the one primary per position, before scoring
    PY scripts/research_starters_over.py score      # protocol.verdict on the registered primaries

Served numbers, rolling origin 2021-26: the strong-wind job's measure.pkl (SO_MEASURE; research_strong_wind.py
measure: the Blend's shipped walk-forward series, shifted, rank member where served, leaned to the Base), with the
WR level shift (blend_model.LEVEL_SHIFT_POS, on since 16 Dec) applied here walk-forward. Members come from a
blend-train checkout's wf/<POS>.json.gz (SO_WF; `git show
origin/blend-train:wf/WR.json.gz > $SO_WF/WR.json.gz`), row facts from .cache/own_model_rows.json.gz (the rows measure.pkl
was built on, same order), stat lines from nflverse weekly stats. Nothing here is read by a build.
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
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blend_model as BM  # noqa: E402
import own_model as OM  # noqa: E402
import calibrate as C  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402

CACHE = Path(os.environ.get("SO_CACHE") or ROOT / ".cache")
OUT = Path(os.environ.get("SO_OUT") or ROOT / ".startwork")
MEASURE = Path(os.environ.get("SO_MEASURE") or CACHE / "rainwork" / "measure.pkl")
WF = Path(os.environ.get("SO_WF") or OUT / "wf")      # git show origin/blend-train:wf/<POS>.json.gz > SO_WF/<POS>.json.gz
REG = ROOT / "reports" / "registry" / "research_starters_over.jsonl"
T = list(range(2021, 2027))
POS = ("RB", "WR", "TE")
ALT = {"WR": "E4", "TE": "E6", "RB": "E3"}
START = {"RB": 24, "WR": 36, "TE": 12}
MIN_ROWS = 200
FACTS = ("share", "om_tsh", "om_tsh_c", "om_csh", "om_csh_c", "om_td", "om_ntd", "om_ppg", "om_shr", "om_g",
         "om_xtgt_cq", "om_xcar_cq", "exp_targets", "snap4", "recent", "xfp", "sleeper", "rz", "om_yrs", "om_rookie",
         "om_ppg_prev", "om_xpts_cq", "p_play")
SOUND = ("Starters score above the served median more than half the time (WR top 24 52.6%, z 2.6); a median that "
         "half the rows beat is the stated objective, so a walk-forward correction of that tilt is real and measured.")


# ------------------------------------------------------------------------------------------------------ frame
def wshift(u, y, order, k, table=False):
    """Walk-forward shift per row from earlier graded rows of the same series: (constant, level-table shift)."""
    const, lvl = np.zeros(len(u)), np.zeros(len(u))
    for o in sorted(set(order[k].tolist())):
        rows = (order == o) & ~np.isnan(u)
        past = k & (order < o)
        if past.sum() <= MIN_ROWS:
            continue
        c = float(np.median((y - u)[past]))
        const[rows] = c
        if table:
            t = BM.level_shift_table(u[past].tolist(), y[past].tolist())
            lvl[rows] = [BM.level_shift(t, float(v), c) for v in u[rows]]
        else:
            lvl[rows] = c
    return const, lvl


def stat_lines():
    """{(season, week, gsis): (rec, rec yards, rec TD, rush yards, rush TD, targets, carries)} regular season."""
    out = {}
    f = lambda r, k: float(r.get(k) or 0)     # noqa: E731
    for s in range(2020, 2027):
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] == "REG":
                    out[(s, int(r["week"]), r["player_id"])] = (
                        f(r, "receptions"), f(r, "receiving_yards"), f(r, "receiving_tds"), f(r, "rushing_yards"),
                        f(r, "rushing_tds"), f(r, "targets"), f(r, "carries"))
    return out


def frame(log=print):
    S = pickle.loads(MEASURE.read_bytes())
    rows = json.load(gzip.open(CACHE / "own_model_rows.json.gz"))["rows"]
    assert len(rows) == len(S["pos"]) and all(
        r["pos"] == p and r["season"] == s and r["week"] == w
        for r, p, s, w in zip(rows[::97], S["pos"][::97], S["season"][::97], S["week"][::97])), "rows moved"
    n = len(rows)
    A = {k: S[k] for k in ("season", "week", "pos", "actual", "graded", "cluster", "champ", "implied", "key")}
    for c in FACTS:
        A[c] = np.array([r[c] if r.get(c) is not None else np.nan for r in rows], float)
    A["name"] = np.array([r.get("name") or "" for r in rows])
    A["team"] = np.array([r.get("team") or "" for r in rows])
    order = A["season"] * 100 + A["week"]
    y = A["actual"]
    for c in ("u", "served", "old", "raw", "l2", "m1", "alt", "r3", "lw", "const", "lvl", "mean_c"):
        A[c] = np.full(n, np.nan)
    A["rank"] = np.zeros(n, bool)
    for pos in POS:
        st = json.loads(gzip.decompress((WF / f"{pos}.json.gz").read_bytes()))["series"]
        m = A["pos"] == pos
        get = lambda nm: np.array([st[nm].get(k, np.nan) if mm else np.nan for k, mm in zip(A["key"], m)], float)  # noqa: E731
        alt, r3 = get(ALT[pos]), get("R3")
        A["l2"][m], A["m1"][m], A["alt"][m], A["r3"][m] = get("L2")[m], get("M1")[m], alt[m], r3[m]
        k = A["graded"] & np.isin(A["season"], T) & m
        ca, _ = wshift(alt, y, order, k & ~np.isnan(alt))
        cr, _ = wshift(r3, y, order, k & ~np.isnan(r3))
        un = S["unleaned"]
        # the rank member is served where the walk-forward file has it and the weekly scrape passes own_model's gate
        has = m & ~np.isnan(r3) & np.array([mm and (kk_ in st["R3m"]) and bool(OM.rank_fresh(r))
                                            for kk_, mm, r in zip(A["key"], m, rows)], bool)
        other = m & ~has & ~np.isnan(un)
        bad = int((np.abs(np.maximum(alt + ca, 0) - un)[other] > 1e-9).sum())
        u = np.where(has, r3, alt)
        const = np.where(has, cr, ca)
        lvl = const.copy()
        if True:     # the table is computed for every position; served reads it at WR
            for sel, ser in ((has, r3), (m & ~has, alt)):
                _, lv = wshift(ser, y, order, k & ~np.isnan(ser), table=True)
                lvl[sel] = lv[sel]
        # today's lean: line, QB change; the return lean only where the rank member does not read returns
        w = np.array([BM.lean_weight_for(r.get("implied"), pos, r, ret=pos not in BM.RANK_RET_POS) if mm else 0.0
                      for r, mm in zip(rows, m)], float)
        ch = np.array([st["champ"].get(kk_, np.nan) if (mm and "champ" in st) else np.nan for kk_, mm in zip(A["key"], m)], float)
        A["champ"] = np.where(m & ~np.isnan(ch), ch, A["champ"])
        S["champ"] = A["champ"]
        lean = lambda raw: np.where(np.isnan(S["champ"]), raw, np.maximum((1 - w) * raw + w * S["champ"], 0.0))  # noqa: E731
        old = lean(np.maximum(u + const, 0.0))
        new = lean(np.maximum(u + lvl, 0.0))
        gap = float(np.nanmax(np.abs(old - S["served"])[m & ~np.isnan(S["served"])]))
        A["u"][m], A["const"][m], A["lvl"][m], A["lw"][m] = u[m], const[m], lvl[m], w[m]
        A["old"][m], A["raw"][m] = old[m], np.maximum(u + const, 0.0)[m]
        A["lvl_served"] = A.get("lvl_served", np.full(n, np.nan))
        A["lvl_served"][m] = new[m]
        A["served"][m] = (new if pos in BM.LEVEL_SHIFT_POS else old)[m]
        A["rank"][m] = has[m]
        # a walk-forward mean on the same footing: the unshifted number + the mean miss of earlier rows
        mc = np.zeros(n)
        for o in sorted(set(order[k].tolist())):
            past = k & (order < o) & ~np.isnan(u)
            if past.sum() > MIN_ROWS:
                mc[(order == o) & m] = float(np.mean((y - u)[past]))
        A["mean_c"][m] = lean(np.maximum(u + mc, 0.0))[m]
        kk = k & ~np.isnan(A["served"])
        log(f"{pos}: rows {int(kk.sum())}, rank member {int((has & kk).sum())}, rebuilt-vs-measure max gap {gap:.2e}, "
            f"unmatched {bad}; MAE served {np.abs(y - A['served'])[kk].mean():.4f} (constant shift "
            f"{np.abs(y - old)[kk].mean():.4f}), Base {np.abs(y - A['champ'])[kk & ~np.isnan(A['champ'])].mean():.4f}")
    sl = stat_lines()
    z = (np.nan,) * 7
    L = np.array([sl.get((int(s), int(w), k.split("|")[2]), z) for s, w, k in zip(A["season"], A["week"], A["key"])])
    for i, c in enumerate(("a_rec", "a_recyd", "a_rectd", "a_rushyd", "a_rushtd", "a_tgt", "a_car")):
        A[c] = L[:, i]
    A["k"] = A["graded"] & np.isin(A["season"], T) & np.isin(A["pos"], POS) & ~np.isnan(A["served"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frame.pkl").write_bytes(pickle.dumps(A))
    return A


def load():
    return pickle.loads((OUT / "frame.pkl").read_bytes())


# ----------------------------------------------------------------------------------------------------- tables
def top_mask(A, pos, n, col="served", lo=0):
    """Each week's rows ranked lo+1 .. n by `col` among the position's graded rows."""
    out = np.zeros(len(A["actual"]), bool)
    base = A["k"] & (A["pos"] == pos)
    order = A["season"] * 100 + A["week"]
    for o in np.unique(order[base]):
        i = np.where(base & (order == o))[0]
        out[i[np.argsort(-A[col][i], kind="stable")[lo:n]]] = True
    return out


def cse(v, cl):
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=v - v.mean())
    return math.sqrt(float((sums ** 2).sum())) / len(v) * math.sqrt(len(u) / max(len(u) - 1, 1))


def stat(A, m, col="served"):
    m = m & ~np.isnan(A[col])
    n = int(m.sum())
    if n < 30:
        return None
    d = (A["actual"] - A[col])[m]
    ab = (d > 0).astype(float)
    cl = A["cluster"][m]
    return dict(n=n, lvl=float(A[col][m].mean()), y=float(A["actual"][m].mean()), mean=float(d.mean()),
                zm=float(d.mean() / max(cse(d, cl), 1e-12)), med=float(np.median(d)), above=float(ab.mean()),
                za=float((ab.mean() - 0.5) / max(cse(ab, cl), 1e-12)))


def cell(b, mean=False):
    if b is None:
        return "n/a"
    if mean:
        return f"{b['mean']:+.2f} (z {b['zm']:+.1f})"
    return f"{b['med']:+.2f}, {100 * b['above']:.1f}% (z {b['za']:+.1f})"


def starters(A):
    return {p: top_mask(A, p, START[p]) for p in POS}


def bias(log=print):
    A = load()
    ST = starters(A)
    res = {}
    log("\n### 1a. Scored minus served, pooled 2021-26 (median miss, share above, z v 50%; mean miss v the median; "
        "mean miss v a walk-forward mean)\n")
    log("| Position | Rows | n | Served | Scored | Median miss, above | Mean miss v median | Mean miss v walk-forward mean, above it |\n|---|---|---|---|---|---|---|---|")
    for p in POS:
        base = A["k"] & (A["pos"] == p)
        half = top_mask(A, p, START[p] // 2)
        for nm, m in ((f"starters (top {START[p]})", ST[p]), (f"top {START[p] // 2}", half),
                      (f"next {START[p]} (ranks {START[p] + 1}-{2 * START[p]})", top_mask(A, p, 2 * START[p], lo=START[p])),
                      ("the rest", base & ~ST[p]), ("all", base)):
            b, bm = stat(A, m), stat(A, m, "mean_c")
            res[f"{p}|{nm}"] = dict(med=b, mean=bm)
            log(f"| {p} | {nm} | {b['n']} | {b['lvl']:.1f} | {b['y']:.1f} | {cell(b)} | {cell(b, True)} | "
                f"{cell(bm, True)}, {100 * bm['above']:.1f}% |")
    log("\n### 1b. Starters by season: median miss, share above (z v 50%)\n")
    log("| Position | Number | " + " | ".join(str(s) for s in T) + " |\n|---|---|" + "---|" * len(T))
    for p in POS:
        for col, nm in (("served", "served (today)"), ("old", "constant shift"), ("champ", "Base"), ("sleeper", "Sleeper")):
            m = top_mask(A, p, START[p], col=col) if col != "old" else top_mask(A, p, START[p], col="old")
            log(f"| {p} | {nm} | " + " | ".join(cell(stat(A, m & (A["season"] == s), col)) for s in T) + " |")
        if p == "WR":       # the McConkey report's cut (top 24), for a like-for-like read of its 1.4 and 1.8
            for col, nm in (("served", "top 24, served (today)"), ("old", "top 24, constant shift")):
                m = top_mask(A, p, 24, col=col)
                log(f"| {p} | {nm} | " + " | ".join(cell(stat(A, m & (A["season"] == s), col)) for s in T) + " |")
    log("\n### 1c. Starters by season: mean miss v the walk-forward mean (z), and the rest's\n")
    log("| Position | Rows | " + " | ".join(str(s) for s in T) + " |\n|---|---|" + "---|" * len(T))
    for p in POS:
        base = A["k"] & (A["pos"] == p)
        for nm, m in (("starters", ST[p]), ("the rest", base & ~ST[p])):
            log(f"| {p} | {nm} | " + " | ".join(cell(stat(A, m & (A["season"] == s), "mean_c"), True) for s in T) + " |")
    log("\n### 1d. Is the season pattern more than chance? Starters' share above the served number\n")
    log("| Position | Pooled | Season spread chi2 (5 df) | p | Seasons at |z| 2+ |\n|---|---|---|---|---|")
    for p in POS:
        zs = []
        pooled = stat(A, ST[p])
        for s in T:
            b = stat(A, ST[p] & (A["season"] == s))
            se = (b["above"] - 0.5) / b["za"] if b["za"] else float("nan")
            zs.append((b["above"] - pooled["above"]) / abs(se))
        chi = float(np.sum(np.square(zs)))
        log(f"| {p} | {100 * pooled['above']:.1f}% (z {pooled['za']:+.1f}) | {chi:.1f} | {chi2_p(chi, 5):.3f} | "
            f"{sum(abs(z) >= 2 for z in zs)} |")
        res[f"{p}|chi"] = chi
    (OUT / "bias.json").write_text(json.dumps(res, indent=1, default=float))
    return res


def chi2_p(x, k):
    """Upper tail of chi-square with k df (series; k odd or even)."""
    if k % 2 == 0:
        t, s = math.exp(-x / 2), 0.0
        term = 1.0
        for i in range(k // 2):
            s += term
            term *= (x / 2) / (i + 1)
        return t * s
    p = math.erfc(math.sqrt(x / 2))
    term = math.sqrt(2 * x / math.pi) * math.exp(-x / 2)
    for i in range(1, k, 2):
        p += term
        term *= x / (i + 2)
    return p


# ------------------------------------------------------------------------------------------------------ cause
def grp(A, log, title, groups, col="served"):
    log(f"\n**{title}**\n")
    log("| Rows | n | Served | Median miss, above | Mean miss v walk-forward mean | 2024 above | 2026 above |\n|---|---|---|---|---|---|---|")
    for nm, m in groups:
        b = stat(A, m, col)
        if b is None:
            log(f"| {nm} | {int(m.sum())} | too few | | | | |")
            continue
        f = lambda s: (lambda q: "n/a" if q is None else f"{100 * q['above']:.0f}% ({q['n']})")(stat(A, m & (A["season"] == s), col))  # noqa: E731
        log(f"| {nm} | {b['n']} | {b['lvl']:.1f} | {cell(b)} | {cell(stat(A, m, 'mean_c'), True)} | {f(2024)} | {f(2026)} |")


def cause(log=print):
    A = load()
    ST = starters(A)
    order = A["season"] * 100 + A["week"]
    y = A["actual"]
    log("\n### 2a. Stat lines: what starters did, by season (per game; points on PPR weights)\n")
    log("| Position | Season | n | Served | Scored | Miss (mean) | Targets | Carries | Catch points | Yard points | TD points | TD points over the pooled line at his served level | Yard + catch points over the line |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    comp = {}
    for p in POS:
        m = ST[p] & ~np.isnan(A["a_rec"])
        td = 6 * (A["a_rectd"] + A["a_rushtd"])
        yd = 0.1 * (A["a_recyd"] + A["a_rushyd"])
        rc = A["a_rec"]
        X = np.column_stack([np.ones(m.sum()), A["served"][m]])
        fit = lambda v: X @ np.linalg.lstsq(X, v[m], rcond=None)[0]     # noqa: E731
        etd, eyr = np.full(len(y), np.nan), np.full(len(y), np.nan)
        etd[m], eyr[m] = fit(td), fit(yd + rc)
        for s in T:
            q = m & (A["season"] == s)
            d_td, d_yr = (td - etd)[q], (yd + rc - eyr)[q]
            cl = A["cluster"][q]
            comp[f"{p}|{s}"] = dict(td=float(d_td.mean()), yr=float(d_yr.mean()))
            log(f"| {p} | {s} | {int(q.sum())} | {A['served'][q].mean():.1f} | {y[q].mean():.1f} | {(y - A['served'])[q].mean():+.2f} | "
                f"{A['a_tgt'][q].mean():.1f} | {A['a_car'][q].mean():.1f} | {rc[q].mean():.1f} | {yd[q].mean():.1f} | {td[q].mean():.2f} | "
                f"{d_td.mean():+.2f} (z {d_td.mean() / cse(d_td, cl):+.1f}) | {d_yr.mean():+.2f} (z {d_yr.mean() / cse(d_yr, cl):+.1f}) |")
    log("\n### 2b. Starters only, by point-in-time group\n")
    for p in POS:
        s_ = ST[p]
        use = A["om_csh_c"] if p == "RB" else A["om_tsh_c"]
        qs = np.nanquantile(use[s_], [1 / 3, 2 / 3])
        nm = "carry share" if p == "RB" else "target share"
        G = [(f"{nm} input, low third (under {100 * qs[0]:.0f}%)", s_ & (use < qs[0])),
             (f"middle third", s_ & (use >= qs[0]) & (use < qs[1])),
             (f"high third ({100 * qs[1]:.0f}%+)", s_ & (use >= qs[1]))]
        imp = A["implied"]
        G += [("implied under 19", s_ & (imp < 19)), ("implied 19-25", s_ & (imp >= 19) & (imp < 25)),
              ("implied 25+", s_ & (imp >= 25)),
              ("rank member served", s_ & A["rank"]), ("rank member not served", s_ & ~A["rank"]),
              ("lean to the Base applied (w > 0)", s_ & (A["lw"] > 0.01)), ("no lean", s_ & (A["lw"] <= 0.01))]
        if p != "RB":
            # the pro-rata denominator: the row's own share input against the volume model's share
            lag = A["share"] - A["om_tsh_c"]
            G += [("share input 5+ points under the volume model's share", s_ & (lag >= .05)),
                  ("2-5 under", s_ & (lag >= .02) & (lag < .05)), ("within 2", s_ & (np.abs(lag) < .02)),
                  ("share input 2+ over", s_ & (lag <= -.02))]
        tdq = np.nanquantile(A["om_td"][s_], [1 / 3, 2 / 3])
        G += [(f"recent TD rate, low third (under {tdq[0]:.2f} a game)", s_ & (A["om_td"] < tdq[0])),
              ("middle third", s_ & (A["om_td"] >= tdq[0]) & (A["om_td"] < tdq[1])),
              (f"high third ({tdq[1]:.2f}+)", s_ & (A["om_td"] >= tdq[1])),
              ("weeks 2-6", s_ & (A["week"] <= 6)), ("weeks 7-12", s_ & (A["week"] >= 7) & (A["week"] <= 12)),
              ("weeks 13+", s_ & (A["week"] >= 13)),
              ("rookie", s_ & (A["om_rookie"] > 0)), ("years 2-4", s_ & (A["om_rookie"] == 0) & (A["om_yrs"] <= 4)),
              ("years 5+", s_ & (A["om_yrs"] >= 5))]
        grp(A, log, f"{p} starters (top {START[p]})", G)
    log("\n### 2c. The Blend's members on today's starters, each with its own walk-forward constant shift\n")
    log("| Position | Member | Starters: median miss, above | 2024 | 2026 | The rest | MAE on starters |\n|---|---|---|---|---|---|---|")
    for p in POS:
        base = A["k"] & (A["pos"] == p)
        for col, nm in (("l2", "median regression (L2)"), ("m1", "boosted trees (M1)"), ("alt", f"recipe {ALT[p]}"),
                        ("r3", "rank recipe (R3)"), ("champ", "Base"), ("served", "served"), ("sleeper", "Sleeper (benchmark)")):
            v = A[col].copy()
            if col in ("l2", "m1", "alt", "r3"):
                c, _ = wshift(v, y, order, base & ~np.isnan(v))
                v = np.maximum(v + c, 0.0)
            A["_m"] = v
            b = stat(A, ST[p], "_m")
            mae = float(np.abs(y - v)[ST[p] & ~np.isnan(v)].mean())
            log(f"| {p} | {nm} | {cell(b)} | {cell(stat(A, ST[p] & (A['season'] == 2024), '_m'))} | "
                f"{cell(stat(A, ST[p] & (A['season'] == 2026), '_m'))} | {cell(stat(A, base & ~ST[p], '_m'))} | {mae:.3f} |")
    log("\n### 2d. Slope: scored on served among starters (1 = no shrinkage), and the level a calibrated median needs\n")
    log("| Position | Median-regression slope of scored on served, starters | all rows | Median miss by served band |\n|---|---|---|---|")
    for p in POS:
        base = A["k"] & (A["pos"] == p)
        sl = lambda m: qslope(A["served"][m], y[m])      # noqa: E731
        edges = (0, 4, 7, 10, 13, 16, 99)
        bands = " ; ".join(f"{lo}-{hi if hi < 99 else '+'}: {np.median((y - A['served'])[base & (A['served'] >= lo) & (A['served'] < hi)]):+.2f}"
                           for lo, hi in zip(edges, edges[1:]) if (base & (A['served'] >= lo) & (A['served'] < hi)).sum() >= 100)
        log(f"| {p} | {sl(ST[p]):.3f} | {sl(base):.3f} | {bands} |")
    (OUT / "cause.json").write_text(json.dumps(comp, indent=1))


def qslope(x, y, iters=60):
    """Median-regression slope by iteratively reweighted least squares."""
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        w = 1.0 / np.maximum(np.abs(y - X @ b), 1e-3)
        b = np.linalg.lstsq(X * w[:, None] ** 0.5, y * w ** 0.5, rcond=None)[0]
    return float(b[1])


# ----------------------------------------------------------------------------------------------------- decide
def decide(log=print):
    """Calls a level tilt can flip. Inside a position a rising correction keeps the order, so only (a) a FLEX call
    across positions and (b) a gain bar (waivers' 0.5 a week) can change."""
    A = load()
    y = A["actual"]
    order = A["season"] * 100 + A["week"]
    fix = np.where(np.isnan(A["lvl_served"]), A["served"], A["lvl_served"])       # every position on its level table
    log("\n### 3a. The size of the correction a point-in-time level table makes (level table minus today's served)\n")
    log("| Position | Starters: mean move | largest up / down | The rest: mean move | Same-position pairs whose order flips |\n|---|---|---|---|---|")
    ST = starters(A)
    for p in POS:
        base = A["k"] & (A["pos"] == p)
        d = fix - A["served"]
        flips = tot = 0
        for o in np.unique(order[base]):
            i = np.where(base & (order == o))[0]
            a, b = np.subtract.outer(A["served"][i], A["served"][i]), np.subtract.outer(fix[i], fix[i])
            tot += int((a > 0).sum())
            flips += int(((a > 0) & (b < 0)).sum())
        log(f"| {p} | {d[ST[p]].mean():+.2f} | {d[ST[p]].max():+.2f} / {d[ST[p]].min():+.2f} | {d[base & ~ST[p]].mean():+.2f} | "
            f"{flips} of {tot} |")
    log("\n### 3b. FLEX calls across positions (pairs in the same week, both served 7+, within 3 points)\n")
    log("| Seasons | Pairs | Order flips with every position on its level table | Today picks the higher scorer | With the table | Flipped pairs: today right | table right |\n|---|---|---|---|---|---|---|")
    for nm, seasons in (("2021-26", T), ("2026", [2026]), ("2024", [2024])):
        n = fl = r0 = r1 = f0 = f1 = 0
        for o in np.unique(order[A["k"] & np.isin(A["season"], seasons)]):
            i = np.where(A["k"] & (order == o) & (A["served"] >= 7))[0]
            for a in range(len(i)):
                for b in range(a + 1, len(i)):
                    ia, ib = i[a], i[b]
                    if A["pos"][ia] == A["pos"][ib] or abs(A["served"][ia] - A["served"][ib]) > 3 or y[ia] == y[ib]:
                        continue
                    d0, d1 = A["served"][ia] - A["served"][ib], fix[ia] - fix[ib]
                    if d0 == 0 or d1 == 0:
                        continue
                    n += 1
                    ok0, ok1 = (d0 > 0) == (y[ia] > y[ib]), (d1 > 0) == (y[ia] > y[ib])
                    r0 += ok0
                    r1 += ok1
                    if (d0 > 0) != (d1 > 0):
                        fl += 1
                        f0 += ok0
                        f1 += ok1
        log(f"| {nm} | {n} | {fl} ({100 * fl / max(n, 1):.1f}%) | {100 * r0 / max(n, 1):.1f}% | {100 * r1 / max(n, 1):.1f}% | "
            f"{f0} | {f1} |")
    log("\n### 3c. Waiver bar: a starter-level player against one below the line, same position (gain bar 0.5)\n")
    log("| Position | Pairs (starter v a player ranked in the next group, same week) | Gain crosses 0.5 with the table | Share | Mean change in the gain | Starter outscored him (share) | by (mean points) | our gain (mean) |\n|---|---|---|---|---|---|---|---|")
    for p in POS:
        nx = top_mask(A, p, 2 * START[p], lo=START[p])
        n = cr = 0
        dg, win, real, ours = [], [], [], []
        for o in np.unique(order[A["k"] & (A["pos"] == p)]):
            a, b = np.where(ST[p] & (order == o))[0], np.where(nx & (order == o))[0]
            if not len(a) or not len(b):
                continue
            g0 = np.subtract.outer(A["served"][a], A["served"][b])
            g1 = np.subtract.outer(fix[a], fix[b])
            n += g0.size
            cr += int(((g0 >= .5) != (g1 >= .5)).sum())
            dg.append((g1 - g0).mean())
            yy = np.subtract.outer(y[a], y[b])
            win.append((yy > 0).mean())
            real.append(yy.mean())
            ours.append(g0.mean())
        log(f"| {p} | {n} | {cr} | {100 * cr / max(n, 1):.2f}% | {np.mean(dg):+.2f} | {100 * np.mean(win):.1f}% | "
            f"{np.mean(real):+.2f} | {np.mean(ours):+.2f} |")
    log("\n### 3d. Starter v next group on the mean: what a waiver sum is under by\n")
    log("| Position | Season | Scored gap (starters - next group) | Served gap (median) | Walk-forward mean gap | Under by (median) | Under by (mean) |\n|---|---|---|---|---|---|---|")
    for p in POS:
        nx = top_mask(A, p, 2 * START[p], lo=START[p])
        for s in ["all"] + T:
            q = np.ones(len(y), bool) if s == "all" else A["season"] == s
            a, b = ST[p] & q, nx & q
            gy = y[a].mean() - y[b].mean()
            gs = A["served"][a].mean() - A["served"][b].mean()
            gm = A["mean_c"][a].mean() - A["mean_c"][b].mean()
            log(f"| {p} | {s} | {gy:+.2f} | {gs:+.2f} | {gm:+.2f} | {gy - gs:+.2f} | {gy - gm:+.2f} |")


# ------------------------------------------------------------------------------------------- register / score
HI_LINE = 25.0      # the team's implied total from which starters ran over the number (table 2b, RB and TE)
IDEAS = {
    "RB starters over": [
        ("rb_hi_line", True,
         "RB rows whose team's implied total is 25+: served x (1 + g); g = weighted median of scored/served - 1 "
         "(weights served, rows served 1+) on earlier graded implied-25+ rows minus the same on earlier other rows, "
         "walk-forward, 0 until 100 earlier 25+ rows, clipped +-0.3. Every RB row at 25+, not starters only. "
         "Targeted rows: each week's top 24 by today's number at 25+."),
        ("rb_level_shift", False,
         "diagnostic: the walk-forward median shift read by level (blend_model.level_shift_table) in place of the "
         "constant, as at WR")],
    "TE starters over": [
        ("te_hi_line", True, "TE: the same implied-25+ layer as rb_hi_line. Targeted rows: top 12 at 25+."),
        ("te_level_shift", False, "diagnostic: the level table in place of the constant shift")],
    "WR starters over": [
        ("wr_no_primary", True,
         "WR: no change. Nothing stands out after the level shift (starters 51.0% above, z 1.1; season spread within "
         "chance), so the registered primary is today's number through the same path (scores 0)."),
        ("wr_season_top", False,
         "diagnostic: on top of the level shift, rows whose unleaned number is 10+ add this season's own median miss "
         "of earlier 10+ rows, shrunk k/(k+100)"),
        ("wr_hi_line", False, "diagnostic: the implied-25+ layer at WR"),
        ("wr_level_shift_check", False,
         "diagnostic: today's level shift against the constant (the adopted change, re-scored on this frame)")],
}


def wmedian(x, w):
    o = np.argsort(x, kind="stable")
    c = np.cumsum(w[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def hi_line(A, pos):
    """The registered implied-25+ layer: (number, {week: g})."""
    order = A["season"] * 100 + A["week"]
    m = A["k"] & (A["pos"] == pos)
    ev = A["implied"] >= HI_LINE
    ok = m & (A["served"] >= 1.0)
    ratio = A["actual"] / np.maximum(A["served"], 1.0) - 1.0
    out, par = A["served"].copy(), {}
    for o in np.unique(order[m]):
        pe, po = ok & ev & (order < o), ok & ~ev & (order < o)
        g = 0.0
        if pe.sum() >= 100 and po.sum() >= 100:
            g = wmedian(ratio[pe], A["served"][pe]) - wmedian(ratio[po], A["served"][po])
            g = float(np.clip(g, -0.3, 0.3))
        rows = m & ev & (order == o)
        out[rows] = np.maximum(A["served"][rows] * (1 + g), 0.0)
        par[int(o)] = round(g, 4)
    return out, par


def register():
    reg = P.Registry(REG)
    for idea, vs in IDEAS.items():
        for name, primary, spec in vs:
            reg.register(idea, name, spec, primary=primary)
    print(P.registry_table(REG))


def season_top(A, pos, floor=10.0, k0=100.0):
    order = A["season"] * 100 + A["week"]
    m = A["k"] & (A["pos"] == pos)
    raw = np.maximum(A["u"] + A["lvl"], 0.0)
    out = np.zeros(len(order))
    hi = m & (raw >= floor)
    for o in np.unique(order[m]):
        te = hi & (order == o)
        tr = hi & (order < o) & (A["season"] == o // 100)
        k = int(tr.sum())
        if k and te.any():
            out[te] = k / (k + k0) * float(np.median((A["actual"] - raw)[tr]))
    return out


def lean(A, raw):
    return np.where(np.isnan(A["champ"]), raw, np.maximum((1 - A["lw"]) * raw + A["lw"] * A["champ"], 0.0))


def judge(A, reg, idea, name, a, b, pos, log, only=None):
    D = SimpleNamespace(actual=A["actual"], cluster=A["cluster"])
    k = A["k"] & (A["pos"] == pos) & ~np.isnan(a) & ~np.isnan(b)
    per = {s: C.compare(D, a, b, k & (A["season"] == s)) for s in T}
    per = {s: d for s, d in per.items() if d.get("n")}
    tgt = top_mask(A, pos, START[pos])
    if only is not None:
        tgt = tgt & only
    sub = C.compare(D, a, b, k & tgt)
    v = P.verdict(per, subset=sub, sound=SOUND)
    reg.record(idea, name, {"summary": f"{pos} {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; starters "
                                       f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')}"})
    v = P.verdict(per, subset=sub, sound=SOUND, registry_entry=reg.entry(idea, name))
    f = lambda c: f"{100 * (c.get('pct') or 0):+.2f}% (z {c.get('z')})"       # noqa: E731
    s26 = C.compare(D, a, b, k & tgt & (A["season"] == 2026))
    A["_b"] = b
    before, after = stat(A, tgt), stat(A, tgt, "_b")
    log(f"| {name} | {100 * (v['pooled']['pct'] or 0):+.3f}% (z {v['pooled']['z']}) | {v['wins_or_ties']}/{len(per)} | "
        + " ".join(f"{100 * (d['pct'] or 0):+.2f}" for d in v["seasons"].values())
        + f" | z {v['seasons'][2026]['z']} | {f(sub)} | {f(s26)} | {100 * before['above']:.1f}% -> {100 * after['above']:.1f}% | "
        f"{v['path'] or 'fail'}{'' if v['adopt'] else ' (not adopted: ' + '; '.join(v['reasons'] or v['small_win'] or [str(v.get('registry'))]) + ')'} |")
    return dict(pooled=v["pooled"], seasons={s: [d["pct"], d["z"]] for s, d in v["seasons"].items()}, targeted=sub,
                targeted_2026=s26, path=v["path"], adopt=v["adopt"], two_se=v["two_se"], small_win=v["small_win"],
                sound_fails=v["reasons"], registry=v["registry"], expected_realised=v["expected_realised"])


def score(log=print):
    A = load()
    reg = P.Registry(REG)
    log("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows | Targeted 2026 | Targeted above the number | Verdict |\n|---|---|---|---|---|---|---|---|---|")
    out, par = {}, {}
    ev = A["implied"] >= HI_LINE
    for pos in POS:
        idea = f"{pos} starters over"
        b, par[pos] = hi_line(A, pos)
        if pos == "WR":
            out["wr_no_primary"] = judge(A, reg, idea, "wr_no_primary", A["served"], A["served"].copy(), pos, log)
            wr = lean(A, np.maximum(A["u"] + A["lvl"], 0.0) + season_top(A, "WR"))
            out["wr_season_top"] = judge(A, reg, idea, "wr_season_top", A["served"], wr, pos, log)
            out["wr_hi_line"] = judge(A, reg, idea, "wr_hi_line", A["served"], b, pos, log, only=ev)
            out["wr_level_shift_check"] = judge(A, reg, idea, "wr_level_shift_check", A["old"], A["served"], pos, log)
        else:
            nm = pos.lower()
            out[f"{nm}_hi_line"] = judge(A, reg, idea, f"{nm}_hi_line", A["served"], b, pos, log, only=ev)
            out[f"{nm}_level_shift"] = judge(A, reg, idea, f"{nm}_level_shift", A["served"], A["lvl_served"], pos, log)
    log("\ng by season (last week of each): " + "; ".join(
        f"{p} " + " ".join(f"{s}: {max((o, g) for o, g in par[p].items() if o // 100 == s)[1]:+.3f}" for s in T) for p in POS))
    (OUT / "score.json").write_text(json.dumps(dict(results=out, g=par), indent=1, default=float))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bias"
    {"frame": frame, "bias": bias, "cause": cause, "decide": decide, "register": register, "score": score}[cmd]()
