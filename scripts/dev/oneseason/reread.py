#!/usr/bin/env python3
"""reread.py: the blocking season of each one-season block, read again on today's model and data
(reports/one_season_blocks.md, diagnostic `blocking_season_reread` of reports/registry/one_season_blocks.jsonl).
Research only: it reads stores and writes one JSON part per command into OUT (a scratch folder); nothing live.

    P=/home/user/nfl_fantasy/.claude/worktrees/splitrebuild/.cache/venv/bin/python   # numpy (+ LightGBM for the seeds)
    S=/tmp/claude-0/s/411218860976/scratchpad; H=$S/splitrebuild/arms/H/.cache/blend; O=$S/oneseason
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0

    # WR tree seeds 2 and 3 on today's WR store (arm H's matrix; about 8 CPU-minutes each), written to scratch only
    SPLITR4_SEED=2 LEDGER_DIR=$S/splitrebuild/ledger $P scripts/dev/splitr4/rebuild.py WR $H/mat $O/wr/wf_seed2 $H/wf_new/WR.json.gz 2026 15
    SPLITR4_SEED=3 LEDGER_DIR=$S/splitrebuild/ledger $P scripts/dev/splitr4/rebuild.py WR $H/mat $O/wr/wf_seed3 $H/wf_new/WR.json.gz 2026 15

    $P scripts/dev/oneseason/reread.py rbsplit  $O/parts     # reads the three recorded seeds (registry rb_split_on), no run
    $P scripts/dev/oneseason/reread.py xtgt     $O/parts $H/mat $H/wf_new $O/wr/wf_seed2 $O/wr/wf_seed3
    $P scripts/dev/oneseason/reread.py qbhurt   $O/parts     # returns_fit's own rows and family, in memory (never hurt-served)
    $P scripts/dev/oneseason/reread.py qbswitch $O/parts     # own_model_eval's walk, QB, live design -> own model
    $P scripts/dev/oneseason/reread.py mix      $O/parts $S/mixrewalk    # the 25 Dec served re-walk's saved rows, read-only
    $P scripts/dev/oneseason/reread.py partn    $O/parts     # TE share window 2 v 4, Base model re-walked for TE
    $P scripts/dev/oneseason/reread.py merge    $O/parts     # -> reports/one_season_blocks_reread.json

Every scorer here also scores its control against itself (must be exactly 0). Gain + = the change misses by less
(MAE vs actual fantasy points; the QB hurt chance is a Brier gain). SEs clustered by team-game.

Labels (registered before any number): NOISE = the season's z is >= -2 on the median of the seeds, or on the one
deterministic re-read; REAL = below -2 on every seed, or (no trees) below -2 with a team-game cluster bootstrap 90%
interval of that season's gain wholly below 0; STILL BLOCKED = below -2 but not REAL (under 300 rows in the season
is named thin); NOT CHEAP = a store rebuild over about 2 CPU-hours."""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
for p in (SCRIPTS, SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff", SCRIPTS / "dev" / "wrfix"):
    sys.path.insert(0, str(p))
import protocol as P  # noqa: E402

SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
CUT = P.SEASON_BLOCK_Z
THIN = 300
BOOT = 4000


def head():
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def cl_stats(d, cl):
    """mean, clustered SE and z of per-row gains d."""
    d = np.asarray(d, float)
    n = len(d)
    if n < 2:
        return {"gain": float(d.mean()) if n else None, "se": None, "z": None, "n": n, "clusters": n}
    u, inv = np.unique(np.asarray(cl), return_inverse=True)
    sums = np.bincount(inv, weights=d - d.mean())
    se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
    return {"gain": float(d.mean()), "se": se, "z": (float(d.mean() / se) if se else 0.0), "n": n, "clusters": len(u)}


def boot90(d, cl, seed=20261225):
    """Team-game cluster bootstrap: the 90% interval of the mean gain (whole clusters redrawn, BOOT times)."""
    d = np.asarray(d, float)
    u, inv = np.unique(np.asarray(cl), return_inverse=True)
    if len(u) < 2:
        return None
    s, c = np.bincount(inv, weights=d), np.bincount(inv).astype(float)
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(u), size=(BOOT, len(u)))
    m = s[ix].sum(1) / c[ix].sum(1)
    return [float(np.quantile(m, 0.05)), float(np.quantile(m, 0.95))]


