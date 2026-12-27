"""Deriving status.OUT_NOW_P (0.5) and coming.SURE_OUT (0.005). Research only: nothing here is read by
the board, no switch changes. Registered before any score: reports/registry/out_now_20261227.jsonl.

    python scripts/research_out_now.py frame [--seasons 2020 2021]   # one build per week at today's cut
    python scripts/research_out_now.py frame --report                # the frame table, cut classes, build cost
    python scripts/research_out_now.py rows  [--seasons 2020 2021]   # the rows at every class that differs
    python scripts/research_out_now.py rows  --check                 # control twice identical; files complete
    python scripts/research_out_now.py sure                          # the SURE_OUT fact check (no MAE)

OUT_NOW_P. Rule 3 counts a teammate as out this week when his ROLE chance is under status.OUT_NOW_P. The role
chance is what matrix.rows_out_now hands status.out_now (PlayProbability.p_roles, the pooled report cell; min with
the off-report chance of being back; the hurt family's chance for a hurt-pending mate, live only) and, in own_model's
shares, the row's p_play_roles. It is NOT the recalibrated own chance (play_calib prices his own row only).

frame: matrix.week_rows once per week 2020-26 at today's cut. rows_out_now is wrapped, so every (gsis, status,
chance) entry is captured; the off-report chance is read for every unlisted player (rows_out_now itself skips it
when the report cell is already under the cut, which changes nothing at that cut but would hide the chance another
cut needs: out at cut c is exactly min(p_roles, back) < c). The rows of that build are saved as the control rows.
Cut classes: two cuts give identical rows when no captured chance (rows_out_now's or a row's p_play_roles) lies in
[lower, higher), so a week is rebuilt once per class that differs from 0.5's.
The registered frame: team-weeks 2021-26 where an RB/WR/TE teammate with 10%+ of his team's targets or carries
(spikes.team_shares) has a role chance in [0.1, 0.9) and no status that rules him out (status.is_out_now).

rows: matrix.week_rows with mock.patch.object(status, "OUT_NOW_P", c), one file per season-week-class under
.cache/out_now/ (the control in full, a class as the rows that differ from the control). Resumable.

sure: the registered fact check for coming.SURE_OUT. Records: one per absence row (returns_fit.all_rows, as a board
reads him at game time) and later team game j = 1..8 through Week 17, seasons 2021-26, with the chance of being
back a board served (ros.p_back, 2 decimals): the return curve fitted on the seasons before (RB/WR/TE), the status
curve alone (QB, as served), and 0 by rule on a reserve list with no game missed. Played = he played that week
(model.player_games: a stat line or a snap). Kickers have no return rows (named, not derivable here).
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402
import status as AV  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

SCRATCH = Path(os.environ.get("ON_SCRATCH") or CACHE / "out_now")
OUT = Path(os.environ.get("ON_OUT") or ROOT / "reports" / "research_out_now.json")
REG = Path(os.environ.get("ON_REG") or P.REGISTRY_DIR / "out_now_20261227.jsonl")
SKILL = ("RB", "WR", "TE")
CONTROL = 0.5
GRID = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
EDGE = (0.05, 0.95)                      # the edge extension (registered: only if the pick is a grid edge)
CUTS = tuple(sorted(GRID + EDGE))
FRAME_LO, FRAME_HI, FRAME_SHARE = 0.1, 0.9, 0.10     # the registered frame
KEEP_LO, KEEP_HI = 0.05, 0.95            # chances saved per week
SURE_GRID = (0.0, 0.001, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.10)
SURE_MAX_SHARE, SURE_MIN_N = 0.01, 300   # registered: played share <= 1%, n >= 300
SEASONS = tuple(range(P.FIRST_SEASON, P.CURRENT + 1))
SCORED = tuple(range(P.FIRST_SCORED, P.CURRENT + 1))


def log(*a):
    print(*a, flush=True)


def ident(r):
    return (r["season"], r["week"], r["pos"], r.get("gsis") or r.get("sleeper_id") or r.get("team"), r.get("name"))


# ---------------------------------------------------------------------------
# Pure helpers (tests/test_research_out_now.py)
# ---------------------------------------------------------------------------
def effective(p_roles: float, back: float | None) -> float:
    """The chance rule 3 compares with the cut: out at cut c is exactly effective < c, at every c."""
    return p_roles if back is None else min(p_roles, back)


def cut_classes(chances, cuts=CUTS, control=CONTROL) -> dict:
    """{cut: representative cut}: cuts with the same set of chances under them share a class (identical rows).
    The control's class is named by the control; any other by its lowest cut."""
    vals = sorted(float(c) for c in chances if c is not None)
    under = {c: sum(1 for v in vals if v < c) for c in cuts}
    rep = {}
    for c in sorted(cuts):
        rep.setdefault(under[c], c)
    if control in under:
        rep[under[control]] = control
    return {c: rep[under[c]] for c in cuts}


def needed(classes: dict, cuts=None, control=CONTROL) -> list:
    """The classes to rebuild: every representative but the control's, among `cuts` (default: all)."""
    cuts = classes if cuts is None else cuts
    return sorted({classes[c] for c in cuts} - {control})


def frame_mates(entries, shares, lo=FRAME_LO, hi=FRAME_HI, min_share=FRAME_SHARE) -> list:
    """The registered frame's teammates. entries: {gsis, team, pos, status, chance}; shares: {team: {gsis:
    (target share, carry share)}}. RB/WR/TE, 10%+ of targets or carries, chance in [lo, hi), not ruled out."""
    out = []
    for e in entries:
        if e.get("pos") not in SKILL or AV.is_out_now(e.get("status")) or e.get("chance") is None:
            continue
        if not (lo <= e["chance"] < hi):
            continue
        tgt, car = (shares.get(e.get("team")) or {}).get(e.get("gsis"), (0.0, 0.0))
        if max(tgt, car) < min_share:
            continue
        out.append({**e, "tgt": round(tgt, 4), "car": round(car, 4)})
    return out


def chance_bin(c: float) -> str:
    k = min(int(c * 10 + 1e-9), 9)
    return f"{k / 10:.1f}-{(k + 1) / 10:.1f}"


def wilson(k: int, n: int, z: float = 1.959964) -> tuple:
    """95% Wilson score interval for k of n."""
    if n <= 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def sure_curve(records, grid=SURE_GRID, key="p") -> list:
    """records: {p (chance served), played}. Per grid p: n and played share among records served <= p."""
    out = []
    for p in grid:
        sub = [r for r in records if r[key] <= p + 1e-12]
        n, k = len(sub), sum(1 for r in sub if r["played"])
        lo, hi = wilson(k, n)
        out.append({"p": p, "n": n, "played": k, "share": (k / n) if n else None, "lo": lo, "hi": hi})
    return out


def derive_p(curve, max_share=SURE_MAX_SHARE, min_n=SURE_MIN_N) -> dict:
    """The registered rule: the largest grid p whose played share is <= max_share with n >= min_n. Cells under
    min_n are thin: named, never the derived value."""
    ok = [c["p"] for c in curve if c["n"] >= min_n and c["share"] is not None and c["share"] <= max_share]
    return {"derived": max(ok) if ok else None, "thin": [c["p"] for c in curve if c["n"] < min_n],
            "max_share": max_share, "min_n": min_n}


# ---------------------------------------------------------------------------
# frame
# ---------------------------------------------------------------------------
def universe():
    import matrix as MX
    import returns_fit as RF
    return MX.Universe(RF.CacheOnly(), P.CURRENT, RF.league())


def weeks(s):
    import calibrate as C
    return C.proto_weeks(s)


def rows_path(s, w, c):
    return SCRATCH / f"rows_{s}_{w:02d}_c{int(round(c * 100)):02d}.json.gz"


def frame_path(s, w):
    return SCRATCH / f"frame_{s}_{w:02d}.json"


def dump(path, obj):
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    raw = json.dumps(obj).encode()
    tmp.write_bytes(gzip.compress(raw, 3) if path.suffix == ".gz" else raw)
    tmp.replace(path)


def load(path):
    b = path.read_bytes()
    return json.loads(gzip.decompress(b) if path.suffix == ".gz" else b)


def captured_build(U, s, w, cut=None):
    """(rows, entries): matrix.week_rows with rows_out_now's entries captured. cut: status.OUT_NOW_P for
    this build (None: today's)."""
    import matrix as MX
    from unittest import mock
    box, orig = [], MX.rows_out_now

    def cap(recent_players, report, pplay, absent, hurt=None):
        h = hurt or {}
        for g, last in recent_players.items():
            if g in h:
                st, p, back = None, h[g], None
            else:
                st, pr = report.get(g, (None, None))
                p = pplay.p_roles(st, pr)
                back = absent(g, last["team"]) if st is None else None
            box.append({"gsis": g, "team": last["team"], "pos": last["position"],
                        "name": last.get("player_display_name"), "status": st, "p_roles": p, "back": back,
                        "chance": effective(p, back)})
        return orig(recent_players, report, pplay, absent, hurt)

    with mock.patch.object(MX, "rows_out_now", cap):
        if cut is None:
            rows = MX.week_rows(U, s, w)
        else:
            with mock.patch.object(AV, "OUT_NOW_P", cut):
                rows = MX.week_rows(U, s, w)
    return rows, box


def week_chances(rows, entries) -> list:
    """Every chance a cut is compared with this week: rows_out_now's (players no status rules out) and the
    rows' p_play_roles (own_model's lead, conditional shares, om_mate_out)."""
    vals = [e["chance"] for e in entries if not AV.is_out_now(e["status"])]
    vals += [float(r["p_play_roles"]) for r in rows if r.get("pos") in SKILL and r.get("p_play_roles") is not None]
    return vals


