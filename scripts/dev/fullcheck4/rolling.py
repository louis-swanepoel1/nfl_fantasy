"""Full check after 4 graded weeks (2026 Week 16), rolling origin (offline research; numpy).

    python scripts/dev/fullcheck4/rolling.py a      # the median fit (the pre-registered primary) from raw
    python scripts/dev/fullcheck4/rolling.py b      # the TE blend from the training job's walk-forward store

Registry reports/registry/full_check_2026_wk16.jsonl, idea full_check_2026_wk16 (registered before any
score). Writes reports/full_check_2026_wk16_rolling.json. Changes nothing live.

Part A reuses scripts/research_full_checks.py (score) and scripts/research_median_round2.py (the "as
wired" against fit_mode mean_shift comparison): rows are rebuilt from raw now (the training packs and
this season's matrix rows through Week 16, own_model.add_fields on every week, as
own_model_eval.augmented_rows does today, into the private .cache/fullcheck4/rows.json.gz; never the
shared own_model_rows cache or the 3 Dec full_checks_rows file). calibrate.LAST_WEEK still says 12 for
2026, so it is set to 16 in this process only (as qb_change_eval does). Deterministic: no tree or
boosted model is refitted, so no seeds.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
SCRIPTS = HERE.parents[2]
sys.path.insert(0, str(SCRIPTS))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as V  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

LAST_GRADED = 16
C.LAST_WEEK[P.CURRENT] = LAST_GRADED          # this process only: 2026 is graded through Week 16
WORK = CACHE / "fullcheck4"
ROWS = WORK / "rows.json.gz"
WALKS = WORK / "walks.npz"
OUT = ROOT / "reports" / "full_check_2026_wk16_rolling.json"
REG = ROOT / "reports" / "registry" / "full_check_2026_wk16.jsonl"
IDEA = "full_check_2026_wk16"
SKILL = ("RB", "WR", "TE")
LATE = (13, 14, 15, 16)
REASON = "we are graded on absolute error, so fit absolute error (owner, 3 Dec 2026; CLAUDE.md)"
ADOPTION = {"family": (0.0037, 3.46), "RB": (0.0042, 1.97), "WR": (0.0023, 1.68), "TE": (0.0069, 2.55)}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------------------
# Rows from raw
# ---------------------------------------------------------------------------
def rebuilt_rows() -> tuple[list[dict], dict]:
    """Rows with every own_model field recomputed now (own_model_eval.augmented_rows' steps, no cache read)."""
    src = hashlib.sha256(b"".join((SCRIPTS / f).read_bytes() for f in ("own_model.py", "news.py", "status.py"))
                         ).hexdigest()[:16]
    if ROWS.exists():
        got = json.loads(gzip.decompress(ROWS.read_bytes()))
        if got["meta"]["src"] == src and got["meta"]["last_week"] == LAST_GRADED:
            return got["rows"], dict(got["meta"], resumed=True)
    import derived_qbstat
    rows = C.load_rows()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    key = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "")   # noqa: E731
    derived_qbstat.overlay(rows, CACHE, key)
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    t = time.time()
    for _, rs in sorted(by_sw.items()):
        OM.add_fields(rs, hist, key)
    weeks26 = sorted({r["week"] for r in rows if r["season"] == P.CURRENT})
    meta = {"src": src, "last_week": LAST_GRADED, "rows": len(rows), "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "seconds": round(time.time() - t), "fields_version": OM.FIELDS_VERSION, "weeks_2026": weeks26,
            "qbstat_stamp": derived_qbstat.stamp(),
            "source": "data/training/rows_2020..2025.json.gz + .cache/matrix_rows_2026_02..16.json; every own_model "
                      "field recomputed by own_model.add_fields from the stat history (history_from_cache)"}
    log(f"rows rebuilt from raw ({meta['seconds']}s), {len(rows)} rows, 2026 weeks {weeks26[0]}-{weeks26[-1]}")
    ROWS.write_bytes(gzip.compress(json.dumps({"meta": meta, "rows": rows}).encode(), 5))
    return rows, meta


def rows_vs_shared_cache(rows) -> dict:
    """How the rebuilt rows differ from the shared quick-check cache on the rows both hold (report only)."""
    p = CACHE / "own_model_rows.json.gz"
    if not p.exists():
        return {"cached": False}
    old = json.loads(gzip.decompress(p.read_bytes()))["rows"]
    k = lambda r: (r["season"], r["week"], r.get("sleeper_id") or r.get("gsis") or r.get("name"), r.get("pos"))  # noqa: E731
    om = {k(r): r for r in old}
    diff, both = defaultdict(int), 0
    for r in rows:
        o = om.get(k(r))
        if o is None:
            continue
        both += 1
        for f in OM.NEW_FIELDS:
            x, y = o.get(f), r.get(f)
            if x == y:
                continue
            try:
                if x is not None and y is not None and abs(float(x) - float(y)) <= 1e-9:
                    continue
            except (TypeError, ValueError):
                pass
            diff[f] += 1
    return {"cached": True, "n_cached": len(old), "n_rebuilt": len(rows), "rows_in_both": both,
            "fields_differing": dict(sorted(diff.items(), key=lambda kv: -kv[1])[:12])}


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------
def cmp_brief(d):
    return {k: d.get(k) for k in ("n", "mae_a", "mae_b", "gain", "se", "z", "pct")}


def season_table(D, a, b, mask):
    """{seasons, pooled} of b against a on mask (+ = b better), seasons equal."""
    m = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(a) & ~np.isnan(b) & mask
    per = C.by_season(D, a, b, m, E.TARGETS)
    per = {Y: d for Y, d in per.items() if d.get("n")}
    return {"seasons": {int(Y): cmp_brief(d) for Y, d in per.items()}, "pooled": P.pooled(per), "_raw": per}


