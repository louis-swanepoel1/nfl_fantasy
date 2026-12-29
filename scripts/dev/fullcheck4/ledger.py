"""Full check after 4 graded weeks (Weeks 13-16 of 2026), ledger side. Research only: reads the prediction
ledger (git origin/ledger) and Sleeper's stat lines through grade_ledger's own loaders and row builders, writes
reports/full_check_2026_wk16_ledger.json and records four registered diagnostics (ledger_grade_wk13_16,
range_coverage_wk13_16, chance_brier_wk16, watch_rows_3_under key 'ledger') plus one extra registered cut
(chance_brier_first_pub). Nothing live reads this file. The primary (median_fit_family) is NOT scored here.

  python3 scripts/dev/fullcheck4/ledger.py            # write the JSON
  python3 scripts/dev/fullcheck4/ledger.py --record   # and record the results in the registry

Conventions (grade_ledger): projection = the published exp_pts (chance x value); actual = league scoring on
Sleeper's stat line, 0 when he did not play; bias = actual - published; SEs clustered by team-game
(stats.cluster_mean), withheld under 5 team-games. healthy_pts = the served number if he plays (the blend's at
RB/WR/TE from Week 13); own_pts = own_model's number on the same row; mean_pts = the mean if he plays.
All boundary times are UTC in code; the report converts to SAST (UTC+2).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import grade_ledger as G  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import stats as ST  # noqa: E402

SEASON = 2026
IDEA = "full_check_2026_wk16"
REGISTRY = ROOT / "reports" / "registry" / "full_check_2026_wk16.jsonl"
OUT = ROOT / "reports" / "full_check_2026_wk16_ledger.json"
WINDOWS = {"wk13_16": (13, 14, 15, 16), "season_wk12_16": (12, 13, 14, 15, 16)}
SKILL = ("RB", "WR", "TE")
RANGE_ORDER = ("RB", "WR", "K", "QB", "TE", "DEF")

# When each range_params.json version could first be read by a build from main (first-parent merge time on
# origin/main, UTC), and the commit times the registered spec named. A build publishes what main held.
RANGE_IN_FORCE = [("v0 before PR 127 (refit 2dbf6131)", None),
                  ("v1 refit on main, 23 Dec 19:07 SAST (PR 127, 6c874174)", "2026-12-23T17:06:59Z"),
                  ("v2 card range spread on, 24 Dec 11:47 SAST (PR 132, 4b5a5dd3)", "2026-12-24T09:46:36Z"),
                  ("v3 0.9-a-season range weights, 29 Dec 08:36 SAST (PR 164, c9c39aa9)", "2026-12-29T06:35:45Z")]
RANGE_REGISTERED = [("before 23 Dec 16:26 SAST (commit 2dbf6131)", None),
                    ("23 Dec 16:26 to 28 Dec 12:44 SAST", "2026-12-23T14:26:54Z"),
                    ("from 28 Dec 12:44 SAST (commit 4b6f939b)", "2026-12-28T10:44:26Z")]
# The play-chance pair (recalibrated chance + plays-hurt discount, derived_r6.ON, commit aacf6984) reached main
# with PR 128 (f7b8884f), 23 Dec 2026 21:42:17 SAST; the kicker layer (db5bbf40) with PR 132, 24 Dec 11:46:36 SAST.
PAIR_ON_MAIN = "2026-12-23T19:42:17Z"
K_ON_MAIN = "2026-12-24T09:46:36Z"
WATCH_GAP = 3.0


def r_(x, k=3):
    return None if x is None else round(x, k)


def load():
    """(wide rows with their ledger entry under "e", owner-board rows, pending count by week, weeks graded)."""
    from actuals import week_projections, week_stats
    from sources import Fetcher
    now = datetime.now(timezone.utc)
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    scoring = f.sleeper(f"/league/{cfg['league_id']}")["scoring_settings"]
    weeks = G.load_weeks(SEASON, None, "origin/ledger")
    wide, owner, pend = [], [], {}
    for w, rec in sorted(weeks.items()):
        st = week_stats(f, SEASON, w, final=False)
        proj = week_projections(f, SEASON, w)
        ent = G.wide_entries(rec)
        rows, pending = G.wide_rows(SEASON, w, rec, st, scoring, now, proj)
        for r in rows:
            r["e"] = ent[r["id"]][1]
        wide += rows
        pend[w] = len(pending)
        owner += G.player_rows(SEASON, w, rec, st, scoring, now, proj)[0]
    return wide, owner, pend, sorted(weeks)


def pick(rows, num="projection", other="sleeper") -> dict:
    """Pick-right over same-position same-week pairs (pairwise.hit_rate; close = numbers within pairwise.CLOSE),
    ours and the other number's on the same pairs. Pairs share players, so no SE is quoted."""
    h = PW.hit_rate([((r["week"], r["pos"]), r.get(num), r["actual"], r.get(other)) for r in rows], other=True)
    return {"pairs": h["pairs"], "hit": r_(h["hit"]), "other_hit": r_(h["other_hit"]),
            "close_pairs": h["close_pairs"], "close_hit": r_(h["close_hit"]), "close_other_hit": r_(h["close_other_hit"])}