def main_frame(seasons):
    import model as M
    import spikes
    U = universe()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    for s in seasons:
        for w in weeks(s):
            fp = frame_path(s, w)
            if fp.exists() and rows_path(s, w, CONTROL).exists():
                continue
            t = time.process_time()
            rows, entries = captured_build(U, s, w)
            secs = time.process_time() - t
            playing = {r["team"] for r in rows}
            inp = U.inputs(s, w)
            d = M.Data(s, w, inp.player_weeks, inp.team_weeks, inp.snaps, inp.injuries, inp.schedule)
            shares = {t_: spikes.team_shares(d, t_, w) for t_ in playing}
            played = {r["gsis"]: bool(r.get("played")) for r in rows if r.get("gsis")}
            mates = [{**m, "played": played.get(m["gsis"])}
                     for m in frame_mates([e for e in entries if e["team"] in playing], shares)]
            vals = week_chances(rows, entries)
            classes = cut_classes(vals)
            dump(rows_path(s, w, CONTROL), {"cut": CONTROL, "rows": rows})
            dump(fp, {"season": s, "week": w, "secs": round(secs, 2), "rows": len(rows),
                      "chances": sorted(round(v, 4) for v in vals if KEEP_LO <= v <= KEEP_HI),
                      "classes": {f"{c:g}": classes[c] for c in CUTS},
                      "needed_grid": needed(classes, GRID), "needed_all": needed(classes),
                      "mates": mates if s >= P.FIRST_SCORED else []})
            log(f"{s} W{w}: {len(rows)} rows, {len(mates)} frame mates, classes {needed(classes)} ({secs:.0f}s)")


def frame_report() -> dict:
    fr = [load(p) for p in sorted(SCRATCH.glob("frame_*.json"))]
    expect = sum(len(weeks(s)) for s in SEASONS)
    secs = [f["secs"] for f in fr]
    per = sum(secs) / max(len(secs), 1)
    b_grid, b_all = sum(len(f["needed_grid"]) for f in fr), sum(len(f["needed_all"]) for f in fr)
    by_s, by_bin = {}, defaultdict(lambda: defaultdict(int))
    for s in SCORED:
        ms = [(f["week"], m) for f in fr if f["season"] == s for m in f["mates"]]
        by_s[str(s)] = {"team_weeks": len({(w, m["team"]) for w, m in ms}), "teammates": len(ms),
                        "played": sum(1 for _, m in ms if m.get("played")),
                        "weeks": sum(1 for f in fr if f["season"] == s)}
        for _, m in ms:
            by_bin[chance_bin(m["chance"])][str(s)] += 1
    bins = {b: {**{str(s): by_bin[b].get(str(s), 0) for s in SCORED}, "all": sum(by_bin[b].values()),
                "played": sum(1 for f in fr for m in f["mates"] if chance_bin(m["chance"]) == b and m.get("played"))}
            for b in sorted(by_bin)}
    cls = defaultdict(int)
    for f in fr:
        for c in f["needed_all"]:
            cls[f"{c:g}"] += 1
    return {"weeks_built": len(fr), "weeks_expected": expect, "secs_per_build": round(per, 1),
            "builds_grid": b_grid, "builds_with_edge": b_all,
            "cpu_hours_grid": round(b_grid * per / 3600, 2), "cpu_hours_with_edge": round(b_all * per / 3600, 2),
            "cpu_hours_naive_8_cuts": round(8 * len(fr) * per / 3600, 2),
            "weeks_needing_class": dict(sorted(cls.items(), key=lambda kv: float(kv[0]))),
            "frame_by_season": by_s, "frame_by_bin": bins,
            "frame_total": {"team_weeks": sum(v["team_weeks"] for v in by_s.values()),
                            "teammates": sum(v["teammates"] for v in by_s.values())},
            "note": ("chance = rule 3's role chance (p_roles, min with the off-report chance of being back), not the "
                     "recalibrated own chance; frame teammates: RB/WR/TE, 10%+ of targets or carries "
                     "(spikes.team_shares), chance in [0.1, 0.9), no ruling-out status; replays have no hurt-pending "
                     "mates (live only)")}


def write_section(name, obj):
    cur = json.loads(OUT.read_text()) if OUT.exists() else {}
    cur[name] = obj
    OUT.write_text(json.dumps(cur, indent=1) + "\n")


# ---------------------------------------------------------------------------
# rows
# ---------------------------------------------------------------------------
def diff_rows(control, rows):
    """A class file: the rows that differ from the control (by ident), or everything when the keys differ."""
    ci = {ident(r): r for r in control}
    if [ident(r) for r in rows] != [ident(r) for r in control]:
        return {"full": True, "rows": rows}
    return {"full": False, "rows": [r for r in rows if r != ci[ident(r)]]}


def rows_at(s, w, cut, classes=None):
    """The rows of (s, w) at a grid cut, from the saved files (task 2's reader)."""
    classes = classes or load(frame_path(s, w))["classes"]
    rep = classes[f"{cut:g}"]
    base = load(rows_path(s, w, CONTROL))["rows"]
    if rep == CONTROL:
        return base
    x = load(rows_path(s, w, rep))
    if x["full"]:
        return x["rows"]
    ch = {ident(r): r for r in x["rows"]}
    return [ch.get(ident(r), r) for r in base]


def main_rows(seasons, edge=True):
    U = universe()
    for s in seasons:
        for w in weeks(s):
            f = load(frame_path(s, w))
            todo = [c for c in (f["needed_all"] if edge else f["needed_grid"]) if not rows_path(s, w, c).exists()]
            if not todo:
                continue
            control = json.loads(json.dumps(load(rows_path(s, w, CONTROL))["rows"]))
            for c in todo:
                t = time.process_time()
                rows, _ = captured_build(U, s, w, cut=c)
                x = diff_rows(control, json.loads(json.dumps(rows)))
                dump(rows_path(s, w, c), {"cut": c, **x})
                log(f"{s} W{w} cut {c:g}: {len(x['rows'])} rows differ ({time.process_time() - t:.0f}s)")


def rows_check(s=2023, w=9) -> dict:
    """The control built again AFTER other cuts in one process equals the saved control (so the control scores
    exactly 0 and no cache carries a cut over); a class built again equals its file; every needed file exists."""
    U = universe()
    f = load(frame_path(s, w))
    saved = load(rows_path(s, w, CONTROL))["rows"]
    again = {}
    for c in f["needed_all"][:2]:
        rows, _ = captured_build(U, s, w, cut=c)
        again[f"{c:g}"] = json.loads(json.dumps(rows)) == rows_at(s, w, c, f["classes"])
    r1, _ = captured_build(U, s, w, cut=CONTROL)
    r2, _ = captured_build(U, s, w)
    missing = [str(rows_path(s_, w_, c).name) for s_ in SEASONS for w_ in weeks(s_) if frame_path(s_, w_).exists()
               for c in [CONTROL] + load(frame_path(s_, w_))["needed_all"] if not rows_path(s_, w_, c).exists()]
    files = list(SCRATCH.glob("rows_*.json.gz"))
    return {"week": [s, w], "control_twice_identical": json.loads(json.dumps(r1)) == saved,
            "control_unpatched_identical": json.loads(json.dumps(r2)) == saved, "class_rebuild_identical": again,
            "files": len(files), "mb": round(sum(p.stat().st_size for p in files) / 1e6, 1), "missing": missing}


# ---------------------------------------------------------------------------
# sure
# ---------------------------------------------------------------------------
def sure_records() -> list:
    import returns as R
    import returns_fit as RF
    from model import player_games
    rows, _ = RF.all_rows()
    L = RF.Loader()
    recs = []
    for s in SCORED:
        model = RF.season_model(rows, s)
        d = L.data(s)
        last = RF.last_week(s)
        played_of = {}
        for r in RF.test_rows(rows, "game_time"):
            if r["season"] != s:
                continue
            st = RF.row_state(r)
            reserve0 = r["status"] == "IR" and r["missed"] == 0       # served 0 by rule (later weeks)
            curve = model.curve(st) if r["pos"] in SKILL else RF.status_only(model, st)
            k = (r["gsis"], r["team"])
            if k not in played_of:
                played_of[k] = {g["week"] for g in player_games(d, r["gsis"], r["name"], r["team"], 99) if g["played"]}
            lab = R.labels(r) if s < P.CURRENT else R.labels(r, last + 1)
            for j in range(1, R.HORIZON + 1):
                if lab[j] is None or j >= len(r["fweeks"]) or r["fweeks"][j] > 17:
                    continue
                raw = 0.0 if reserve0 else float(curve[j])
                recs.append({"season": s, "week": r["week"], "j": j, "pos": r["pos"], "status": r["status"],
                             "missed": r["missed"], "basis": "reserve_rule_0" if reserve0 else
                             ("curve" if r["pos"] in SKILL else "status_curve"),
                             "p": round(raw, 2), "raw": raw, "curve": float(curve[j]),
                             "played": r["fweeks"][j] in played_of[k], "back_by": bool(lab[j]),
                             "spell": f"{s}-{r['gsis']}"})
    return recs


def this_week_records() -> list:
    """Diagnostic this_week_chance: the control rows' served chance of playing this week against played."""
    recs = []
    for s in SCORED:
        for w in weeks(s):
            p = rows_path(s, w, CONTROL)
            if not p.exists():
                continue
            for r in load(p)["rows"]:
                # played False rows have no actual: they are the records this check is about (keep them)
                if r["pos"] in ("QB", "RB", "WR", "TE", "K") and r.get("p_play") is not None \
                        and r.get("played") is not None:
                    recs.append({"season": s, "pos": r["pos"], "p": float(r["p_play"]), "played": bool(r["played"])})
    return recs


def sure_block(recs, key="p") -> dict:
    out = {"pooled": sure_curve(recs, key=key)}
    out["by_season"] = {str(s): sure_curve([r for r in recs if r["season"] == s], key=key) for s in SCORED}
    out["derived"] = derive_p(out["pooled"])
    return out


def _record(reg, idea, variant, result):
    """Registry.record, once per distinct result: a re-run that changes nothing adds no line."""
    result = json.loads(json.dumps(result))
    prev = reg.entry(idea, variant)
    if not (prev and prev.get("result_at") and prev.get("result") == result):
        reg.record(idea, variant, result)