def top_mask(D, num, mask, n):
    """The top n a week at each position by `num` (rows of mask)."""
    out = np.zeros(D.n, bool)
    groups = defaultdict(list)
    for i in np.where(mask & ~np.isnan(num))[0]:
        groups[(int(D.season[i]), int(D.week[i]), str(D.pos[i]))].append(i)
    for idx in groups.values():
        idx = sorted(idx, key=lambda i: -num[i])[:n]
        out[idx] = True
    return out


def pick_right(D, a, b, mask):
    """Pick-right (scripts/pairwise.py; pairs within a season-week-position): arm b and arm a on b's close
    pairs, and each arm on its own close pairs."""
    idx = np.where(mask & ~np.isnan(a) & ~np.isnan(b))[0]
    g = [(int(D.season[i]), int(D.week[i]), str(D.pos[i])) for i in idx]
    rb = PW.hit_rate([(k, float(b[i]), float(D.actual[i]), float(a[i])) for k, i in zip(g, idx)], other=True)
    ra = PW.hit_rate([(k, float(a[i]), float(D.actual[i])) for k, i in zip(g, idx)])
    r = lambda x: None if x is None else round(x, 4)   # noqa: E731
    return {"pairs": rb["pairs"], "b_all": r(rb["hit"]), "a_all": r(rb["other_hit"]),
            "close_pairs_by_b": rb["close_pairs"], "b_close": r(rb["close_hit"]), "a_on_b_close": r(rb["close_other_hit"]),
            "close_pairs_by_a": ra["close_pairs"], "a_close_own": r(ra["close_hit"])}


def family_word(pooled_z, blocks, holds):
    """2-SE / small-win evidence (the registered words)."""
    if pooled_z is None:
        return "not computed"
    if pooled_z < -1 or len(blocks) >= 2:
        return "REVERSED"
    if pooled_z < 1 or len(blocks) == 1:
        return "WEAKENED"
    return "HOLDS" if holds else "WEAKENED"


def sound_word(pooled_z, targeted: dict, blocks):
    """Sound-path adoptions (the registered words). targeted: {view: z} (None z = no rows, not judged)."""
    tz = [z for z in targeted.values() if z is not None]
    if pooled_z is None:
        return "not computed"
    if pooled_z < -2 or len(blocks) >= 2:
        return "REVERSED"
    if pooled_z < -1 or any(z < -1 for z in tz) or len(blocks) == 1:
        return "WEAKENED"
    return "HOLDS"


def verdict_brief(v):
    return {k: v.get(k) for k in ("adopt", "verdict", "path", "two_se", "small_win", "watch", "wins_or_ties",
                                  "expected_realised", "guard", "reasons") if k in v}


def full_score(D, a, b, mask, ev, items_fn, pos_label, targeted_names=None, tops=(12, 24, 36), sound_reason=None,
               top_num=None):
    """Everything registered for one comparison of b against a on `mask` (+ = b better). top_num: the number
    the weekly top n is ranked by (default: the average of the two arms)."""
    tab = season_table(D, a, b, mask)
    per = tab.pop("_raw")
    blocks = P.season_check(per)
    holds = P.still_holds(per)
    scored = D.graded & np.isin(D.season, E.TARGETS) & mask
    events = {k: cmp_brief(C.compare(D, a, b, scored & m)) for k, m in ev.items()}
    events_by_season = {k: {int(Y): d.get("z") for Y, d in C.by_season(D, a, b, scored & m, E.TARGETS).items() if d.get("n")}
                        for k, m in ev.items()}
    won = sum(1 for d in per.values() if (d.get("gain") or 0) > 0)
    wt = sum(1 for d in per.values() if P.wins_or_ties(d))
    late = scored & np.isin(D.week, LATE)
    late_tab = season_table(D, a, b, mask & np.isin(D.week, LATE))
    late_raw = late_tab.pop("_raw")
    prior = {Y: d for Y, d in per.items() if Y < P.CURRENT}
    late_prior = {Y: d for Y, d in late_raw.items() if Y < P.CURRENT}
    avg = (a + b) / 2.0 if top_num is None else top_num
    top = {}
    for n in tops:
        tm = top_mask(D, avg, scored, n)
        t = season_table(D, a, b, mask & tm)
        raw = t.pop("_raw")
        top[f"top{n}"] = {"pooled": t["pooled"], "season_z": {int(Y): d.get("z") for Y, d in raw.items()},
                          "pick_right": pick_right(D, a, b, scored & tm)}
    targeted = {f"event:{k}": d.get("z") for k, d in events.items() if d.get("n")}
    worst = min(targeted.items(), key=lambda kv: kv[1] if kv[1] is not None else 99) if targeted else (None, None)
    subset = events.get(worst[0].split(":", 1)[1]) if worst[0] else None
    v_plain = P.verdict(per, None, None)
    v_sound = P.verdict(per, subset, sound_reason) if sound_reason else None
    ps = V.player_season_view(items_fn(), "a", "b")
    out = {"rows": int((scored & ~np.isnan(a) & ~np.isnan(b)).sum()),
           "rows_changed": int((scored & (np.abs(np.nan_to_num(a) - np.nan_to_num(b)) > 1e-9)).sum()),
           "pooled": tab["pooled"], "seasons": tab["seasons"], "seasons_won": won, "seasons_won_or_tied": wt,
           "season_check_clearly_worse": blocks, "still_holds": bool(holds),
           "pick_right": pick_right(D, a, b, scored),
           "pick_right_by_season": {int(Y): pick_right(D, a, b, scored & (D.season == Y)) for Y in E.TARGETS},
           "top": top,
           "weeks_13_16": {"2026": late_tab["seasons"].get(P.CURRENT), "2021_25_pooled": P.pooled(late_prior),
                           "2021_25_by_season_z": {int(Y): d.get("z") for Y, d in late_prior.items()},
                           "2021_25_all_weeks_pooled": P.pooled(prior), "2026_all_weeks": tab["seasons"].get(P.CURRENT),
                           "note": "2026 Weeks 13-16 beside 2021-25; four weeks alone decide nothing"},
           "events": events, "events_by_season_z": events_by_season,
           "player_season": {"player_seasons": ps.get("player_seasons"),
                             **{side: {k: ps[side].get(k) for k in ("late_gain", "late_se", "late_z", "a", "b")}
                                for side in ("over", "under")}},
           "protocol_verdict_no_reason": verdict_brief(v_plain),
           "protocol_verdict_sound": verdict_brief(v_sound) if v_sound else None,
           "targeted_z": targeted, "worst_targeted": list(worst)}
    z = tab["pooled"]["z"]
    out["word_2se_small_win"] = family_word(z, blocks, holds)
    out["word_sound_path"] = sound_word(z, targeted, blocks)
    return out