def cell(rows) -> dict:
    """n, MAE, bias +- SE, share under, ours vs Sleeper paired, pick-right (rows that played; all rows beside it)."""
    if not rows:
        return {"n": 0}
    out = G.summarize(rows)
    out = {k: out.get(k) for k in ("n", "n_clusters", "mae", "bias", "bias_se", "bias_z", "under", "under_se", "sleeper")}
    out["n_played"] = sum(1 for r in rows if r["played"])
    out["pick_right_played"] = pick([r for r in rows if r["played"]])
    out["pick_right_all_rows"] = pick(rows)
    return out


def model_label(r) -> str:
    if r.get("blend"):
        return f"blend {r.get('recipe') or '?'}"
    return {True: "own_model", False: "matrix"}.get(r.get("own_model"), "unknown")


def by(rows, key) -> dict:
    return {str(k): cell([r for r in rows if key(r) == k]) for k in sorted({key(r) for r in rows}, key=str)}


def top_n(rows, pos, n) -> dict:
    """The top n rows a week at one position, ranked by our published number, among the players the ledger holds."""
    keep = []
    for w in sorted({r["week"] for r in rows}):
        sub = sorted((r for r in rows if r["week"] == w and r["pos"] == pos),
                     key=lambda r: (-r["projection"], r["id"]))
        keep += sub[:n]
    c = cell(keep)
    c["rows_by_week"] = {str(w): sum(1 for r in keep if r["week"] == w) for w in sorted({r["week"] for r in keep})}
    return c


def blend_vs_own(rows) -> dict:
    """grade_ledger.blend_vs_own (healthy_pts vs own_pts on blend rows that played; + = the blend more accurate)
    with pick-right of the two numbers on the same pairs."""
    out = G.blend_vs_own(rows)
    pr = [r for r in rows if r.get("blend") and r.get("played") and r.get("own_pts") is not None
          and r.get("healthy_pts") is not None]
    if pr:
        h = pick(pr, "healthy_pts", "own_pts")
        out["pick_right"] = {"pairs": h["pairs"], "blend": h["hit"], "own": h["other_hit"],
                             "close_pairs": h["close_pairs"], "close_blend": h["close_hit"], "close_own": h["close_other_hit"]}
    return out