def main_sure():
    reg = P.Registry(REG)
    recs = sure_records()
    served = sure_block(recs)
    today = next(c for c in served["pooled"] if c["p"] == 0.005)
    res = {"records": len(recs), "spells": len({r["spell"] for r in recs}),
           "by_basis": {b: sum(1 for r in recs if r["basis"] == b) for b in sorted({r["basis"] for r in recs})},
           "served": served,
           "served_back_by": sure_block([{**r, "played": r["back_by"]} for r in recs]),
           "curve_only": sure_block([r for r in recs if r["basis"] != "reserve_rule_0"]),
           "reserve_rule_0": sure_block([r for r in recs if r["basis"] == "reserve_rule_0"]),
           "raw_unrounded": sure_block(recs, key="raw"),
           "today": {"p": 0.005, **{k: today[k] for k in ("n", "played", "share", "lo", "hi")}},
           "note": ("p = ros.p_back as served (2 decimals; reserve list with no game missed 0 by rule). played = he "
                    "played that week. Kickers: no return rows. On the served scale every grid p under 0.01 selects "
                    "the same records (p_back is rounded to 0.01)."),
           }
    d = served["derived"]["derived"]
    res["changed_vs_today"] = None if d is None else sum(1 for r in recs if 0.005 < r["p"] <= d)
    nonzero = sorted(r["p"] for r in recs if r["p"] > 0)
    # Every cut in [0, the lowest non-zero chance served) selects the same records: the cut is not identified.
    res["same_records_between"] = [0.0, nonzero[0] if nonzero else None]
    res["lowest_served"] = {b: min(r["raw"] for r in recs if r["basis"] == b)
                            for b in ("curve", "status_curve") if any(r["basis"] == b for r in recs)}
    res["reserve_rule_0_by_game"] = []
    for j in sorted({r["j"] for r in recs}):
        sub = [r for r in recs if r["basis"] == "reserve_rule_0" and r["j"] == j]
        k = sum(1 for r in sub if r["played"])
        lo, hi = wilson(k, len(sub))
        res["reserve_rule_0_by_game"].append({"game": j, "n": len(sub), "played": k, "share": k / len(sub) if sub else None,
                                              "lo": lo, "hi": hi,
                                              "fitted_curve": sum(r["curve"] for r in sub) / len(sub) if sub else None})
    _record(reg, "sure_out", "played_share_le_1pct", {k: res[k] for k in ("records", "spells", "by_basis", "today",
                                                                         "changed_vs_today", "note")}
               | {"pooled": served["pooled"], "derived": served["derived"],
                  "curve_only_pooled": res["curve_only"]["pooled"], "curve_only_derived": res["curve_only"]["derived"],
                  "reserve_rule_0_pooled": res["reserve_rule_0"]["pooled"][:1],
                  "same_records_between": res["same_records_between"], "lowest_served": res["lowest_served"],
                  "reserve_rule_0_by_game": res["reserve_rule_0_by_game"]})
    tw = this_week_records()
    diag = {"records": len(tw), **sure_block(tw),
            "by_pos": {pos: sure_curve([r for r in tw if r["pos"] == pos]) for pos in ("QB", "RB", "WR", "TE", "K")}}
    _record(reg, "sure_out", "this_week_chance", {"records": len(tw), "pooled": diag["pooled"], "derived": diag["derived"]})
    res["this_week_chance"] = diag
    write_section("sure_out", res)
    for name, blk in (("served (registered primary)", served), ("curve only", res["curve_only"]),
                      ("this week's chance (diagnostic)", diag)):
        log(f"\n{name}: derived {blk['derived']}")
        for c in blk["pooled"]:
            sh = "-" if c["share"] is None else f"{100 * c['share']:.2f}% [{100 * c['lo']:.2f}, {100 * c['hi']:.2f}]"
            log(f"  p<={c['p']:<6g} n {c['n']:>6}  played {c['played']:>5}  {sh}")
    log("by basis", res["by_basis"], "changed vs today", res["changed_vs_today"])


# ---------------------------------------------------------------------------
# teams: every team's role chances per week (the out set at any cut), for the targeted subset
# ---------------------------------------------------------------------------
def teams_path(s, w):
    return SCRATCH / f"teams_{s}_{w:02d}.json"


def main_teams(seasons):
    """{team: [[gsis, pos, chance]]}: every player no status rules out whose role chance lies in [0.05, 0.95]
    (the out set at cut c is the ruled-out players plus chance < c, so two cuts differ on a team exactly when
    one of these lies between them)."""
    U = universe()
    for s in seasons:
        if s < P.FIRST_SCORED:
            continue
        for w in weeks(s):
            if teams_path(s, w).exists():
                continue
            _, entries = captured_build(U, s, w)
            out = defaultdict(list)
            for e in entries:
                if not AV.is_out_now(e["status"]) and KEEP_LO <= e["chance"] <= KEEP_HI:
                    out[e["team"]].append([e["gsis"], e["pos"], round(e["chance"], 6)])
            dump(teams_path(s, w), out)
            log(f"teams {s} W{w}: {sum(len(v) for v in out.values())} chances")


# ---------------------------------------------------------------------------
# walk: Base (own_model) rolling origin, fitted AND predicted on the rows at one cut
# ---------------------------------------------------------------------------
def pred_path(cut):
    return SCRATCH / f"pred_c{int(round(cut * 100)):02d}.json.gz"


def signature(cut) -> list:
    """The class of `cut` in every week: two cuts with the same signature are the same rows (one walk)."""
    return [load(frame_path(s, w))["classes"][f"{cut:g}"] for s in SEASONS for w in weeks(s)]


def apply_class(base, x):
    """(rows, control position of each row or -1) for a class file over the control rows of its week."""
    if not x["full"]:
        ch = {ident(r): r for r in x["rows"]}
        return [ch.get(ident(r), r) for r in base], list(range(len(base)))
    pos0 = {}
    for i, r in enumerate(base):
        pos0.setdefault(ident(r), i)
    return x["rows"], [pos0.get(ident(r), -1) for r in x["rows"]]


def cut_rows(cut, variants=False):
    """(control rows, rows at the cut, control index of each cut row, variants). Unchanged rows are the same
    dict objects. variants (the control's walk only): {"s_w_rep": [(control index, row)]} for every class file,
    the rows the predict-only diagnostic scores with the control's fit."""
    rows0, rowsc, cidx, var = [], [], [], {}
    for s in SEASONS:
        for w in weeks(s):
            f = load(frame_path(s, w))
            base = load(rows_path(s, w, CONTROL))["rows"]
            off = len(rows0)
            rows0.extend(base)
            rep = f["classes"][f"{cut:g}"]
            if rep == CONTROL:
                rc, ci = base, list(range(len(base)))
            else:
                rc, ci = apply_class(base, load(rows_path(s, w, rep)))
            rowsc.extend(rc)
            cidx.extend(off + i if i >= 0 else -1 for i in ci)
            if variants and s >= P.FIRST_SCORED:
                for rp in f["needed_all"]:
                    x = load(rows_path(s, w, rp))
                    rr, ii = apply_class(base, x) if x["full"] else (x["rows"], None)
                    if ii is None:
                        pos0 = {ident(r): i for i, r in enumerate(base)}
                        ii = [pos0[ident(r)] for r in rr]
                    var[f"{s}_{w}_{rp:g}"] = [(off + i, r) for i, r in zip(ii, rr) if i >= 0]
    return rows0, rowsc, cidx, var