def line(name, s, word_key):
    p = s["pooled"]
    ss = " ".join(f"{Y % 100}:{100 * (d['pct'] or 0):+.2f}%(z {d['z']})" for Y, d in s["seasons"].items())
    return (f"{name}: {100 * (p['pct'] or 0):+.3f}% z {p['z']} (MAE {p['mae_a']} -> {p['mae_b']}, n {p['n']}), won "
            f"{s['seasons_won']}/{len(s['seasons'])}, {s[word_key]}, still_holds {s['still_holds']} | {ss}")


def save(key, val):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    res[key] = E._clean(val)
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")


# ---------------------------------------------------------------------------
# Part A: the median fit
# ---------------------------------------------------------------------------
def part_a():
    WORK.mkdir(parents=True, exist_ok=True)
    reg = P.Registry(REG)
    assert reg.entry(IDEA, "median_fit_family")["primary"] is True
    rows, meta = rebuilt_rows()
    E.augmented_rows = lambda log=print: rows       # the Lab reads the rebuilt rows, never the shared cache
    import own_model_exp2 as X2
    import research_full_checks as FC
    t0 = time.time()
    lab = X2.Lab(lambda *x: None)
    D, cols, base = lab.D, lab.cols, lab.R.base
    log(f"champion walked ({time.time() - t0:.0f}s), {D.n} rows; FIT_MODE {OM.FIT_MODE}; CALIB_MODE {OM.CALIB_MODE}")
    sig = f"{meta['src']}|{D.n}|{LAST_GRADED}"
    got = np.load(WALKS, allow_pickle=False) if WALKS.exists() else None
    if got is not None and str(got["sig"]) == sig:
        again, old, mean = got["again"], got["old"], got["mean"]
        log("second walk, mean_shift walk and mean walk read from", WALKS)
    else:
        again = E.walk(D, cols, lambda p: OM.FEATURES[p])
        log(f"second walk ({time.time() - t0:.0f}s)")
        old = E.walk(D, cols, lambda p: OM.FEATURES[p], opts={"fit_mode": "mean_shift"})
        log(f"mean_shift walk ({time.time() - t0:.0f}s)")
        mean = E.walk(D, cols, lambda p: OM.FEATURES[p], calib=False, positions=SKILL)
        log(f"mean walk ({time.time() - t0:.0f}s)")
        np.savez(WALKS, sig=sig, base=base, again=again, old=old, mean=mean)
    same = lambda x, y: bool(np.array_equal(np.nan_to_num(x, nan=-9e9), np.nan_to_num(y, nan=-9e9)))  # noqa: E731
    ctl = E.by_pos_season(D, base, base.copy(), positions=OM.POSITIONS)
    control = {"gain_by_position": {p: ctl[p]["pooled"].get("gain") for p in OM.POSITIONS + ("ALL",)},
               "zero_exactly": all((ctl[p]["pooled"].get("gain") or 0) == 0 and not (ctl[p]["pooled"].get("z") or 0)
                                   for p in OM.POSITIONS + ("ALL",)),
               "second_walk_identical": same(again, base),
               "mean_shift_equals_wired_at_QB_K_DEF": same(np.where(np.isin(D.pos, SKILL), 0, old),
                                                           np.where(np.isin(D.pos, SKILL), 0, base)),
               "champion_mae": {p: ctl[p]["pooled"]["mae_a"] for p in OM.POSITIONS},
               "rows": {p: ctl[p]["pooled"]["n"] for p in OM.POSITIONS}}
    log("control:", json.dumps(control))
    assert control["zero_exactly"] and control["second_walk_identical"], "control failed: stop"
    graded26 = D.graded & (D.season == P.CURRENT)
    setup = {"rows_from_raw": meta, "rows_vs_shared_cache": rows_vs_shared_cache(rows),
             "fit_mode": dict(OM.FIT_MODE), "calib_mode": OM.CALIB_MODE, "fields_version": OM.FIELDS_VERSION,
             "needs_inputs_in_features": {p: [n for n in OM.FEATURES[p] if n in OM.NEEDS] for p in SKILL},
             "seasons": list(E.TARGETS), "weeks_2026_graded": sorted({int(w) for w in D.week[graded26]}),
             "pooling": P.POOLING, "rule": P.RULE, "seeds": "none (deterministic ridge and LAD fits; no tree or boosted refit)",
             "calibrate_LAST_WEEK": "set to 16 for 2026 in this process only (the file still says 12)",
             "top_n_rule": "top n a week at each position by the average of the two arms' numbers (neutral to both)",
             "arms": "a = the same walk with fit_mode mean_shift at every position; b = own_model as wired; + = b (median fit) better",
             "control": control}
    save("setup", setup)

    skill = np.isin(D.pos, SKILL)
    res = {}
    items = lambda pos: (lambda: lab.items({"a": old, "b": base}, pos=pos))   # noqa: E731
    fam = full_score(D, old, base, skill, lab.ev, items(SKILL), "RB+WR+TE")
    fam["verdict_word"] = fam["word_2se_small_win"]
    fam["adoption_reference"] = {"pct": ADOPTION["family"][0], "z": ADOPTION["family"][1], "seasons_won": 6}
    fam["control_zero_exactly"] = control["zero_exactly"]
    fam["second_walk_identical"] = control["second_walk_identical"]
    fam["rows_from_raw"] = True
    res["median_fit_family"] = fam
    log(line("PRIMARY median_fit_family", fam, "verdict_word"))
    for pos in SKILL:
        s = full_score(D, old, base, D.pos == pos, lab.ev, items((pos,)), pos, sound_reason=REASON)
        s["verdict_word"] = s["word_sound_path"]
        s["adoption_reference"] = {"pct": ADOPTION[pos][0], "z": ADOPTION[pos][1]}
        fc = FC.score(lab, old, base, pos)     # the 3 Dec scorer on the same arrays (cross-check)
        s["research_full_checks_score"] = {"pooled": fc["pooled"], "verdict": fc["verdict"], "still_holds": fc["still_holds"]}
        assert fc["pooled"]["gain"] == s["pooled"]["gain"] and fc["pooled"]["z"] == s["pooled"]["z"]
        res[f"median_fit_{pos}"] = s
        log(line(f"median_fit_{pos}", s, "verdict_word"), "| targeted", s["targeted_z"])
    res["median_fit_player_season"] = {k: res[k]["player_season"] for k in res}
    # watch rows: the median fit 3+ points under the mean fit (the ridge mean, no shift)
    watch = {"definition": "graded RB/WR/TE rows, 2021-26, where the mean fit (ridge, no shift) minus the median fit "
                           "as wired is 3.0 or more; + = the median fit is closer", "adoption": {"RB": 161, "WR": 92, "TE": 41}}
    scored = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(base) & ~np.isnan(old)
    for pos in SKILL + ("RB+WR+TE",):
        pm = scored & (skill if pos == "RB+WR+TE" else (D.pos == pos))
        far = pm & (mean - base >= 3.0)
        late26 = far & (D.season == P.CURRENT) & np.isin(D.week, LATE)
        watch[pos] = {"rows": int(pm.sum()), "rows_3_under": int(far.sum()), "share": round(float(far.sum() / max(1, pm.sum())), 4),
                      "by_season": {int(Y): {"rows_3_under": int((far & (D.season == Y)).sum()),
                                             "share": round(float((far & (D.season == Y)).sum() / max(1, (pm & (D.season == Y)).sum())), 4),
                                             "median_vs_mean_shift_z": C.compare(D, old, base, far & (D.season == Y)).get("z")}
                                    for Y in E.TARGETS},
                      "median_vs_mean_shift": cmp_brief(C.compare(D, old, base, far)),
                      "median_vs_mean_fit": cmp_brief(C.compare(D, mean, base, far)),
                      "share_scoring_under_median": round(float((D.actual[far] < base[far]).mean()), 3) if far.any() else None,
                      "2026_weeks_13_16": {"rows_3_under": int(late26.sum()),
                                           "median_vs_mean_shift": cmp_brief(C.compare(D, old, base, late26)),
                                           "median_vs_mean_fit": cmp_brief(C.compare(D, mean, base, late26))},
                      "2021_25": {"rows_3_under": int((far & (D.season < P.CURRENT)).sum()),
                                  "median_vs_mean_shift": cmp_brief(C.compare(D, old, base, far & (D.season < P.CURRENT)))}}
        log("watch", pos, json.dumps({k: watch[pos][k] for k in ("rows_3_under", "share", "median_vs_mean_shift", "median_vs_mean_fit")}))
    res["watch_rows_3_under"] = {"rolling": watch}
    save("part_a", res)

    # registry: every scored variant
    file = "reports/full_check_2026_wk16_rolling.json"
    short = lambda s: {"file": file, "pooled": s["pooled"], "seasons": {Y: {"pct": d["pct"], "z": d["z"], "n": d["n"]} for Y, d in s["seasons"].items()},  # noqa: E731
                       "seasons_won": s["seasons_won"], "seasons_won_or_tied": s["seasons_won_or_tied"],
                       "season_check_clearly_worse": s["season_check_clearly_worse"], "still_holds": s["still_holds"],
                       "verdict_word": s["verdict_word"], "targeted_z": s["targeted_z"],
                       "pick_right": s["pick_right"], "weeks_13_16": s["weeks_13_16"],
                       "protocol_verdict_no_reason": s["protocol_verdict_no_reason"], "protocol_verdict_sound": s["protocol_verdict_sound"],
                       "rows_from_raw": True, "control_zero_exactly": control["zero_exactly"],
                       "second_walk_identical": control["second_walk_identical"], "seeds": "none (no tree or boosted refit)"}
    reg.record(IDEA, "median_fit_family", E._clean(short(fam)))
    for pos in SKILL:
        reg.record(IDEA, f"median_fit_{pos}", E._clean(short(res[f"median_fit_{pos}"])))
    reg.record(IDEA, "median_fit_player_season", E._clean(dict(res["median_fit_player_season"], file=file)))
    prev = (reg.entry(IDEA, "watch_rows_3_under") or {}).get("result") or {}
    carry = {k: v for k, v in prev.items() if k != "rolling"}          # Task 1's 'ledger' key is carried forward
    slim = {pos: {k: watch[pos][k] for k in ("rows", "rows_3_under", "share", "median_vs_mean_shift", "median_vs_mean_fit",
                                             "2026_weeks_13_16")} for pos in SKILL + ("RB+WR+TE",)}
    reg.record(IDEA, "watch_rows_3_under", E._clean(dict(carry, rolling=dict(slim, file=file, definition=watch["definition"]))))
    log("part A recorded")