def table(d, season, cl, base_err=None):
    """Per season and pooled: gain, z, n, the bootstrap interval; pct of the control's error where given."""
    out = {"seasons": {}}
    for s in SEASONS:
        k = season == s
        if k.sum() < 2:
            continue
        r = cl_stats(d[k], cl[k])
        r["boot90"] = boot90(d[k], cl[k])
        if base_err is not None:
            r["pct"] = float(d[k].mean() / base_err[k].mean())
        out["seasons"][str(s)] = r
    k = np.isin(season, SEASONS)
    out["pooled"] = cl_stats(d[k], cl[k])
    out["pooled"]["boot90"] = boot90(d[k], cl[k])
    if base_err is not None:
        out["pooled"]["pct"] = float(d[k].mean() / base_err[k].mean())
        out["pooled"]["mae_control"] = float(base_err[k].mean())
    out["won_or_tied"] = sum(1 for r in out["seasons"].values() if r["gain"] >= 0)
    return out


def label(season_zs, n_rows, boot=None, trees=False):
    """The registered label of one blocking season. season_zs: one z per seed (one entry when deterministic)."""
    zs = [z for z in season_zs if z is not None]
    med = float(np.median(zs))
    if med >= CUT:
        return "NOISE", med
    if trees and len(zs) > 1:
        real = all(z < CUT for z in zs)
    else:
        real = boot is not None and boot[1] < 0
    if real and n_rows >= THIN:
        return "REAL", med
    return "STILL BLOCKED", med


def save(out_dir, name, obj):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    obj["build_commit"] = head()
    (Path(out_dir) / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float) + "\n")
    print(json.dumps({k: v for k, v in obj.items() if k in ("id", "label", "blocking_season", "z_then", "z_now",
                                                           "rows_in_season", "z_by_season_now", "pooled_now")},
                     default=float))


# ---------------------------------------------------------------- RB share split: the three recorded seeds
def rbsplit(out):
    reg = ROOT / "reports" / "registry" / "rb_split_on_20261225.jsonl"
    seeds = {}
    for line in reg.read_text().splitlines():
        d = json.loads(line)
        v = d.get("variant") or ""
        if d.get("kind") == "result" and v.startswith("H_to_HRB_seed"):
            seeds[v[-1]] = d["result"]
    assert sorted(seeds) == ["1", "2", "3"], sorted(seeds)
    zs = {s: [seeds[k]["seasons"][str(s)][1] for k in "123"] for s in SEASONS}
    n25 = seeds["1"]["seasons"]["2025"][2]
    lab, med = label(zs[2025], n25, trees=True)
    noise = next(json.loads(x)["result"] for x in reg.read_text().splitlines()
                 if json.loads(x).get("variant") == "seed_noise_H_s1_s2" and json.loads(x).get("kind") == "result")
    save(out, "rb_share_split", {
        "id": "rb_share_split", "what": "RB share split by games, on the build (WR/TE split + R4): arm H -> arm HRB",
        "basis": "three tree seeds recorded 25 Dec (reports/registry/rb_split_on_20261225.jsonl); read, not re-run",
        "blocking_season": 2025, "z_then": -2.0978, "then": "split alone on build F -> G, seed 1 (23 Dec)",
        "z_by_seed": {str(s): zs[s] for s in SEASONS}, "z_by_season_now": {str(s): float(np.median(zs[s])) for s in SEASONS},
        "z_now": med, "rows_in_season": n25, "label": lab,
        "pooled_now": {"pct_by_seed": [seeds[k]["pooled"][0] for k in "123"], "z_by_seed": [seeds[k]["pooled"][1] for k in "123"],
                       "mae": [seeds[k]["mae"] for k in "123"], "n": seeds["1"]["pooled"][2]},
        "pick_right": {"all_pairs_by_seed": [[seeds[k]["pairwise"][0], seeds[k]["pairwise"][1]] for k in "123"],
                       "close_pairs_by_seed": [[seeds[k]["pairwise"][3], seeds[k]["pairwise"][4]] for k in "123"],
                       "pairs": seeds["1"]["pairwise"][2], "close_pairs": seeds["1"]["pairwise"][5]},
        "seed_noise_same_arm_s1_s2": {"pooled_z": noise["pooled"][1], "z_by_season": {s: noise["seasons"][s][1] for s in noise["seasons"]}},
        "control": 0.0})


