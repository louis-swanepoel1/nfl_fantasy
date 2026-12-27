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
    if not (prev and prev.get("kind") == "result" and prev.get("result") == result):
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