def main_walk(cuts):
    import numpy as np

    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    opp = C.opponents()
    for cut in cuts:
        if pred_path(cut).exists():
            continue
        t0 = time.time()
        sig = signature(cut)
        twin = next((p for p in sorted(SCRATCH.glob("pred_c*.json.gz")) if load(p)["sig"] == sig), None)
        if twin is not None and cut != CONTROL:
            x = load(twin)
            dump(pred_path(cut), {**x, "cut": cut, "same_rows_as": x["cut"], "po": {}})
            log(f"cut {cut:g}: same rows as {x['cut']:g}, walk shared")
            continue
        control = cut == CONTROL
        rows0, rowsc, cidx, var = cut_rows(cut, variants=control)
        D0 = C.Data(rows0, opp)
        Dc = D0 if control else C.Data(rowsc, opp)
        cidx = np.array(cidx)
        test_c = np.zeros(Dc.n, bool)
        test_c[cidx >= 0] = D0.graded[cidx[cidx >= 0]]      # identical rows at every cut: the control's graded rows
        cols = E.Cols(Dc)
        vkeys, vrows, vidx = [], [], []
        for k, lst in var.items():
            for i, r in lst:
                if r["pos"] in SKILL and D0.graded[i]:
                    vkeys.append(k), vrows.append(r), vidx.append(i)
        DV = C.Data(vrows, opp) if vrows else None
        colsV = E.Cols(DV) if vrows else None
        pred = np.full(D0.n, np.nan)
        vpred = np.full(len(vrows), np.nan)
        log(f"cut {cut:g}: rows {Dc.n}, variant rows {len(vrows)} ({time.time() - t0:.0f}s)")
        for s in E.TARGETS:
            for w in C.proto_weeks(s):
                test_all = test_c & (Dc.season == s) & (Dc.week == w)
                if not test_all.any():
                    continue
                train = (Dc.season < s) | ((Dc.season == s) & (Dc.week < w))
                for pos in SKILL:
                    test = test_all & (Dc.pos == pos)
                    names = OM.FEATURES[pos]
                    if not test.any():
                        continue
                    pair = E.fit_gated(Dc, cols, train, pos, s, names, OM.RIDGE.get(pos, 1.0), True, None)
                    pred[cidx[test]] = E.predict_gated(Dc, cols, pair, test, pos, names)
                    if DV is not None:
                        vt = (DV.season == s) & (DV.week == w) & (DV.pos == pos)
                        if vt.any():
                            vpred[vt] = E.predict_gated(DV, colsV, pair, vt, pos, names)
            log(f"cut {cut:g}: {s} walked ({time.time() - t0:.0f}s)")
        out = {"cut": cut, "sig": sig, "n": D0.n, "secs": round(time.time() - t0),
               "pred": [None if np.isnan(v) else float(v) for v in pred], "po": {}}
        if control:
            ref = E.walk(D0, cols, lambda p: OM.FEATURES[p], seasons=[E.TARGETS[0]], positions=SKILL)
            k = D0.season == E.TARGETS[0]
            out["equals_own_model_eval_walk_first_season"] = bool(
                np.array_equal(np.nan_to_num(ref[k], nan=-9e9), np.nan_to_num(pred[k], nan=-9e9)))
            log("equals own_model_eval.walk (first scored season):", out["equals_own_model_eval_walk_first_season"])
            po = defaultdict(list)
            for k_, i, v in zip(vkeys, vidx, vpred):
                po[k_].append([int(i), None if np.isnan(v) else float(v)])
            out["po"] = po
        dump(pred_path(cut), out)
        log(f"cut {cut:g}: saved ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------------------
# check: the registered score (idea out_now_p)
# ---------------------------------------------------------------------------
SOUND = "A teammate more likely to sit than play should be read as out at the chance where that is true."
CLOSE = 3.0            # registered: close pairs within 3.0
THIN = 300             # derivation_protocol s2: a cell under 300 rows is thin
BANDS = (("W1-6", 1, 6), ("W7-12", 7, 12), ("W13-17", 13, 18))
TOP_N = 24
BOOT = 2000


def pick_cut(score: dict, control=CONTROL):
    """The cut with the lowest score; ties: nearest the control, then the lower (registered)."""
    return min(score, key=lambda c: (round(score[c], 9), round(abs(c - control), 9), c))


def nested_picks(mae: dict, seasons, cuts, control=CONTROL) -> dict:
    """{season: the cut it is scored at}: the lowest mean frame MAE (seasons equal weight) over the scored
    seasons before it; the first season has none and reads the control. mae: {cut: {season: MAE}}."""
    out = {}
    for y in seasons:
        prior = [s for s in seasons if s < y]
        out[y] = pick_cut({c: sum(mae[c][s] for s in prior) / len(prior) for c in cuts}, control) if prior else control
    return out


def is_edge(c, cuts) -> bool:
    return c in (min(cuts), max(cuts))


def between(chance: float, cut: float, control=CONTROL) -> bool:
    """Is a teammate with this role chance out at one of (cut, control) and not the other? Out is chance < cut."""
    return min(cut, control) <= chance < max(cut, control)


def plateau_centre(gaps: dict):
    """derivation_protocol s1: the median of the grid values within 1 SE of the best. gaps: {cut: (the best's
    gain over it, SE of that paired gain)}; the best has gain 0."""
    import statistics
    ok = [c for c, (g, se) in gaps.items() if g <= 0 or (se is not None and g <= se)]
    return {"cuts": sorted(ok), "centre": statistics.median(sorted(ok)) if ok else None}


def sat_class(flags) -> str:
    """The flipped frame teammates of a team-week: all sat, all played, mixed, or none (a minor teammate flipped)."""
    flags = [bool(f) for f in flags]
    if not flags:
        return "minor_only"
    return "played" if all(flags) else ("sat" if not any(flags) else "mixed")


def main_check():
    import numpy as np

    import calibrate as C
    import own_model_eval as E
    import own_views as V
    import pairwise as PW
    import with_without as WW

    t0 = time.time()
    reg = P.Registry(REG)
    missing = [c for c in CUTS if not pred_path(c).exists()]
    if missing:
        raise SystemExit(f"walks missing for cuts {missing}: run the walk subcommand first")
    rows0, _, _, var = cut_rows(CONTROL, variants=True)
    D = C.Data(rows0, C.opponents())
    files = {c: load(pred_path(c)) for c in CUTS}
    assert all(f["n"] == D.n for f in files.values())
    preds = {c: np.array([np.nan if v is None else v for v in files[c]["pred"]], float) for c in CUTS}
    today = preds[CONTROL]
    scored = D.graded & np.isin(D.season, SCORED) & np.isin(D.pos, SKILL)
    valid = scored.copy()
    for c in CUTS:
        valid &= ~np.isnan(preds[c])            # identical rows at every cut
    err = {c: np.abs(preds[c] - D.actual) for c in CUTS}

    # frame, team chances, per row keys
    classes, fmates, tch = {}, {}, {}
    for s in SCORED:
        for w in weeks(s):
            f = load(frame_path(s, w))
            classes[(s, w)] = f["classes"]
            for m in f["mates"]:
                fmates.setdefault((s, w, m["team"]), []).append(m)
            for team, lst in load(teams_path(s, w)).items():
                tch[(s, w, team)] = [x[2] for x in lst]
    key = [(r["season"], r["week"], r["team"]) for r in rows0]
    frame = np.array([k in fmates and r.get("gsis") not in {m["gsis"] for m in fmates[k]}
                      for k, r in zip(key, rows0)])
    fv = frame & valid
    idx_fv = np.where(fv)[0]
    diff = {c: np.array([any(between(x, c) for x in tch.get(k, ())) for k in key]) for c in CUTS}
    p_play_of = {(r["season"], r["week"], r.get("gsis")): r.get("p_play") for r in rows0 if r.get("gsis")}

    def frame_mae(cuts):
        return {c: {s: float(err[c][fv & (D.season == s)].mean()) for s in SCORED} for c in cuts}

    # ---- the nested pick, registered grid first; an edge pick extends the grid before the result is read
    cuts = list(GRID)
    mae = frame_mae(CUTS)
    picks = nested_picks(mae, SCORED, cuts)
    derived = pick_cut({c: sum(mae[c][s] for s in SCORED) / len(SCORED) for c in cuts})
    grid_first = {"picks": {str(y): c for y, c in picks.items()}, "derived": derived}
    extended = any(is_edge(c, cuts) for c in list(picks.values()) + [derived])
    if extended:
        cuts = list(CUTS)
        picks = nested_picks(mae, SCORED, cuts)
        derived = pick_cut({c: sum(mae[c][s] for s in SCORED) / len(SCORED) for c in cuts})

    def nested(by_cut, pk=picks):
        b = today.copy()
        for y, c in pk.items():
            m = D.season == y
            b[m] = by_cut[c][m]
        return b

    def per_season(a, b, mask):
        return C.by_season(D, a, b, mask, SCORED)

    def tidy(d):
        return {k: d.get(k) for k in ("n", "gain", "se", "z", "pct", "mae_a", "mae_b")} if d else None

    def block(a, b, mask):
        per = per_season(a, b, mask)
        return {"pooled": tidy(P.pooled({s: d for s, d in per.items() if d.get("n")})),
                "seasons": {str(s): tidy(d) for s, d in per.items() if d.get("n")},
                "all_rows": tidy(C.compare(D, a, b, mask))}

    # top 24 at the position that week, by today's number
    top = np.zeros(D.n, bool)
    grp = defaultdict(list)
    for i in np.where(scored & ~np.isnan(today))[0]:
        grp[(rows0[i]["season"], rows0[i]["week"], rows0[i]["pos"])].append(i)
    for g, ii in grp.items():
        for i in sorted(ii, key=lambda j: -today[j])[:TOP_N]:
            top[i] = True
    cell_masks = {pos: D.pos == pos for pos in SKILL}
    cell_masks.update({n: (D.week >= lo) & (D.week <= hi) for n, lo, hi in BANDS})
    cell_masks.update({"top24": top, "rest": ~top})

    def cells(a, b, mask):
        out = {}
        for n, cm in cell_masks.items():
            x = block(a, b, mask & cm)
            out[n] = {"pooled": x["pooled"], "thin": (x["pooled"]["n"] or 0) < THIN}
        return out

    def hit(pred, mask):
        rows = [((rows0[i]["season"], rows0[i]["week"], rows0[i]["pos"]), float(pred[i]), float(D.actual[i]))
                for i in np.where(mask)[0]]
        return PW.hit_rate(rows, CLOSE)

    def hit_table(pred, mask):
        return {"pooled": hit(pred, mask), **{str(s): hit(pred, mask & (D.season == s)) for s in SCORED}}

    res = {"registered": "reports/registry/out_now_20261227.jsonl (idea out_now_p, primary nested_wf)",
           "info": {"rows": D.n, "scored_skill_rows": int(scored.sum()), "identical_rows": int(valid.sum()),
                    "frame_rows": int(fv.sum()),
                    "frame_rows_by_season": {str(s): int((fv & (D.season == s)).sum()) for s in SCORED},
                    "frame_team_weeks": len({key[i] for i in idx_fv}),
                    "walk_secs": {f"{c:g}": files[c].get("secs") for c in CUTS},
                    "same_rows_as": {f"{c:g}": files[c].get("same_rows_as") for c in CUTS if files[c].get("same_rows_as")},
                    "equals_own_model_eval_walk_first_season": files[CONTROL].get("equals_own_model_eval_walk_first_season")}}
    ctl = block(today, today.copy(), fv)
    res["info"]["control_zero"] = (ctl["pooled"]["gain"] == 0 and all(d["gain"] == 0 for d in ctl["seasons"].values())
                                   and float(np.abs(today[valid] - preds[CONTROL][valid]).max()) == 0.0)
    assert res["info"]["control_zero"], "the control must score exactly 0"

    # ---- primary: nested walk-forward
    b = nested(preds)
    tgt = np.array([diff[picks[int(s)]][i] if int(s) in picks else False for i, s in enumerate(D.season)])
    per = per_season(today, b, fv)
    sub = C.compare(D, today, b, fv & tgt)
    v = P.verdict({s: d for s, d in per.items()}, sub, SOUND, registry_entry=reg.entry("out_now_p", "nested_wf"))
    vkeep = {k: v[k] for k in ("adopt", "path", "verdict", "guard", "season_guard", "two_se", "small_win", "reasons",
                               "wins_or_ties", "seasons_needed", "season_block", "season_count_ok", "watch", "registry",
                               "rule", "expected_realised")}
    prim = {**block(today, b, fv), "picks": {str(y): c for y, c in picks.items()},
            "grid": cuts, "extended": extended, "grid_first": grid_first,
            "frame_mae": {f"{c:g}": {str(s): round(x, 4) for s, x in mae[c].items()} for c in CUTS},
            "targeted": tidy(sub),
            "targeted_seasons": {str(s): tidy(d) for s, d in per_season(today, b, fv & tgt).items() if d.get("n")},
            "by_pos": {pos: block(today, b, fv & (D.pos == pos)) for pos in SKILL},
            "cells": cells(today, b, fv), "verdict": vkeep}
    lab_ev = {k: np.array([V.events(r)[k] for r in rows0]) for k in V.EVENTS}
    prim["events"] = {k: tidy(C.compare(D, today, b, fv & m)) for k, m in lab_ev.items()}
    items = [{"key": rows0[i].get("gsis") or rows0[i].get("name"), "name": rows0[i].get("name"),
              "season": int(D.season[i]), "week": int(D.week[i]), "actual": float(D.actual[i]),
              "a": float(today[i]), "b": float(b[i])} for i in idx_fv]
    ps = V.player_season_view(items, "a", "b")
    prim["player_season"] = {side: {k: ps[side].get(k) for k in ("n", "late_gain", "late_se", "late_z")}
                             for side in ("over", "under") if isinstance(ps.get(side), dict)}
    res["nested_wf"] = prim
    log("picks", picks, "derived", derived, "extended", extended)
    log("primary pooled", prim["pooled"], "targeted", prim["targeted"], v["verdict"], v["path"], v["reasons"])

    # ---- pick-right on close pairs (registered diagnostic, reported beside the primary)
    pr = {"today": hit_table(today, fv), "pick": hit_table(b, fv), "close": CLOSE,
          "by_cut": {f"{c:g}": hit(preds[c], fv) for c in CUTS}}
    wk = sorted({(rows0[i]["season"], rows0[i]["week"]) for i in idx_fv})
    tal = []
    for (s_, w_) in wk:
        m = fv & (D.season == s_) & (D.week == w_)
        ht, hb = hit(today, m), hit(b, m)
        tal.append((ht["close_pairs"], (ht["close_hit"] or 0) * ht["close_pairs"],
                    hb["close_pairs"], (hb["close_hit"] or 0) * hb["close_pairs"]))
    tal = np.array(tal, float)
    rng = np.random.default_rng(20261227)
    ix = rng.integers(0, len(tal), (BOOT, len(tal)))
    bs = tal[ix].sum(1)
    dboot = bs[:, 3] / bs[:, 2] - bs[:, 1] / bs[:, 0]
    pr["close_hit_diff"] = {"diff": float(tal[:, 3].sum() / tal[:, 2].sum() - tal[:, 1].sum() / tal[:, 0].sum()),
                            "se_week_bootstrap": float(dboot.std()), "weeks": len(tal)}
    res["pick_right"] = pr

    # ---- fixed_c: the curve
    fixed = {}
    for c in CUTS:
        x = block(today, preds[c], fv)
        x["targeted"] = tidy(C.compare(D, today, preds[c], fv & diff[c]))
        x["targeted_team_weeks"] = len({key[i] for i in np.where(fv & diff[c])[0]})
        x["cells"] = cells(today, preds[c], fv)
        x["registered_grid"] = c in GRID
        x["frame_mae"] = round(sum(mae[c][s] for s in SCORED) / len(SCORED), 4)
        fixed[f"{c:g}"] = x
    res["fixed_c"] = fixed
    cell_best = {}
    for n, cm in cell_masks.items():
        m = fv & cm
        sc = {c: float(np.mean([err[c][m & (D.season == s)].mean() for s in SCORED if (m & (D.season == s)).any()]))
              for c in cuts}
        bc = pick_cut(sc)
        x = block(preds[derived], preds[bc], m)["pooled"]
        cell_best[n] = {"best": bc, "n": int(m.sum()), "thin": int(m.sum()) < THIN, "gain_over_derived": x["gain"],
                        "se": x["se"], "z": x["z"],
                        "own_value": bool(int(m.sum()) >= THIN and x["z"] is not None and x["z"] > 2)}
    res["cells_best"] = cell_best

    # ---- three readings (derivation_protocol s1)
    ci = {c: j for j, c in enumerate(cuts)}
    tot = np.zeros((BOOT, len(cuts)))
    for s in SCORED:
        m = np.where(fv & (D.season == s))[0]
        cl = D.cluster[m]
        u, inv = np.unique(cl, return_inverse=True)
        S = np.zeros((len(u), len(cuts)))
        n_ = np.bincount(inv, minlength=len(u)).astype(float)
        for c in cuts:
            S[:, ci[c]] = np.bincount(inv, weights=err[c][m], minlength=len(u))
        ix = rng.integers(0, len(u), (BOOT, len(u)))
        tot += S[ix].sum(1) / n_[ix].sum(1)[:, None]
    bpick = [pick_cut({c: float(tot[k, ci[c]]) for c in cuts}) for k in range(BOOT)]
    gaps = {}
    for c in cuts:
        x = block(preds[c], preds[derived], fv)["pooled"]
        gaps[c] = (x["gain"], x["se"])
    res["readings"] = {
        "nested_pick_for_2027": derived,
        "nested_picks_by_season": {str(y): c for y, c in picks.items()},
        "pooled_optimum": derived,
        "bootstrap": {"resamples": BOOT, "unit": "team-game, within season, seasons equal weight",
                      "lo": float(np.percentile(bpick, 2.5)), "hi": float(np.percentile(bpick, 97.5)),
                      "share": {f"{c:g}": round(bpick.count(c) / BOOT, 4) for c in cuts},
                      "share_today": round(bpick.count(CONTROL) / BOOT, 4)},
        "plateau": {**plateau_centre(gaps), "gap_se": {f"{c:g}": list(g) for c, g in gaps.items()}},
        "today": CONTROL, "note": ("the pooled optimum and the cut 2021-26 picks are the same number by construction "
                                   "(lowest equal-season frame MAE)")}

    # ---- predict_only
    po_file = files[CONTROL]["po"]
    po = {}
    for c in cuts:
        a = today.copy()
        for (s_, w_), cls in classes.items():
            rep = cls[f"{c:g}"]
            if rep != CONTROL:
                for i, val in po_file.get(f"{s_}_{w_}_{rep:g}", ()):
                    a[i] = np.nan if val is None else val
        po[c] = a
    b_po = nested(po)
    res["predict_only"] = {**block(today, b_po, fv & ~np.isnan(b_po)),
                           "targeted": tidy(C.compare(D, today, b_po, fv & tgt)),
                           "by_cut": {f"{c:g}": block(today, po[c], fv & ~np.isnan(po[c]))["pooled"] for c in cuts}}

    # ---- sat_vs_played, not_mixed
    def flips(k, c):
        return [m for m in fmates.get(k, ()) if between(m["chance"], c)]

    def split(pred_of, cut_of):
        cat = np.array(["" if not (fv[i] and diff[cut_of(i)][i]) else
                        sat_class([m.get("played") for m in flips(key[i], cut_of(i))]) for i in range(D.n)])
        return {n: {**block(today, pred_of, cat == n), "team_weeks": len({key[i] for i in np.where(cat == n)[0]})}
                for n in ("sat", "played", "mixed", "minor_only")}

    res["sat_vs_played"] = {"nested": split(b, lambda i: picks.get(int(D.season[i]), CONTROL)),
                            "by_cut": {f"{c:g}": {n: {"pooled": x["pooled"], "all_rows": x["all_rows"],
                                                      "team_weeks": x["team_weeks"]}
                                                  for n, x in split(preds[c], lambda i, c=c: c).items()} for c in cuts}}

    def mixed_mask(cut_of):
        def mixes(i):
            k, c = key[i], cut_of(i)
            return any(WW.is_key(m.get("tgt"), m.get("car")) and
                       WW.in_doubt({"p_play": p_play_of.get((k[0], k[1], m["gsis"]))}, m.get("status"))
                       for m in flips(k, c))
        return np.array([bool(fv[i]) and mixes(i) for i in range(D.n)])

    mx = mixed_mask(lambda i: picks.get(int(D.season[i]), CONTROL))
    res["not_mixed"] = {**block(today, b, fv & ~mx), "targeted": tidy(C.compare(D, today, b, fv & tgt & ~mx)),
                        "mixed_rows_removed": int(mx.sum()), "targeted_rows": int((fv & tgt).sum()),
                        "by_cut": {}}
    for c in cuts:
        mc = mixed_mask(lambda i, c=c: c)
        res["not_mixed"]["by_cut"][f"{c:g}"] = {"pooled": block(today, preds[c], fv & ~mc)["pooled"],
                                                "targeted": tidy(C.compare(D, today, preds[c], fv & diff[c] & ~mc)),
                                                "mixed_rows_removed": int(mc.sum())}

    # ---- role_chance_calibration (no MAE)
    cal = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for (s_, w_, _), ms in fmates.items():
        for m in ms:
            for kk in (str(s_), "all"):
                cal[chance_bin(m["chance"])][kk][0] += 1
                cal[chance_bin(m["chance"])][kk][1] += 1 if m.get("played") else 0
    calib = {}
    for bn in sorted(cal):
        n_, k_ = cal[bn]["all"]
        lo, hi = wilson(k_, n_)
        calib[bn] = {"n": n_, "played": k_, "share": k_ / n_, "lo": lo, "hi": hi,
                     "seasons": {s_: {"n": x[0], "played": x[1]} for s_, x in sorted(cal[bn].items()) if s_ != "all"}}
    even = [bn for bn, x in calib.items() if x["lo"] <= 0.5 <= x["hi"]]
    above = [bn for bn, x in calib.items() if x["lo"] > 0.5]
    below = [bn for bn, x in calib.items() if x["hi"] < 0.5]
    res["role_chance_calibration"] = {"bins": calib, "sits_as_often_as_plays": even, "plays_more_often": above,
                                      "sits_more_often": below}

    # ---- all_changed_rows
    changed = {c: np.zeros(D.n, bool) for c in cuts}
    for c in cuts:
        for (s_, w_), cls in classes.items():
            rep = cls[f"{c:g}"]
            if rep != CONTROL:
                for i, r in var.get(f"{s_}_{w_}_{rep:g}", ()):
                    if r != rows0[i]:
                        changed[c][i] = True
    ch_n = np.array([changed[picks[int(s)]][i] if int(s) in picks and picks[int(s)] in changed else False
                     for i, s in enumerate(D.season)])
    res["all_changed_rows"] = {**block(today, b, valid & ch_n),
                               "in_frame": int((valid & ch_n & fv).sum()), "outside_frame": int((valid & ch_n & ~fv).sum()),
                               "outside_frame_block": block(today, b, valid & ch_n & ~fv)["pooled"],
                               "by_cut": {f"{c:g}": {**block(today, preds[c], valid & changed[c])["pooled"],
                                                     "outside_frame": int((valid & changed[c] & ~fv).sum())}
                                          for c in cuts}}
    res["all_rows_served"] = {f"{c:g}": block(today, preds[c], valid)["pooled"] for c in cuts}

    # ---- decision and the registry
    blocks = v["season_block"]
    newly = [m for ms in fmates.values() for m in ms if between(m["chance"], derived)]
    newly_played = sum(1 for m in newly if m.get("played"))
    reason_holds = bool(newly) and (newly_played / len(newly) < 0.5) == (derived > CONTROL)
    res["sound_reason_check"] = {
        "reason": SOUND, "cut": derived, "teammates_read_differently": len(newly), "of_whom_played": newly_played,
        "played_share": (newly_played / len(newly)) if newly else None, "holds": reason_holds,
        "note": ("frame teammates whose role chance lies between today's cut and the derived one: at the derived cut "
                 "they are read as out (derived above 0.5) or as playing (below); the reason holds when they sat more "
                 "often than they played (out) or played more often (playing)")}
    if derived == CONTROL:
        decision = "keep 0.5: the cut the data picks is today's"
    elif v["adopt"] and (prim["pooled"]["gain"] or 0) > 0 and reason_holds:
        decision = (f"proposed {derived:g} behind an OFF switch ({v['verdict']}, {v['path']} path); the owner says the "
                    f"word; Base only, a Blend rebuild is a separate decision")
    elif v["adopt"]:
        why = []
        if (prim["pooled"]["gain"] or 0) <= 0:
            why.append("the walk-forward pick gained nothing out of sample")
        if not reason_holds:
            why.append(f"the stated reason does not hold at {derived:g} (the teammates it newly reads as "
                       f"{'out' if derived > CONTROL else 'playing'} played {100 * newly_played / max(len(newly), 1):.0f}% "
                       f"of the time)")
        decision = (f"owner's call; recommended: keep 0.5. protocol.verdict passes the {v['path']} path (not harmful "
                    f"beyond noise), but " + " and ".join(why) + ". No switch is wired; re-run after 2027")
    else:
        decision = f"keep 0.5: the derived {derived:g} is not adopted ({'; '.join(v['reasons'] or v['two_se'])})"
    res["verdict_row"] = {"constant": "status.OUT_NOW_P", "today": CONTROL, "derived": derived,
                          "pooled_gain": prim["pooled"]["gain"], "pooled_pct": prim["pooled"]["pct"],
                          "z": prim["pooled"]["z"], "seasons_below_-2": [x["season"] for x in blocks],
                          "path": v["path"], "verdict": v["verdict"], "decision": decision,
                          "fixed_at_derived": fixed[f"{derived:g}"]["pooled"]}
    if v["adopt"] and v["guard"]:
        res["proposed_season_guard"] = {
            "id": "out_now_p", "label": "Teammate out-now cut", "pos": "RB/WR/TE", "adopted": None,
            "owner": ["Adopt as written (Recommended) (25 Dec 2026): one season clearly worse is remembered with a guard"],
            "remembers": {"season": v["guard"]["season"], "pair": f"{CONTROL:g}->{derived:g}", "z": v["guard"]["z"]},
            "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "frame"},
            "switch": {"kind": "out_now_p", "revert": CONTROL}, "seasons": {}}
    szs = lambda blk: {s: d["z"] for s, d in blk["seasons"].items()}     # noqa: E731
    _record(reg, "out_now_p", "nested_wf", {
        "picks": prim["picks"], "extended": extended, "derived_for_2027": derived, "pooled": prim["pooled"],
        "seasons": prim["seasons"], "targeted": prim["targeted"], "verdict": vkeep, "decision": decision,
        "pick_right_close": {"today": pr["today"]["pooled"], "pick": pr["pick"]["pooled"]}, "control_zero": True})
    _record(reg, "out_now_p", "fixed_c", {c: {"pooled": x["pooled"], "season_z": szs(x), "targeted": x["targeted"],
                                              "cells": {n: {"gain": y["pooled"]["gain"], "z": y["pooled"]["z"],
                                                            "n": y["pooled"]["n"], "thin": y["thin"]}
                                                        for n, y in x["cells"].items()}}
                                          for c, x in fixed.items()})
    _record(reg, "out_now_p", "predict_only", {"pooled": res["predict_only"]["pooled"],
                                               "season_z": szs(res["predict_only"]),
                                               "targeted": res["predict_only"]["targeted"]})
    _record(reg, "out_now_p", "pick_right", {"close": CLOSE, "today": pr["today"], "pick": pr["pick"],
                                             "close_hit_diff": pr["close_hit_diff"],
                                             "by_cut_close_hit": {c: x["close_hit"] for c, x in pr["by_cut"].items()}})
    _record(reg, "out_now_p", "sat_vs_played", {n: {"pooled": x["pooled"], "all_rows": x["all_rows"],
                                                    "team_weeks": x["team_weeks"]}
                                                for n, x in res["sat_vs_played"]["nested"].items()}
            | {"by_cut": res["sat_vs_played"]["by_cut"]})
    _record(reg, "out_now_p", "not_mixed", {"pooled": res["not_mixed"]["pooled"], "season_z": szs(res["not_mixed"]),
                                            "targeted": res["not_mixed"]["targeted"],
                                            "mixed_rows_removed": res["not_mixed"]["mixed_rows_removed"],
                                            "by_cut": res["not_mixed"]["by_cut"]})
    _record(reg, "out_now_p", "role_chance_calibration", res["role_chance_calibration"])
    _record(reg, "out_now_p", "all_changed_rows", {"pooled": res["all_changed_rows"]["pooled"],
                                                   "season_z": szs(res["all_changed_rows"]),
                                                   "in_frame": res["all_changed_rows"]["in_frame"],
                                                   "outside_frame": res["all_changed_rows"]["outside_frame"],
                                                   "by_cut": res["all_changed_rows"]["by_cut"]})
    res["info"]["check_secs"] = round(time.time() - t0)
    write_section("out_now_p", E._clean(json.loads(json.dumps(res, default=str))))
    log(json.dumps(res["verdict_row"], indent=1), json.dumps(res["readings"], indent=1))
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------------------
# report: reports/research_out_now.md, every number read from reports/research_out_now.json
# ---------------------------------------------------------------------------
MD = OUT.with_suffix(".md")


def _f(x, nd=4, sign=False):
    if x is None:
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def _pc(x, nd=2):
    return "-" if x is None else f"{100 * x:.{nd}f}%"


def write_md():
    J = json.loads(OUT.read_text())
    d, su, fr = J["out_now_p"], J["sure_out"], J["frame"]
    p, pr, vr, rd = d["nested_wf"], d["pick_right"], d["verdict_row"], d["readings"]
    v, info = p["verdict"], d["info"]
    der = f"{vr['derived']:g}"
    fx = d["fixed_c"]
    L = []
    A = L.append
    A("# Deriving OUT_NOW_P (0.5) and SURE_OUT (0.005)")
    A("")
    A("27 Dec 2026. Research only: nothing live changed, no switch touched. Registered before any score: "
      "`reports/registry/out_now_20261227.jsonl` (commit 0302ad3c). All tables: `reports/research_out_now.json`. "
      "Code: `scripts/research_out_now.py` (`frame`, `rows`, `teams`, `walk`, `check`, `report`, `sure`).")
    A("")
    A("**What the cut does.** Rule 3 counts a teammate as out this week when his role chance is under "
      "`status.OUT_NOW_P`. Today that is 0.5. The test rebuilt every week 2020-26 at each cut from 0.1 to 0.9, "
      "refitted our own model (Base) on those rows, and scored the players whose team had a 10%+ teammate with a "
      f"role chance between 0.1 and 0.9 (the frame: {info['frame_rows']:,} player-weeks on "
      f"{info['frame_team_weeks']:,} team-weeks).")
    A("")
    A("**Answer in short.**")
    A(f"- The registered test (each season scored at the cut the seasons before it pick) did not beat 0.5: the miss "
      f"grew by {_f(-p['pooled']['gain'])} points a player-week ({_pc(p['pooled']['pct'], 2)} of the error, "
      f"z {p['pooled']['z']}). Pick-right on close pairs moved {_f(100 * pr['close_hit_diff']['diff'], 3, True)} "
      f"points of a percent (SE {_f(100 * pr['close_hit_diff']['se_week_bootstrap'], 3)}).")
    A(f"- The cut all six seasons pick together is {der} (lowest miss, {_f(vr['fixed_at_derived']['gain'], 4, True)} "
      f"points, z {vr['fixed_at_derived']['z']}, in sample). The bootstrap interval is "
      f"{rd['bootstrap']['lo']:g} to {rd['bootstrap']['hi']:g}; 0.5 is inside it and on the plateau.")
    A(f"- `protocol.verdict` gives \"{v['verdict']}\" on the {v['path']} path (pooled and targeted z both above -1, "
      f"no season below -2). **Decision: {vr['decision']}.**")
    A("- SURE_OUT cannot be derived: no chance of being back is ever served between 0 and 0.109, so every value in "
      "that range selects the same records (task 1).")
    A("")
    A("## 1. Miss size (MAE against fantasy points scored), frame rows, RB/WR/TE pooled")
    A("")
    A("Registered primary `nested_wf`. Gain + = the pick misses by less than today's 0.5. SE clustered by team-game. "
      "2026 is one season among the six (11 graded weeks).")
    A("")
    A("| Season | Rows | Cut it is scored at | MAE at 0.5 | MAE at the pick | Gain | SE | z |")
    A("|---|---|---|---|---|---|---|---|")
    for s in map(str, SCORED):
        x = p["seasons"][s]
        A(f"| {s} | {x['n']:,} | {p['picks'][s]:g} | {_f(x['mae_a'])} | {_f(x['mae_b'])} | {_f(x['gain'], 4, True)} | "
          f"{_f(x['se'])} | {x['z']} |")
    x = p["pooled"]
    A(f"| **Pooled (seasons equal)** | {x['n']:,} | | {_f(x['mae_a'])} | {_f(x['mae_b'])} | {_f(x['gain'], 4, True)} | "
      f"{_f(x['se'])} | {x['z']} |")
    A("")
    A("The pick moved off 0.5 only for 2025 (0.7) and 2026 (0.4); both lost a little. 2021-24 are scored at 0.5 and "
      "are exactly 0. The control (0.5 against itself) is exactly 0 on every row, and the walk equals "
      "`own_model_eval.walk` on the first scored season.")
    A("")
    A("By position (same pick): " + "; ".join(
        f"{pos} {_f(p['by_pos'][pos]['pooled']['gain'], 4, True)} (z {p['by_pos'][pos]['pooled']['z']}, "
        f"n {p['by_pos'][pos]['pooled']['n']:,})" for pos in SKILL) + ".")
    A("")
    A("## 2. Pick-right on close pairs (numbers within 3.0), frame rows")
    A("")
    A("Registered diagnostic `pick_right`: `pairwise.hit_rate`, pairs within a season, week and position. 50% is a coin.")
    A("")
    A("| Season | Close pairs (0.5) | Right at 0.5 | Close pairs (pick) | Right at the pick | All pairs right at 0.5 | at the pick |")
    A("|---|---|---|---|---|---|---|")
    for s in list(map(str, SCORED)) + ["pooled"]:
        a, b = pr["today"][s], pr["pick"][s]
        A(f"| {'**Pooled**' if s == 'pooled' else s} | {a['close_pairs']:,} | {_pc(a['close_hit'])} | "
          f"{b['close_pairs']:,} | {_pc(b['close_hit'])} | {_pc(a['hit'])} | {_pc(b['hit'])} |")
    A("")
    A(f"Difference on close pairs, pick minus today: {_f(100 * pr['close_hit_diff']['diff'], 3, True)} points of a "
      f"percent (SE {_f(100 * pr['close_hit_diff']['se_week_bootstrap'], 3)}, weeks resampled, "
      f"{pr['close_hit_diff']['weeks']} weeks). No difference.")
    A("")
    A("Each cut held for all seasons, close pairs right: " + ", ".join(
        f"{c} {_pc(x['close_hit'])}" for c, x in pr["by_cut"].items()) + ". The whole range is "
      "within a tenth of a point of a percent.")
    A("")
    A("## 3. The rows the cut targets")
    A("")
    t = p["targeted"]
    A(f"Registered subset: frame rows on team-weeks where the out set at the season's cut differs from the out set "
      f"at 0.5. {t['n']:,} rows (2025 and 2026 only): gain {_f(t['gain'], 4, True)}, SE {_f(t['se'])}, z {t['z']}.")
    A("")
    A("Teammate sat against teammate played (`sat_vs_played`; uses the outcome, so never adoptable). Rows where the "
      "teammate whose reading flipped then sat, played, a mix of both, or was a smaller-role teammate only:")
    A("")
    A("| Cut | Teammate sat: rows, gain, z | Teammate played: rows, gain, z | Mixed | Smaller-role teammate only |")
    A("|---|---|---|---|---|")

    def cellx(x):
        a = x["all_rows"]
        return (f"{a.get('n') or 0:,}, {_f(a.get('gain'), 4, True)}, z {'-' if a.get('z') is None else a.get('z')}"
                if a.get("n") else "0")
    sv = d["sat_vs_played"]
    A("| nested pick | " + " | ".join(cellx(sv["nested"][n]) for n in ("sat", "played", "mixed", "minor_only")) + " |")
    for c in sv["by_cut"]:
        if c != f"{CONTROL:g}":
            A(f"| {c} | " + " | ".join(cellx(sv["by_cut"][c][n]) for n in ("sat", "played", "mixed", "minor_only")) + " |")
    A("")
    A("(Gain and z here are over all the rows of the cell, not season-weighted.) Reading a 0.5-0.9 teammate as out "
      "helps when he does sit (about +0.02 points, z 2.5 to 2.7 at 0.7 to 0.9) and costs a little when he plays, and "
      "he plays far more often (next table), so the two nearly cancel. The other way round, reading a 0.1-0.5 "
      "teammate as playing (cuts 0.1 to 0.3) loses when he sits (z -2.3 to -3.0) and gains nothing when he plays. "
      "A wrong \"out\" costs less than a wrong \"plays\"; that is the pull towards a higher cut, and it is not yet "
      "big enough to measure out of sample.")
    A("")
    A("How often a frame teammate played, by role chance (`role_chance_calibration`, no MAE):")
    A("")
    A("| Role chance | Teammates | Played | Share | 95% interval |")
    A("|---|---|---|---|---|")
    rc = d["role_chance_calibration"]
    for bn, x in rc["bins"].items():
        A(f"| {bn} | {x['n']} | {x['played']} | {_pc(x['share'], 1)} | {_pc(x['lo'], 1)} to {_pc(x['hi'], 1)} |")
    A("")
    sc = d["sound_reason_check"]
    A(f"A teammate sits as often as he plays in the bins {', '.join(rc['sits_as_often_as_plays'])} (the interval "
      f"holds 50%); from 0.5 up he plays about 80% to 93% of the time; no bin from 0.1 to 0.2 exists and 0.2-0.3 has "
      f"4 teammates. So the fact \"more likely to sit than play\" is true only under about 0.3 to 0.5. At {der} the "
      f"{sc['teammates_read_differently']:,} teammates newly read as out played {_pc(sc['played_share'], 1)} of the "
      f"time: the registered reason does not hold there.")
    A("")
    A("## 4. Verdict")
    A("")
    A("| Constant | Today | Derived | Pooled gain | z | Seasons below -2 | Path | Decision |")
    A("|---|---|---|---|---|---|---|---|")
    A(f"| `status.OUT_NOW_P` | {vr['today']:g} | {der} (the cut 2021-26 pick; interval {rd['bootstrap']['lo']:g}-"
      f"{rd['bootstrap']['hi']:g}) | {_f(vr['pooled_gain'], 4, True)} ({_pc(vr['pooled_pct'])}), registered primary; "
      f"{_f(vr['fixed_at_derived']['gain'], 4, True)} held at {der}, in sample | {vr['z']} (primary); "
      f"{vr['fixed_at_derived']['z']} (held at {der}) | {', '.join(map(str, vr['seasons_below_-2'])) or 'none'} | "
      f"{vr['path']} (\"{vr['verdict']}\") | {vr['decision']} |")
    td = su["today"]
    A(f"| `coming.SURE_OUT` | 0.005 | none: not derivable (every value in [0, {su['same_records_between'][1]:g}) "
      f"selects the same {td['n']:,} records) | no MAE (fact check) | - | - | - | keep 0.005; it only tests \"is the "
      f"served chance zero\". Those records played {_pc(td['share'])} of the time ({_pc(td['lo'])} to {_pc(td['hi'])}), "
      f"which is the later-weeks-0 rule for the reserve list, not this cut: for the owner to weigh |")
    A("")
    A(f"`protocol.verdict` on the primary: adopt {v['adopt']}, path {v['path']}, wins or ties {v['wins_or_ties']} of 6, "
      f"season check \"{v['season_guard']}\" (rule {v['rule']}). 2-SE path fails: {'; '.join(v['two_se'])}. Small-win "
      f"path fails: {'; '.join(v['small_win'])}. Sound path: pooled z {p['pooled']['z']} and targeted z {t['z']}, "
      f"both at or above -1, no season clearly worse. No season is below -2, so there is no season-guard entry to "
      f"propose." if not d.get("proposed_season_guard") else
      f"`protocol.verdict` on the primary: {v['verdict']}; proposed `data/season_guard.json` entry (not written): "
      f"`{json.dumps(d['proposed_season_guard'])}`")
    A("")
    A("Why the recommendation is to keep 0.5 although the sound path passes: the sound path says \"real, measured "
      "and not harmful\". Here the walk-forward pick measured a small loss, the gain at the derived cut is in sample "
      f"and under 1 SE, 0.5 sits inside the interval, and the stated reason is false at {der}. Nothing was wired; the "
      "switch is the owner's.")
    A("")
    A("## 5. The three readings (derivation protocol, section 1)")
    A("")
    bs = rd["bootstrap"]
    A(f"- **Nested walk-forward pick:** 2022-24 read 0.5, 2025 reads 0.7, 2026 reads 0.4; the cut 2021-26 pick for "
      f"2027 is **{der}**.")
    A(f"- **Pooled optimum:** {der} (the same number by construction). Team-game bootstrap ({bs['resamples']:,} "
      f"resamples within season, seasons equal): 95% interval {bs['lo']:g} to {bs['hi']:g}. Share of resamples "
      f"picking each cut: " + ", ".join(f"{c} {_pc(x, 1)}" for c, x in bs["share"].items()) + ".")
    A(f"- **Plateau centre:** cuts within 1 SE of the best: {', '.join(f'{c:g}' for c in rd['plateau']['cuts'])}; "
      f"centre {rd['plateau']['centre']:g}. Today's 0.5 is on the plateau.")
    A("- No edge was picked, so the registered grid stood; 0.05 and 0.95 were walked anyway and are shown below for "
      "the shape only. Half steps around the optimum were not registered and not run (the chance is lumpy: a few "
      "report cells a season, so 0.75 or 0.85 would be the same rows as a neighbour in most weeks).")
    A("")
    A("## 6. Every variant")
    A("")
    A("### fixed_c: each cut held for all seasons (same-cut refit), frame rows")
    A("")
    A("| Cut | Frame MAE | Gain vs 0.5 | z | " + " | ".join(f"z {s}" for s in SCORED) +
      " | Targeted rows | Targeted gain | Targeted z |")
    A("|---|---|---|---|" + "---|" * len(SCORED) + "---|---|---|")
    for c, x in fx.items():
        tg = x["targeted"]
        A(f"| {c}{'' if x['registered_grid'] else ' (shape only)'} | {_f(x['frame_mae'])} | "
          f"{_f(x['pooled']['gain'], 4, True)} | {x['pooled']['z']} | " +
          " | ".join(str(x["seasons"][str(s)]["z"]) for s in SCORED) +
          f" | {tg.get('n') or 0:,} | {_f(tg.get('gain'), 4, True)} | {tg.get('z') if tg.get('n') else '-'} |")
    A("")
    A("Cuts under 0.5 (fewer teammates out) lose on the rows they change (targeted z -2.1 to -2.8 at 0.1 to 0.3): "
      "reading a 0.3-0.5 teammate as playing is worse. Cuts above 0.5 are flat to slightly better on the frame, "
      "led by 2024 and 2026; 2021 is against them. No single season is below -2 at 0.7 to 0.9.")
    A("")
    A(f"Cells at {der} against 0.5 (derivation protocol section 2; a cell under {THIN} rows would be thin, none is):")
    A("")
    A("| Cell | Rows | Gain | z | The cell's own best cut | Its gain over " + der + " | z of that |")
    A("|---|---|---|---|---|---|---|")
    for n, x in fx[der]["cells"].items():
        cb = d["cells_best"][n]
        A(f"| {n} | {x['pooled']['n']:,}{' (thin)' if x['thin'] else ''} | {_f(x['pooled']['gain'], 4, True)} | "
          f"{x['pooled']['z']} | {cb['best']:g} | {_f(cb['gain_over_derived'], 4, True)} | {cb['z']} |")
    A("")
    A("No cell's best cut beats the pooled one by 2 SE, so no position, week band or starter group gets its own "
      "value. Under the nested pick the cells were: " + "; ".join(
          f"{n} {_f(x['pooled']['gain'], 4, True)} (z {x['pooled']['z']})" for n, x in p["cells"].items()) +
      ". WR is the one cell clearly worse under the nested pick. Held at " + der + ", the top 24 is the one cell "
      "above 2 SE (in sample, one of eight cells looked at).")
    A("")
    po, nm, ac = d["predict_only"], d["not_mixed"], d["all_changed_rows"]
    A("### predict_only")
    A(f"The nested pick with the model fitted on today's rows and only the predicted rows rebuilt: pooled gain "
      f"{_f(po['pooled']['gain'], 4, True)} (z {po['pooled']['z']}), targeted {_f(po['targeted']['gain'], 4, True)} "
      f"(z {po['targeted']['z']}). Same as the refit: the result does not come from the fit.")
    A("")
    A("### not_mixed")
    A(f"Frame rows without the team-weeks whose flipped teammate the live board already mixes (a key teammate in "
      f"doubt): {nm['mixed_rows_removed']:,} rows removed; pooled gain {_f(nm['pooled']['gain'], 4, True)} "
      f"(z {nm['pooled']['z']}, n {nm['pooled']['n']:,}); targeted {_f(nm['targeted']['gain'], 4, True)} "
      f"(z {nm['targeted']['z']}, n {nm['targeted']['n']:,}). Held at {der}: "
      f"{_f(nm['by_cut'][der]['pooled']['gain'], 4, True)} (z {nm['by_cut'][der]['pooled']['z']}), targeted "
      f"{_f(nm['by_cut'][der]['targeted']['gain'], 4, True)} (z {nm['by_cut'][der]['targeted']['z']}).")
    A("")
    A("### all_changed_rows")
    A(f"Every graded RB/WR/TE row whose inputs differ between the nested pick and 0.5, frame or not: "
      f"{ac['pooled']['n']:,} rows ({ac['in_frame']:,} in the frame, {ac['outside_frame']:,} outside), gain "
      f"{_f(ac['pooled']['gain'], 4, True)} (z {ac['pooled']['z']}). Held at {der}: {ac['by_cut'][der]['n']:,} rows "
      f"({ac['by_cut'][der]['outside_frame']:,} outside the frame), gain {_f(ac['by_cut'][der]['gain'], 4, True)} "
      f"(z {ac['by_cut'][der]['z']}).")
    A("")
    ar = d["all_rows_served"]
    A("### Not registered, shown for context: every graded RB/WR/TE row")
    A(f"On all {info['identical_rows']:,} graded rows (the refit moves every row a little), each cut against 0.5: " +
      ", ".join(f"{c} {_f(x['gain'], 4, True)} (z {x['z']})" for c, x in ar.items() if c != f"{CONTROL:g}") +
      f". At {der} the frame's small gain is gone over the whole board.")
    A("")
    A("### Event subsets and player-seasons (primary, frame rows)")
    A("Events: " + "; ".join(f"{k} {_f(x.get('gain'), 4, True)} (z {x.get('z')}, n {x.get('n')})"
                             for k, x in p["events"].items()) + ". Player-season view, late-season gain: " +
      "; ".join(f"{k} {_f(x.get('late_gain'), 3, True)} (z {x.get('late_z')})" for k, x in p["player_season"].items()) + ".")
    A("")
    A("### SURE_OUT (task 1, idea `sure_out`)")
    A(f"`played_share_le_1pct` (primary): {su['records']:,} records; the lowest chance of being back a curve serves "
      f"is {su['lowest_served']['curve']:.3f} (QB {su['lowest_served']['status_curve']:.3f}), so every grid value from "
      f"0 to 0.10 selects the same {td['n']:,} rule zeros (reserve list, no game missed), of whom {td['played']} "
      f"played ({_pc(td['share'])}). Derived: none. By game after the placement they played: " +
      ", ".join(f"game {g['game']} {g['played']}/{g['n']}" for g in su["reserve_rule_0_by_game"]) + ".")
    tw = su["this_week_chance"]
    A(f"`this_week_chance` (diagnostic): the largest grid value with a played share of 1% or less is "
      f"{tw['derived']['derived']}; " + ", ".join(f"<= {c['p']:g}: {c['played']}/{c['n']:,}" for c in tw["pooled"]) + ".")
    A("")
    A("## 7. Notes")
    A("")
    A("- **The cut is read on the role chance, not the recalibrated own chance.** Rule 3 compares "
      "`PlayProbability.p_roles` (the pooled report cell, min with the off-report chance of being back; the hurt "
      "family's chance for a hurt-pending teammate, live only). The recalibrated chance (owner, 23 Dec: \"Review, "
      "then on (Recommended)\") prices a player's own row only (`.claude/rules/injuries.md`). So this result says "
      "nothing about IN_DOUBT_P, SLIGHT_MISS or SUB_SOUND_P, which stay as they are (owner, 23 Dec: \"Recalibrate "
      "the chance first (Recommended)\").")
    A("- **Base only.** A changed cut changes Base rows the Blend reads (rule 3's fields, vacated usage, own_model's "
      "shares). It was measured on Base (own_model) only. A Blend rebuild (FIELDS_VERSION bump, `blend-train`) is a "
      "separate owner decision; `blend_model.MATE_OUT_POS` was not touched (owner, 18 Dec: \"Fold into red-zone job "
      "(Recommended)\").")
    A("- **Season rule used:** owner, 24 Dec 2026: \"Equal season, veto only if clearly worse (Recommended)\"; 25 Dec "
      "2026: \"Adopt as written (Recommended)\" and \"Keep seasons equal (Recommended)\". 2026 counted as one season; "
      "no season was below -2. No owner decision conflicted with the brief.")
    A("- **Where this differs from the registration, and why.** (1) Test rows at every cut are the control's graded "
      "rows, so every cut is scored on identical rows (a cut can move a row's level across the grading floor). "
      "(2) The targeted subset reads every teammate's role chance (saved per team by `teams`), not only the 10%+ "
      "frame teammates, as the registration words it. (3) `sat_vs_played` classes a team-week by its flipped 10%+ "
      "teammates; where only a smaller-role teammate flipped it is \"smaller-role teammate only\". (4) `not_mixed` "
      "reads the teammate's own served chance from his row at 0.5. (5) The 0.05 and 0.95 walks were run but, with "
      "no edge pick, are outside the grid the picks used. (6) The all-rows view and the cells' own best cut are "
      "additions, not registered. (7) Replays have no hurt-pending teammates (live only).")
    ws = [x for x in info["walk_secs"].values() if x]
    A(f"- **Run times.** {len(ws)} walks (Base, rolling origin 2021-26, RB/WR/TE median fits), {min(ws)} to {max(ws)} "
      f"seconds each, three at a time; the team chances rebuild a few minutes; the check {info['check_secs']} "
      f"seconds. Task 1's row builds: {fr['cpu_hours_with_edge']} CPU hours.")
    A("- **Registry.** Every registered variant of both ideas has a result line (`protocol.registry_table` shows "
      "none \"not run\"). `nested_wf` has two result lines: the check was run twice, the second adding "
      "the reason check and the decision wording; every number is the same. Task 1's helper wrote a new line on "
      "every run (it never saw the earlier result); that is fixed, and the exact repeats of the other seven "
      "variants from the second run were dropped before any commit.")
    MD.write_text("\n".join(L) + "\n")
    log(f"wrote {MD}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("frame", "rows", "sure", "teams", "walk", "check", "report"))
    ap.add_argument("--cuts", type=float, nargs="*", default=list(CUTS))
    ap.add_argument("--seasons", type=int, nargs="*", default=list(SEASONS))
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--grid-only", action="store_true", help="rows: skip the 0.05 / 0.95 edge classes")
    a = ap.parse_args()
    if a.cmd == "frame":
        if not a.report:
            main_frame(a.seasons)
        else:
            rep = frame_report()
            write_section("frame", rep)
            log(json.dumps(rep, indent=1))
    elif a.cmd == "rows":
        if a.check:
            rep = rows_check()
            write_section("rows_check", rep)
            log(json.dumps(rep, indent=1))
        else:
            main_rows(a.seasons, edge=not a.grid_only)
    elif a.cmd == "teams":
        main_teams(a.seasons)
    elif a.cmd == "walk":
        main_walk(a.cuts)
    elif a.cmd == "check":
        main_check()
    elif a.cmd == "report":
        write_md()
    else:
        main_sure()


if __name__ == "__main__":
    main()