# ---------------------------------------------------------------------------
# Part B: the TE blend from the training job's walk-forward store
# ---------------------------------------------------------------------------
BT = WORK / "bt"          # read-only copies: git show origin/blend-train:<path>
BT_FILES = {"wf/TE.json.gz": "wf_TE.json.gz", "models/blend_TE/export.json": "models_blend_TE_export.json",
            "last_run.json": "last_run.json"}
TE_REASON = "sound-path adoption (owner, 6 Dec 2026: blend on across the board; CLAUDE.md The blend > TE)"


GAPS = [
    "Rows 'from raw' are the training packs (data/training/rows_2020..25) and this season's matrix rows with every "
    "own_model field recomputed now by own_model.add_fields; the packs' own matrix columns were not re-derived from "
    "nflverse files in this check.",
    "calibrate.LAST_WEEK still says 12 for 2026 on main; this check set 16 in its own process. Any other walk that "
    "does not do the same stops at Week 12.",
    "own_model as wired is not rank-free: own_model.NEEDS holds the expert-rank inputs and rows with a usable scrape "
    "run on the model with them (CLAUDE.md's line that NEEDS is empty is out of date). Both arms of the primary carry "
    "them, so the median-fit comparison is unaffected; the TE blend comparison is: see te_blend_vs_wired_own_model.",
    "TE blend: the store's champion series is the rank-free own_model. Against it the served number is +1.47% (z 5.7); "
    "against Part A's own_model walk as wired (rank inputs on) it is level (z 0.0), with QB-change rows z -1.7 and "
    "new-team rows z -2.4. That second cut was registered after its two MAE levels had been seen (stated in its spec).",
    "TE blend frame: triggered recency (weight 0.10) is not applied (its expected-points columns are in the feature "
    "store, not on blend-train), q_swap is missing from the QB-change lean, and the shift counts graded Weeks 2-17 "
    "only. The frame was rebuilt here from the store's series and the rebuilt rows, not by scripts/dev/stage6/cuts.py "
    "(that needs the training matrices, which are not on this machine and would be a rebuild).",
    "TE midweek, rolling origin: not computed (needs the rank member refitted on Wednesday scrapes; no refit here; "
    ".cache/blend/midweek.json is absent). The 2026 ledger split is given instead: 1 frozen TE row was published 48+ "
    "hours before kickoff, so the registered frozen split decides nothing; the first-publication split is shown beside it.",
    "Pick-right has no standard error (pairs share players).",
    "The 3 Dec ('fit absolute error') and 6 Dec ('blend on across the board') owner quotes are in CLAUDE.md, not in "
    "reports/owner_decisions.jsonl.",
    "RB and WR store reads (optional in the brief) were not run.",
]