# ---------------------------------------------------------------- WR input xtgt_l4 on the served WR number
def xtgt(out, mat, *wfs):
    import l2walk as LW
    import pairwise as PW
    import rainx as R
    M = None
    per_seed, zs, picks = [], {s: [] for s in SEASONS}, []
    ctrl = new = None
    for i, wf in enumerate(wfs):
        F = R.frame("WR", Path(mat), Path(wf))
        if M is None:
            M = F["M"]
            lam = LW.lams(Path(wfs[0]) / "WR.json.gz")       # the frozen L2 penalty per season (seed-free)
            keep = Path(out) / "xtgt_walks.npz"          # the three walks (about 4 CPU-minutes each), kept for a re-run
            if keep.exists():
                z = np.load(keep)
                ctrl, ctrl2, new = z["ctrl"], z["ctrl2"], z["new"]
            else:
                ctrl = LW.walk(M, lam, *LW.VARIANTS["control"])
                ctrl2 = LW.walk(M, lam, *LW.VARIANTS["control"])       # the control walked twice: must be the same number
                new = LW.walk(M, lam, *LW.VARIANTS["xtgt_l4"])
                Path(out).mkdir(parents=True, exist_ok=True)
                np.savez(keep, ctrl=ctrl, ctrl2=ctrl2, new=new)
            assert len(ctrl) == M.n and np.array_equal(np.nan_to_num(ctrl, nan=-9e9), np.nan_to_num(ctrl2, nan=-9e9))
        y, a = F["y"], F["served"]
        ok = F["ok"] & ~np.isnan(ctrl) & ~np.isnan(new) & ~np.isnan(a) & ~np.isnan(y)
        b = np.maximum(a + F["wt"] * (new - ctrl), 0.0)
        c0 = np.maximum(a + F["wt"] * (ctrl2 - ctrl), 0.0)     # the control against itself, through the same path
        control = float((np.abs(a[ok] - y[ok]) - np.abs(c0[ok] - y[ok])).mean())
        assert control == 0.0, control
        ea, eb = np.abs(a - y), np.abs(b - y)
        t = table((ea - eb)[ok], F["season"][ok], F["cl"][ok], ea[ok])
        top = ok & F["top"]
        tt = table((ea - eb)[top], F["season"][top], F["cl"][top], ea[top])
        pr = {}         # scripts/pairwise.py on each week's top 36 (the frame's own top rows), close pairs within 3 points
        for nm, x in (("a", a), ("b", b)):
            h = PW.hit_rate([(int(F["sw"][j]), float(x[j]), float(y[j])) for j in np.where(top)[0]])
            pr[nm] = {k: h[k] for k in ("pairs", "hit", "close_pairs", "close_hit")}
        p0, n0 = R.pick_right(dict(F, ok=ok), a)
        p1, _ = R.pick_right(dict(F, ok=ok), b)
        picks.append({"close_calls_pct": [p0, p1], "pairs": n0, "pairwise": pr})
        for s in SEASONS:
            zs[s].append(t["seasons"][str(s)]["z"])
        per_seed.append({"wf": str(wf), "table": t, "top36": tt, "control": control,
                         "mean_abs_move": float(np.abs(b - a)[ok].mean()), "p95_abs_move": float(np.quantile(np.abs(b - a)[ok], 0.95)),
                         "top36_mean_abs_move": float(np.abs(b - a)[top].mean()),
                         "top36_p95_abs_move": float(np.quantile(np.abs(b - a)[top], 0.95)),
                         "max_abs_move": float(np.abs(b - a)[ok].max())})
    n22 = per_seed[0]["table"]["seasons"]["2022"]["n"]
    lab, med = label(zs[2022], n22, boot=per_seed[0]["table"]["seasons"]["2022"]["boot90"], trees=len(wfs) > 1)
    save(out, "wr_recent_targets_xtgt_l4", {
        "id": "wr_recent_targets_xtgt_l4",
        "what": "WR input xtgt_l4 in the median-regression member (4-weekly refits, light penalty), moved into the served "
                "WR number at the member's weight, as scripts/dev/wrfix/score.py l2 does; today's WR store (arm H)",
        "basis": f"{len(wfs)} tree seed(s) of today's WR walk-forward file; the input itself has no trees, so the seeds "
                 "change only the number it is added to",
        "blocking_season": 2022, "z_then": -2.433, "then": "16 Dec store, seed 1 (reports/registry/wr_fix_20261216.json)",
        "z_by_seed": {str(s): zs[s] for s in SEASONS}, "z_by_season_now": {str(s): float(np.median(zs[s])) for s in SEASONS},
        "z_now": med, "rows_in_season": n22, "label": lab,
        "pooled_now": {"pct_by_seed": [x["table"]["pooled"]["pct"] for x in per_seed],
                       "z_by_seed": [x["table"]["pooled"]["z"] for x in per_seed],
                       "gain_by_seed": [x["table"]["pooled"]["gain"] for x in per_seed], "n": per_seed[0]["table"]["pooled"]["n"],
                       "mae_control": per_seed[0]["table"]["pooled"]["mae_control"]},
        "targeted_top36": {"z_by_seed": [x["top36"]["pooled"]["z"] for x in per_seed],
                           "pct_by_seed": [x["top36"]["pooled"]["pct"] for x in per_seed], "n": per_seed[0]["top36"]["pooled"]["n"]},
        "boot90_blocking_season_by_seed": [x["table"]["seasons"]["2022"]["boot90"] for x in per_seed],
        "won_or_tied_by_seed": [x["table"]["won_or_tied"] for x in per_seed],
        "pick_right": picks, "per_seed": per_seed, "control": 0.0})