def grade_block(rows) -> dict:
    out = {"all": cell(rows), "skill_RB_WR_TE": cell([r for r in rows if r["pos"] in SKILL]),
           "by_week": by(rows, lambda r: r["week"]),
           "by_position": {p: cell([r for r in rows if r["pos"] == p]) for p in G.POSITIONS},
           "by_own_fit": by(rows, lambda r: r.get("own_fit") or "none"),
           "by_model": by(rows, model_label),
           "by_position_model": by(rows, lambda r: f"{r['pos']} {model_label(r)}"),
           "by_position_own_fit": by(rows, lambda r: f"{r['pos']} {r.get('own_fit') or 'none'}"),
           "by_group": by(rows, lambda r: r.get("group")),
           "top_rows": {p: {f"top{n}": top_n(rows, p, n) for n in (12, 24, 36)} for p in G.POSITIONS},
           "blend_vs_own": {"all": blend_vs_own(rows),
                            "by_position": {p: blend_vs_own([r for r in rows if r["pos"] == p]) for p in SKILL},
                            "by_recipe": {k: blend_vs_own([r for r in rows if r.get("recipe") == k])
                                          for k in sorted({r["recipe"] for r in rows if r.get("blend") and r.get("recipe")})},
                            "by_position_recipe": {k: blend_vs_own([r for r in rows if f"{r['pos']} {r.get('recipe')}" == k])
                                                   for k in sorted({f"{r['pos']} {r['recipe']}" for r in rows
                                                                    if r.get("blend") and r.get("recipe")})},
                            "by_week": {str(w): blend_vs_own([r for r in rows if r["week"] == w])
                                        for w in sorted({r["week"] for r in rows})}},
           "lean_vs_raw": {p: G.lean_vs_raw([r for r in rows if r["pos"] == p]) for p in SKILL}}
    return out


# ---------------------------------------------------------------------------
# Range coverage
# ---------------------------------------------------------------------------
def version(pub: str, table) -> str:
    lab = table[0][0]
    for name, start in table[1:]:
        if G.ts(pub) >= G.ts(start):
            lab = name
    return lab


def share(vals, cl) -> dict:
    c = ST.cluster_mean(vals, cl)
    n = len(vals)
    return {"share": r_(c["mean"]), "se": r_(c["se"]), "n": n, "n_clusters": c["n_clusters"],
            "se_binomial": r_(math.sqrt(c["mean"] * (1 - c["mean"]) / n)) if n else None}


def range_rows(rows):
    """Rows that played and carry a published range. The if-plays range (range.plays) where the entry has one
    (a player in doubt: the top-level keys mix in the chance of a zero), else the range itself. A range published
    as all zero (ruled out, then played) is left out and counted."""
    keep, zero, plays = [], 0, 0
    for r in rows:
        rg = (r["e"].get("range") or {})
        if not r["played"] or rg.get("p10") is None:
            continue
        if isinstance(rg.get("plays"), dict):
            rg = rg["plays"]
            plays += 1
        if not rg.get("p90"):
            zero += 1
            continue
        keep.append((r, rg))
    return keep, zero, plays


def coverage(pairs) -> dict:
    if not pairs:
        return {"n": 0}
    cl = [r["cluster"] for r, _ in pairs]
    a = [(r["actual"], g) for r, g in pairs]
    out = {"n": len(pairs), "n_clusters": len(set(cl)),
           "in_p10_p90": share([1.0 if g["p10"] <= x <= g["p90"] else 0.0 for x, g in a], cl),
           "in_p25_p75": share([1.0 if g["p25"] <= x <= g["p75"] else 0.0 for x, g in a], cl),
           "below_p10": share([1.0 if x < g["p10"] else 0.0 for x, g in a], cl),
           "above_p90": share([1.0 if x > g["p90"] else 0.0 for x, g in a], cl),
           "below_p50": share([1.0 if x < g["p50"] else 0.0 for x, g in a], cl)}
    for key, target in (("in_p10_p90", 0.8), ("in_p25_p75", 0.5)):
        c = out[key]
        c["target"] = target
        c["target_within_2se"] = None if c["se"] is None else abs(c["share"] - target) <= 2 * c["se"]
        se2 = None if c["se"] is None else max(c["se"], c["se_binomial"] or 0.0)
        c["target_within_2se_floored"] = None if se2 is None else abs(c["share"] - target) <= 2 * se2
    return out


