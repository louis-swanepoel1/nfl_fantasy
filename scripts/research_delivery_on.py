"""Delivery settings switched on (29 Dec 2026): what the SERVED switch scores (offline; numpy).

    python scripts/research_delivery_on.py score [--record] [--cache DIR]      # primary + two diagnostics
    python scripts/research_delivery_on.py reproduce --repro FILE [--record]   # cell_joint_nested_reproduce

Pre-registered in reports/registry/delivery_on_20261229.jsonl (committed f01efd93 before any score), idea
delivery_on. PRIMARY served_switch_on_walkforward: delivery.delivery()'s pooled horizon factor (QB/RB/WR/TE/K, a DEF
1.0, this week never scaled) with the six values fixed at derived_later.DERIVED (flatten 15), the table refitted
point-in-time on the seasons before each scored season (research_derived_later.Frame.fit), against today's served
factor fitted the same way with TODAY's values (PRIOR 3000, snap 0.5/0.65/0.6, 3 games, level 3, chance 0.5,
flatten 5). Rows: research_delivery.py's rows, TODAY's population for both arms (chance 0.5+, level 3+, not
absence-priced), weeks w0+1 .. 17, 2021-26 scored, 2020 trains only.

The owner switched the settings on regardless of the verdict (29 Dec 2026, "Switch on anyway"): the verdict is
reported, not a gate. research_derived_later.py is imported as a library and never edited; since derived_later.ON
is True, delivery.py's module values are the derived ones, so TODAY's settings and population are stated here
explicitly (not read from delivery.py). Pick-right uses ONE close-pair set, built once from TODAY's served numbers;
both arms are scored on exactly those pairs (the job-7 finding: each arm picking its own close pairs overstates a
gain). 0 seeds: no arm refits trees or boosted models (refits=False). Nothing live is read or changed. Results go
to reports/delivery_on.json; --record appends one result line per registered variant.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import subprocess
import sys
import types
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import delivery as DL  # noqa: E402
import derived_later  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import research_derived_later as RDL  # noqa: E402
from sources import ROOT  # noqa: E402

REG = ROOT / "reports" / "registry" / "delivery_on_20261229.jsonl"
OUT = ROOT / "reports" / "delivery_on.json"
T1 = ROOT / "reports" / "derived_later_t1.json"
CACHE = Path("/tmp/claude-0/s/411218860976/scratchpad/job7t1")
IDEA = "delivery_on"
PRIMARY = "served_switch_on_walkforward"
SEASONS = RDL.SEASONS
POS = RDL.POS
BOOT = RDL.BOOT
SEED = RDL.SEED
SOUND = RDL.SOUND["later_delivery"]

# TODAY's values (before the switch), stated: delivery.py's module values are the derived ones while ON is True
TODAY = {"PRIOR": 3000.0, "SNAP_RB": 0.5, "SNAP_WR": 0.65, "SNAP_TE": 0.6, "RETURN_GAMES": 3, "MIN_LEVEL": 3.0,
         "MIN_P_PLAY": 0.5, "FLATTEN": 5}
D = derived_later.DERIVED
DERIVED = {"PRIOR": D["delivery.PRIOR"], "SNAP_RB": D["delivery.STARTER_SNAP"]["RB"],
           "SNAP_WR": D["delivery.STARTER_SNAP"]["WR"], "SNAP_TE": D["delivery.STARTER_SNAP"]["TE"],
           "RETURN_GAMES": D["delivery.RETURN_GAMES"], "MIN_LEVEL": D["delivery.MIN_LEVEL"],
           "MIN_P_PLAY": D["delivery.MIN_P_PLAY"], "FLATTEN": D["delivery.HORIZONS"][-1]}
assert DERIVED == {"PRIOR": 100000.0, "SNAP_RB": 0.35, "SNAP_WR": 0.85, "SNAP_TE": 0.45, "RETURN_GAMES": 16,
                   "MIN_LEVEL": 12.0, "MIN_P_PLAY": 0.0, "FLATTEN": 15}, DERIVED


def log(*a):
    print(*a, flush=True)


def save(block: str, value) -> None:
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.setdefault("about", "Delivery settings switched on (owner 29 Dec 2026, 'Switch on anyway'): what the served "
                            "switch scores. scripts/research_delivery_on.py; registry "
                            "reports/registry/delivery_on_20261229.jsonl (primary " + PRIMARY + "); season rule "
                            + P.RULE + "; 0 seeds (no arm refits trees or boosted models); the verdict is reported, "
                            "not a gate; nothing live changed.")
    old[block] = RDL.clean(value)
    OUT.write_text(json.dumps(old, indent=1) + "\n")


def record(args, variant: str, result) -> None:
    if args.record:
        reg = P.Registry(REG)
        if (reg.entry(IDEA, variant) or {}).get("result") is not None:     # a re-run never records twice
            log(f"{IDEA} / {variant} already has a result line: not recorded again")
            return
        reg.record(IDEA, variant, RDL.clean(result))
        log(f"recorded {IDEA} / {variant}")


# ---------------------------------------------------------------------------
# The frame at TODAY's population
# ---------------------------------------------------------------------------
def frame(cache: Path) -> RDL.Frame:
    rs = json.loads(gzip.decompress((cache / "research_delivery_rows.json.gz").read_bytes()))
    F = RDL.Frame(rs)
    # Frame reads delivery.MIN_LEVEL / MIN_P_PLAY (derived while ON): fix the scored rows at TODAY's population
    F.elig = (F.L >= TODAY["MIN_LEVEL"]) & ~F.absent & (F.pp >= TODAY["MIN_P_PLAY"])
    F.T = F.elig & (F.s >= P.FIRST_SCORED) & (F.h >= 1)
    T = F.T
    F.rsum = np.bincount(F.rid[T], weights=F.act[T], minlength=F.n_rows)
    F.rhave = np.bincount(F.rid[T], minlength=F.n_rows) > 0
    F.rs, F.rts, F.rtop = np.zeros(F.n_rows, int), np.zeros(F.n_rows, int), np.zeros(F.n_rows, bool)
    F.rs[F.rid], F.rts[F.rid], F.rtop[F.rid] = F.s, F.ts, F.top
    return F


def check_served_table(F: RDL.Frame):
    """Frame.fit with the derived settings on every season equals the served delivery.TABLE['pooled'] (3 dp)."""
    pooled = F.fit(DERIVED, 10 ** 4)[0]
    served = DL.TABLE["pooled"]
    assert sorted(served) == list(range(1, 16)), sorted(served)
    bad = {h: (served[h], round(float(pooled[h]), 3)) for h in served if abs(served[h] - round(float(pooled[h]), 3)) > 1e-9}
    assert not bad, bad
    log("CHECK Frame.fit (derived settings, every season) equals delivery.TABLE['pooled'] at 3 dp, horizons 1-15")


def served_table_factor(F: RDL.Frame, pooled: dict) -> np.ndarray:
    """A hard-coded pooled table served as is: pooled[min(h, last)] for QB/RB/WR/TE/K, DEF 1.0, this week 1.0."""
    last = max(int(h) for h in pooled)
    arr = np.ones(HMAX := 20)
    for h in range(1, HMAX):
        arr[h] = float(pooled[min(h, last)])
    f = np.ones(len(F.s))
    k = F.h >= 1
    f[k] = np.where(F.pos[k] == 5, 1.0, arr[F.h[k]])
    return f


# ---------------------------------------------------------------------------
# Pick-right on ONE close-pair set
# ---------------------------------------------------------------------------
def pairs_fixed(group, origin, num_ref, nums: dict, act, s, close: float = PW.CLOSE) -> dict:
    """pairwise.hit_rate's count on ONE pair set: the close pairs (same group, numbers differ, within `close`)
    are chosen once from num_ref (TODAY's served numbers); every arm in `nums` is scored on exactly those pairs
    (a hit when its higher number scored more, half when the scores tie, half when its numbers tie). Also every
    pair (numbers differing under num_ref). Difference to the "today" arm with a bootstrap SE over origin weeks."""
    order = np.argsort(group, kind="stable")
    g = group[order]
    cut = np.flatnonzero(np.diff(g)) + 1
    starts, ends = np.r_[0, cut], np.r_[cut, len(g)]
    names = list(nums)
    tri, rows = {}, []
    for a, b in zip(starts, ends):
        n = b - a
        if n < 2:
            continue
        if n not in tri:
            tri[n] = np.triu_indices(n, 1)
        i, j = tri[n]
        ix = order[a:b]
        dy = act[ix][i] - act[ix][j]
        dr = num_ref[ix][i] - num_ref[ix][j]
        ok = dr != 0
        c = ok & (np.abs(dr) <= close)
        rec = [origin[ix[0]], s[ix[0]], int(ok.sum()), int(c.sum())]
        for nm in names:
            dn = nums[nm][ix][i] - nums[nm][ix][j]
            h = np.where((dy == 0) | (dn == 0), 0.5, ((dn > 0) == (dy > 0)).astype(float))
            rec += [float(h[ok].sum()), float(h[c].sum())]
        rows.append(rec)
    R = np.array(rows, float)

    def rates(M):
        t = M.sum(0)
        out = {"pairs": int(t[2]), "close_pairs": int(t[3])}
        for k, nm in enumerate(names):
            out[nm] = {"hit": t[4 + 2 * k] / t[2] if t[2] else None, "close_hit": t[5 + 2 * k] / t[3] if t[3] else None}
        return out
    full = rates(R)
    og, inv = np.unique(R[:, 0], return_inverse=True)
    S = np.vstack([np.bincount(inv, weights=R[:, k], minlength=len(og)) for k in range(2, R.shape[1])]).T
    rng = np.random.default_rng(SEED)
    boots = {nm: [] for nm in names[1:]}
    for _ in range(BOOT):
        t = S[rng.integers(0, len(og), len(og))].sum(0)
        for k, nm in enumerate(names[1:], start=1):
            boots[nm].append(t[3 + 2 * k] / t[1] - t[3] / t[1])
    out = {"pair_set": "close under TODAY's served numbers (|difference| <= %.1f, numbers differ), same position, "
                       "origin week and later week (so the same horizon); every arm on exactly these pairs" % close,
           "pairs": full["pairs"], "close_pairs": full["close_pairs"], "arms": {}}
    base = full[names[0]]
    for nm in names[1:]:
        d = full[nm]["close_hit"] - base["close_hit"]
        se = float(np.std(boots[nm], ddof=1))
        da = full[nm]["hit"] - base["hit"]
        seasons = {}
        for y in SEASONS:
            r = rates(R[R[:, 1] == y])
            if not r["close_pairs"]:
                continue
            seasons[y] = {"close_pairs": r["close_pairs"], "close_hit_today": round(r[names[0]]["close_hit"], 5),
                          "close_hit_arm": round(r[nm]["close_hit"], 5),
                          "close_diff_points": round(100 * (r[nm]["close_hit"] - r[names[0]]["close_hit"]), 4),
                          "all_diff_points": round(100 * (r[nm]["hit"] - r[names[0]]["hit"]), 4)}
        out["arms"][nm] = {"close_hit_today": base["close_hit"], "close_hit_arm": full[nm]["close_hit"],
                           "close_diff_points": round(100 * d, 4), "close_diff_se_points": round(100 * se, 4),
                           "close_diff_z": None if se == 0 else round(d / se, 2) if se else None,
                           "hit_today": base["hit"], "hit_arm": full[nm]["hit"], "all_diff_points": round(100 * da, 4),
                           "seasons": seasons}
    return out


def check_pairs_fixed():
    """pairs_fixed against scripts/pairwise.py on a synthetic board (the reference arm alone)."""
    rng = np.random.default_rng(1)
    n = 400
    g = rng.integers(0, 12, n)
    num = np.round(rng.normal(10, 4, n), 1)
    act = np.round(rng.normal(10, 6, n), 0)
    ref = PW.hit_rate(list(zip(g.tolist(), num.tolist(), act.tolist())))
    got = pairs_fixed(g, g, num, {"today": num, "same": num}, act, np.full(n, SEASONS[0]))
    assert got["pairs"] == ref["pairs"] and got["close_pairs"] == ref["close_pairs"], (got, ref)
    a = got["arms"]["same"]
    assert abs(a["hit_today"] - ref["hit"]) < 1e-12 and abs(a["close_hit_today"] - ref["close_hit"]) < 1e-12
    assert a["close_diff_points"] == 0.0 and a["all_diff_points"] == 0.0
    log("CHECK pairs_fixed equals pairwise.hit_rate on a synthetic board; an arm against itself scores 0")


# ---------------------------------------------------------------------------
# Measures
# ---------------------------------------------------------------------------
def measures(F, fa, fb, pair_set: bool = True) -> tuple[dict, dict]:
    """Arm b (factors fb) against today (fa) on TODAY's population: weekly MAE (zeros included, team-game
    clusters) and the rest-of-season sum (team-season clusters), each pooled and season by season with starters;
    scored / delivered by horizon; pick-right on ONE pair set (close under TODAY's served numbers)."""
    T = F.T
    out, pers = {}, {}
    for ob, top in (("weekly", F.top[T]), ("ros", F.rtop[F.rhave])):
        ea, cl, s = RDL.dl_errors(F, fa, ob)
        eb = RDL.dl_errors(F, fb, ob)[0]
        pers[ob] = (RDL.per_season(ea, eb, cl, s), RDL.per_season(ea, eb, cl, s, top))
        out["weekly" if ob == "weekly" else "ros_sum"] = RDL.brief(pers[ob][0])
        out["starters" if ob == "weekly" else "ros_sum_starters"] = RDL.brief(pers[ob][1])
    band = np.minimum(F.h[T], 6)
    sd = {}
    for h in range(1, 7):
        k = band == h
        sd["+%d" % h if h < 6 else "+6 on"] = {"today": round(float(F.act[T][k].sum() / (F.pub * fa)[T][k].sum()), 4),
                                              "arm": round(float(F.act[T][k].sum() / (F.pub * fb)[T][k].sum()), 4),
                                              "n": int(k.sum())}
    sd["all"] = {"today": round(float(F.act[T].sum() / (F.pub * fa)[T].sum()), 4),
                 "arm": round(float(F.act[T].sum() / (F.pub * fb)[T].sum()), 4)}
    out["scored_over_delivered"] = sd
    if pair_set:
        grp = ((F.s[T] * 100 + F.w0[T]) * 10 + F.pos[T]) * 100 + F.w[T]
        out["pick_right"] = pairs_fixed(grp, F.s[T] * 100 + F.w0[T], (F.pub * fa)[T],
                                        {"today": (F.pub * fa)[T], "arm": (F.pub * fb)[T]}, F.act[T], F.s[T])
    return out, pers


def verdict_of(variant: str, pers: dict) -> dict:
    per, per_t = pers["weekly"]
    v = P.verdict(per, RDL.subset(per_t), SOUND, registry_entry=P.Registry(REG).entry(IDEA, variant))
    keys = ("adopt", "path", "verdict", "reasons", "two_se", "small_win", "season_block", "guard", "season_guard",
            "wins_or_ties", "seasons_needed", "expected_realised", "realised_factor", "rule", "registry", "watch")
    out = {k: v[k] for k in keys}
    out["season_check_weekly"] = P.season_check(per)
    out["season_check_ros_sum"] = P.season_check(pers["ros"][0])
    if v["registry"]:      # a diagnostic is never adoptable: what the rule alone would say is shown beside the refusal
        r = P.verdict(per, RDL.subset(per_t), SOUND)
        out["rule_alone"] = {k: r[k] for k in ("adopt", "path", "verdict", "reasons", "season_block", "expected_realised")}
    return out


def control(F, f0) -> dict:
    out = {}
    for ob in ("weekly", "ros"):
        e0, cl, s = RDL.dl_errors(F, f0, ob)
        out[ob] = RDL.control_line(f"{IDEA} ({ob})", e0, cl, s)
    pr = measures(F, f0, f0)[0]["pick_right"]["arms"]["arm"]
    assert pr["close_diff_points"] == 0.0 and pr["all_diff_points"] == 0.0
    assert all(d["close_diff_points"] == 0.0 for d in pr["seasons"].values())
    out["pick_right"] = "0 in every season (close and all pairs)"
    return out


def short(m: dict) -> dict:
    pr = m["pick_right"]
    return {"weekly": m["weekly"], "starters": m["starters"], "ros_sum": m["ros_sum"],
            "ros_sum_starters": m["ros_sum_starters"], "scored_over_delivered": m["scored_over_delivered"],
            "pick_right": {"pair_set": pr["pair_set"], "pairs": pr["pairs"], "close_pairs": pr["close_pairs"],
                           **{k: v for k, v in pr["arms"]["arm"].items()}}}


def old_table() -> dict:
    """delivery.TABLE['pooled'] before the switch (commit f3fe86c7, 5 horizons)."""
    src = subprocess.run(["git", "show", "f3fe86c7:scripts/delivery.py"], capture_output=True, text=True,
                         cwd=ROOT, check=True).stdout
    mod = types.ModuleType("delivery_before")
    exec(compile(src, "delivery_before", "exec"), mod.__dict__)
    return dict(mod.TABLE["pooled"])


def run_score(args):
    F = frame(Path(args.cache))
    check_served_table(F)
    check_pairs_fixed()
    T = F.T
    log(f"frame: {F.n_rows} origin rows, {int(T.sum())} later player-weeks scored, {int(F.rhave.sum())} origin rows "
        f"with a rest of season, {int((T & F.top).sum())} starter weeks")
    today_all = {y: dict(TODAY) for y in SEASONS}
    f0 = F.factors(today_all, "served")
    ctl = control(F, f0)
    # ---- PRIMARY (scored and recorded before any diagnostic is read)
    f1 = F.factors({y: dict(DERIVED) for y in SEASONS}, "served")
    m, pers = measures(F, f0, f1)
    m["verdict"] = verdict_of(PRIMARY, pers)
    m["control"] = ctl
    m["tables_by_season"] = {y: {"today": [round(float(x), 4) for x in F.fit(TODAY, y)[0][1:6]],
                                 "derived": [round(float(x), 4) for x in F.fit(DERIVED, y)[0][1:16]]} for y in SEASONS}
    res = {"rows": F.n_rows, "player_weeks_scored": int(T.sum()), "origin_rows_scored": int(F.rhave.sum()),
           "starter_weeks": int((T & F.top).sum()), "seeds": 0, "today": TODAY, "derived": DERIVED,
           "frame": "research_delivery.py's rows (DELIVERY_CACHE job7t1), TODAY's population for both arms (chance "
                    "0.5+, level 3+, not absence-priced), weeks w0+1 .. 17, zeros for missed games included, 2021-26 "
                    "scored, 2020 trains only", PRIMARY: m}
    save(PRIMARY, res)
    v = m["verdict"]
    log(f"PRIMARY weekly {m['weekly']['pooled']}\n  starters {m['starters']['pooled']}\n  ros {m['ros_sum']['pooled']}"
        f"\n  ros starters {m['ros_sum_starters']['pooled']}\n  verdict {v['verdict']} ({v['path']}) "
        f"wins/ties {v['wins_or_ties']} blocks {v['season_block']} exp realised {v['expected_realised']}")
    log("  weekly seasons", {y: (d["pct"], round(d["z"], 2)) for y, d in m["weekly"]["seasons"].items()})
    log("  ros seasons", {y: (d["pct"], round(d["z"], 2)) for y, d in m["ros_sum"]["seasons"].items()})
    log("  scored/delivered", m["scored_over_delivered"])
    pr = m["pick_right"]["arms"]["arm"]
    log("  pick-right one pair set", {k: x for k, x in pr.items() if k != "seasons"})
    record(args, PRIMARY, {**short(m), "verdict": v, "seeds": 0, "control": "0 in every season (weekly, ROS sum, "
                           "pick-right)", "detail": "reports/delivery_on.json " + PRIMARY,
                           "note": "the owner switched this on regardless (29 Dec 2026, 'Switch on anyway'): the "
                                   "verdict is reported, not a gate"})
    # ---- DIAGNOSTIC served_insample_refit_table: the hard-coded tables as is (both fitted on every season)
    old = old_table()
    fo, fn = served_table_factor(F, old), served_table_factor(F, DL.TABLE["pooled"])
    mi, pi = measures(F, fo, fn)
    mi["verdict"] = verdict_of("served_insample_refit_table", pi)
    mi["tables"] = {"before": old, "after": DL.TABLE["pooled"]}
    # the pair set of this diagnostic is the primary's (close under TODAY's point-in-time served numbers)
    grp = ((F.s[T] * 100 + F.w0[T]) * 10 + F.pos[T]) * 100 + F.w[T]
    mi["pick_right"] = pairs_fixed(grp, F.s[T] * 100 + F.w0[T], (F.pub * f0)[T],
                                   {"today": (F.pub * fo)[T], "arm": (F.pub * fn)[T]}, F.act[T], F.s[T])
    save("served_insample_refit_table", mi)
    log(f"DIAG insample: weekly {mi['weekly']['pooled']} ros {mi['ros_sum']['pooled']} "
        f"verdict {mi['verdict']['verdict']} rule alone {mi['verdict'].get('rule_alone')}")
    record(args, "served_insample_refit_table", {**short(mi), "verdict": mi["verdict"], "seeds": 0,
                                                 "tables": mi["tables"], "detail": "reports/delivery_on.json"})
    # ---- DIAGNOSTIC served_nested_picks: the three served settings at their nested picks (job 7's served arm)
    t1 = json.loads(T1.read_text())["later_delivery"]["served"]["joint_settings_by_season"]
    nested = {y: dict(TODAY, **{k: t1[str(y)][k] for k in RDL.SERVED_SETTINGS}) for y in SEASONS}
    fnp = F.factors(nested, "served")
    mn, pn = measures(F, f0, fnp)
    mn["verdict"] = verdict_of("served_nested_picks", pn)
    mn["settings_by_season"] = {y: {k: nested[y][k] for k in RDL.SERVED_SETTINGS} for y in SEASONS}
    save("served_nested_picks", mn)
    log(f"DIAG nested: weekly {mn['weekly']['pooled']} ros {mn['ros_sum']['pooled']} "
        f"verdict {mn['verdict']['verdict']} rule alone {mn['verdict'].get('rule_alone')}")
    log("  weekly seasons", {y: (d["pct"], round(d["z"], 2)) for y, d in mn["weekly"]["seasons"].items()})
    record(args, "served_nested_picks", {**short(mn), "verdict": mn["verdict"], "seeds": 0,
                                         "settings_by_season": mn["settings_by_season"],
                                         "detail": "reports/delivery_on.json"})


def leaves(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, f"{p}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, f"{p}/{i}")
    else:
        yield p, o


def run_reproduce(args):
    """cell_joint_nested_reproduce: research_derived_later.py delivery re-run from an export of f3fe86c7 (the
    committed code before the switch; research_derived_later.py is identical at HEAD) with a fresh bytecode
    cache; its later_delivery block compared leaf by leaf with reports/derived_later_t1.json."""
    new = json.loads(Path(args.repro).read_text())["later_delivery"]
    ref = json.loads(T1.read_text())["later_delivery"]
    a, b = dict(leaves(ref)), dict(leaves(new))
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    j = new["primary"]["joint"]
    res = {"leaves": len(a), "differing_leaves": len(diff), "first_differing": diff[:10],
           "weekly": j["weekly"]["pooled"], "ros_sum": j["ros_sum"]["pooled"], "verdict": j["verdict"]["verdict"],
           "path": j["verdict"]["path"], "seeds": 0,
           "how": "git archive f3fe86c7 (scripts, reports/derived_later_t1.json, registry); PYTHONDONTWRITEBYTECODE=1 "
                  "python3 -I scripts/research_derived_later.py delivery --cache job7t1 (no --record)"}
    save("cell_joint_nested_reproduce", res)
    log(f"REPRODUCE: {len(diff)} differing leaves of {len(a)}; weekly {res['weekly']} ros {res['ros_sum']} "
        f"verdict {res['verdict']} ({res['path']})")
    record(args, "cell_joint_nested_reproduce", res)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("score", "reproduce"))
    ap.add_argument("--cache", default=str(CACHE))
    ap.add_argument("--repro", help="the re-run's reports/derived_later_t1.json")
    ap.add_argument("--record", action="store_true", help="append the results to the registry")
    args = ap.parse_args()
    {"score": run_score, "reproduce": run_reproduce}[args.cmd](args)


if __name__ == "__main__":
    main()