# ---------------------------------------------------------------- QB hurt-family chance this week (Brier)
def qbhurt(out):
    import returns_fit as RF
    rows, _events = RF.all_rows()
    recs = [{**x, "family": x["hurt"], "today": 0.0}
            for x in RF.hurt_predictions(RF.hurt_all_rows(), rows, RF.HURT_DEF, None) if x["j"] == 0]
    qb = [x for x in recs if x["pos"] == "QB"]
    block = RF._prob_block(qb)
    zs = RF.season_zs(block)
    d = np.array([(x["today"] - x["y"]) ** 2 - (x["family"] - x["y"]) ** 2 for x in qb])
    season = np.array([x["season"] for x in qb])
    cl = np.array([str(x["cluster"]) for x in qb])
    t = table(d, season, cl)
    ctl = RF._prob_vs(qb, "today")["brier_gain"]
    assert ctl == 0, ctl
    k = season == 2025
    lab, z = label([zs.get(2025)], int(k.sum()), boot=t["seasons"]["2025"]["boot90"])
    allb = RF._prob_block(recs)
    save(out, "qb_hurt_family_this_week", {
        "id": "qb_hurt_family_this_week", "what": "QB hurt in the game just played: the family's chance this week against 0 (Brier)",
        "basis": "deterministic; returns_fit.hurt_predictions on today's records, in memory", "measure": "Brier gain",
        "blocking_season": 2025, "z_then": -2.57, "z_by_season_now": {str(s): zs.get(s) for s in SEASONS}, "z_now": z,
        "rows_in_season": int(k.sum()), "rows_by_season": {str(s): int((season == s).sum()) for s in SEASONS},
        "played_by_season": {str(s): (block["by_season"][s].get("played") if s in block["by_season"] else None) for s in SEASONS},
        "said_by_season": {str(s): (block["by_season"][s].get("said") if s in block["by_season"] else None) for s in SEASONS},
        "pooled_now": {"brier": [block["today"]["brier"], block["family"]["brier"]], **block["vs_today"], "n": block["n"],
                       "boot90": t["pooled"]["boot90"]},
        "boot": t, "label": lab, "thin": bool(k.sum() < THIN), "week_verdict_today": RF.week_verdict(block),
        "every_position": {"n": allb["n"], **allb["vs_today"], "z_by_season": {str(s): v for s, v in RF.season_zs(allb).items()}},
        "points_rows": "none: a QB's this-week points are not in the family's points records (SKILL only)",
        "control": 0.0})