def git(*a) -> bytes:
    import subprocess
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout


def store():
    BT.mkdir(parents=True, exist_ok=True)
    for src, dst in BT_FILES.items():
        if not (BT / dst).exists():
            (BT / dst).write_bytes(git("show", f"origin/blend-train:{src}"))
    wf = json.loads(gzip.decompress((BT / "wf_TE.json.gz").read_bytes()))
    exp = json.loads((BT / "models_blend_TE_export.json").read_text())
    run = json.loads((BT / "last_run.json").read_text())
    head = git("log", "-1", "--format=%H|%cI|%s", "origin/blend-train").decode().strip().split("|")
    return wf, exp, run, head


def wmedian(v, w):
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return float(v[o][np.searchsorted(c, 0.5 * c[-1])])


def te_frame(D, keyof, wf):
    """The TE number as served today, rebuilt walk-forward from the store's series on the rebuilt rows:
    the ranked recipe (R3) where the row has a usable weekly scrape (R3m has a number exactly there; TE has no
    freshness gate), else the rank-free one (E6); each week's own median shift from the rows before it
    (train_blend.shift_const); the line and QB-change lean toward the champion (blend_model.lean_weight_for);
    the high-line lift (train_blend.hi_line_g, blend_model.HI_LINE_POS). Triggered recency is NOT applied: its
    expected-points columns live in the feature store, which is not on blend-train."""
    import blend_model as BM
    import train_blend as TB
    S = wf["series"]
    n = D.n
    arr = {k: np.full(n, np.nan) for k in ("champ", "E6", "R3", "R3m")}
    te = np.where(D.pos == "TE")[0]
    hit = 0
    for i in te:
        k = f"{int(D.season[i])}|{int(D.week[i])}|{keyof(D.rows[i])}"
        if k in S["champ"]:
            hit += 1
        for name in arr:
            v = S[name].get(k)
            if v is not None:
                arr[name][i] = v
    ok = D.graded & np.isin(D.season, E.TARGETS) & (D.week <= C.PROTO_LAST) & ~np.isnan(arr["champ"]) & ~np.isnan(arr["E6"])
    ranked = ok & ~np.isnan(arr["R3m"]) & ~np.isnan(arr["R3"])
    u = np.where(ranked, arr["R3"], arr["E6"])
    order = D.season * 100 + D.week
    y = D.actual
    imp = np.array([np.nan if r.get(BM.LEAN_COL) is None else float(r[BM.LEAN_COL]) for r in D.rows])
    const = np.zeros(n)
    g = np.zeros(n)
    lw = np.zeros(n)
    for i in np.where(ok)[0]:
        lw[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), "TE", D.rows[i],
                                   ret=not ("TE" in BM.RANK_RET_POS))
    shift_u = np.zeros(n)        # hi_line_g's own walk: the shift of the served series u
    hi_log = {}
    for o in np.unique(order[ok]):
        wk = ok & (order == o)
        past = ok & (order < o)
        for series, sel in (("R3", wk & ranked), ("E6", wk & ~ranked)):
            k = past & ~np.isnan(arr[series])
            if k.sum() > TB.SHIFT_MIN:
                const[sel] = float(np.median((y - arr[series])[k]))
        if past.sum() > TB.SHIFT_MIN:
            shift_u[wk] = float(np.median((y - u)[past]))
        raw = np.maximum(u + shift_u, 0.0)
        srv = np.maximum((1 - lw) * raw + lw * arr["champ"], 0.0)
        good = past & (srv >= 1.0) & ~np.isnan(imp)
        pe, po = good & (imp >= BM.HI_LINE_IMPLIED), good & (imp < BM.HI_LINE_IMPLIED)
        if pe.sum() >= BM.HI_LINE_MIN_ROWS and po.sum() >= BM.HI_LINE_MIN_ROWS:
            ratio = y / np.maximum(srv, 1.0) - 1.0
            gg = float(np.clip(wmedian(ratio[pe], srv[pe]) - wmedian(ratio[po], srv[po]), -BM.HI_LINE_CLIP, BM.HI_LINE_CLIP))
            g[wk] = gg
            hi_log[int(o)] = round(gg, 4)
    simple = np.where(ok, np.maximum(u + const, 0.0), np.nan)
    leaned = np.where(lw > 0, np.maximum((1 - lw) * simple + lw * arr["champ"], 0.0), simple)
    lift = ("TE" in BM.HI_LINE_POS) & (imp >= BM.HI_LINE_IMPLIED) & (g != 0)
    served = np.where(lift, np.maximum(leaned * (1.0 + g), 0.0), leaned)
    free = np.where(ok, np.maximum(arr["E6"] + np.where(ranked, 0.0, const), 0.0), np.nan)   # filled below
    # the rank-free recipe on every row (E6 + its own walk-forward shift): what the rank member is measured against
    c6 = np.zeros(n)
    for o in np.unique(order[ok]):
        k = ok & (order < o)
        if k.sum() > TB.SHIFT_MIN:
            c6[ok & (order == o)] = float(np.median((y - arr["E6"])[k]))
    free = np.where(ok, np.maximum(arr["E6"] + c6, 0.0), np.nan)
    champ = np.where(ok, arr["champ"], np.nan)
    info = {"te_rows_in_rebuilt_rows": int(len(te)), "te_rows_with_a_store_number": hit, "store_keys": len(S["champ"]),
            "frame_rows": int(ok.sum()), "ranked_rows": int(ranked.sum()), "ranked_share": round(float(ranked.sum() / max(1, ok.sum())), 4),
            "lean_rows": int((ok & (lw > 0)).sum()), "qb_change_lean_rows": int(sum(1 for i in np.where(ok)[0] if BM.qb_change(D.rows[i]))),
            "hi_line_rows_lifted": int((ok & lift).sum()), "hi_line_g_last": hi_log.get(max(hi_log)) if hi_log else None,
            "shift_last_week": {"R3": round(float(const[ok & ranked & (order == order[ok].max())].mean()), 4) if (ok & ranked & (order == order[ok].max())).any() else None},
            "last_week_in_frame": int(order[ok].max()), "switches": {"LEAN_POS": list(BM.LEAN_POS), "QB_LEAN_POS": list(BM.QB_LEAN_POS),
                                                                   "HI_LINE_POS": list(BM.HI_LINE_POS), "TRIGGER_RECENT_POS": list(BM.TRIGGER_RECENT_POS),
                                                                   "RANK_RET_POS": list(BM.RANK_RET_POS)}}
    # y agreement with the job's labels: the export's shift is median(y - series) over every store row
    allk = ~np.isnan(arr["R3"]) & (D.actual == D.actual)
    info["export_shift_check"] = {"mine_R3_all_matched_rows": round(float(np.median((y - arr["R3"])[allk & D.graded])), 4),
                                  "mine_E6_all_matched_rows": round(float(np.median((y - arr["E6"])[allk & D.graded])), 4)}
    return {"ok": ok, "ranked": ranked, "champ": champ, "simple": simple, "served": served, "free": free, "lw": lw}, info


