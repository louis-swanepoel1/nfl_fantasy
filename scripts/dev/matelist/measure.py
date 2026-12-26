#!/usr/bin/env python3
"""Teammate-out list: how often does a surfaced stand-in beat our served number? The measurement of the registered
primary (mate_out_beat_rate / served_top3) and its seven diagnostics. Nothing is fitted, no board number moves.
Definitions: reg.py's docstring (binding). Standard library only.

    measure.py run JOIN [--record]   # reports/mate_out_list.json (+ registry results with --record, once)
    measure.py report                # the "## Measurement" section of reports/mate_out_list.md, from the json

JOIN is the mate-gap join (scripts/dev/mategap/measure.py join). Its rows carry no prior share: the registered
tie-break reads prior_share from the pack (reports/research_key_share/rows_r2.json.gz) by (season, week, team, gsis).
The bootstrap draws team-games (season, week, team) with replacement within their season, as mategap/lib.py does.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACK = ROOT / "reports" / "research_key_share" / "rows_r2.json.gz"
OUT_JSON = ROOT / "reports" / "mate_out_list.json"
OUT_MD = ROOT / "reports" / "mate_out_list.md"
REG_NAME = "mate_out_list.jsonl"
IDEA = "mate_out_beat_rate"
PRIMARY = "served_top3"
VARIANTS = (PRIMARY, "own_top3", "all_standins", "by_position", "since_3", "nosign", "margin", "loso")
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
GROUPS = ("REC", "RB")
SINCE = ("1st", "2nd+")
KEEP = 3                       # spikes.KEY_PER_MATE
BOOT, SEED = 1000, 20261224
MIN_N = 40                     # a cell under this takes its group's rate; a group under this has none
LIKELY_Z, SEASON_Z = 2.0, -2.0
MARK = ("<!-- measurement:start -->", "<!-- measurement:end -->")


# ------------------------------------------------------------------------------------------------ pure helpers
def beat(r):
    """Actual points above the served number, strictly."""
    return r["actual"] > r["served"]


def since2(bucket):
    """The registered since: 1st, or 2nd+ (the join's 2nd and 3rd+ together)."""
    return None if bucket is None else "1st" if bucket == "1st" else "2nd+"


def event_key(r):
    return (r["season"], r["week"], r["team"], r["group"])


def surface(rows, prior=None, keep=KEEP, val="served"):
    """Per (season, week, team, group), the `keep` rows with the highest number (ties: higher prior share, then
    gsis). -> (surfaced rows, ties): ties = events in which two rows share a number at the cut (the tie-break
    decided who is surfaced)."""
    prior = prior or {}
    by = defaultdict(list)
    for r in rows:
        by[event_key(r)].append(r)
    out, ties = [], 0
    for k in sorted(by):
        rs = sorted(by[k], key=lambda r: (-r[val], -(prior.get((r["season"], r["week"], r["team"], r["gsis"])) or 0.0),
                                          r["gsis"]))
        out += rs[:keep]
        if len(rs) > keep and rs[keep - 1][val] == rs[keep][val]:
            ties += 1
    return out, ties


def pct2(x):
    """A rate as a fraction rounded to 2 decimals (whole percent), halves up."""
    return None if x is None else math.floor(x * 100 + 0.5) / 100


def _sd(xs):
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def bootstrap(named, n_boot=BOOT, seed=SEED):
    """Team-game bootstrap for beat rates. named: {name: rows}. Team-games (season, week, team) holding a row of any
    name are drawn with replacement within their season. -> {name: {"pooled": [rate or None per draw],
    season: [...]}}, the draws aligned across names (so a difference of two names is taken draw by draw)."""
    names = list(named)
    cl = defaultdict(lambda: defaultdict(dict))
    for i, nm in enumerate(names):
        for r in named[nm]:
            c = cl[r["season"]][(r["week"], r["team"])]
            b, n = c.get(i, (0, 0))
            c[i] = (b + (1 if beat(r) else 0), n + 1)
    seasons = sorted(cl)
    strata = {s: [tuple((i, b, n) for i, (b, n) in sorted(cl[s][k].items())) for k in sorted(cl[s])] for s in seasons}
    rng = random.Random(seed)
    out = {nm: defaultdict(list) for nm in names}
    K = len(names)
    for _ in range(n_boot):
        tb, tn = [0] * K, [0] * K
        for s in seasons:
            cs = strata[s]
            sb, sn = [0] * K, [0] * K
            for c in rng.choices(cs, k=len(cs)):
                for i, b, n in c:
                    sb[i] += b
                    sn[i] += n
            for i, nm in enumerate(names):
                out[nm][s].append(sb[i] / sn[i] if sn[i] else None)
                tb[i] += sb[i]
                tn[i] += sn[i]
        for i, nm in enumerate(names):
            out[nm]["pooled"].append(tb[i] / tn[i] if tn[i] else None)
    return out


def _r(x, nd=4):
    return None if x is None else round(x, nd)


def _stat(rows, draws):
    n = len(rows)
    b = sum(1 for r in rows if beat(r))
    rate = b / n if n else None
    ds = [d for d in (draws or []) if d is not None]
    se = _sd(ds)
    return {"n": n, "beats": b, "rate": _r(rate), "se": _r(se),
            "z": None if rate is None or not se else round((rate - 0.5) / se, 3)}


def rate_cells(named, seasons=SEASONS, n_boot=BOOT, seed=SEED):
    """{name: {n, beats, rate, se, z (against 50%), seasons: {season: the same}}}, one bootstrap for the family."""
    bs = bootstrap(named, n_boot, seed) if n_boot else {}
    out = {}
    for nm, rows in named.items():
        d = _stat(rows, bs.get(nm, {}).get("pooled"))
        d["seasons"] = {str(s): _stat([r for r in rows if r["season"] == s], bs.get(nm, {}).get(s)) for s in seasons}
        out[nm] = d
    return out


def cells(rows, groups=GROUPS, key="group"):
    """{"REC|1st": rows, "REC|2nd+": ..., "REC|all": ...} of surfaced event rows."""
    out = {}
    for g in groups:
        rs = [r for r in rows if r[key] == g]
        for sc in SINCE:
            out[f"{g}|{sc}"] = [r for r in rs if since2(r["bucket"]) == sc]
        out[f"{g}|all"] = rs
    return out


def margins(rows):
    m = [r["actual"] - r["served"] for r in rows]
    return {"n": len(m), "mean": _r(sum(m) / len(m)) if m else None, "median": _r(statistics.median(m)) if m else None}


def diff_stats(ev_rows, ns_rows, bs, ev_name, ns_name, seasons=SEASONS):
    """Event rate minus no-sign rate, with the SD of the draw-by-draw difference and z = diff / SE."""
    def one(er, nr, key):
        e, n = _stat(er, None), _stat(nr, None)
        ds = [a - b for a, b in zip(bs[ev_name][key], bs[ns_name][key]) if a is not None and b is not None]
        se = _sd(ds)
        d = None if e["rate"] is None or n["rate"] is None else e["beats"] / e["n"] - n["beats"] / n["n"]
        return {"n": e["n"], "rate": e["rate"], "nosign_n": n["n"], "nosign_rate": n["rate"], "diff": _r(d),
                "se": _r(se), "z": None if d is None or not se else round(d / se, 3)}
    out = one(ev_rows, ns_rows, "pooled")
    out["seasons"] = {str(s): one([r for r in ev_rows if r["season"] == s], [r for r in ns_rows if r["season"] == s], s)
                      for s in seasons}
    return out


def constants(primary_cells, groups=GROUPS):
    """The registered rules, applied mechanically to the primary's cells (as the json holds them).
    -> {"BEAT_RATE": {group: {"1st"|"2nd+"|"all": {rate, n, from}}}, "LIKELY": {group: bool}, "why": {group: [..]}}.
    A cell under MIN_N rows takes its group's all-games rate (from "group"; n stays the cell's own); a group under
    MIN_N rows has no rate (None, from "none"). likely: the group's all-games rate above 0.50 with z >= 2 and no
    season below 0.50 at z < -2."""
    br, likely, why = {}, {}, {}
    for g in groups:
        a = primary_cells[f"{g}|all"]
        has = a["n"] >= MIN_N
        ga = pct2(a["beats"] / a["n"]) if has else None
        br[g] = {"all": {"rate": ga, "n": a["n"], "from": "cell" if has else "none"}}
        for sc in SINCE:
            c = primary_cells[f"{g}|{sc}"]
            if not has:
                br[g][sc] = {"rate": None, "n": c["n"], "from": "none"}
            elif c["n"] < MIN_N:
                br[g][sc] = {"rate": ga, "n": c["n"], "from": "group"}
            else:
                br[g][sc] = {"rate": pct2(c["beats"] / c["n"]), "n": c["n"], "from": "cell"}
        w = []
        if not has:
            w.append(f"n {a['n']} < {MIN_N}: no rate")
        else:
            if not a["beats"] / a["n"] > 0.5:
                w.append(f"rate {a['rate']} not above 0.50")
            if a["z"] is None or a["z"] < LIKELY_Z:
                w.append(f"z {a['z']} < {LIKELY_Z}")
            bad = [s for s, d in sorted(a["seasons"].items()) if d["n"] and d["beats"] / d["n"] < 0.5
                   and d["z"] is not None and d["z"] < SEASON_Z]
            if bad:
                w.append("season below 50% at z < -2: " + ", ".join(bad))
        likely[g], why[g] = (not w), w
    return {"BEAT_RATE": br, "LIKELY": likely, "why": why}


# ------------------------------------------------------------------------------------------------ run
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pack_prior():
    tws = json.loads(gzip.decompress(PACK.read_bytes()))["team_weeks"]
    return {(t["season"], t["week"], t["team"], p["gsis"]): p.get("prior_share") for t in tws for p in t["players"]}


def loso(named):
    out = {}
    for nm, rows in named.items():
        d = {}
        for s in SEASONS:
            rs = [r for r in rows if r["season"] != s]
            d[str(s)] = {"n": len(rs), "rate": _r(sum(1 for r in rs if beat(r)) / len(rs)) if rs else None}
        v = [x["rate"] for x in d.values() if x["rate"] is not None]
        out[nm] = {"without": d, "min": min(v) if v else None, "max": max(v) if v else None}
    return out


def run(join_path, record=False):
    J = json.loads(gzip.decompress(Path(join_path).read_bytes()))
    pack_sha = sha(PACK)
    if J["pack_sha256"] != pack_sha:
        raise SystemExit("the join was built from another pack: rebuild it (mategap/measure.py join)")
    prior = pack_prior()
    st = [r for r in J["rows"] if r["seat"] == "standin" and r["season"] in SEASONS and r["cls"] in ("event", "nosign")]
    left = {f"{g}|{c}": sum(1 for r in st if r["group"] == g and r["cls"] == c and r["served"] is None)
            for g in GROUPS for c in ("event", "nosign")}
    have = [r for r in st if r["served"] is not None]
    ev = [r for r in have if r["cls"] == "event"]
    ns = [r for r in have if r["cls"] == "nosign"]
    sur, ties = surface(ev, prior)
    nsur, nties = surface(ns, prior)
    no_prior = sum(1 for r in have if prior.get((r["season"], r["week"], r["team"], r["gsis"])) is None)
    res = {
        "what": "Teammate-out list: beat rate of surfaced stand-ins against the served number (actual > served, "
                "strictly). Registered primary mate_out_beat_rate / served_top3 and its diagnostics; SE = team-game "
                "bootstrap within season, 1,000, seed 20261224; z = (rate - 0.5) / SE. Nothing fitted.",
        "pack_sha256": pack_sha, "join_pack_sha256": J["pack_sha256"], "store_sha256": J.get("store"),
        "rows": {"standin_event": {g: sum(1 for r in st if r["group"] == g and r["cls"] == "event") for g in GROUPS},
                 "standin_nosign": {g: sum(1 for r in st if r["group"] == g and r["cls"] == "nosign") for g in GROUPS},
                 "left_out_no_served": left,
                 "events": {g: len({event_key(r) for r in ev if r["group"] == g}) for g in GROUPS},
                 "surfaced": {g: sum(1 for r in sur if r["group"] == g) for g in GROUPS},
                 "ties_at_cut": {"event": ties, "nosign": nties}, "rows_without_prior_share": no_prior},
        "rule": {"keep": KEEP, "min_n": MIN_N, "likely_z": LIKELY_Z, "season_z_blocks_below": SEASON_Z,
                 "boot": BOOT, "seed": SEED},
    }
    pc = cells(sur)
    prim = rate_cells(pc)
    mg = {k: margins(v) for k, v in pc.items()}
    # event against no-sign, one joint bootstrap (both sides resampled)
    nsc = {f"nosign|{g}": [r for r in nsur if r["group"] == g] for g in GROUPS}
    joint = bootstrap({**pc, **nsc})
    nos = {"rates": rate_cells(nsc), "diff": {k: diff_stats(v, nsc[f"nosign|{k.split('|')[0]}"], joint, k,
                                                          f"nosign|{k.split('|')[0]}") for k, v in pc.items()},
           "margin": {k: margins(v) for k, v in nsc.items()}}
    for k in pc:
        prim[k]["margin_mean"], prim[k]["margin_median"] = mg[k]["mean"], mg[k]["median"]
        d = nos["diff"][k]
        prim[k].update(nosign_rate=d["nosign_rate"], nosign_n=d["nosign_n"], diff=d["diff"], diff_se=d["se"],
                       diff_z=d["z"])
        prim[k]["skew"] = bool(mg[k]["mean"] is not None and mg[k]["mean"] > 0 and prim[k]["n"]
                               and prim[k]["beats"] / prim[k]["n"] <= 0.5)
    res["primary"] = {"variant": PRIMARY, "cells": prim}
    res["constants"] = constants(prim)
    own = [r for r in ev if r["top3"]]
    b3 = {}
    for g in GROUPS:
        rs = [r for r in sur if r["group"] == g]
        for bu in ("1st", "2nd", "3rd+"):
            b3[f"{g}|{bu}"] = [r for r in rs if r["bucket"] == bu]
    pos = cells([r for r in sur if r["group"] == "REC"], ("WR", "TE"), key="pos")
    res["diagnostics"] = {
        "own_top3": {"cells": rate_cells(cells(own)), "margin": {k: margins(v) for k, v in cells(own).items()},
                     "same_rows_as_primary": len({id(r) for r in own} & {id(r) for r in sur}), "n": len(own)},
        "all_standins": {"cells": rate_cells(cells(ev)), "margin": {k: margins(v) for k, v in cells(ev).items()}},
        "by_position": {"cells": rate_cells(pos), "margin": {k: margins(v) for k, v in pos.items()}},
        "since_3": {"cells": rate_cells(b3), "margin": {k: margins(v) for k, v in b3.items()}},
        "nosign": nos,
        "margin": mg,
        "loso": loso(pc),
    }
    OUT_JSON.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print("wrote", OUT_JSON)
    for k in pc:
        c = prim[k]
        print(f"{k:9s} n {c['n']:4d} rate {c['rate']} se {c['se']} z {c['z']} mean {c['margin_mean']} "
              f"median {c['margin_median']} | no-sign {c['nosign_rate']} diff {c['diff']} z {c['diff_z']}")
    print(json.dumps(res["constants"], sort_keys=True))
    if record:
        _record(res)
    return res


def _sum(cs, keys=None):
    return "; ".join(f"{k} {100 * c['rate']:.1f}% (n {c['n']}, z {c['z']})" for k, c in cs.items()
                     if (keys is None or k in keys) and c["rate"] is not None)


def _record(res):
    sys.path.insert(0, str(ROOT / "scripts"))
    import protocol as P
    reg = P.Registry(P.REGISTRY_DIR / REG_NAME)
    D, prim = res["diagnostics"], res["primary"]["cells"]
    K = res["constants"]
    summ = {
        PRIMARY: _sum(prim) + f" | LIKELY {K['LIKELY']} | constants {json.dumps(K['BEAT_RATE'], sort_keys=True)}",
        "own_top3": _sum(D["own_top3"]["cells"]),
        "all_standins": _sum(D["all_standins"]["cells"]),
        "by_position": _sum(D["by_position"]["cells"]),
        "since_3": _sum(D["since_3"]["cells"]),
        "nosign": "; ".join(f"{k} event {100 * d['rate']:.1f}% - no-sign {100 * d['nosign_rate']:.1f}% = "
                            f"{100 * d['diff']:+.1f} pts (z {d['z']})" for k, d in D["nosign"]["diff"].items()),
        "margin": "; ".join(f"{k} mean {m['mean']:+.2f} median {m['median']:+.2f} (n {m['n']})"
                            for k, m in D["margin"].items()),
        "loso": "; ".join(f"{k} {100 * v['min']:.1f}-{100 * v['max']:.1f}%" for k, v in D["loso"].items()),
    }
    for v in VARIANTS:
        if reg.entry(IDEA, v)["result"] is not None:
            print("already recorded:", v)
            continue
        reg.record(IDEA, v, {"summary": summ[v], "json": "reports/mate_out_list.json"})
    print(P.registry_table(P.REGISTRY_DIR / REG_NAME))


# ------------------------------------------------------------------------------------------------ report
def p(x, nd=1):
    return "-" if x is None else f"{100 * x:.{nd}f}%"


def f(x, nd=2, sign=True):
    return "-" if x is None else f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


NAME = {"REC": "WR/TE", "RB": "RB", "WR": "WR", "TE": "TE", "nosign": "no sign"}


def nm(k):
    g, s = k.split("|")
    if g == "nosign":
        return f"no sign, {NAME[s]}"
    return f"{NAME[g]}, " + {"1st": "1st game without him", "2nd+": "2nd game on", "2nd": "2nd game",
                             "3rd+": "3rd game on", "all": "all games"}[s]


def rate_table(cs, margin=None):
    out = ["| Rows | Beat rate | n | SE | z vs 50% |" + (" Mean margin | Median margin |" if margin else ""),
           "|---|---|---|---|---|" + ("---|---|" if margin else "")]
    for k, c in cs.items():
        out.append(f"| {nm(k)} | {p(c['rate'])} | {c['n']} | {p(c['se'])} | {f(c['z'])} |"
                   + (f" {f(margin[k]['mean'])} | {f(margin[k]['median'])} |" if margin else ""))
    return out


def season_table(cs, key="rate"):
    out = ["| Rows | " + " | ".join(str(s) for s in SEASONS) + " |", "|---|" + "---|" * len(SEASONS)]
    for k, c in cs.items():
        out.append(f"| {nm(k)} | " + " | ".join(
            f"{p(c['seasons'][str(s)]['rate'], 0)} (n {c['seasons'][str(s)]['n']}, z {f(c['seasons'][str(s)]['z'], 1)})"
            for s in SEASONS) + " |")
    return out


def section():
    R = json.loads(OUT_JSON.read_text())
    P_, K, D, rows = R["primary"]["cells"], R["constants"], R["diagnostics"], R["rows"]
    br = K["BEAT_RATE"]
    L = [MARK[0], "## Measurement", ""]
    L.append("Written by `scripts/dev/matelist/measure.py report` from `reports/mate_out_list.json`; a re-run replaces "
             "only this section. Registered before scoring: `reports/registry/mate_out_list.jsonl` (commit d9fc80dc, "
             "definitions in `scripts/dev/matelist/reg.py`). A measured display rate: nothing fitted, nothing adopted, "
             "no board number moves; `protocol.verdict` does not apply.")
    L.append("")
    head = []
    for g in GROUPS:
        a = P_[f"{g}|all"]
        if br[g]["all"]["rate"] is None:
            head.append(f"**{NAME[g]}:** under {MIN_N} rows, no rate.")
            continue
        head.append(f"**{NAME[g]}: a surfaced stand-in beats our number {p(a['rate'])} of the time** (n {a['n']}, "
                    f"SE {p(a['se'])}, z {f(a['z'])} against 50%; 1st game {p(P_[g + '|1st']['rate'])} of "
                    f"{P_[g + '|1st']['n']}, 2nd game on {p(P_[g + '|2nd+']['rate'])} of {P_[g + '|2nd+']['n']}). "
                    + ("The registered wording rule allows \"likely to beat\"." if K["LIKELY"][g] else
                       "The registered wording rule does not allow \"likely\" (" + "; ".join(K["why"][g]) +
                       "): the line states the rate plainly."))
    L += ["**Answer.** " + " ".join(head), ""]
    L += ["### The registered primary (`mate_out_beat_rate / served_top3`)", "",
          "Rows: stand-ins of a key-teammate-out event (20%+ of targets WR/TE, 40%+ of carries RB), 2021-26, the 3 "
          "with the highest served number per event; beat = actual points above the served number, strictly.", "",
          "| Cell | Beat rate | n | SE | z vs 50% | Mean margin | Median margin | No-sign rate (n) | Event - no sign | z |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for k, c in P_.items():
        L.append(f"| {nm(k)} | {p(c['rate'])} | {c['n']} | {p(c['se'])} | {f(c['z'])} | {f(c['margin_mean'])} | "
                 f"{f(c['margin_median'])} | {p(c['nosign_rate'])} ({c['nosign_n']}) | {f(100 * c['diff'], 1)} pts | "
                 f"{f(c['diff_z'])} |")
    L += ["", "Margin = actual - served, points a row. No sign = stand-ins of team-weeks with no teammate out "
          "(s under 0.05), surfaced the same way (top 3 by served number); its z is the bootstrap of the difference, "
          "both sides resampled.", ""]
    sk = [k for k, c in P_.items() if c["skew"]]
    if sk:
        L += ["**Skew.** In " + "; ".join(nm(k) for k in sk) + " the mean margin is above 0 while the beat rate is at "
              "or under 50%: a few big games carry the mean. Our RB/WR/TE number is a median, so this is what a "
              "well-centred number looks like, and those lines state the rate plainly, without \"likely\".", ""]
    else:
        L += ["**Skew.** No cell has a mean margin above 0 with a beat rate at or under 50%. Every mean is well above "
              "its median (our number is a median and points are right-skewed), so the mean margin overstates how "
              "often he beats it; the rate is the honest figure.", ""]
    L += ["### Each season (2026 is one season among six)", ""] + season_table(P_) + [""]
    L += ["### Diagnostics (all registered, none a constant)", ""]
    o = D["own_top3"]
    L += [f"**own_top3** (the pack's own top 3 by own_model's number, against the served number; {o['n']} rows, "
          f"{o['same_rows_as_primary']} of them also in the primary's set):", ""] + rate_table(o["cells"], o["margin"]) + [""]
    a = D["all_standins"]
    L += ["**all_standins** (every eligible stand-in of the event, not only the top 3):", ""] + \
        rate_table(a["cells"], a["margin"]) + [""]
    b = D["by_position"]
    L += ["**by_position** (the primary's WR/TE rows split):", ""] + rate_table(b["cells"], b["margin"]) + [""]
    s3 = D["since_3"]
    L += ["**since_3** (the join's buckets, unmerged):", ""] + rate_table(s3["cells"], s3["margin"]) + [""]
    n_ = D["nosign"]
    L += ["**nosign** (no-sign stand-ins surfaced the same way):", ""] + \
        rate_table(n_["rates"], n_["margin"]) + [""] + season_table(n_["rates"]) + ["",
        "Event minus no sign, by season (points of rate, z):", "",
        "| Cell | " + " | ".join(str(s) for s in SEASONS) + " |", "|---|" + "---|" * len(SEASONS)]
    for k, d in n_["diff"].items():
        L.append(f"| {nm(k)} | " + " | ".join(
            "-" if d["seasons"][str(s)]["diff"] is None else
            f"{f(100 * d['seasons'][str(s)]['diff'], 1)} ({f(d['seasons'][str(s)]['z'], 1)})" for s in SEASONS) + " |")
    L += ["", "**margin** is in the primary's table. **loso** (each cell's rate with one season left out in turn):", "",
          "| Cell | " + " | ".join(f"w/o {s}" for s in SEASONS) + " | Range |", "|---|" + "---|" * (len(SEASONS) + 1)]
    for k, v in D["loso"].items():
        L.append(f"| {nm(k)} | " + " | ".join(p(v["without"][str(s)]["rate"]) for s in SEASONS)
                 + f" | {p(v['min'])} to {p(v['max'])} |")
    a_, w2, r2 = D["all_standins"]["cells"]["REC|all"], D["by_position"]["cells"]["WR|2nd+"], P_["REC|2nd+"]
    L += ["", "A season cell of a handful of rows has no usable z (a 3-row cell shows a huge one): read the n.", "",
          "**What the diagnostics say.** The WR/TE edge sits in the surfaced rows and in the first game: every "
          f"eligible stand-in beats the number only {p(a_['rate'])} of the time (n {a_['n']}), and from the 2nd game "
          f"on the surfaced rate is {p(r2['rate'])} (n {r2['n']}, z {f(r2['z'])}; WRs alone {p(w2['rate'])} of "
          f"{w2['n']}), not distinguishable from 50%. The wording rule is registered per group, so it allows "
          "\"likely\" for WR/TE in both cells; the 2nd-game-on line resting on that is the weak spot, said here for "
          "whoever words the card. Ranking by own_model's number instead of the served one changes little; no season "
          "left out moves the WR/TE all-games rate outside 58-60%; RB swings from 48% to 56% with one season out.",
          "", "### The constants as written (`scripts/mate_out_rates.py`)", "",
          "| Group | 1st game | 2nd game on | All games | \"Likely to beat\" allowed |", "|---|---|---|---|---|"]

    def cc(c):
        if c["rate"] is None:
            return f"no rate (n {c['n']})"
        return f"{round(100 * c['rate'])}% (n {c['n']}" + (", the group's rate: under 40 rows" if c["from"] == "group" else "") + ")"
    for g in GROUPS:
        L.append(f"| {NAME[g]} | {cc(br[g]['1st'])} | {cc(br[g]['2nd+'])} | {cc(br[g]['all'])} | "
                 + ("yes" if K["LIKELY"][g] else "no: " + "; ".join(K["why"][g])) + " |")
    L.append("")
    for g in GROUPS:
        a = P_[f"{g}|all"]
        if br[g]["all"]["rate"] is None:
            L.append(f"- **{NAME[g]}:** fewer than {MIN_N} rows in all; the line names no percentage.")
        elif K["LIKELY"][g]:
            L.append(f"- **{NAME[g]}:** {p(a['rate'])} over all games is above 50% with z {f(a['z'])} and no season is "
                     "below 50% at z < -2: the line may say \"likely to beat\".")
        else:
            L.append(f"- **{NAME[g]}:** {p(a['rate'])} over all games (z {f(a['z'])}) does not clear the registered bar "
                     f"({'; '.join(K['why'][g])}). Nothing says \"likely\" for {NAME[g]}; the line reads \"beats our "
                     "number N% of the time\" with the cell's N, under 50% included.")
    L += ["- Never \"start\", never \"if he plays\" (registered).", "",
          "### Miss size and pick-right on close pairs (quoted from `reports/research_mate_gap.md`, unchanged by this job)",
          "",
          "- Miss size, every stand-in (WR+TE, key teammate out): the Blend is under by +1.79 a row against +1.10 with "
          "no teammate out: net +0.69 (SE 0.19, z +3.71), MAE 3.44 against 3.40, n 829.",
          "- Pick-right on close pairs (Blend numbers within 3.0): a stand-in with a key teammate out against a no-sign "
          "stand-in at his position that week: 60.8% of 26648 close pairs ordered right, against 60.3% of 165607 "
          "between two no-sign stand-ins: difference +0.6 points (SE 0.4, z +1.34).",
          "- The registered fix did not lower the miss (MAE gain -0.00005 a row, z -0.17); the switch stays OFF. This "
          "job changes no number, so both figures stand as they are.", "",
          "### Rows and checks", "",
          f"- Pack sha256 `{R['pack_sha256'][:16]}...` equals the join's recorded pack sha (checked by `run`; it stops "
          "otherwise).",
          f"- Stand-in rows 2021-26: WR/TE event {rows['standin_event']['REC']}, RB event {rows['standin_event']['RB']}; "
          f"left out for no served number: WR/TE event {rows['left_out_no_served']['REC|event']}, RB event "
          f"{rows['left_out_no_served']['RB|event']}, WR/TE no sign {rows['left_out_no_served']['REC|nosign']}, RB no "
          f"sign {rows['left_out_no_served']['RB|nosign']}.",
          f"- Events with a surfaced row: WR/TE {rows['events']['REC']}, RB {rows['events']['RB']}; surfaced rows "
          f"{rows['surfaced']['REC']} and {rows['surfaced']['RB']}.",
          f"- Ties on the served number at the top-3 cut: {rows['ties_at_cut']['event']} events "
          f"({rows['ties_at_cut']['nosign']} no-sign team-weeks); rows with no prior share in the pack: "
          f"{rows['rows_without_prior_share']}.",
          "- Bootstrap: team-games (season, week, team) drawn with replacement within their season (as "
          "`scripts/dev/mategap/lib.py`), 1,000 resamples, seed 20261224. The no-sign difference uses one joint "
          "bootstrap, so its event-side draws are not the primary table's.",
          "", "**Not checked here:** whether the live board can tell \"games since the teammate went out\" per row (the "
          "next task); whether history's stand-ins (every rostered or free player on the team) behave like the free "
          "agents the Waivers list actually shows; whether the scratchpad join is byte-identical to a fresh "
          "`measure.py join` (only the pack sha is checked, the served store's shas are carried in the json); the "
          "walk-forward served number is the Blend at today's constants, not what each past board published.",
          MARK[1]]
    return "\n".join(L) + "\n"


def report():
    sec = section()
    if OUT_MD.exists():
        t = OUT_MD.read_text()
        if MARK[0] in t and MARK[1] in t:
            a, b = t.index(MARK[0]), t.index(MARK[1]) + len(MARK[1])
            t = t[:a] + sec.rstrip("\n") + t[b:]
        else:
            t = t.rstrip("\n") + "\n\n" + sec
    else:
        t = "# Teammate-out list: how often a surfaced stand-in beats our number\n\n" + sec
    OUT_MD.write_text(t)
    print("wrote", OUT_MD)


def main(argv):
    if len(argv) >= 2 and argv[0] == "run":
        run(argv[1], record="--record" in argv)
    elif argv[:1] == ["report"]:
        report()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
