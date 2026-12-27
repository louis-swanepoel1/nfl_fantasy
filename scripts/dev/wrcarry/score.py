#!/usr/bin/env python3
"""score.py: stage 2 of the WR carry-over share (reports/wr_carryover_share.md, registry
reports/registry/wr_carryover_share.jsonl; primary `served_seedmean_nested_fstar`, fixed before any score). Offline,
numpy.

    score.py run OFF1 OFF2 ON1 ON2 [--record]      # each DIR: <dir>/mat/mat_WR.npz and <dir>/wf/WR.json.gz
    score.py control OFF1 OFF2                      # the no-change control: must score exactly 0
    score.py untouched OFF_MAT ON_MAT               # served_te_rb_untouched: TE and RB matrices, ON against OFF
    score.py named OFF1 OFF2 ON1 ON2 ROWS_OFF ROWS_ON [--record]   # named_latest_week (ROWS_*: matrix_rows caches)

The served WR number of each arm and seed is rebuilt as dev/rainx/rainx.frame does (recipe, walk-forward median shift,
lean to the Base model). PRIMARY = the seed mean: each row's absolute error against actual points averaged over seeds
1 and 2 within an arm, ON minus OFF, identical graded WR rows 2021 to the last week both arms hold; paired SEs
clustered by team-game within a season, six seasons equal (protocol.pooled); protocol.verdict with protocol.season_check,
subset = rows whose vol moved 0.05+. Then the registered adopt rule, line by line. Pick-right: scripts/pairwise.py on
the control's top 36 WR a week (OFF's seed-mean number), close = within 3 points, SE by a bootstrap over weeks.

Env (defaults = stage 2, unchanged): WRCARRY_REG (registry file), WRCARRY_IDEA, WRCARRY_PRIMARY. The switch-on check
(reports/wr_carry_on.md) runs the same code with WRCARRY_REG=reports/registry/wr_carry_on_20261226.jsonl
WRCARRY_IDEA=wr_carry_on WRCARRY_PRIMARY=served_seedmean_on_vs_today_bthead: it records under that idea's variant
names, adds close pairs season by season and the registered ship rule (protocol.verdict's season_guard state)."""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
for p in (SCRIPTS, SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import rainx as R  # noqa: E402

REG = Path(os.environ.get("WRCARRY_REG") or SCRIPTS.parent / "reports" / "registry" / "wr_carryover_share.jsonl")
IDEA = os.environ.get("WRCARRY_IDEA") or "wr_carryover_share"
PRIMARY = os.environ.get("WRCARRY_PRIMARY") or "served_seedmean_nested_fstar"
SWITCH_ON = IDEA == "wr_carry_on"          # the switch-on check on blend-train's head (registry wr_carry_on_20261226)
NAMES = ({"seed1": "seed1_shipped_files", "seed2": "seed2", "noise": "seed_noise_off_s1_s2", "top36": "top36_rows",
          "changed": "changed_rows", "pairs": "close_pairs_by_season", "untouched": "te_rb_untouched"} if SWITCH_ON else
         {"seed1": "served_seed1", "seed2": "served_seed2", "noise": "served_noise_s1_s2",
          "changed": "served_changed_rows", "untouched": "served_te_rb_untouched"})
SOUND = ("a WR's target share has a long memory (half-life about 6 games, reports/wr_recent_weight.md); after 3 to 5 "
         "games this season the share that still reads last season's late games predicts his next game's share better "
         "(stage 1, nested)")          # the registered wording
if SWITCH_ON:
    SOUND = ("a WR's target share has a long memory; the share that still reads last season's games predicts his next "
             "game's share better (+1.40% of the share error, z +4.0, nested; reports/wr_carryover_share.md)")
TOPN, CLOSE, BOOT = 36, 3.0, 500
if IDEA == "ridge_wr_qbk_v22":   # calib-season step 3 (registry calib_season_on_20261227)
    SOUND = ("the values are derived from the data (reports/research_calib_season.md: WR ridge 3 passed round 1's "
             "registered rule; reports/derive_qb_priors.md: QB_K 6 is the plateau centre of a level curve) and the "
             "owner switched them on (27 Dec 2026)")


def paired_err(ea, eb, season, cl, mask):
    """Paired comparison of two error arrays (gain + = B better): per season clustered by team-game, pooled with the
    six seasons equal (protocol.pooled)."""
    ok = mask & ~np.isnan(ea) & ~np.isnan(eb)
    per = {}
    for s in R.TARGETS:
        kk = ok & (season == s)
        n = int(kk.sum())
        if n < 20:
            continue
        d = ea[kk] - eb[kk]
        u, inv = np.unique(cl[kk], return_inverse=True)
        sums = np.bincount(inv, weights=d - d.mean())
        se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
        per[int(s)] = {"gain": float(d.mean()), "se": se, "n": n, "mae_a": float(ea[kk].mean()),
                       "mae_b": float(eb[kk].mean()), "pct": float(d.mean() / ea[kk].mean()),
                       "z": float(d.mean() / se) if se else 0.0}
    if not per:
        return None
    w = {s: 1.0 for s in per}
    tw = sum(w.values())
    gain = sum(w[s] * per[s]["gain"] for s in per) / tw
    se = math.sqrt(sum((w[s] / tw * per[s]["se"]) ** 2 for s in per))
    mae_a = sum(w[s] * per[s]["mae_a"] for s in per) / tw
    mae_b = sum(w[s] * per[s]["mae_b"] for s in per) / tw
    return {"per": per, "gain": gain, "se": se, "z": gain / se if se else 0.0, "pct": gain / mae_a, "n": int(ok.sum()),
            "mae_a": mae_a, "mae_b": mae_b, "won": sum(1 for v in per.values() if v["gain"] >= 0),
            "below_m2": [s for s, v in per.items() if v["z"] < -2]}


def short(c):
    if c is None:
        return None
    return {"pct": c["pct"], "z": c["z"], "n": c["n"], "mae": [c["mae_a"], c["mae_b"]], "won": c["won"],
            "seasons": {str(s): [v["pct"], v["z"], v["n"]] for s, v in c["per"].items()}, "below_m2": c["below_m2"]}


def cell(c):
    return "n/a" if c is None else f"{100 * c['pct']:+.3f}% (z {c['z']:+.2f}, n {c['n']})"


def top_mask(F, num, ok):
    top = np.zeros(len(num), bool)
    for q in np.unique(F["sw"][ok]):
        m = np.where(ok & (F["sw"] == q))[0]
        top[m[np.argsort(-num[m], kind="stable")][:TOPN]] = True
    return top


def pick(F, base, a, b, top, rng):
    """pairwise.py on the control's top 36 a week (the same rows for both numbers): all pairs and close pairs (both
    numbers within 3 points), B minus A, SE by a bootstrap over weeks."""
    weeks = np.unique(F["sw"][top])
    A, B = [], []
    for q in weeks:
        m = np.where(top & (F["sw"] == q))[0]
        for num, out in ((a, A), (b, B)):
            h = PW.hit_rate([((0,), float(num[i]), float(F["y"][i])) for i in m], close=CLOSE)
            out.append((h["pairs"], (h["hit"] or 0) * h["pairs"], h["close_pairs"], (h["close_hit"] or 0) * h["close_pairs"]))
    A, B = np.array(A, float), np.array(B, float)
    rate = lambda X, k: X[:, k + 1].sum() / X[:, k].sum()  # noqa: E731
    draws = rng.integers(0, len(weeks), size=(BOOT, len(weeks)))
    out = {}
    for name, k in (("all", 0), ("close", 2)):
        bs = [rate(B[r], k) - rate(A[r], k) for r in draws]
        out[name] = {"control": float(rate(A, k)), "change": float(rate(B, k)), "delta": float(rate(B, k) - rate(A, k)),
                     "se": float(np.std(bs)), "pairs": int(A[:, k].sum()), "pairs_b": int(B[:, k].sum())}
    return out


def pick_seeds(F, top, pairs, rng):
    """The registered reading: close-pair pick-right as the seed mean of the seeds' readings (each seed's B minus A on
    the control's top 36), SE by one bootstrap over weeks shared by the seeds."""
    weeks = np.unique(F["sw"][top])
    per = []
    for a, b in pairs:
        A, B = [], []
        for q in weeks:
            m = np.where(top & (F["sw"] == q))[0]
            for num, out in ((a, A), (b, B)):
                h = PW.hit_rate([((0,), float(num[i]), float(F["y"][i])) for i in m], close=CLOSE)
                out.append((h["pairs"], (h["hit"] or 0) * h["pairs"], h["close_pairs"], (h["close_hit"] or 0) * h["close_pairs"]))
        per.append((np.array(A, float), np.array(B, float)))
    rate = lambda X, k: X[:, k + 1].sum() / X[:, k].sum()  # noqa: E731
    draws = rng.integers(0, len(weeks), size=(BOOT, len(weeks)))
    out = {}
    for name, k in (("all", 0), ("close", 2)):
        d = float(np.mean([rate(B, k) - rate(A, k) for A, B in per]))
        bs = [np.mean([rate(B[r], k) - rate(A[r], k) for A, B in per]) for r in draws]
        out[name] = {"control": float(np.mean([rate(A, k) for A, B in per])), "change": float(np.mean([rate(B, k) for A, B in per])),
                     "delta": d, "se": float(np.std(bs)), "pairs": int(np.mean([A[:, k].sum() for A, B in per]))}
    return out


def run(off1, off2, on1, on2, record=False):
    Fs = [R.frame("WR", Path(d) / "mat", Path(d) / "wf") for d in (off1, off2, on1, on2)]
    for F in Fs[1:]:
        assert list(F["key"]) == list(Fs[0]["key"]), "the frames hold different rows"
        assert np.allclose(F["y"], Fs[0]["y"], equal_nan=True)
    A1, A2, B1, B2 = Fs
    ok = A1["ok"] & A2["ok"] & B1["ok"] & B2["ok"]
    y, season, cl = A1["y"], A1["season"], A1["cl"]
    e = {k: np.abs(F["served"] - y) for k, F in zip(("a1", "a2", "b1", "b2"), Fs)}
    ea, eb = (e["a1"] + e["a2"]) / 2, (e["b1"] + e["b2"]) / 2
    na, nb = (A1["served"] + A2["served"]) / 2, (B1["served"] + B2["served"]) / 2
    va, vb = R.x_of(A1["M"], "vol"), R.x_of(B1["M"], "vol")
    dv = np.nan_to_num(np.abs(vb - va), nan=0.0)
    moved, changed = ok & (dv >= 0.05), ok & (dv > 1e-9)
    top = top_mask(A1, na, ok)
    last = int((A1["sw"][ok]).max())
    rng = np.random.default_rng(20261225)
    res = {"rows": int(ok.sum()), "last_week": f"{last // 100} W{last % 100}", "moved_rows": int(moved.sum()),
           "changed_rows": int(changed.sum()), "top_rows": int((ok & top).sum())}
    # the primary: seed mean
    c = paired_err(ea, eb, season, cl, ok)
    sub = paired_err(ea, eb, season, cl, moved)
    tp = paired_err(ea, eb, season, cl, ok & top)
    ch = paired_err(ea, eb, season, cl, changed)
    pk = pick_seeds(A1, ok & top, ((A1["served"], B1["served"]), (A2["served"], B2["served"])), rng)
    pk_mean_number = pick(A1, na, na, nb, ok & top, rng)
    reg = P.Registry(REG)
    subset = {"gain": sub["gain"], "se": sub["se"], "z": sub["z"], "n": sub["n"]}
    vd = P.verdict(c["per"], subset=subset, sound=SOUND, registry_entry=reg.entry(IDEA, PRIMARY))
    vd_rule = P.verdict(c["per"], subset=subset, sound=SOUND)
    block = P.season_check(c["per"])
    # each seed alone, and the seed noise (OFF seed 1 against OFF seed 2)
    seeds = {}
    for s, (ka, kb) in (("1", ("a1", "b1")), ("2", ("a2", "b2"))):
        cs = paired_err(e[ka], e[kb], season, cl, ok)
        FA = A1 if s == "1" else A2
        FB = B1 if s == "1" else B2
        seeds[s] = {"all": short(cs), "moved": short(paired_err(e[ka], e[kb], season, cl, moved)),
                    "top36": short(paired_err(e[ka], e[kb], season, cl, ok & top)),
                    "changed": short(paired_err(e[ka], e[kb], season, cl, changed)),
                    "pick": pick(A1, na, FA["served"], FB["served"], ok & top, rng),
                    "path_rule_alone": P.verdict(cs["per"], subset={k: paired_err(e[ka], e[kb], season, cl, moved)[k]
                                                                     for k in ("gain", "se", "z", "n")},
                                                 sound=SOUND)["path"]}
    cn = paired_err(e["a1"], e["a2"], season, cl, ok)
    noise = {"all": short(cn), "top36": short(paired_err(e["a1"], e["a2"], season, cl, ok & top)),
             "pick": pick(A1, na, A1["served"], A2["served"], ok & top, rng)}
    base = R.paired(y, A1["M"].champ, B1["M"].champ, season, cl, ok)
    base_ch = R.paired(y, A1["M"].champ, B1["M"].champ, season, cl, changed)
    # the adopt rule, line by line
    rule = [
        ("protocol.verdict returns a path", bool(vd["path"]), vd["path"] or "; ".join(vd["reasons"] or vd["small_win"])),
        ("seed 1 alone pooled z >= -1", seeds["1"]["all"]["z"] >= -1, f"{seeds['1']['all']['z']:+.2f}"),
        ("seed 2 alone pooled z >= -1", seeds["2"]["all"]["z"] >= -1, f"{seeds['2']['all']['z']:+.2f}"),
        ("top 36 (seed mean) z >= -1", tp["z"] >= -1, f"{tp['z']:+.2f}"),
        ("rows F* changes z >= -1", ch["z"] >= -1, f"{ch['z']:+.2f}"),
        ("close-pair pick-right not lower by more than 1 SE", pk["close"]["delta"] >= -pk["close"]["se"],
         f"{100 * pk['close']['delta']:+.2f} points (SE {100 * pk['close']['se']:.2f})"),
        ("fewer than two seasons below z -2 (seed mean)", len(c["below_m2"]) < 2, str(c["below_m2"] or "none")),
    ]
    met = all(r[1] for r in rule)
    call = ("adopt (behind the OFF switch)" if met and not c["below_m2"] else
            f"adopt with a season guard on {c['below_m2'][0]}" if met else "not adopted")
    one_seed_low = sorted({int(s) for k in ("1", "2") for s, v in seeds[k]["all"]["seasons"].items() if v[1] < -2})
    res.update(primary=short(c), moved=short(sub), top36=short(tp), changed=short(ch), pick=pk,
               verdict={"path": vd["path"], "path_rule_alone": vd_rule["path"], "registry": vd.get("registry"),
                        "reasons": vd["reasons"], "two_se": vd["two_se"], "small_win": vd["small_win"],
                        "watch": vd["watch"], "season_check": block, "expected_realised": vd.get("expected_realised")},
               pick_seed_mean_number=pk_mean_number, adopt_rule=[[a, bool(b), x] for a, b, x in rule], call=call, seasons_below_m2_one_seed=one_seed_low,
               seeds=seeds, noise=noise,
               base_member={"all": [base["pct"], base["z"], base["n"]],
                            "changed": None if base_ch is None else [base_ch["pct"], base_ch["z"], base_ch["n"]]},
               moves={"mean_abs": float(np.nanmean(np.abs(nb - na)[ok])), "largest": float(np.nanmax(np.abs(nb - na)[ok])),
                      "rows_0.5": int((np.abs(nb - na)[ok] >= 0.5).sum()),
                      "mean_abs_changed": float(np.nanmean(np.abs(nb - na)[changed]))})
    if SWITCH_ON:
        by = {}
        for s in R.TARGETS:
            m = ok & top & (season == s)
            if m.any():
                by[str(int(s))] = pick_seeds(A1, m, ((A1["served"], B1["served"]), (A2["served"], B2["served"])), rng)
        res["pick_by_season"] = by
        res["ship"] = ship_rule(vd)
        res["control"] = control(off1, off2)
    show(res)
    if record and SWITCH_ON:
        reg.record(IDEA, PRIMARY, {k: res[k] for k in ("rows", "last_week", "primary", "moved", "top36", "changed",
                                                       "pick", "pick_seed_mean_number", "verdict", "ship", "control",
                                                       "seasons_below_m2_one_seed", "moves")})
        for s in ("1", "2"):
            reg.record(IDEA, NAMES["seed" + s], seeds[s])
        reg.record(IDEA, NAMES["noise"], noise)
        reg.record(IDEA, NAMES["top36"], {"top_rows": res["top_rows"], "seed_mean": short(tp),
                                          "seed1": seeds["1"]["top36"], "seed2": seeds["2"]["top36"]})
        reg.record(IDEA, NAMES["changed"], {"changed_rows": res["changed_rows"], "seed_mean": short(ch),
                                            "moved_rows": res["moved_rows"], "moved": short(sub),
                                            "base_member": res["base_member"], "moves": res["moves"]})
        reg.record(IDEA, NAMES["pairs"], {"pooled": pk, "by_season": by})
    elif record:
        reg.record(IDEA, PRIMARY, {k: res[k] for k in ("rows", "last_week", "primary", "moved", "top36", "changed",
                                                       "pick", "pick_seed_mean_number", "verdict", "adopt_rule", "call",
                                                       "seasons_below_m2_one_seed")})
        for s in ("1", "2"):
            reg.record(IDEA, f"served_seed{s}", seeds[s])
        reg.record(IDEA, "served_noise_s1_s2", noise)
        reg.record(IDEA, "served_changed_rows", {"changed_rows": res["changed_rows"], "seed_mean": short(ch),
                                                 "top36": short(tp), "base_member": res["base_member"],
                                                 "moves": res["moves"]})
    return res


def control(off1, off2):
    """The no-change control: OFF's two seeds read again from their files as if they were the change, through the same
    frame, seed mean and paired comparison. Must score exactly 0."""
    Fs = [R.frame("WR", Path(d) / "mat", Path(d) / "wf") for d in (off1, off2, off1, off2)]
    A1, A2, B1, B2 = Fs
    ok = A1["ok"] & A2["ok"]
    y = A1["y"]
    ea = (np.abs(A1["served"] - y) + np.abs(A2["served"] - y)) / 2
    eb = (np.abs(B1["served"] - y) + np.abs(B2["served"] - y)) / 2
    c = paired_err(ea, eb, A1["season"], A1["cl"], ok)
    out = {"gain": c["gain"], "se": c["se"], "rows": c["n"],
           "largest_number_difference": float(np.nanmax(np.abs((B1["served"] + B2["served"]) - (A1["served"] + A2["served"]))[ok]) / 2),
           "exactly_zero": bool(c["gain"] == 0.0 and c["se"] == 0.0)}
    assert out["exactly_zero"] and out["largest_number_difference"] == 0.0, f"the control does not score 0: {out}"
    return out


def ship_rule(vd):
    """The switch-on check's registered ship rule, read from protocol.verdict (its season_guard state, RULE
    season-guard-r3-2026-12-25): a path and no season below z -2 = SHIP; a path with exactly one = SHIP WITH A GUARD
    (verdict's guard); otherwise STOP."""
    state = vd.get("season_guard")
    if vd.get("path") and state == "none":
        call = "SHIP"
    elif vd.get("path") and state == "guard" and vd.get("guard"):
        call = "SHIP WITH A GUARD"
    else:
        call = "STOP"
    return {"call": call, "rule": P.RULE, "path": vd.get("path"), "verdict": vd.get("verdict"), "season_guard": state,
            "guard": vd.get("guard"), "registry": vd.get("registry"),
            "why_stop": None if call != "STOP" else (vd.get("registry") or "; ".join(vd.get("reasons") or []) or state)}


def show(r):
    print(f"WR served, rows {r['rows']} to {r['last_week']}; vol moved 0.05+ {r['moved_rows']}; changed {r['changed_rows']}; top-36 rows {r['top_rows']}")
    for nm, c in (("PRIMARY seed mean", r["primary"]), ("seed 1", r["seeds"]["1"]["all"]), ("seed 2", r["seeds"]["2"]["all"]),
                  ("noise OFF s1 -> s2", r["noise"]["all"])):
        print(f"  {nm}: MAE {c['mae'][0]:.4f} -> {c['mae'][1]:.4f}, {100 * c['pct']:+.3f}% (z {c['z']:+.2f}); won/tied {c['won']}/6; "
              + " ".join(f"{s} {100 * v[0]:+.3f}% (z {v[1]:+.2f})" for s, v in c["seasons"].items()))
    for nm in ("moved", "top36", "changed"):
        c = r[nm]
        print(f"  {nm}: {100 * c['pct']:+.3f}% (z {c['z']:+.2f}, n {c['n']})")
    for nm, pk in (("seed mean of the seeds' readings (registered)", r["pick"]), ("seed-mean number", r["pick_seed_mean_number"]),
                   ("seed 1", r["seeds"]["1"]["pick"]), ("seed 2", r["seeds"]["2"]["pick"]), ("noise", r["noise"]["pick"])):
        print(f"  pick-right {nm} (control's top 36): all {100 * pk['all']['control']:.2f}% -> {100 * pk['all']['change']:.2f}% "
          f"({pk['all']['pairs']} pairs, SE {100 * pk['all']['se']:.2f}); close {100 * pk['close']['control']:.2f}% -> "
          f"{100 * pk['close']['change']:.2f}% ({pk['close']['pairs']} pairs, SE {100 * pk['close']['se']:.2f})")
    print(f"  verdict: {r['verdict']['path']} (rule alone {r['verdict']['path_rule_alone']}); season_check {r['verdict']['season_check'] or 'none'}")
    for a, b, x in r["adopt_rule"]:
        print(f"    [{'x' if b else ' '}] {a}: {x}")
    print(f"  CALL: {r['call']}; one-seed seasons below -2: {r['seasons_below_m2_one_seed'] or 'none'}")
    print(json.dumps({k: r[k] for k in ("base_member", "moves")}))
    if "ship" in r:
        print(f"  control (OFF v OFF): {json.dumps(r['control'])}")
        for s, pk in r["pick_by_season"].items():
            print(f"  close pairs {s}: {100 * pk['close']['control']:.2f}% -> {100 * pk['close']['change']:.2f}%, "
                  f"{100 * pk['close']['delta']:+.2f} points (SE {100 * pk['close']['se']:.2f}; {pk['close']['pairs']} pairs); "
                  f"all {100 * pk['all']['delta']:+.2f} (SE {100 * pk['all']['se']:.2f})")
        print(f"  SHIP RULE ({r['ship']['rule']}): {r['ship']['call']}; path {r['ship']['path']}; season guard state "
              f"{r['ship']['season_guard']}; guard {r['ship']['guard']}")


def untouched(off_mat, on_mat, record=False):
    out = {}
    for pos in ("TE", "RB"):
        a = np.load(Path(off_mat) / f"mat_{pos}.npz", allow_pickle=True)
        b = np.load(Path(on_mat) / f"mat_{pos}.npz", allow_pickle=True)
        d = {"keys_a": sorted(a.files) == sorted(b.files)}
        mx = 0.0
        diff = []
        for k in a.files:
            x, z = a[k], b[k]
            if x.shape != z.shape:
                diff.append(f"{k} shape")
                continue
            if x.dtype.kind in "fc":
                m = float(np.nanmax(np.abs(x - z))) if x.size else 0.0
                if not np.array_equal(np.isnan(x), np.isnan(z)):
                    diff.append(f"{k} nan pattern")
                mx = max(mx, m)
                if m > 0:
                    diff.append(f"{k} {m:.3g}")
            elif not np.array_equal(x, z):
                diff.append(f"{k} differs")
        d.update(max_abs_diff=mx, differing=diff)
        d["blend_inputs_identical"] = all(np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind in "fc")
                                          for k in ("X", "L", "legacy", "champ", "champ_4w", "bm_champ", "y"))
        out[pos] = d
    out["note"] = ("TE and RB Blend inputs (X, L, legacy, the Base model's numbers, labels) are identical in ON and OFF, "
                   "so their walk-forward refits are the same by construction and were not rerun in ON; only `matrix` "
                   "(matrix.py's decision-matrix number, a benchmark the Blend does not read) moves, because matrix.py "
                   "fits its weights on every position's rows. Rows: every TE/RB matrix row 2020-26 and pack row is "
                   "OFF's (rows.py: rows_changed_outside_pack_pos 0 in every season).")
    out["pass"] = all(out[p]["blend_inputs_identical"] for p in ("TE", "RB"))
    print(json.dumps(out, indent=1))
    if record:
        P.Registry(REG).record(IDEA, NAMES["untouched"], out)
    return out