# ---------------------------------------------------------------- QB own-model switch
def qbswitch(out):
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    rows = E.augmented_rows()
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    live = E.baselines(D)["preds"]["live"]
    om = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=("QB",))
    m = D.graded & np.isin(D.season, SEASONS) & (D.pos == "QB") & ~np.isnan(live) & ~np.isnan(om)
    tab = E.by_pos_season(D, live, om, positions=("QB",))["QB"]
    ctl = E.by_pos_season(D, om, om, positions=("QB",))["QB"]["pooled"]["gain"]
    assert ctl == 0, ctl
    v = OM.switch_verdict(tab["seasons"])
    ea, eb = np.abs(live - D.actual), np.abs(om - D.actual)
    t = table((ea - eb)[m], D.season[m], D.cluster[m], ea[m])
    zs = {str(s): tab["seasons"][s]["z"] for s in SEASONS if s in tab["seasons"]}
    n23 = int((m & (D.season == 2023)).sum())
    lab, z = label([zs["2023"]], n23, boot=t["seasons"]["2023"]["boot90"])
    pr = {}
    try:        # pick-right on each week's top 24 QBs by the live design's number, close = within 3 points on both
        sw = D.season * 100 + D.week
        tot = {"a": [0, 0], "b": [0, 0], "ca": [0, 0], "cb": [0, 0]}
        for q in np.unique(sw[m]):
            ix = np.where(m & (sw == q))[0]
            ix = ix[np.argsort(-live[ix], kind="stable")[:24]]
            for i in range(len(ix)):
                for j in range(i + 1, len(ix)):
                    p, r = ix[i], ix[j]
                    if D.actual[p] == D.actual[r]:
                        continue
                    truth = D.actual[p] > D.actual[r]
                    close = abs(live[p] - live[r]) <= 3 and abs(om[p] - om[r]) <= 3
                    for nm, x in (("a", live), ("b", om)):
                        hit = 0.5 if x[p] == x[r] else float((x[p] > x[r]) == truth)
                        tot[nm][0] += hit
                        tot[nm][1] += 1
                        if close:
                            tot["c" + nm][0] += hit
                            tot["c" + nm][1] += 1
        pr = {"all_pairs": [tot["a"][0] / tot["a"][1], tot["b"][0] / tot["b"][1]], "pairs": tot["a"][1],
              "close_pairs": [tot["ca"][0] / tot["ca"][1], tot["cb"][0] / tot["cb"][1]], "n_close": tot["ca"][1],
              "how": "each week's top 24 QBs on the live design's number; close = both numbers within 3 points"}
    except Exception as e:
        pr = {"error": str(e)[:120]}
    save(out, "qb_own_model_switch", {
        "id": "qb_own_model_switch", "what": "QB on our own model against the live (matrix) design",
        "basis": "deterministic; own_model_eval's walk re-run for QB on today's rows", "blocking_season": 2023,
        "z_then": -2.04, "z_by_season_now": zs, "z_now": z, "rows_in_season": n23, "label": lab,
        "pooled_now": {**tab["pooled"], "boot90": t["pooled"]["boot90"]}, "seasons_now": tab["seasons"], "boot": t,
        "switch_verdict_today": {"switch": v["switch"], "reasons": v["reasons"], "wins_or_ties": v["wins_or_ties"]},
        "pick_right": pr, "mean_abs_move": float(np.abs(om - live)[m].mean()),
        "p95_abs_move": float(np.quantile(np.abs(om - live)[m], 0.95)), "control": 0.0})