def ledger_midweek():
    """The registered fallback for te_blend_midweek: 2026 ledger TE rows, blend number against own_model's, by
    how long before kickoff the number was published (Task 1's loaders; read only)."""
    import importlib.util
    from datetime import datetime
    sp = importlib.util.spec_from_file_location("fc4_ledger", HERE.parent / "ledger.py")
    L = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(L)
    wide = L.load()[0]
    ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))   # noqa: E731
    te = [r for r in wide if r.get("pos") == "TE" and r.get("blend") and r.get("played")
          and r.get("own_pts") is not None and r.get("healthy_pts") is not None]
    out = {"rows": len(te), "weeks": sorted({r["week"] for r in te})}
    for label, key in (("frozen_publication", lambda r: r.get("published_at")),
                       ("first_publication", lambda r: ((r.get("e") or {}).get("first") or {}).get("published_at"))):
        early, late, nots = [], [], 0
        for r in te:
            p = key(r)
            if not p or not r.get("kickoff_utc"):
                nots += 1
                continue
            h = (ts(r["kickoff_utc"]) - ts(p)).total_seconds() / 3600.0
            rr = r
            if label == "first_publication":
                f = (r.get("e") or {}).get("first") or {}
                if f.get("healthy_pts") is None or f.get("own_pts") is None:
                    nots += 1
                    continue
                rr = dict(r, healthy_pts=f["healthy_pts"], own_pts=f["own_pts"])
            (early if h >= 48 else late).append(rr)
        out[label] = {"published_48h_or_more_before_kickoff": L.blend_vs_own(early) if early else {"n": 0},
                      "inside_48h": L.blend_vs_own(late) if late else {"n": 0}, "rows_without_the_fields": nots}
    return out