def named(off1, off2, on1, on2, rows_off, rows_on, record=False):
    """named_latest_week: the last week both arms hold, the control's top 36 WR (seed-mean served number): served
    number and expected targets (matrix rows' exp_targets), OFF against ON, and the order."""
    Fs = [R.frame("WR", Path(d) / "mat", Path(d) / "wf") for d in (off1, off2, on1, on2)]
    A1, A2, B1, B2 = Fs
    ok = A1["ok"] & A2["ok"] & B1["ok"] & B2["ok"]
    q = int(A1["sw"][ok].max())
    s, w = q // 100, q % 100
    na, nb = (A1["served"] + A2["served"]) / 2, (B1["served"] + B2["served"]) / 2
    m = np.where(ok & (A1["sw"] == q))[0]
    o = m[np.argsort(-na[m], kind="stable")][:TOPN]
    ob = list(m[np.argsort(-nb[m], kind="stable")])
    ro = {str(r.get("gsis")): r for r in json.load(open(Path(rows_off) / f"matrix_rows_{s}_{w:02d}.json")) if r.get("gsis")}
    rn = {str(r.get("gsis")): r for r in json.load(open(Path(rows_on) / f"matrix_rows_{s}_{w:02d}.json")) if r.get("gsis")}
    out = []
    for rank, i in enumerate(o, 1):
        g = str(A1["M"].pid[i])
        a, b = ro.get(g, {}), rn.get(g, {})
        out.append({"name": a.get("name", g), "team": a.get("team"), "rank_off": rank, "rank_on": ob.index(i) + 1,
                    "off": round(float(na[i]), 2), "on": round(float(nb[i]), 2), "scored": round(float(A1["y"][i]), 1),
                    "xt_off": a.get("exp_targets"), "xt_on": b.get("exp_targets")})
    d = np.array([x["on"] - x["off"] for x in out])
    dt = np.array([(x["xt_on"] or 0) - (x["xt_off"] or 0) for x in out])
    summ = {"week": f"{s} W{w}", "mean_abs_move": float(np.abs(d).mean()), "moved_0.3": int((np.abs(d) >= 0.3).sum()),
            "moved_0.5": int((np.abs(d) >= 0.5).sum()), "mean_abs_targets": float(np.abs(dt).mean()),
            "targets_0.5": int((np.abs(dt) >= 0.5).sum()),
            "rank_changes": sum(1 for x in out if x["rank_on"] != x["rank_off"]),
            "left_top36": [x["name"] for x in out if x["rank_on"] > TOPN],
            "mae_top36": [float(np.abs(na[o] - A1["y"][o]).mean()), float(np.abs(nb[o] - A1["y"][o]).mean())]}
    print(json.dumps(summ))
    for x in sorted(out, key=lambda x: -abs(x["on"] - x["off"])):
        print(f"  {x['rank_off']:>2}->{x['rank_on']:<2} {x['name']} ({x['team']}): {x['off']:.2f} -> {x['on']:.2f} "
              f"({x['on'] - x['off']:+.2f}); targets {x['xt_off']} -> {x['xt_on']}; scored {x['scored']}")
    if record:
        P.Registry(REG).record(IDEA, "named_latest_week", {"summary": summ, "rows": out})
    return summ, out