# ---------------------------------------------------------------- teammate-in-doubt mix: the 25 Dec served re-walk
def mix(out, folder):
    d = json.loads((Path(folder) / "mix_results.json").read_text())
    res = d["results"]
    then = {"RB": (-2.08, "mate_in_doubt_mix_rb"), "ALL": (-2.32, "mate_in_doubt_mix_all")}
    for g, (z_then, iid) in then.items():
        sv, bs = res[f"mix_rewalk_{g}/served_mix_p_play"], res[f"mix_rewalk_{g}/base_mix_p_play"]
        zs = {s: sv["seasons"][s]["z"] for s in sv["seasons"]}
        n22 = sv["seasons"]["2022"]["n"]
        lab, z = label([zs["2022"]], n22)
        save(out, iid, {
            "id": iid, "what": f"teammate-in-doubt mix, {g}: the row's number as the mix of teammate plays / sits",
            "basis": "deterministic; the 25 Dec re-walk on the served number (branch claude/mix-rewalk, "
                     "scratch mix_results.json, read-only), not run again here",
            "blocking_season": 2022, "z_then": z_then, "then": "7 Dec run's saved table (Base number)",
            "z_by_season_now": zs, "z_now": z, "rows_in_season": n22, "label": lab,
            "pooled_now": {k: v for k, v in sv.items() if k != "seasons"}, "seasons_now": sv["seasons"],
            "base_number_now": {"z_by_season": {s: bs["seasons"][s]["z"] for s in bs["seasons"]},
                                "pooled": {k: v for k, v in bs.items() if k != "seasons"}},
            "wf_served": d.get("wf_served"), "control": "the re-walk's own (walk_equals_own_model_eval true)"})


# ---------------------------------------------------------------- TE share-denominator window 2 against 4 (Base)
def partn(out):
    sys.path.insert(0, str(SCRIPTS / "dev" / "stage11"))
    os.environ.setdefault("STAGE11_OUT", str(Path(out) / "s11"))
    import own_model as OM
    import own_model_eval as E
    import run as S11
    R = S11.Ctx()
    D = R.D
    feats = lambda p: OM.FEATURES[p]  # noqa: E731
    a = E.walk(D, R.cols, feats, positions=("TE",))
    a2 = E.walk(D, R.cols, feats, positions=("TE",))
    r4 = {k: dict(v) for k, v in OM.R4_VALUES.items()}
    r4["PART_N"] = dict(r4.get("PART_N", {}), TE=2)
    ov = S11.refields(R, {"R4_VALUES": r4})
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    cols.cache.update(ov)
    moved_inputs = sorted(n for n in ov if n in OM.FEATURES["TE"] and not np.array_equal(
        np.nan_to_num(ov[n][D.pos == "TE"], nan=-9e9), np.nan_to_num(R.cols.col(n)[D.pos == "TE"], nan=-9e9)))
    b = E.walk(D, cols, feats, positions=("TE",))
    m = D.graded & np.isin(D.season, SEASONS) & (D.pos == "TE") & ~np.isnan(a) & ~np.isnan(b)
    ea, eb, e2 = np.abs(a - D.actual), np.abs(b - D.actual), np.abs(a2 - D.actual)
    ctl = float((ea - e2)[m].mean())
    assert ctl == 0.0, ctl
    t = table((ea - eb)[m], D.season[m], D.cluster[m], ea[m])
    zs = {s: t["seasons"][s]["z"] for s in t["seasons"]}
    n26 = t["seasons"]["2026"]["n"]
    lab, z = label([zs["2026"]], n26, boot=t["seasons"]["2026"]["boot90"])
    worst = min(zs, key=zs.get)
    save(out, "te_share_window_part_n2", {
        "id": "te_share_window_part_n2", "what": "TE share denominator over the team's last 2 games against 4 (Base model)",
        "basis": "deterministic; the Base model re-walked for TE on today's rows, R4_VALUES PART_N TE 2 against today's (4)",
        "blocking_season": 2026, "z_then": -1.1, "then": "23 Dec, old rule's 2026 z >= -1 bar", "z_by_season_now": zs, "z_now": z,
        "rows_in_season": n26, "label": lab, "worst_season_now": [worst, zs[worst]],
        "season_check_now": [x for x in zs if zs[x] < CUT], "pooled_now": t["pooled"], "boot": t,
        "won_or_tied": t["won_or_tied"], "moved_inputs": moved_inputs, "pick_right": pick_top(D, m, a, b, 12),
        "mean_abs_move": float(np.abs(b - a)[m].mean()), "p95_abs_move": float(np.quantile(np.abs(b - a)[m], 0.95)),
        "control": 0.0})