def range_verdict(by_pos: dict) -> dict:
    """Registered rule: HOLDS = the target lies within coverage +- 2 SE (clustered by team-game) at every position
    with 30+ rows; WEAKENED = outside at one or two positions; no REVERSED call from four weeks."""
    out = {}
    for key in ("in_p10_p90", "in_p25_p75"):
        judged = [p for p, c in by_pos.items() if c.get("n", 0) >= 30 and c[key]["se"] is not None]
        outside = [p for p in judged if not c_ok(by_pos[p][key])]
        out[key] = {"judged": judged, "outside": outside,
                    "words": "not judged (no position with 30+ rows)" if not judged else "HOLDS" if not outside
                    else "WEAKENED" if len(outside) <= 2 else "WEAKENED (outside at 3+ positions; no REVERSED call from four weeks)"}
    return out


def c_ok(c) -> bool:
    return bool(c["target_within_2se"])


def range_block(rows) -> dict:
    pairs, zero, plays = range_rows(rows)
    def block(ps):
        bp = {p: coverage([x for x in ps if x[0]["pos"] == p]) for p in RANGE_ORDER}
        return {"all": coverage(ps), "by_position": bp, "verdict": range_verdict(bp)}
    out = {"n": len(pairs), "left_out_all_zero_range": zero, "used_if_plays_range": plays,
           "weeks_13_16": block(pairs),
           "by_week": {str(w): coverage([x for x in pairs if x[0]["week"] == w]) for w in sorted({x[0]["week"] for x in pairs})},
           "by_version_in_force_on_main": {}, "by_version_registered_commit_times": {}}
    for key, table in (("by_version_in_force_on_main", RANGE_IN_FORCE), ("by_version_registered_commit_times", RANGE_REGISTERED)):
        for name, _ in table:
            ps = [x for x in pairs if version(x[0]["published_at"], table) == name]
            b = block(ps)
            b["weeks"] = sorted({x[0]["week"] for x in ps})
            out[key][name] = b
    return out


# ---------------------------------------------------------------------------
# Chance to play
# ---------------------------------------------------------------------------
def brier(rows, key=lambda r: r.get("p_play"), ref=None) -> dict:
    """Brier of a chance against played, against a reference chance on the same rows (default: everyone plays).
    gain = reference - ours (+ = ours better), SE clustered by team-game."""
    pr = [(r, key(r)) for r in rows]
    pr = [(r, p, 1.0 if ref is None else ref(r)) for r, p in pr if p is not None]
    pr = [x for x in pr if x[2] is not None]
    if not pr:
        return {"n": 0}
    y = [1.0 if r["played"] else 0.0 for r, _, _ in pr]
    d = ST.paired_diff([q - yi for (_, _, q), yi in zip(pr, y)], [p - yi for (_, p, _), yi in zip(pr, y)],
                       [r["cluster"] for r, _, _ in pr], squared=True)
    return {"n": len(pr), "n_clusters": d["n_clusters"], "did_not_play": int(len(y) - sum(y)),
            "brier": r_(d["loss_b"], 4), "brier_reference": r_(d["loss_a"], 4), "gain": r_(d["mean"], 4),
            "se": r_(d["se"], 4), "z": r_(d["z"], 2),
            "words": ("not judged: nobody in these rows sat, so 'everyone plays' scores 0" if ref is None and sum(y) == len(y)
                      else None if d["z"] is None else "HOLDS" if d["z"] >= -2
                      else "WEAKENED (worse than the reference beyond 2 SE)")}


def reliability(rows, key=lambda r: r.get("p_play")) -> list:
    out = []
    for lo in (0.0, 0.2, 0.4, 0.6, 0.8):
        hi = lo + 0.2
        sub = [(r, key(r)) for r in rows]
        sub = [(r, p) for r, p in sub if p is not None and (lo <= p < hi or (hi >= 1.0 and p == 1.0))]
        cl = ST.cluster_mean([1.0 if r["played"] else 0.0 for r, _ in sub], [r["cluster"] for r, _ in sub])
        out.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(sub), "mean_chance": r_(sum(p for _, p in sub) / len(sub)) if sub else None,
                    "played": r_(cl["mean"]) if sub else None, "se": r_(cl["se"])})
    return out


def listed(r, key=lambda r: r.get("p_play")) -> bool:
    p = key(r)
    return bool(r["e"].get("status")) or (p is not None and p < 0.95)