def part_b():
    reg = P.Registry(REG)
    rows, meta = rebuilt_rows()
    assert meta.get("resumed"), "part b reads part a's rebuilt rows"
    D = C.Data(rows, C.opponents())
    ids = E.sleeper_to_gsis()
    keyof = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "") or r.get("sleeper_id") or r.get("name")   # noqa: E731
    wf, exp, run, head = store()
    F, info = te_frame(D, keyof, wf)
    info["export_recipes"] = exp["recipes"]
    ev_all = [V.events(r) for r in D.rows]
    ev = {k: np.array([e[k] for e in ev_all]) for k in V.EVENTS}
    key = [keyof(r) for r in D.rows]

    def items(a, b):
        def fn():
            out = []
            for i in np.where(F["ok"])[0]:
                out.append({"key": key[i], "name": D.rows[i].get("name"), "season": int(D.season[i]), "week": int(D.week[i]),
                            "actual": float(D.actual[i]), "a": float(a[i]), "b": float(b[i])})
            return out
        return fn

    base = np.load(WALKS, allow_pickle=False)["base"] if WALKS.exists() else None
    agree = None
    if base is not None:
        m = F["ok"] & ~np.isnan(base)
        d = np.abs(base[m] - F["champ"][m])
        agree = {"rows": int(m.sum()), "mean_abs_diff": round(float(d.mean()), 4), "share_within_0.05": round(float((d <= 0.05).mean()), 4),
                 "share_within_0.5": round(float((d <= 0.5).mean()), 4), "corr": round(float(np.corrcoef(base[m], F["champ"][m])[0, 1]), 5),
                 "mae_store_champ": round(float(np.abs(F["champ"][m] - D.actual[m]).mean()), 4),
                 "mae_part_a_wired": round(float(np.abs(base[m] - D.actual[m]).mean()), 4),
                 "by_season_mean_abs_diff": {int(Y): round(float(np.abs(base[m & (D.season == Y)] - F["champ"][m & (D.season == Y)]).mean()), 4) for Y in E.TARGETS}}
    setup = {"store": {"branch": "origin/blend-train", "commit": head[0], "committed_sast": head[1], "subject": head[2],
                       "file": "wf/TE.json.gz", "fields_version": wf["inputs"]["fields"], "own_model_FIELDS_VERSION_here": OM.FIELDS_VERSION,
                       "last_run": {k: run.get(k) for k in ("season", "week", "fit_week", "ok")},
                       "export_as_of": exp.get("as_of"), "weeks_in_store": len(wf["weeks"]),
                       "last_week_in_store": max((int(k.split("|")[0]), int(k.split("|")[1])) for k in wf["weeks"]),
                       "note": "the walk-forward store rebuilt from raw by the weekly training job; read only, not rebuilt or refitted here"},
             "frame": info, "store_champ_vs_part_a_wired": agree,
             "arms": "a = the store's champion series (own_model walk-forward); b = the TE number as served (below); + = the blend better",
             "served_definition": te_frame.__doc__, "seeds": "none (no refit: the store's series are the walk-forward predictions)",
             "top_n_rule": "top n TEs a week by the champion's number (as registered)",
             "not_modelled": ["triggered recency (TRIGGER_RECENT_W 0.10 at TE): needs the feature store's expected-points columns",
                              "q_swap in the QB-change lean (not on the rebuilt rows; qb_good_delta and om_newqb are)",
                              "the shift's earlier rows are the frame's graded weeks 2-17 (the job also counts Week 18 rows it holds)"]}
    te = D.pos == "TE"
    res = {}
    full = full_score(D, F["champ"], F["served"], te & F["ok"], ev, items(F["champ"], F["served"]), "TE", tops=(12, 24),
                      sound_reason=TE_REASON, top_num=F["champ"])
    other = {}
    for name, a, b in (("recipe_and_shift_only_vs_champion", F["champ"], F["simple"]),
                       ("rank_free_E6_shift_vs_champion", F["champ"], F["free"]),
                       ("served_vs_rank_free_E6_shift", F["free"], F["served"]),
                       ("ranked_rows_only_served_vs_champion", np.where(F["ranked"], F["champ"], np.nan), F["served"]),
                       ("unranked_rows_only_served_vs_champion", np.where(F["ranked"], np.nan, F["champ"]), F["served"])):
        t = season_table(D, a, b, te & F["ok"])
        t.pop("_raw")
        other[name] = {"pooled": t["pooled"], "season_z": {Y: d["z"] for Y, d in t["seasons"].items()},
                       "pick_right": pick_right(D, a, b, te & F["ok"] & ~np.isnan(a))}
    full["other_arms"] = other
    # Extra cut, registered before it is scored (primary=False). The store's champion is the rank-free own_model
    # (its export names no rank input); Part A's walk is own_model as the research walks and OwnModels run it,
    # with the weekly-rank inputs (own_model.NEEDS) on rows that have a usable scrape. Disclosure: the two MAE
    # levels on these rows (store champion 3.7452, Part A's walk 3.6912) were printed by the agreement check
    # before this registration; the paired result, seasons and views were not.
    X = "te_blend_vs_wired_own_model"
    if reg.entry(IDEA, X) is None:
        reg.register(IDEA, X, "DIAGNOSTIC (never the verdict of the primary; added after te_blend_all showed the store's "
                     "champion series is the rank-free own_model: mean abs difference 0.65 points from Part A's walk). The "
                     "TE number as served (te_blend_all's arm b) against Part A's own_model walk as wired (median fit, with "
                     "own_model.NEEDS rank inputs on rows with a usable scrape) on the same graded TE rows, rolling origin "
                     "2021-26 through Week 16, paired, clustered by team-game, equal seasons; top 12/24 a week by the "
                     "wired number; QB-change rows; sound-path words. The two MAE levels were seen before registering "
                     "(3.7452 and 3.6912 against the blend's 3.6923); no paired figure was. No refit: no seeds.",
                     primary=False)
    wired = None
    if base is not None:
        wb = np.where(F["ok"], base, np.nan)
        wired = full_score(D, wb, F["served"], te & F["ok"], ev, items(np.nan_to_num(wb), F["served"]), "TE", tops=(12, 24),
                           sound_reason=TE_REASON, top_num=wb)
        wt = {"top12": wired["top"]["top12"]["pooled"]["z"], "qb_change": wired["events"]["qb_change"].get("z")}
        wired["registered_targeted_z"] = wt
        wired["verdict_word"] = sound_word(wired["pooled"]["z"], wt, wired["season_check_clearly_worse"])
        t = season_table(D, wb, F["champ"], te & F["ok"])
        t.pop("_raw")
        wired["store_champion_vs_wired_walk"] = {"pooled": t["pooled"], "season_z": {Y: d["z"] for Y, d in t["seasons"].items()},
                                                 "note": "+ = the store's rank-free champion better than Part A's wired walk"}
        res[X] = wired
        log(line(X, wired, "verdict_word"), "| targeted", wt, "| top12", wired["top"]["top12"]["pooled"], "top24",
            wired["top"]["top24"]["pooled"], "| store champ vs wired", t["pooled"])
        reg.record(IDEA, X, E._clean({"file": "reports/full_check_2026_wk16_rolling.json", "pooled": wired["pooled"],
                   "seasons": {Y: {"pct": d["pct"], "z": d["z"], "n": d["n"]} for Y, d in wired["seasons"].items()},
                   "seasons_won": wired["seasons_won"], "season_check_clearly_worse": wired["season_check_clearly_worse"],
                   "still_holds": wired["still_holds"], "verdict_word": wired["verdict_word"], "registered_targeted_z": wt,
                   "top12": wired["top"]["top12"]["pooled"], "top24": wired["top"]["top24"]["pooled"],
                   "pick_right": wired["pick_right"], "weeks_13_16": wired["weeks_13_16"],
                   "store_champion_vs_wired_walk": wired["store_champion_vs_wired_walk"], "seeds": "none (no refit)"}))
    try:
        mid = ledger_midweek()
        mid_err = None
    except Exception as e:      # the ledger needs the network: say so, never fill the gap
        mid, mid_err = None, repr(e)
    midweek = {"rolling_origin": "not computed: a Wednesday-scrape ship needs the rank member (R3m) refitted per week on "
                                 "Wednesday scrapes (reports/foundation_wirein.md); the store holds only the fresh-scrape "
                                 "series and .cache/blend/midweek.json is not on this machine; nothing is refitted in this check",
               "adoption_reference": "Wednesday ship vs champion +1.30% (z 4.5); vs E6+s +0.37% (z 2.2) (foundation_wirein.md)",
               "ledger_2026": mid, "ledger_error": mid_err}
    mz = None
    if mid and (mid["frozen_publication"]["published_48h_or_more_before_kickoff"].get("n") or 0) >= 30:
        mz = mid["frozen_publication"]["published_48h_or_more_before_kickoff"].get("z")
    targeted = {"top12": full["top"]["top12"]["pooled"]["z"], "qb_change": full["events"]["qb_change"].get("z"),
                "midweek_ledger_48h": mz}
    full["registered_targeted_z"] = targeted
    full["verdict_word"] = sound_word(full["pooled"]["z"], targeted, full["season_check_clearly_worse"])
    full["verdict_note"] = ("midweek is judged only if the ledger split has 30+ rows published 48+ hours before kickoff; "
                            "otherwise the word rests on pooled, top 12, QB change and the season check")
    res["te_blend_all"] = full
    res["te_blend_top12"] = {"top12": full["top"]["top12"], "top24": full["top"]["top24"]}
    qm = te & F["ok"] & ev["qb_change"]
    tq = season_table(D, F["champ"], F["served"], qm)
    tq.pop("_raw")
    res["te_blend_qb_change"] = {"pooled_all_rows_together": full["events"]["qb_change"], "seasons": tq["seasons"],
                                 "pooled_equal_seasons": tq["pooled"], "pick_right": pick_right(D, F["champ"], F["served"], qm),
                                 "lean_rows_in_frame": info["qb_change_lean_rows"]}
    res["te_blend_midweek"] = midweek
    save("gaps", GAPS)
    save("setup_b", setup)
    save("part_b", res)
    log(line("te_blend_all", full, "verdict_word"), "| targeted", targeted)
    log("top12", full["top"]["top12"]["pooled"], "top24", full["top"]["top24"]["pooled"])
    log("qb_change", res["te_blend_qb_change"]["pooled_equal_seasons"], full["events"]["qb_change"])
    log("other", json.dumps({k: v["pooled"] for k, v in other.items()}))
    log("agree", json.dumps(agree), json.dumps(info)[:900])
    log("midweek", json.dumps(mid)[:1500] if mid else mid_err)
    file = "reports/full_check_2026_wk16_rolling.json"
    common = {"file": file, "store_commit": head[0][:8], "store_fields_version": wf["inputs"]["fields"], "seeds": "none (no refit)",
              "triggered_recency_applied": False}
    reg.record(IDEA, "te_blend_all", E._clean(dict(common, pooled=full["pooled"],
               seasons={Y: {"pct": d["pct"], "z": d["z"], "n": d["n"]} for Y, d in full["seasons"].items()},
               seasons_won=full["seasons_won"], season_check_clearly_worse=full["season_check_clearly_worse"],
               still_holds=full["still_holds"], verdict_word=full["verdict_word"], registered_targeted_z=targeted,
               pick_right=full["pick_right"], weeks_13_16=full["weeks_13_16"], protocol_verdict_sound=full["protocol_verdict_sound"],
               other_arms={k: v["pooled"] for k, v in other.items()})))
    reg.record(IDEA, "te_blend_top12", E._clean(dict(common, top12=full["top"]["top12"], top24=full["top"]["top24"])))
    reg.record(IDEA, "te_blend_qb_change", E._clean(dict(common, **res["te_blend_qb_change"])))
    reg.record(IDEA, "te_blend_midweek", E._clean(dict(common, **midweek)))
    log("part B recorded")


if __name__ == "__main__":
    {"a": part_a, "b": part_b}[sys.argv[1]]()