def pick_top(D, m, a, b, top, close=3.0):
    """Pick-right on each week's top rows by the control number; close = both numbers within `close` points."""
    sw = D.season * 100 + D.week
    tot = {"a": [0.0, 0], "b": [0.0, 0], "ca": [0.0, 0], "cb": [0.0, 0]}
    for q in np.unique(sw[m]):
        ix = np.where(m & (sw == q))[0]
        ix = ix[np.argsort(-a[ix], kind="stable")[:top]]
        for i in range(len(ix)):
            for j in range(i + 1, len(ix)):
                p, r = ix[i], ix[j]
                if D.actual[p] == D.actual[r]:
                    continue
                truth = D.actual[p] > D.actual[r]
                cl = abs(a[p] - a[r]) <= close and abs(b[p] - b[r]) <= close
                for nm, x in (("a", a), ("b", b)):
                    hit = 0.5 if x[p] == x[r] else float((x[p] > x[r]) == truth)
                    tot[nm][0] += hit
                    tot[nm][1] += 1
                    if cl:
                        tot["c" + nm][0] += hit
                        tot["c" + nm][1] += 1
    return {"all_pairs": [tot["a"][0] / max(tot["a"][1], 1), tot["b"][0] / max(tot["b"][1], 1)], "pairs": tot["a"][1],
            "close_pairs": [tot["ca"][0] / max(tot["ca"][1], 1), tot["cb"][0] / max(tot["cb"][1], 1)], "n_close": tot["ca"][1],
            "how": f"each week's top {top} on the control number; close = both numbers within {close:g} points"}


# ---------------------------------------------------------------- merge
def merge(out):
    parts = {p.stem: json.loads(p.read_text()) for p in sorted(Path(out).glob("*.json"))}
    extra = HERE / "reread_recorded.json"        # items labelled from recorded numbers, with the reason no walk was run
    rec = json.loads(extra.read_text()) if extra.exists() else {}
    items = {**rec, **parts}
    res = {"diagnostic": "blocking_season_reread", "registry": "reports/registry/one_season_blocks.jsonl",
           "labels": {"NOISE": f"season z >= {CUT} on the seed median or the one deterministic re-read",
                      "REAL": f"below {CUT} on every seed, or no trees and the team-game bootstrap 90% interval wholly below 0",
                      "STILL BLOCKED": f"below {CUT} but not REAL (unstable, or thin: under {THIN} rows in the season)",
                      "NOT CHEAP": "a store rebuild over about 2 CPU-hours; command and cost named"},
           "sign": "gain + = the change misses by less (MAE vs actual fantasy points; QB hurt chance: Brier)",
           "counts": {}, "items": items}
    for v in items.values():
        res["counts"][v["label"]] = res["counts"].get(v["label"], 0) + 1
    (ROOT / "reports" / "one_season_blocks_reread.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    for k, v in items.items():
        print(f"{k:34} {v['label']:14} then {v.get('z_then')} now {v.get('z_now')} rows {v.get('rows_in_season')}")
    print(res["counts"])


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    {"rbsplit": rbsplit, "xtgt": xtgt, "qbhurt": qbhurt, "qbswitch": qbswitch, "mix": mix, "partn": partn, "merge": merge}[cmd](*a)