def chance_block(rows, key=lambda r: r.get("p_play")) -> dict:
    rows = [r for r in rows if key(r) is not None]
    pre = [r for r in rows if G.ts(r["published_at"]) < G.ts(PAIR_ON_MAIN)]
    post = [r for r in rows if G.ts(r["published_at"]) >= G.ts(PAIR_ON_MAIN)]
    li = lambda rs: [r for r in rs if listed(r, key)]  # noqa: E731
    return {"all": brier(rows, key), "before_pair": brier(pre, key), "after_pair": brier(post, key),
            "weeks_before": sorted({r["week"] for r in pre}), "weeks_after": sorted({r["week"] for r in post}),
            "listed": {"all": brier(li(rows), key), "before_pair": brier(li(pre), key), "after_pair": brier(li(post), key)},
            "by_position_after_pair": {p: brier([r for r in post if r["pos"] == p], key) for p in G.POSITIONS},
            "by_position_before_pair": {p: brier([r for r in pre if r["pos"] == p], key) for p in G.POSITIONS},
            "reliability_5_bins": reliability(rows, key),
            "reliability_5_bins_listed": reliability(li(rows), key)}


def plays_hurt_block(rows) -> dict:
    """The plays-hurt discount on the ledger: does a row store the discounted and the undiscounted number?"""
    stored = [r for r in rows if r["e"].get("plays_hurt") is not None]
    lp = [r for r in rows if listed(r) and r["played"] and r.get("healthy_pts") is not None]

    def desc(rs):
        if not rs:
            return {"n": 0}
        b = ST.cluster_mean([r["actual"] - r["healthy_pts"] for r in rs], [r["cluster"] for r in rs])
        return {"n": len(rs), "n_clusters": b["n_clusters"],
                "mae_healthy_pts": r_(sum(abs(r["actual"] - r["healthy_pts"]) for r in rs) / len(rs), 2),
                "bias_actual_minus_healthy": r_(b["mean"], 2), "bias_se": r_(b["se"], 2)}
    out = {"rows_storing_plays_hurt": len(stored),
           "listed_and_played": {"all": desc(lp),
                                 "before_pair": desc([r for r in lp if G.ts(r["published_at"]) < G.ts(PAIR_ON_MAIN)]),
                                 "after_pair": desc([r for r in lp if G.ts(r["published_at"]) >= G.ts(PAIR_ON_MAIN)])}}
    if stored:
        both = [r for r in stored if r["played"] and isinstance(r["e"]["plays_hurt"], dict)]
        out["stored_rows"] = [{"id": r["id"], "week": r["week"], "pos": r["pos"], "plays_hurt": r["e"]["plays_hurt"],
                               "healthy_pts": r.get("healthy_pts"), "actual": r["actual"], "played": r["played"]} for r in stored]
        out["note"] = f"{len(both)} stored rows played; see stored_rows"
    else:
        out["note"] = ("not stored: no graded ledger row carries plays_hurt (ledger.py copies it only when the build set "
                       "it, and a frozen pre-kickoff number is never discounted), so the discounted against the "
                       "undiscounted number cannot be compared from the ledger. The healthy number's bias on listed "
                       "players who played is given instead (descriptive).")
    return out


# ---------------------------------------------------------------------------
# Watch rows: the median number 3+ under the mean
# ---------------------------------------------------------------------------
def watch_block(rows, num="healthy_pts") -> dict:
    """RB/WR/TE rows fitted on the median that played: where `num` (the served number if he plays, or own_model's)
    is 3+ under mean_pts. diff = |mean - actual| - |num - actual| (+ = the median number closer)."""
    out = {}
    for pos in SKILL + ("RB+WR+TE",):
        base = [r for r in rows if (r["pos"] == pos or (pos == "RB+WR+TE" and r["pos"] in SKILL)) and r["played"]
                and r.get("own_fit") == "median" and r.get(num) is not None and r.get("mean_pts") is not None]

        def pair(rs):
            if not rs:
                return {"n": 0}
            d = ST.paired_diff([r["mean_pts"] - r["actual"] for r in rs], [r[num] - r["actual"] for r in rs],
                               [r["cluster"] for r in rs])
            return {"n": len(rs), "n_clusters": d["n_clusters"], "mae_median_number": r_(d["loss_b"], 2),
                    "mae_mean_pts": r_(d["loss_a"], 2), "diff": r_(d["mean"], 3), "se": r_(d["se"], 3), "z": r_(d["z"], 2),
                    "under_median_number": r_(sum(r["actual"] < r[num] for r in rs) / len(rs))}
        w3 = [r for r in base if r["mean_pts"] - r[num] >= WATCH_GAP]
        out[pos] = {"rows": len(base), "rows_3_under": len(w3), "share": r_(len(w3) / len(base)) if base else None,
                    "on_3_under_rows": pair(w3), "on_all_rows": pair(base)}
    return out