TOP_BY_POS = {"WR": 36, "RB": 24, "TE": 12}


def seeds_run(pos, offs, ons, variant=None, record=False, guard=False):
    """Step 3 of the calib-season switch-on (reports/calib_season_on.md; registry calib_season_on_20261227, idea
    ridge_wr_qbk_v22): any position, N seeds a side (owner, 27 Dec 2026: three seeds by default). offs, ons: one dir a
    seed, each holding mat/ and wf/ (<pos>.json.gz). The seed mean of each row's absolute error, ON minus OFF, on
    identical graded rows 2021 to the last week both arms hold (paired_err: SE by team-game, six seasons equal);
    subset = rows whose Base member (champ) moved 0.05+; pick-right on the control's top N a week (WR 36, RB 24,
    TE 12), close = within 3 points, the seed mean of the seeds' readings. The registered ship rule with the seed
    clause: a season blocks only if below z -2 on the seed mean and on every seed alone."""
    Fs = [R.frame(pos, Path(d) / "mat", Path(d) / "wf") for d in list(offs) + list(ons)]
    for F in Fs[1:]:
        assert list(F["key"]) == list(Fs[0]["key"]), "the frames hold different rows"
        assert np.allclose(F["y"], Fs[0]["y"], equal_nan=True)
    k = len(offs)
    A, B = Fs[:k], Fs[k:]
    ok = np.logical_and.reduce([F["ok"] for F in Fs])
    y, season, cl = A[0]["y"], A[0]["season"], A[0]["cl"]
    ea = np.mean([np.abs(F["served"] - y) for F in A], axis=0)
    eb = np.mean([np.abs(F["served"] - y) for F in B], axis=0)
    na, nb = np.mean([F["served"] for F in A], axis=0), np.mean([F["served"] for F in B], axis=0)
    dch = np.nan_to_num(np.abs(B[0]["M"].champ - A[0]["M"].champ), nan=0.0)
    moved, changed = ok & (dch >= 0.05), ok & (np.abs(nb - na) > 1e-9)
    top_n = TOP_BY_POS[pos]
    global TOPN
    TOPN = top_n
    top = top_mask(A[0], na, ok)
    last = int((A[0]["sw"][ok]).max())
    rng = np.random.default_rng(20261227)
    c = paired_err(ea, eb, season, cl, ok)
    sub = paired_err(ea, eb, season, cl, moved)
    tp = paired_err(ea, eb, season, cl, ok & top)
    pairs = [(a["served"], b["served"]) for a, b in zip(A, B)]
    pk = pick_seeds(A[0], ok & top, pairs, rng)
    by = {str(int(s)): pick_seeds(A[0], ok & top & (season == s), pairs, rng) for s in R.TARGETS if (ok & top & (season == s)).any()}
    reg = P.Registry(REG)
    subset = {"gain": sub["gain"], "se": sub["se"], "z": sub["z"], "n": sub["n"]} if sub else None
    entry = reg.entry(IDEA, variant) if variant else None
    vd = P.verdict(c["per"], subset=subset, sound=SOUND, registry_entry=entry)
    block = P.season_check(c["per"])
    seeds = {}
    for i, (a, b) in enumerate(zip(A, B), 1):
        cs = paired_err(np.abs(a["served"] - y), np.abs(b["served"] - y), season, cl, ok)
        seeds[str(i)] = {"all": short(cs), "pick": pick(A[0], na, a["served"], b["served"], ok & top, rng)}
    noise = {}
    for i in range(1, k):
        cn = paired_err(np.abs(A[0]["served"] - y), np.abs(A[i]["served"] - y), season, cl, ok)
        noise[f"s1_s{i + 1}"] = {"all": short(cn), "pick": pick(A[0], na, A[0]["served"], A[i]["served"], ok & top, rng)}
    base = R.paired(y, A[0]["M"].champ, B[0]["M"].champ, season, cl, ok)
    low_mean = [int(s) for s in c["below_m2"]]
    blocking = [s for s in low_mean if all(seeds[x]["all"]["seasons"].get(str(s), [0, 0])[1] < -2 for x in seeds)]
    if not vd["path"]:
        call = "STOP: no path"
    elif pk["close"]["delta"] / max(pk["close"]["se"], 1e-12) < -2:
        call = "STOP: pooled close-pair pick-right z below -2"
    elif len(blocking) >= 2:
        call = f"STOP: seasons {blocking} below z -2 on the seed mean and every seed"
    elif len(blocking) == 1:
        call = f"SHIP WITH A GUARD on {blocking[0]}"
    else:
        call = "SHIP"
    res = {"pos": pos, "seeds_a_side": k, "rows": int(ok.sum()), "last_week": f"{last // 100} W{last % 100}",
           "moved_rows": int(moved.sum()), "changed_rows": int(changed.sum()), "top_n": top_n, "top_rows": int((ok & top).sum()),
           "primary": short(c), "moved": short(sub), "top": short(tp), "pick": pk, "pick_by_season": by,
           "verdict": {"path": vd["path"], "registry": vd.get("registry"), "reasons": vd["reasons"], "two_se": vd["two_se"],
                       "small_win": vd["small_win"], "watch": vd["watch"], "season_check": block,
                       "season_guard": vd.get("season_guard"), "expected_realised": vd.get("expected_realised")},
           "seasons_below_m2_seed_mean": low_mean, "seasons_blocking_all_seeds": blocking, "call": call,
           "seeds": seeds, "noise": noise,
           "base_member": None if base is None else [base["pct"], base["z"], base["n"]],
           "moves": {"mean_abs": float(np.nanmean(np.abs(nb - na)[ok])), "largest": float(np.nanmax(np.abs(nb - na)[ok])),
                     "rows_0.5": int((np.abs(nb - na)[ok] >= 0.5).sum())}}
    print(f"{pos} served, {k} seeds a side, rows {res['rows']} to {res['last_week']}; Base moved 0.05+ {res['moved_rows']}; top-{top_n} rows {res['top_rows']}")
    for nm, cc in [("SEED MEAN", res["primary"])] + [(f"seed {x}", seeds[x]["all"]) for x in seeds] + [(f"noise {x}", v["all"]) for x, v in noise.items()]:
        print(f"  {nm}: MAE {cc['mae'][0]:.4f} -> {cc['mae'][1]:.4f}, {100 * cc['pct']:+.3f}% (z {cc['z']:+.2f}); won/tied {cc['won']}/6; "
              + " ".join(f"{s} {100 * v[0]:+.3f}% (z {v[1]:+.2f})" for s, v in cc["seasons"].items()))
    print(f"  Base moved: {cell(sub)}; top {top_n}: {cell(tp)}; Base member alone {None if base is None else f'{100 * base['pct']:+.3f}% (z {base['z']:+.2f})'}")
    for nm, p in [("pooled", pk)] + list(by.items()):
        print(f"  pick-right {nm}: close {100 * p['close']['control']:.2f}% -> {100 * p['close']['change']:.2f}% "
              f"({100 * p['close']['delta']:+.2f} points, SE {100 * p['close']['se']:.2f}; {p['close']['pairs']} pairs); "
              f"all {100 * p['all']['delta']:+.2f} (SE {100 * p['all']['se']:.2f})")
    print(f"  verdict: {vd['path']}; season_check {block}; blocking on every seed: {blocking or 'none'}; CALL: {call}")
    if record and variant:
        reg.record(IDEA, variant, res)
    return res


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--record"]
    if a[0] == "control":
        print(json.dumps(control(a[1], a[2])))
    elif a[0] == "run":
        run(*a[1:5], record="--record" in sys.argv)
    elif a[0] == "untouched":
        untouched(a[1], a[2], record="--record" in sys.argv)
    elif a[0] == "named":
        named(*a[1:7], record="--record" in sys.argv)
    elif a[0] == "seeds":    # seeds POS OFF1,OFF2,... ON1,ON2,... [VARIANT] [--record]
        r = seeds_run(a[1], a[2].split(","), a[3].split(","), a[4] if len(a) > 4 else None, record="--record" in sys.argv)
        print(json.dumps({k: r[k] for k in ("pos", "rows", "last_week", "call", "base_member", "moves")}))
