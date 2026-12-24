#!/usr/bin/env python3
"""Mate-out gap, Stage 1: measure the served (Blend) miss on key-teammate-out rows and decide the registered gate.
No fitting. Offline research (numpy only to read the frames and matrices). Definitions: reg.py's docstring.

    measure.py join CUTS_DIR MAT_DIR WF_DIR JOIN   # lead reproduced on own_model FIRST, then the served numbers joined
    measure.py run JOIN [--record]          # reports/research_mate_gap.json (+ registry results with --record)
    measure.py report                       # reports/research_mate_gap.md from the json

CUTS_DIR holds cuts_{WR,TE,RB}.npz from `scripts/dev/stage6/cuts.py frame POS MAT WF CUTS_DIR`.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "keyshare", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import lib as L  # noqa: E402
import pairwise  # noqa: E402
import protocol as P  # noqa: E402
import rows as R  # noqa: E402  (keyshare/rows.py)
import score as S  # noqa: E402  (keyshare/score.py)

REG = P.REGISTRY_DIR / "mate_gap.jsonl"
IDEA = "mate_gap_measure"
OUT_JSON = ROOT / "reports" / "research_mate_gap.json"
OUT_MD = ROOT / "reports" / "research_mate_gap.md"
SEASONS = tuple(S.SEASONS)
EVENT_S = {"REC": 0.20, "RB": 0.40}            # spikes.KEY_SHARE / blend_model.TRIG_KEY_TSH, TRIG_KEY_CSH
NOSIGN = S.NOSIGN2
QD = "0.08"                                     # cuts.QD_TODAY: the frame's trig column at today's constants
CLOSE = 3.0
EPS = 1e-9
LEAD = {"n": 423, "lift": 1.96, "base": 1.14}  # reports/research_key_share.md round 2, own_model


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------ rows
def nested_caps(tws, group):
    return {y: S.r2_cap(tws, group, [s for s in S.ALL_SEASONS if s < y]) for y in SEASONS}


def pack_rows(tws, group):
    """Every seat row of the group, 2021-26, before any served number: stand-in (round 2's eligible rows, nested
    cap, every one), top-1 (the team's top-1 present by prior share), with the event's s, class and games since."""
    caps = nested_caps(tws, group)
    since = L.since_table(tws, group)
    out = []
    for t in tws:
        if t["group"] != group or t["season"] not in SEASONS:
            continue
        s = t["s_known"] or 0.0
        cls = "event" if s >= EVENT_S[group] - EPS else "nosign" if s < NOSIGN - EPS else "mid"
        k = (t["season"], t["week"], t["team"])
        sn = since.get(k, (None, None))[1] if cls == "event" else None
        el = R.eligible2(t, caps[t["season"]])
        top3 = {p["gsis"] for p in el[:S.KEEP]}
        seats = [("standin", p) for p in el]
        seats += [("top1", p) for p in t["players"] if p.get("share_rank") == 1 and not p.get("is_absent")
                  and p["played"] and p["our"] is not None]
        for seat, p in seats:
            out.append({"season": t["season"], "week": t["week"], "team": t["team"], "group": group,
                        "pos": p["pos"], "gsis": p["gsis"], "seat": seat, "cls": cls, "s": s, "since": sn,
                        "bucket": L.bucket(sn), "actual": p["actual"], "our": p["our"],
                        "top3": seat == "standin" and p["gsis"] in top3})
    return out


def reproduce_lead(rows):
    """The lead on own_model's number, from pack rows alone: n 423, +1.96 against +1.14."""
    ev = [r for r in rows if r["top3"] and r["cls"] == "event"]
    ns = [r for r in rows if r["top3"] and r["cls"] == "nosign"]
    m = lambda xs: sum(r["actual"] - r["our"] for r in xs) / len(xs)     # noqa: E731
    got = {"n": len(ev), "lift": round(m(ev), 4), "base_n": len(ns), "base": round(m(ns), 4)}
    ok = got["n"] == LEAD["n"] and round(got["lift"], 2) == LEAD["lift"] and round(got["base"], 2) == LEAD["base"]
    return got, ok


def join(cuts, mat, wf, out):
    import numpy as np
    tws, pack_sha = S.load2()
    tws = tws["team_weeks"]
    rows = pack_rows(tws, "REC")
    lead, ok = reproduce_lead(rows)
    print("lead on own_model:", lead, "reproduced" if ok else "NOT REPRODUCED")
    if not ok:
        raise SystemExit("the lead does not reproduce: row sets differ; stop")
    rows += pack_rows(tws, "RB")
    served, frames = {}, {}
    for pos in ("WR", "TE", "RB"):
        F = np.load(Path(cuts) / f"cuts_{pos}.npz", allow_pickle=True)
        M = np.load(Path(mat) / f"mat_{pos}.npz", allow_pickle=True)
        cols = M["cols"].tolist()
        col = lambda c: M["X"][:, cols.index(c)].astype(float) if c in cols else np.full(len(M["y"]), np.nan)  # noqa: E731
        mk = {(int(s), int(w), str(g)): i for i, (s, w, g) in enumerate(zip(M["season"], M["week"], M["pid"]))}
        key, sh, new = col("a_mate_key_out"), col("a_mate_out_tsh" if pos != "RB" else "a_mate_out_csh"), \
            col("a_mate_out_new_tsh" if pos != "RB" else "a_mate_out_new_csh")
        y, ref, trig = F["y"], F["ref"], F[f"trig_{QD}"]
        for i, (s, w, g, tm) in enumerate(zip(F["season"], F["week"], F["pid"], F["team"])):
            j = mk[(int(s), int(w), str(g))]
            nz = lambda v: None if np.isnan(v) else float(v)      # noqa: E731
            served[(pos, int(s), int(w), str(g))] = {
                "served": float(ref[i]), "y": float(y[i]), "team": str(tm), "trig": float(trig[i]),
                "key_out": nz(key[j]), "out_sh": nz(sh[j]), "out_new": nz(new[j])}
        ae = np.abs(ref - y)
        frames[pos] = {"rows": int(len(y)), "mae": round(float(ae.mean()), 4),
                       "first": [int(x) for x in min(zip(F["season"].tolist(), F["week"].tolist()))],
                       "seasons": {int(s): {"rows": int((F["season"] == s).sum()),
                                            "mae": round(float(ae[F["season"] == s].mean()), 4)}
                                   for s in sorted(set(F["season"].tolist()))},
                       "sha256": sha(Path(cuts) / f"cuts_{pos}.npz")}
        print(pos, frames[pos]["rows"], frames[pos]["mae"])
    lost, team_diff, y_diff = Counter(), 0, 0
    for r in rows:
        f = served.get((r["pos"], r["season"], r["week"], r["gsis"]))
        if f is None:
            r["served"] = None
            if r["cls"] != "mid":
                lost[(r["group"], r["seat"], r["cls"], r["season"])] += 1
            continue
        team_diff += f["team"] != r["team"]
        y_diff += abs(f["y"] - r["actual"]) > 0.051
        r.update(served=f["served"], trig=f["trig"], key_out=f["key_out"], out_sh=f["out_sh"], out_new=f["out_new"])
    total = Counter((r["group"], r["seat"], r["cls"], r["season"]) for r in rows if r["cls"] != "mid")
    cov = [{"group": g, "seat": st, "cls": c, "season": y, "rows": n, "no_served": lost.get((g, st, c, y), 0)}
           for (g, st, c, y), n in sorted(total.items())]
    obj = {"rows": rows, "lead_own_model": lead, "pack_sha256": pack_sha, "frames": frames, "coverage": cov,
           "join_check": {"team_differs": team_diff, "actual_differs_over_0.05": y_diff},
           "store": {**{f"wf/{p}.json.gz": sha(Path(wf) / f"{p}.json.gz") for p in ("WR", "TE", "RB")},
                     **{f"mat/mat_{p}.npz": sha(Path(mat) / f"mat_{p}.npz") for p in ("WR", "TE", "RB")}}}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_bytes(gzip.compress(json.dumps(obj).encode()))
    print("joined", sum(r["served"] is not None for r in rows), "of", len(rows), "| team differs", team_diff,
          "| actual differs", y_diff)


# ------------------------------------------------------------------------------------------------ cells
def _bk(rows, key):
    return [dict(r, bk=key(r)) for r in rows]


def cell(rows, base, key=lambda r: r["pos"], boot=L.BOOT):
    return L.net_stats(_bk(rows, key), _bk(base, key), seasons=SEASONS, n_boot=boot)


def cells_of(rows, group, positions):
    """seat x position x since, and seat x position with every bucket together; baseline = the no-sign rows of the
    same position and seat."""
    ev = [r for r in rows if r["group"] == group and r["cls"] == "event"]
    ns = [r for r in rows if r["group"] == group and r["cls"] == "nosign"]
    c12, allg = {}, {}
    for seat in ("standin", "top1"):
        for pos in positions:
            e = [r for r in ev if r["seat"] == seat and r["pos"] == pos]
            b = [r for r in ns if r["seat"] == seat and r["pos"] == pos]
            for bu in L.BUCKETS:
                c12[f"{seat}|{pos}|{bu}"] = cell([r for r in e if r["bucket"] == bu], b)
            allg[f"{seat}|{pos}"] = cell(e, b)
    return c12, allg, ev, ns


def pick_right(rows):
    """Close-pair pick-right on the served number (own_model's on the same pairs): every event stand-in row
    against every same-position no-sign stand-in row of the same season and week on another team; and the
    no-sign-only pairing. Round 2's MATE reading; a pair is its own group."""
    st = [r for r in rows if r["group"] == "REC" and r["seat"] == "standin"]
    nos, evs = defaultdict(list), defaultdict(list)
    for r in st:
        (nos if r["cls"] == "nosign" else evs if r["cls"] == "event" else defaultdict(list))[
            (r["season"], r["week"], r["pos"])].append(r)
    tally = {"event": defaultdict(lambda: [0, 0.0, 0.0, 0, 0.0]), "nosign": defaultdict(lambda: [0, 0.0, 0.0, 0, 0.0])}

    def add(side, k, pairs):
        h = pairwise.hit_rate(pairs, close=CLOSE, other=True)
        t = tally[side][k]
        t[0] += h["close_pairs"]
        t[1] += (h["close_hit"] or 0.0) * h["close_pairs"]
        t[2] += (h["close_other_hit"] or 0.0) * h["close_pairs"]
        t[3] += h["pairs"]
        t[4] += (h["hit"] or 0.0) * h["pairs"]
    for k in sorted(set(nos) | set(evs)):
        pe, pn = [], []
        for a in evs.get(k, ()):
            for c in nos.get(k, ()):
                if c["team"] != a["team"]:
                    g = (a["team"], a["gsis"], c["team"], c["gsis"])
                    pe += [(g, a["served"], a["actual"], a["our"]), (g, c["served"], c["actual"], c["our"])]
        xs = nos.get(k, [])
        for i in range(len(xs)):
            for j in range(i + 1, len(xs)):
                a, c = xs[i], xs[j]
                if a["team"] != c["team"]:
                    g = (a["team"], a["gsis"], c["team"], c["gsis"])
                    pn += [(g, a["served"], a["actual"], a["our"]), (g, c["served"], c["actual"], c["our"])]
        add("event", k, pe)
        add("nosign", k, pn)

    def rate(side, pred):
        t = [sum(v[i] for k, v in tally[side].items() if pred(k)) for i in range(5)]
        return {"close_pairs": t[0], "close_hit": round(t[1] / t[0], 4) if t[0] else None,
                "close_hit_own_model": round(t[2] / t[0], 4) if t[0] else None,
                "pairs": t[3], "hit": round(t[4] / t[3], 4) if t[3] else None}

    def both(pred):
        e, n = rate("event", pred), rate("nosign", pred)
        d = None if e["close_hit"] is None or n["close_hit"] is None else round(e["close_hit"] - n["close_hit"], 4)
        return {"event": e, "no_sign": n, "diff": d}
    out = {"pooled": both(lambda k: True), "seasons": {y: both(lambda k, y=y: k[0] == y) for y in SEASONS},
           "by_pos": {p: both(lambda k, p=p: k[2] == p) for p in ("WR", "TE")}}
    # SE of the pooled difference: bootstrap of weeks (season, week), 1,000, the registered seed
    import random
    weeks = sorted({k[:2] for side in tally.values() for k in side})
    per = {w: [[sum(v[i] for k, v in tally[s].items() if k[:2] == w) for i in (0, 1)] for s in ("event", "nosign")]
           for w in weeks}
    rng, ds = random.Random(L.SEED), []
    for _ in range(L.BOOT):
        a = [0.0, 0.0, 0.0, 0.0]
        for w in rng.choices(weeks, k=len(weeks)):
            (e0, e1), (n0, n1) = per[w]
            a[0] += e0
            a[1] += e1
            a[2] += n0
            a[3] += n1
        if a[0] and a[2]:
            ds.append(a[1] / a[0] - a[3] / a[2])
    se = L._sd(ds)
    out["pooled"]["diff_se"] = round(se, 4)
    out["pooled"]["diff_z"] = round(out["pooled"]["diff"] / se, 3) if se else None
    return out


def trigger(rows, group="REC"):
    """Where the Blend's mate trigger acted on event rows (both seats), by games since; net bias with and without.
    acted (registered) = matrix a_mate_key_out == 1 and the frame's triggered-recency factor != 1. Also printed:
    the flag alone, and the trigger's own condition (flag and the out share that already missed the team's last
    game, a_mate_out - a_mate_out_new, at the bar) whatever the factor."""
    bar = EVENT_S[group]
    ev = [r for r in rows if r["group"] == group and r["cls"] == "event"]
    ns = [r for r in rows if r["group"] == group and r["cls"] == "nosign"]
    flag = lambda r: r["key_out"] == 1.0                                              # noqa: E731
    acted = lambda r: flag(r) and abs(r["trig"] - 1.0) > 1e-12                         # noqa: E731
    cond = lambda r: flag(r) and r["out_sh"] is not None and r["out_sh"] - (r["out_new"] or 0.0) >= bar  # noqa: E731
    key = lambda r: (r["pos"], r["seat"])                                             # noqa: E731
    sh = lambda xs, f: round(sum(1 for r in xs if f(r)) / len(xs), 4) if xs else None  # noqa: E731
    out = {"by_since": {}, "no_sign_factor_not_1": sh(ns, lambda r: abs(r["trig"] - 1.0) > 1e-12)}
    for bu in L.BUCKETS + ("all",):
        xs = ev if bu == "all" else [r for r in ev if r["bucket"] == bu]
        on = [r for r in xs if acted(r)]
        out["by_since"][bu] = {"n": len(xs), "flag": sh(xs, flag), "condition": sh(xs, cond), "acted": sh(xs, acted),
                               "factor_not_1": sh(xs, lambda r: abs(r["trig"] - 1.0) > 1e-12),
                               "mean_factor_acted": round(sum(r["trig"] for r in on) / len(on), 4) if on else None}
    out["acted"] = cell([r for r in ev if acted(r)], ns, key)
    out["not_acted"] = cell([r for r in ev if not acted(r)], ns, key)
    return out


def run(join_path, record=False):
    J = json.loads(gzip.decompress(Path(join_path).read_bytes()))
    allrows = J["rows"]
    rows = [r for r in allrows if r["served"] is not None]
    res = {"what": "Mate-out gap, Stage 1 (measure only, nothing fitted). bias = mean(actual - number); net = each "
                   "row less its season's no-sign baseline (same position and seat); SE = team-game bootstrap, "
                   "1,000, seed 20261224; z = net / SE. served = the Blend's number; our = own_model's.",
           "pack_sha256": J["pack_sha256"], "store_sha256": J["store"], "frames": J["frames"], "coverage": J["coverage"],
           "join_check": J["join_check"], "lead_own_model_all_pack_rows": J["lead_own_model"], "gate_rule": {
               "min_n": L.GATE_MIN_N, "net_over": L.GATE_NET, "z_at_least": L.GATE_Z, "season_z_below_blocks": L.GATE_SEASON_Z}}
    c12, allg, ev, ns = cells_of(rows, "REC", ("WR", "TE"))
    res["cells_12"] = c12
    res["gate"] = L.gate(c12)
    for seat in ("standin", "top1"):
        allg[f"{seat}|WR+TE"] = cell([r for r in ev if r["seat"] == seat], [r for r in ns if r["seat"] == seat])
    allg["both|WR+TE"] = cell(ev, ns, lambda r: (r["pos"], r["seat"]))
    for bu in L.BUCKETS:
        allg[f"both|WR+TE|{bu}"] = cell([r for r in ev if r["bucket"] == bu], ns, lambda r: (r["pos"], r["seat"]))
    res["all_games"] = allg
    # the no-sign baseline against itself: exactly 0 by construction, every season
    z = cell(ns, ns, lambda r: (r["pos"], r["seat"]), boot=0)
    res["no_sign_self"] = {"pooled": z["served"]["net"], "seasons": {y: z["seasons"][y]["served"]["net"] for y in SEASONS}}
    assert all(abs(v or 0.0) < 1e-9 for v in [z["served"]["net"]] + list(res["no_sign_self"]["seasons"].values()))
    lead_ev = [r for r in ev if r["top3"]]
    lead_ns = [r for r in ns if r["top3"]]
    res["lead_top3"] = cell(lead_ev, lead_ns)
    res["lead_top3"]["pack_rows"] = sum(1 for r in allrows if r["group"] == "REC" and r["top3"] and r["cls"] == "event")
    res["trigger_fired"] = trigger(rows)
    r6, rall, rev, rns = cells_of(rows, "RB", ("RB",))
    rall["both|RB"] = cell(rev, rns, lambda r: (r["pos"], r["seat"]))
    res["rb"] = {"cells": r6, "all_games": rall, "trigger": trigger(rows, "RB")["by_since"],
                 "gate_as_if": L.gate(r6), "note": "never a gate cell"}
    res["pick_right"] = pick_right(rows)
    res["counts"] = {"rec_event_team_weeks": len({(r["season"], r["week"], r["team"]) for r in ev}),
                     "rec_event_team_weeks_pack": len({(r["season"], r["week"], r["team"]) for r in allrows
                                                       if r["group"] == "REC" and r["cls"] == "event"}),
                     "by_bucket_team_weeks": dict(Counter(b for (_, _, _, b) in {(r["season"], r["week"], r["team"],
                                                                                   r["bucket"]) for r in ev}))}
    OUT_JSON.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    if record:
        reg = P.Registry(REG)

        def cp(c):
            return {"n": c["n"], "base_n": c["base_n"], **{v: {k: c[v][k] for k in ("bias", "net", "se", "z", "mae")}
                                                             for v in ("served", "our")},
                    "season_z": {str(y): c["seasons"][y]["served"]["z"] for y in SEASONS}}
        reg.record(IDEA, "cells_12", {"cells": {k: cp(c) for k, c in c12.items()}, "gate": res["gate"]})
        reg.record(IDEA, "all_games", {k: cp(c) for k, c in allg.items()})
        reg.record(IDEA, "lead_top3", dict(cp(res["lead_top3"]), pack_rows=res["lead_top3"]["pack_rows"],
                                           own_model_all_pack_rows=J["lead_own_model"]))
        t = res["trigger_fired"]
        reg.record(IDEA, "trigger_fired", {"by_since": t["by_since"], "acted": cp(t["acted"]),
                                           "not_acted": cp(t["not_acted"])})
        reg.record(IDEA, "rb", {"cells": {k: cp(c) for k, c in r6.items()},
                                "all_games": {k: cp(c) for k, c in rall.items()}, "gate_cell": False})
    print(json.dumps(res["gate"], indent=1))
    return res


# ------------------------------------------------------------------------------------------------ report
def f(x, nd=2, sign=True):
    return "n/a" if x is None else (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def line(name, c, extra=""):
    s, o = c["served"], c["our"]
    return (f"| {name} | {f(s['bias'])} | {f(s['base_bias'])} | {f(s['net'])} | {f(s['se'], 2, False)} | {f(s['z'])} | "
            f"{f(s['mae'], 2, False)} | {f(s['base_mae'], 2, False)} | {f(o['bias'])} | {f(o['net'])} | {f(o['z'])} | "
            f"{f(o['mae'], 2, False)} | {c['n']} | {c['base_n']} |{extra}")


HEAD = ("| {} | Blend bias | no-sign bias | Blend net | SE | z | Blend MAE | no-sign MAE | own_model bias | "
        "own_model net | z | own_model MAE | n | no-sign n |{}\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|{}")


def table(title, items, extra_h="", extra_s="", extra=None):
    out = [HEAD.format(title, extra_h, extra_s)]
    out += [line(k, c, extra(k, c) if extra else "") for k, c in items]
    return "\n".join(out)


def seasons_table(c):
    return table("Season", [("2021-26", c)] + [(str(y), c["seasons"][str(y)]) for y in SEASONS])


def report():
    r = json.loads(OUT_JSON.read_text())
    g = r["gate"]
    A, C = r["all_games"], r["cells_12"]
    st = A["standin|WR+TE"]
    pr = r["pick_right"]
    seat = {"standin": "stand-in", "top1": "top-1", "both": "both seats"}
    nm = lambda k: " ".join([seat[k.split("|")[0]]] + k.split("|")[1:])      # noqa: E731
    rb_ = r["rb"]["cells"]
    o = []
    o.append("# Mate-out gap, Stage 1: does the Blend's number miss a key teammate's absence?\n")
    o.append("Research only: nothing fitted, nothing live changed, no switch on. Pre-registration: "
             "`reports/registry/mate_gap.jsonl` (commit 94fecad3; definitions in `scripts/dev/mategap/reg.py`). "
             "Code: `scripts/dev/mategap/measure.py`, `lib.py`; tests `tests/test_mategap.py`. Every number: "
             "`reports/research_mate_gap.json`. This file is written by `measure.py report`.\n")
    o.append("## Verdict\n")
    if g["open"]:
        o.append(f"**The gate is OPEN** for: {', '.join(nm(k) for k in g['cells'])}. Stage 2 (the registered "
                 "primary, `mate_gap_lean / nested_w`) may run on those cells only.\n")
    else:
        o.append("**The gate is CLOSED: none of the 12 cells opens.** By the registration the project stops here: "
                 "the Blend already prices it. The registered primary (`mate_gap_lean / nested_w`) is not run.\n")
    o.append(f"- **Miss size, every stand-in (WR+TE, key teammate out, 20%+ of targets):** the Blend is under by "
             f"{f(st['served']['bias'])} a row against {f(st['served']['base_bias'])} with no teammate out: net "
             f"{f(st['served']['net'])} (SE {f(st['served']['se'], 2, False)}, z {f(st['served']['z'])}), MAE "
             f"{f(st['served']['mae'], 2, False)} against {f(st['served']['base_mae'], 2, False)}, n {st['n']}. "
             f"own_model on the same rows: net {f(st['our']['net'])} (z {f(st['our']['z'])}), MAE "
             f"{f(st['our']['mae'], 2, False)}.")
    ld = r["lead_top3"]
    o.append(f"- **The lead's own rows (top 3 by own_model's number):** own_model {f(ld['our']['bias'])} against "
             f"{f(ld['our']['base_bias'])} (net {f(ld['our']['net'])}, z {f(ld['our']['z'])}); the Blend "
             f"{f(ld['served']['bias'])} against {f(ld['served']['base_bias'])} (net {f(ld['served']['net'])}, z "
             f"{f(ld['served']['z'])}), n {ld['n']} of the pack's {ld['pack_rows']}.")
    t1 = A["top1|WR+TE"]
    o.append(f"- **The promoted starter (top-1 present):** Blend net {f(t1['served']['net'])} (z "
             f"{f(t1['served']['z'])}), own_model net {f(t1['our']['net'])} (z {f(t1['our']['z'])}), n {t1['n']}.")
    p = pr["pooled"]
    o.append(f"- **Pick-right on close pairs (Blend numbers within 3.0):** a stand-in with a key teammate out "
             f"against a no-sign stand-in at his position that week: {pct(p['event']['close_hit'])} of "
             f"{p['event']['close_pairs']} close pairs ordered right, against {pct(p['no_sign']['close_hit'])} of "
             f"{p['no_sign']['close_pairs']} between two no-sign stand-ins: difference "
             f"{f(100 * p['diff'], 1)} points (SE {f(100 * p['diff_se'], 1, False)}, z {f(p['diff_z'])}; weeks "
             f"bootstrap). own_model's number on the same pairs: {pct(p['event']['close_hit_own_model'])} against "
             f"{pct(p['no_sign']['close_hit_own_model'])}.\n")
    w1, e1 = C["standin|WR|1st"], C["standin|TE|1st"]
    b2, y26 = A["both|WR+TE|2nd"], st["seasons"]["2026"]
    o.append("What the numbers say:\n")
    o.append(f"- The under-shoot is there on the Blend too, and it is larger than on own_model on the same rows "
             f"(stand-ins: net {f(st['served']['net'])} against {f(st['our']['net'])}). The Blend does not already "
             "price it.")
    o.append(f"- It is a first-game effect: 1st game net {f(A['both|WR+TE|1st']['served']['net'])} (z "
             f"{f(A['both|WR+TE|1st']['served']['z'])}, n {A['both|WR+TE|1st']['n']}); 2nd game net "
             f"{f(b2['served']['net'])} (z {f(b2['served']['z'])}, n {b2['n']}). Both open cells are 1st-game cells.")
    o.append(f"- WR 1st is the clear one (net {f(w1['served']['net'])}, z {f(w1['served']['z'])}, n {w1['n']}). "
             f"TE 1st only just clears the bar (net {f(e1['served']['net'])}, z {f(e1['served']['z'])}, n "
             f"{e1['n']}): a different bootstrap seed could close it. It is open as registered, on the registered seed.")
    o.append(f"- 2026 is the weakest season (stand-ins: net {f(y26['served']['net'])}, z {f(y26['served']['z'])}, n "
             f"{y26['n']}); 2021 and 2025 carry most of the pooled z. No season is below z −2 in an open cell.")
    o.append(f"- The miss is a level miss, not a bigger error: MAE on the stand-in rows is "
             f"{f(st['served']['mae'], 2, False)} against {f(st['served']['base_mae'], 2, False)} with no teammate "
             "out, and close pairs are ordered as well as anywhere. Stage 2 has to show the lean lowers MAE; the "
             "gate does not say it will.")
    o.append("- The promoted starter (top-1) shows nothing measurable at WR or TE on either number (SE about 0.8 "
             "to 1.4 a row). At RB the top-1 back's first game is under by a net "
             f"{f(rb_['top1|RB|1st']['served']['net'])} (z {f(rb_['top1|RB|1st']['served']['z'])}, n "
             f"{rb_['top1|RB|1st']['n']}): a diagnostic only, outside this registration.\n")
    o.append("Bias = mean(actual points − our number): plus means we were under. Net = each row less the no-sign "
             "bias of its season, position and seat. SE: 1,000 bootstrap resamples of team-games, both sides "
             "resampled. 2026 is one season among six.\n")
    o.append("## Lead tables: miss size, pooled and by season\n")
    o.append("### Every stand-in, WR and TE together, all games since\n")
    o.append(seasons_table(st) + "\n")
    o.append("### The lead's own rows (top 3 per event by own_model's number)\n")
    o.append(seasons_table(ld) + "\n")
    lo = r["lead_own_model_all_pack_rows"]
    o.append(f"Replication before any served number was read: on all pack rows own_model gives n {lo['n']}, "
             f"{f(lo['lift'])} against {f(lo['base'])} (no sign n {lo['base_n']}): the lead's 423, +1.96, +1.14.\n")
    o.append("### The promoted starter (top-1 present), WR and TE together\n")
    o.append(seasons_table(t1) + "\n")
    o.append("### Pick-right on close pairs, by season (Blend number)\n")
    o.append("| Season | key-mate-out pairs: close right | close pairs | no-sign pairs: close right | close pairs | "
             "difference | own_model, key-mate-out | own_model, no sign |\n|---|---|---|---|---|---|---|---|")
    for name, d in [("2021-26", p)] + [(str(y), pr["seasons"][str(y)]) for y in SEASONS] + \
            [(k + " only", pr["by_pos"][k]) for k in ("WR", "TE")]:
        o.append(f"| {name} | {pct(d['event']['close_hit'])} | {d['event']['close_pairs']} | "
                 f"{pct(d['no_sign']['close_hit'])} | {d['no_sign']['close_pairs']} | "
                 f"{'n/a' if d['diff'] is None else f(100 * d['diff'], 1)} | {pct(d['event']['close_hit_own_model'])} | "
                 f"{pct(d['no_sign']['close_hit_own_model'])} |")
    o.append("")
    o.append("## The 12 gate cells\n")
    o.append("A cell opens with 40+ rows, pooled net over +0.3 a row, pooled z at least 2 and no season below z −2 "
             "(Blend number). Twelve looks at z 2 open by chance about one time in four.\n")

    def gcol(k, c):
        sz = [f"{y} {f(c['seasons'][str(y)]['served']['z'], 1)}" for y in SEASONS
              if c["seasons"][str(y)]["served"]["z"] is not None]
        return f" {'; '.join(sz) or 'n/a'} | {'OPEN' if k in g['cells'] else 'closed: ' + '; '.join(g['why'][k])} |"
    o.append(table("Cell (seat, position, game since he went out)", [(nm(k), c) for k, c in C.items()],
                   " season z (Blend) | gate |", "---|---|",
                   lambda k, c: gcol(next(kk for kk in C if nm(kk) == k), c)) + "\n")
    o.append("## All games since together (diagnostic `all_games`)\n")
    o.append(table("Cell", [(nm(k), c) for k, c in A.items()]) + "\n")
    t = r["trigger_fired"]
    o.append("## Where the Blend's mate trigger acted (diagnostic `trigger_fired`)\n")
    o.append("Event rows of both seats, WR and TE. Flag = the matrix's `a_mate_key_out` is 1. Condition = flag and "
             "20%+ of the out targets had already missed the team's last game (the trigger's own rule). Acted "
             "(registered) = flag and a triggered-recency factor other than 1; the factor can also move for "
             "another trigger (QB change, return, new team, play caller, usage jump), so 'acted' is an upper bound "
             f"on the mate trigger's own reach. For scale, {pct(t['no_sign_factor_not_1'])} of no-sign rows have a "
             "factor other than 1.\n")
    o.append("| Games since | n | flag | condition | acted | any factor ≠ 1 | mean factor where acted |\n|---|---|---|---|---|---|---|")
    for bu, d in t["by_since"].items():
        o.append(f"| {bu} | {d['n']} | {pct(d['flag'])} | {pct(d['condition'])} | {pct(d['acted'])} | "
                 f"{pct(d['factor_not_1'])} | {f(d['mean_factor_acted'], 3, False)} |")
    o.append("")
    o.append(table("Event rows", [("trigger acted", t["acted"]), ("trigger did not act", t["not_acted"])]) + "\n")
    rb = r["rb"]
    o.append("## RB (diagnostic `rb`; carries, 40%+ out; never a gate cell)\n")
    o.append(table("Cell", [(nm(k), c) for k, c in list(rb["all_games"].items()) + list(rb["cells"].items())]) + "\n")
    o.append("## Coverage and limits\n")
    fr = r["frames"]
    o.append("- **Served frame** (`scripts/dev/stage6/cuts.py frame`, store basecheap `.cache/blend/wf` and `mat`): "
             + "; ".join(f"{p} {fr[p]['rows']} rows, MAE {fr[p]['mae']:.4f}, first week {fr[p]['first'][0]} week "
                         f"{fr[p]['first'][1]}" for p in ("WR", "TE", "RB")) + ".")
    o.append("\n| Position | " + " | ".join(str(y) for y in SEASONS) + " |\n|---|" + "---|" * len(SEASONS))
    for pp in ("WR", "TE", "RB"):
        o.append(f"| {pp} rows (MAE) | " + " | ".join(
            f"{fr[pp]['seasons'][str(y)]['rows']} ({fr[pp]['seasons'][str(y)]['mae']:.3f})" for y in SEASONS) + " |")
    cov = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for c in r["coverage"]:
        a = cov[(c["group"], c["seat"], c["cls"])][c["season"]]
        a[0] += c["rows"]
        a[1] += c["no_served"]
    o.append("\n**Pack rows with no served number (left out), by season: lost / rows.**\n")
    o.append("| Rows | " + " | ".join(str(y) for y in SEASONS) + " | all |\n|---|" + "---|" * (len(SEASONS) + 1))
    for (gr, se, cl), d in sorted(cov.items()):
        tot = [sum(v[i] for v in d.values()) for i in (0, 1)]
        o.append(f"| {gr} {seat[se]}, {'key mate out' if cl == 'event' else 'no sign'} | " + " | ".join(
            f"{d[y][1]} / {d[y][0]}" for y in SEASONS) + f" | {tot[1]} / {tot[0]} |")
    jc, cn = r["join_check"], r["counts"]
    o.append(f"\n- Join on (season, week, gsis): {jc['team_differs']} joined rows carry a different team in the frame; "
             f"{jc['actual_differs_over_0.05']} differ in actual points by more than 0.05.")
    o.append(f"- WR/TE events: {cn['rec_event_team_weeks_pack']} team-weeks in the pack, {cn['rec_event_team_weeks']} "
             f"with at least one served row; by game since: " + ", ".join(
                 f"{k} {v}" for k, v in sorted(cn["by_bucket_team_weeks"].items())) + ".")
    o.append("- The share is read over the team's last four games, so it fades as the man stays out (after four "
             "missed games it is 0): a 3rd+ game with 20%+ still showing is rare, and those cells are thin.")
    o.append("- Played rows only: a number exists only for players who played, so bias and pick-right read them.")
    o.append("- The stand-in is a share-rank proxy (not the team's top-1 present, prior share under the starters' "
             "75th percentile, nested), not real league rosters.")
    o.append("- Twelve looks at z 2: the gate only buys the test; an open cell is not a finding.")
    o.append("- The no-sign baseline against itself is exactly 0 in every season (asserted in the run).\n")
    o.append("## Readings taken where the registration is silent\n")
    for s in READINGS:
        o.append("- " + s)
    OUT_MD.write_text("\n".join(o) + "\n")
    print(OUT_MD)


READINGS = [
    "Bootstrap: team-games are resampled within their season (the baseline is per season), one stream of 1,000 "
    "resamples per cell from the registered seed; the Blend's and own_model's numbers share the draws; season z "
    "uses that season's nets from the same draws. Only team-games holding a row of the cell or of its baseline "
    "are in the draw. A resample (or a season of one) that draws no row of the cell is dropped from that list: "
    "every resample was kept for the pooled reading of every cell with 40+ rows, but in a cell that rests on one or two "
    "team-games (every 3rd+ cell, and single seasons of the 2nd-game cells) the event side barely varies, the SE "
    "is the baseline's alone and the z is not a reading. None of those cells has 40 rows.",
    "A season with too few rows to have a z (no SE) cannot block a cell.",
    "Top-1 seat: the pack's share_rank 1 (top-1 present by prior share), played, with own_model's number, any "
    "prior share (no cap); its baseline is the top-1 seat of no-sign team-weeks, same position and season.",
    "Stand-in rows use the nested cap (season Y's cap from seasons before Y), as the lead's rows did.",
    "Largest-share absent teammate: the largest known-out share (out_row, no_row, res_roster, out_report); ties "
    "go to the lower gsis. 'Preceding games' are the team's earlier team-weeks of the group in the pack that "
    "season, in week order (a bye is not a game).",
    "Pooled cells of more than one position or seat take each row less the baseline of its own season, position "
    "and seat.",
    "Pick-right: round 2's MATE pairing on the stand-in rows (each pair its own group, formed within season, week "
    "and position; other teams only); 'close' is read on the Blend's number, and own_model's rate is on the same "
    "pairs. The difference's SE is a bootstrap of weeks (season, week), 1,000, same seed.",
    "trigger_fired pools both seats and both positions; the frame's factor is the trig column at today's "
    "QB_LEAN_DELTA (0.08).",
    "RB: the same seats and since buckets on the RB group (cap nested on RB starters), event s >= 0.40.",
]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["join"]:
        join(a[1], a[2], a[3], a[4])
    elif a[:1] == ["run"]:
        run(a[1], record="--record" in a)
    elif a[:1] == ["report"]:
        report()
    else:
        raise SystemExit(__doc__)