# ---------------------------------------------------------------------------
def reconcile(owner, wide) -> dict:
    """This file's rows against reports/scorecard_2026.json (written by grade_ledger.py just before)."""
    sc = json.loads((ROOT / "reports" / "scorecard_2026.json").read_text())
    out = {"scorecard_built_at": sc.get("built_at"), "owner_board_by_week": {}, "wide_by_position": {}}
    ok = True
    for w, v in sc["grade"]["weeks"].items():
        mine = G.summarize([r for r in owner if r["week"] == int(w)])
        same = mine.get("n") == v.get("n") and abs((mine.get("mae") or 0) - (v.get("mae") or 0)) <= 0.05
        ok &= same
        out["owner_board_by_week"][w] = {"scorecard": [v.get("n"), v.get("mae")], "here": [mine.get("n"), mine.get("mae")], "same": same}
    for p, v in sc["wide"]["grade"]["positions"].items():
        mine = G.summarize([r for r in wide if r["pos"] == p])
        same = mine.get("n") == v.get("n") and abs((mine.get("mae") or 0) - (v.get("mae") or 0)) <= 0.05
        ok &= same
        out["wide_by_position"][p] = {"scorecard": [v.get("n"), v.get("mae")], "here": [mine.get("n"), mine.get("mae")], "same": same}
    out["wide_n"] = {"scorecard": sc["wide"]["n"], "here": len(wide)}
    ok &= sc["wide"]["n"] == len(wide)
    out["all_same"] = bool(ok)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true", help="record the results in the registry")
    a = ap.parse_args()
    reg = P.Registry(REGISTRY)
    if reg.entry(IDEA, "chance_brier_first_pub") is None:      # an extra cut: registered before it is scored
        reg.register(IDEA, "chance_brier_first_pub", primary=False, spec=(
            "DIAGNOSTIC (never the verdict of the primary). chance_brier_wk16 on the week's FIRST publication of each "
            "player (ledger entry 'first'.p_play, early-week, Weeks 14-16 where the ledger keeps it) instead of the frozen "
            "last pre-kickoff one, which is mostly published after inactives. Brier against played, against 'everyone "
            "plays', listed players separately, 5-bin reliability. Its publication time is the week's first build, so "
            "before/after the play-chance pair is split on first.published_at. Descriptive, no verdict beyond "
            "HOLDS = not worse than 'everyone plays' beyond 2 SE."))
    wide, owner, pend, weeks = load()
    for r in wide:
        fp = r["e"].get("first") or {}
        r["first_p_play"], r["first_published_at"] = fp.get("p_play"), fp.get("published_at")
    win = {k: [r for r in wide if r["week"] in ws] for k, ws in WINDOWS.items()}
    w4 = win["wk13_16"]
    first_rows = [dict(r, published_at=r["first_published_at"]) for r in w4 if r["first_p_play"] is not None
                  and r["first_published_at"]]
    fkey = lambda r: r.get("first_p_play")  # noqa: E731
    rep = [r for r in w4 if r["e"].get("p_play_report") is not None]
    res = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ledger": {"ref": "origin/ledger", "head": G._git("rev-parse", "--short", "origin/ledger").strip(),
                   "weeks_held": weeks, "weeks_graded": sorted({r["week"] for r in wide}),
                   "not_graded_by_week": {str(w): n for w, n in pend.items() if n},
                   "rows_by_week": {str(w): sum(1 for r in wide if r["week"] == w) for w in sorted({r["week"] for r in wide})},
                   "rows_by_week_group": {str(w): {g: sum(1 for r in wide if r["week"] == w and r.get("group") == g)
                                                   for g in G.ROSTER_GROUPS} for w in sorted({r["week"] for r in wide})}},
        "notes": [
            "Rows: every player the ledger holds a pre-kickoff publication for (grade_ledger.wide_rows): the owner's "
            "board, other rosters and free agents a board showed. Weeks 12-13 hold the owner's board only (15-17 rows); "
            "the league-wide rows start in Week 14. Not the whole NFL: top-N tables rank the ledger's rows only.",
            "projection = published exp_pts (chance x value); actual 0 when he did not play. bias = actual - published.",
            "From Week 14 every RB/WR/TE row is own_fit median AND own_model 'blend', so the own_fit and model splits "
            "coincide with position there (median = RB/WR/TE, mean_shift = QB/K/DEF). The paired counterfactuals on the "
            "same row are the comparison: healthy_pts (served) against own_pts (own_model), mean_pts and sleeper_pts.",
            "Pick-right: pairwise.hit_rate, same position and week, close = published numbers within "
            f"{PW.CLOSE} points; 'other' is Sleeper's number on the same pairs. Pairs share players: no SE quoted.",
            f"No SE below {ST.MIN_CLUSTERS} team-games (stats.cluster_mean).",
            "Week 17 is not graded (its rows are pending).",
            "Watch rows: Week 12 rows carry no own_fit, so the season window equals Weeks 13-16 there. The served number "
            "(the blend) is rarely 3+ under mean_pts; own_model's median (own_pts) on the same rows is the closer match "
            "to the adoption-time watch item.",
            "chance_brier_first_pub: 24 first publications of the week gave under 20% (23 of them 0) and 12 of those "
            "players played: mostly a left-over Out status from the week before on the Monday build."],
        "grade": {k: grade_block(v) for k, v in win.items()},
        "owner_board": {k: {"all": cell([r for r in owner if r["week"] in ws]),
                            "by_week": by([r for r in owner if r["week"] in ws], lambda r: r["week"])}
                        for k, ws in WINDOWS.items()},
        "range_coverage_wk13_16": dict(range_block(w4), boundaries_utc={
            "in_force_on_main": RANGE_IN_FORCE, "registered_commit_times": RANGE_REGISTERED,
            "note": "A build reads main, so 'in force' uses the first-parent merge time of each range_params.json version. "
                    "The registered spec named the commit times (14:26 UTC 23 Dec, 10:44 UTC 28 Dec); both splits are given. "
                    "The 28 Dec refit reached main on 29 Dec 08:36 SAST, after the last Week 16 kickoff."}),
        "chance_brier_wk16": dict(chance_block(w4), pair_on_main_utc=PAIR_ON_MAIN, k_layer_on_main_utc=K_ON_MAIN,
                                  season_wk12_16=brier(win["season_wk12_16"]),
                                  k_after_k_layer=brier([r for r in w4 if r["pos"] == "K" and G.ts(r["published_at"]) >= G.ts(K_ON_MAIN)]),
                                  report_only={"rows_with_p_play_report": len(rep),
                                               "served_vs_report": brier(rep, ref=lambda r: r["e"].get("p_play_report")),
                                               "rows_with_p_play_served": sum(1 for r in w4 if r["e"].get("p_play_served") is not None),
                                               "rows_with_p_basis": sum(1 for r in w4 if r["e"].get("p_basis"))},
                                  plays_hurt=plays_hurt_block(w4),
                                  note="The graded number is the last publication before kickoff, mostly after inactives on "
                                       "game day, so most chances are already 0 or near 1; see chance_brier_first_pub for "
                                       "the week's first publication. Rows after the pair span one graded week (Week 16): "
                                       "descriptive only."),
        "chance_brier_first_pub": dict(chance_block(first_rows, fkey), rows=len(first_rows),
                                       weeks=sorted({r["week"] for r in first_rows})),
        "watch_rows_3_under": {k: {"served_healthy_pts_vs_mean_pts": watch_block(v, "healthy_pts"),
                                   "own_model_own_pts_vs_mean_pts": watch_block(v, "own_pts")} for k, v in win.items()},
        "reconcile_with_scorecard": reconcile(owner, wide),
    }
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}; reconcile all_same={res['reconcile_with_scorecard']['all_same']}")
    if a.record:
        g4, gs = res["grade"]["wk13_16"], res["grade"]["season_wk12_16"]
        slim = lambda c: {k: c.get(k) for k in ("n", "n_clusters", "mae", "bias", "bias_se", "under")} | {  # noqa: E731
            "sleeper": {k: (c.get("sleeper") or {}).get(k) for k in ("n", "mae_ours", "mae_sleeper", "gain", "se", "z")},
            "close_pairs": c["pick_right_played"]["close_pairs"], "close_hit": c["pick_right_played"]["close_hit"],
            "close_sleeper_hit": c["pick_right_played"]["close_other_hit"]} if c.get("n") else {"n": 0}
        reg.record(IDEA, "ledger_grade_wk13_16", {
            "file": str(OUT.relative_to(ROOT)), "verdict": "descriptive, no verdict",
            "wk13_16": {"all": slim(g4["all"]), "skill": slim(g4["skill_RB_WR_TE"]),
                        "by_position": {p: slim(c) for p, c in g4["by_position"].items()},
                        "blend_vs_own": g4["blend_vs_own"]["all"], "blend_vs_own_by_position": g4["blend_vs_own"]["by_position"]},
            "season_wk12_16": {"all": slim(gs["all"]), "skill": slim(gs["skill_RB_WR_TE"]),
                               "by_position": {p: slim(c) for p, c in gs["by_position"].items()},
                               "blend_vs_own": gs["blend_vs_own"]["all"]},
            "reconcile_all_same": res["reconcile_with_scorecard"]["all_same"]})
        rc = res["range_coverage_wk13_16"]
        cov = lambda b: {p: {"n": c.get("n"), "p10_p90": (c.get("in_p10_p90") or {}).get("share"),  # noqa: E731
                             "se80": (c.get("in_p10_p90") or {}).get("se"), "p25_p75": (c.get("in_p25_p75") or {}).get("share"),
                             "se50": (c.get("in_p25_p75") or {}).get("se"), "below_p10": (c.get("below_p10") or {}).get("share"),
                             "above_p90": (c.get("above_p90") or {}).get("share")} for p, c in b["by_position"].items()}
        reg.record(IDEA, "range_coverage_wk13_16", {
            "file": str(OUT.relative_to(ROOT)), "n": rc["n"],
            "weeks_13_16": {"by_position": cov(rc["weeks_13_16"]), "verdict": rc["weeks_13_16"]["verdict"]},
            "by_version_in_force_on_main": {k: {"weeks": b["weeks"], "n": b["all"].get("n"), "by_position": cov(b),
                                                "verdict": b["verdict"]} for k, b in rc["by_version_in_force_on_main"].items()}})
        cb = res["chance_brier_wk16"]
        reg.record(IDEA, "chance_brier_wk16", {
            "file": str(OUT.relative_to(ROOT)), "pair_on_main_utc": PAIR_ON_MAIN,
            **{k: cb[k] for k in ("all", "before_pair", "after_pair", "weeks_after", "listed", "report_only", "reliability_5_bins")},
            "plays_hurt": cb["plays_hurt"]})
        fb = res["chance_brier_first_pub"]
        reg.record(IDEA, "chance_brier_first_pub", {
            "file": str(OUT.relative_to(ROOT)),
            **{k: fb[k] for k in ("rows", "weeks", "all", "before_pair", "after_pair", "weeks_after", "listed", "reliability_5_bins")}})
        reg.record(IDEA, "watch_rows_3_under", {"ledger": dict(res["watch_rows_3_under"], file=str(OUT.relative_to(ROOT)))})
        print("recorded 5 results")


if __name__ == "__main__":
    main()
