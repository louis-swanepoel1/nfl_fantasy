"""Re-score past registered verdicts under the season rule protocol.RULE (stdlib only).

Registered in reports/registry/season_rule_20261224.jsonl (primary season_equal_block_z2) BEFORE this
ran: the current season is one season, not a veto. A recorded fail whose EVERY failing condition is a
latest-season condition is a candidate; each latest-season condition is replaced, on the same rows or
cell, by the season clause; it flips when every condition then passes. Missing per-season numbers:
undetermined, never a flip. Diagnostics and post-hoc variants never flip. Nothing is switched; no old
registry line is edited.

ROUND 2 (reports/registry/season_rule_r2_20261224.jsonl, primary sound_block_only_one_season_check,
registered before this re-score): the clause depends on the path the decision was recorded on.
  2-SE, small win   wins or ties (z >= -1) in ceil(2n/3) of the n seasons AND no season at z < -2.
  sound             no season at z < -2 only; no season count (owner's sound-and-not-harmful path).
The path is the recorded one (the verdict's path name). A registered check of the form "2026 z >= -1"
with no path beside it is read as the sound form, and that inference is written beside the row (Z_FORM).
The cut and the rule name come from scripts/protocol.py. The season rule's own registry files are not
past verdicts and are left out. The other verdicts that read the latest season (the own-model switch,
the hurt-family verdicts) are scored in others.py and reported in the same file.

    python3 scripts/dev/seasonrule/rescore.py            # collect from git objects, print the tables
    python3 scripts/dev/seasonrule/rescore.py --write [--ret-cache DIR]   # also write reports/season_rule_rescore.{json,md}
    python3 scripts/dev/seasonrule/rescore.py --write --record            # and append round 2's four results (once)

Reads git objects only (git ls-tree / cat-file / show); no checkout. The pure part (season_clause,
rescore, the extractors) takes plain dicts: tests/test_season_rescore.py.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as _P  # noqa: E402  (standard library only: the rule's own constants, one definition)

RULE = _P.RULE                    # "season-guard-r3-2026-12-25" since 25 Dec 2026 (round 3: one season remembered); round 2 "season-equal-r2-2026-12-24"
ROUND = "r3 (one season clearly worse is a guard, two or more block; sound path: no season count)"
TIE_Z = -_P.TIE_SE                # a season at z >= -1 is won or tied
BLOCK_Z = _P.SEASON_BLOCK_Z       # -2.0: a season below this is clearly worse
CURRENT = 2026
ROUND1_COMMIT = "13d9bbde"        # round 1's saved rows (reports/season_rule_rescore.json), read for the what-changed table
R2_COMMIT = "11de1c79"            # round 2's saved file as it stood before round 3 (adopt and guard, 25 Dec 2026)
R3_REGISTRY = ROOT / "reports" / "registry" / "adopt_and_guard_20261225.jsonl"
R3_IDEA, R3_PRIMARY = "adopt_and_guard_build", "rule_as_written_flips_four"
R3_EXPECTED = {("registry", "Rule 1 share split by games played, served number / split (RB)"): [2025, -2.1],
               ("registry", "wr_input_recent_targets / xtgt_l4 (all)"): [2022, -2.43],
               ("switch", "reports/own_model.json tables.own_model_vs_live QB"): [2023, -2.04],
               ("returns", "week pos QB"): [2025, -2.57]}
R2_REGISTRY = ROOT / "reports" / "registry" / "season_rule_r2_20261224.jsonl"
R2_IDEA, R2_PRIMARY = "season_rule_r2", "sound_block_only_one_season_check"
LATEST_RE = re.compile(r"worse on (20\d\d)|(20\d\d) worse beyond noise|^no (20\d\d) rows$")
POST_HOC_RE = re.compile(r"explorator|post[- ]hoc|chosen after (seeing|round)|not a blind test of a new idea", re.I)
NUM = r"([-+\u2212]?\d+(?:\.\d+)?)"


# ----------------------------------------------------------------------------- the clause (pure)

def seasons_needed(n: int) -> int:
    return _P.seasons_needed(n)


def is_sound(path_name: str) -> bool:
    """A path recorded as the sound-and-not-harmful path: its season clause has no count (round 2)."""
    return str(path_name).strip().lower().startswith("sound")


def _f(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x):
        return float(x)
    if isinstance(x, str):
        try:
            return float(x.replace("\u2212", "-"))
        except ValueError:
            return None
    return None


def season_clause(info: dict | None, block_z: float = BLOCK_Z, count: bool = True) -> dict:
    """The season clause on one set of rows. info is {"seasons": {season: {"z": z, "gain": g}}} (exact)
    or {"k": seasons at z >= -1, "n": seasons scored, "current_z": z} (what an old verdict kept).
    count=True (2-SE and small-win paths): wins or ties in ceil(2n/3) seasons AND the season check.
    count=False (the sound path, round 2): the season check only; the count is reported, not read.
    The season check (round 3, protocol.season_guard): no season below block_z passes; exactly one is
    "guard" (passes, the season remembered in "guard"); two or more fail, and so does exactly one that is
    the latest complete season when info carries a measured cause (info["cause"], protocol.cause_measured).
    Returns {"state": "pass" | "guard" | "fail" | "unknown", "wins", "n", "need", "blocks": [[season, z]],
    "guard": [season, z] or None, "why", "count"}."""
    out = _season_clause(info, block_z, count)
    out["count"] = bool(count)
    return out


def _one(out: dict, info: dict, count_ok: bool) -> dict:
    """Exactly one season below the cut and nothing else failing: protocol.season_guard decides."""
    (s, z), = out["blocks"]
    g = _P.season_guard([{"season": int(s), "z": z}], CURRENT, info.get("cause"))
    if g["state"] == "blocked":
        return dict(out, state="fail", why="; ".join(g["fails"]))
    if not count_ok:
        return dict(out, state="fail", why=f"wins or ties in {out['wins']} of {out['n']} (needs {out['need']})")
    return dict(out, state="guard", guard=[s, z], why=f"one season clearly worse, remembered: {s} (z {z})")


def _season_clause(info, block_z, count) -> dict:
    if not info:
        return {"state": "unknown", "why": "per-season z not saved"}
    ss = info.get("seasons")
    if ss:
        n = len(ss)
        wins, blocks, missing = 0, [], []
        for s, d in sorted(ss.items()):
            z, g = _f(d.get("z")), _f(d.get("gain"))
            if z is None:
                if g is not None and g < 0:
                    blocks.append([s, None])        # rows, a negative gain and no z: clearly worse
                elif g is None:
                    missing.append(s)
                elif g >= 0:
                    wins += 1
                continue
            wins += z >= TIE_Z
            if z < block_z:
                blocks.append([s, round(z, 3)])
        need = seasons_needed(n)
        out = {"wins": wins, "n": n, "need": need, "blocks": blocks, "guard": None}
        if len(blocks) >= 2:                              # two or more seasons clearly worse fail whatever else is missing
            return dict(out, state="fail", why="clearly worse in " + ", ".join(f"{s} (z {z})" for s, z in blocks))
        if missing:
            return dict(out, state="unknown", why=f"no z for {missing}")
        if blocks:
            return _one(out, info, not count or wins >= need)
        if count and wins < need:
            return dict(out, state="fail", why=f"wins or ties in {wins} of {n} (needs {need})")
        if not count:
            return dict(out, state="pass", why=f"no season below {block_z:g} ({wins} of {n} won or tied; no count on the sound path)")
        return dict(out, state="pass", why=f"{wins} of {n} seasons won or tied, none below {block_z:g}")
    k, n, cz = info.get("k"), info.get("n"), _f(info.get("current_z"))
    if k is None or not n:
        return {"state": "unknown", "why": "per-season z not saved"}
    need = seasons_needed(n)
    out = {"wins": k, "n": n, "need": need, "blocks": [], "guard": None}
    if count and k < need:
        return dict(out, state="fail", why=f"wins or ties in {k} of {n} (needs {need})")
    lost = n - k
    if lost == 0:
        return dict(out, state="pass", why=f"{k} of {n} seasons won or tied (so none below -1)")
    if cz is not None and cz < block_z:                  # the current season itself is clearly worse
        out["blocks"] = [[CURRENT, round(cz, 3)]]
        if lost == 1:                                     # and it is the only season lost: exactly one
            return _one(out, info, True)
        return dict(out, state="unknown", why=f"{CURRENT} clearly worse (z {cz:.2f}) and {lost - 1} past season(s) "
                                              f"below z -1 with no saved z: one season or two?")
    if lost == 1 and cz is not None and cz < TIE_Z:      # the one season lost is the current one, z known
        return dict(out, state="pass", why=f"{k} of {n} won or tied; the one lost is {CURRENT} at z {cz:.2f}")
    return dict(out, state="unknown", why=f"{lost} season(s) below z -1 with no saved z: cannot tell if any is below {block_z:g}")


def rescore(entry: dict, block_z: float = BLOCK_Z) -> dict:
    """Classify one recorded decision and recompute it under the season rule. Pure.
    entry: {"primary": bool, "post_hoc": bool, "old_pass": bool | None,
            "paths": [{"name": str, "conds": [{"name": str, "latest": bool, "passed": bool | None,
                                               "info": season info for the clause (latest only)}]}]}
    A decision passes when ANY path has every condition passed. Status:
      no_decision, diagnostic (never adoptable), not_candidate (fails a non-season condition on every
      path, "latest_among" says whether a latest-season condition also failed), flip, stays_failed
      (the clause fails), undetermined (per-season z missing), holds, reverse_flip, reverse_undetermined."""
    paths = entry.get("paths") or []
    old = entry.get("old_pass")
    evals = []
    for p in paths:
        other_fail = [c["name"] for c in p["conds"] if not c.get("latest") and c.get("passed") is False]
        other_unknown = [c["name"] for c in p["conds"] if not c.get("latest") and c.get("passed") is None]
        latest = [c for c in p["conds"] if c.get("latest")]
        latest_fail = [c["name"] for c in latest if c.get("passed") is False]
        latest_unknown = [c["name"] for c in latest if c.get("passed") is None]
        # which clause: the condition says (count key), else the recorded path's name decides
        cl = [dict(season_clause(c.get("info"), block_z, count=c["count"] if "count" in c else not is_sound(p["name"])),
                   cond=c["name"], mode_from=c.get("count_from", "the recorded path's name")) for c in latest]
        states = [c["state"] for c in cl]
        guards = sorted({int(c["guard"][0]) for c in cl if c.get("guard")})
        state = ("fail" if "fail" in states or len(guards) > 1 else "unknown" if "unknown" in states
                 else "guard" if guards else "pass")       # two clauses each with a different season: two seasons
        guard = next(([s, z] for c in cl for s, z in [c.get("guard") or (None, None)] if s is not None), None)
        evals.append({"path": p["name"], "other_fail": other_fail, "other_unknown": other_unknown,
                      "latest_fail": latest_fail, "latest_unknown": latest_unknown, "clauses": cl, "clause": state,
                      "guard": guard if state == "guard" else None,
                      "new_pass": (not other_fail and not other_unknown and state in ("pass", "guard"))})
    out = {"old_pass": old, "paths": evals, "block_z": block_z, "new_pass": None, "path": None, "candidate": False}
    passing = sorted((e for e in evals if e["new_pass"]), key=lambda e: e["guard"] is not None)   # a clean path first
    out["guard"] = None
    if passing:
        out.update(new_pass=True, path=passing[0]["path"], guard=passing[0]["guard"])
    if not entry.get("primary", True) or entry.get("post_hoc"):
        out.update(status="diagnostic", would_pass=bool(passing), new_pass=None)
        return out
    if old is None or not paths:
        out["status"] = "no_decision"
        return out
    if old is False:
        cand = [e for e in evals if not e["other_fail"] and not e["other_unknown"] and e["latest_fail"]]
        if not cand:
            out["status"] = "not_candidate"
            out["latest_among"] = any(e["latest_fail"] for e in evals)
            # a path with nothing known to fail except what the line did not keep: if its latest-season
            # condition is known to have passed, the unsaved condition is what failed (not a candidate)
            out["unknown_reason"] = any(not e["other_fail"] and (e["latest_unknown"] or (e["other_unknown"] and e["latest_fail"]))
                                        for e in evals)
            if out["unknown_reason"]:                      # the registry line did not keep why it failed
                out["status"] = "unknown_reason"
            out["new_pass"] = False
            return out
        out["candidate"] = True
        if passing:
            out["status"] = "flip"
        elif any(e["clause"] == "unknown" for e in cand):
            out.update(status="undetermined", new_pass=None)
        else:
            out.update(status="stays_failed", new_pass=False)
        return out
    if passing:
        out["status"] = "holds"
    elif any(e["clause"] == "unknown" and not e["other_fail"] for e in evals):
        out.update(status="reverse_undetermined", new_pass=None)
    else:
        out.update(status="reverse_flip", new_pass=False)
    return out


# ----------------------------------------------------------------------------- extractors (pure)

def _year(k):
    try:
        y = int(str(k))
    except ValueError:
        return None
    return y if 2015 <= y <= 2035 else None


def _zg(v):
    """One season's saved numbers in any of the shapes the registries use -> {"z", "gain"} or None."""
    if isinstance(v, dict):
        z = _f(v.get("z"))
        g = _f(v.get("gain", v.get("mean", v.get("pct"))))
        se = _f(v.get("se"))
        if z is None and g is not None and se:
            z = g / se
        if z is None and g is None:
            return None
        if v.get("n") == 0:
            return None
        return {"z": z, "gain": g}
    if isinstance(v, (list, tuple)) and len(v) >= 2 and _f(v[1]) is not None:    # [pct, z] or [pct, z, n]
        return {"z": _f(v[1]), "gain": _f(v[0])}
    if isinstance(v, str):
        m = re.search(NUM + r"%.*\(z " + NUM, v)
        if m:
            return {"z": _f(m.group(2)), "gain": _f(m.group(1))}
    return None


def seasons_of(d) -> dict | None:
    if not isinstance(d, dict):
        return None
    out = {}
    for k, v in d.items():
        y = _year(k)
        if y is None:
            continue
        zg = _zg(v)
        if zg is None:
            return None
        out[y] = zg
    return out if len(out) >= 2 else None


def _first(d: dict, keys):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return None


def _z_of(v):
    if isinstance(v, bool):
        return None
    if _f(v) is not None and not isinstance(v, str):
        return _f(v)
    zg = _zg(v)
    return None if zg is None else zg["z"]


def is_protocol(d) -> bool:
    return isinstance(d, dict) and "two_se" in d and ("reasons" in d or "small_win" in d)


def numbers(d: dict, child: dict | None = None) -> dict:
    """The numbers a decision cell saved, whatever it called them."""
    src = [x for x in (child, d) if isinstance(x, dict)]
    def look(keys):
        for s in src:
            v = _first(s, keys)
            if v is not None:
                return v
        return None
    pooled = look(("pooled",))
    pz = _z_of(pooled) if pooled is not None else None
    if pz is None:
        pz = _f(look(("pooled_z", "z")))
    seasons = None
    for s in src:
        for k in ("seasons", "per", "by_season", "per_season"):
            seasons = seasons or seasons_of(s.get(k))
        if isinstance(s.get("pooled"), dict):
            seasons = seasons or seasons_of(s["pooled"].get("seasons"))
    cur = look(("y2026", "all_2026", "current"))
    cz = _z_of(cur) if cur is not None else None
    if cz is None:
        cz = _f(look(("z_2026", "z2026", "z26")))
    cg = _zg(cur)["gain"] if cur is not None and _zg(cur) else None
    if seasons and CURRENT in seasons:
        cz = seasons[CURRENT]["z"] if cz is None else cz
        cg = seasons[CURRENT]["gain"] if cg is None else cg
    tgt = look(("subset", "targeted", "moved", "qbchg", "top24", "bound"))     # "bound": R4's targeted cell
    k = look(("wins_or_ties", "won"))
    n = None
    for s in src:
        if isinstance(s.get("pooled"), dict) and isinstance(s["pooled"].get("seasons"), int):
            n = s["pooled"]["seasons"]
    return {"pooled_z": pz, "seasons": seasons, "current_z": cz, "current_gain": cg,
            "targeted_z": _z_of(tgt) if tgt is not None else None, "has_targeted": tgt is not None,
            "k": k if isinstance(k, int) else None, "n": n or (len(seasons) if seasons else 6)}


def _info(nm: dict) -> dict | None:
    if nm.get("seasons"):
        return {"seasons": nm["seasons"]}
    if nm.get("k") is not None:
        return {"k": nm["k"], "n": nm["n"], "current_z": nm.get("current_z")}
    return None


def paths_from_strings(v: dict, nm: dict) -> list[dict]:
    """A saved protocol.verdict: each string in two_se / small_win / reasons is a failed condition."""
    info, out = _info(nm), []
    for name, key in (("2-SE", "two_se"), ("small win", "small_win"), ("sound", "reasons")):
        if key not in v:
            continue
        if key == "reasons" and v.get("adopt") and v.get("path") != "sound":
            continue                                      # not evaluated when an earlier path adopted
        conds, latest_failed = [], False
        for s in v.get(key) or []:
            if LATEST_RE.search(str(s)) and not str(s).startswith("no "):
                latest_failed = True
                m = re.search(r"beyond noise \(z " + NUM, str(s))
                if m and info and "k" in info and info.get("current_z") is None:
                    info = dict(info, current_z=_f(m.group(1)))
            else:
                conds.append({"name": str(s), "latest": False, "passed": False})
        conds.append({"name": f"{name}: latest season ({CURRENT})", "latest": True, "passed": not latest_failed, "info": info})
        out.append({"name": name, "conds": conds})
    if v.get("adopt") and v.get("path") and v["path"] not in [p["name"] for p in out]:
        out.append({"name": v["path"], "conds": [{"name": f"{v['path']}: latest season ({CURRENT})", "latest": True,
                                                  "passed": True, "info": info}]})      # the saved dict dropped that path's list
    if v.get("adopt") is False and v.get("registry"):
        for p in out:
            p["conds"].append({"name": f"registry: {v['registry']}", "latest": False, "passed": False})
    if v.get("adopt") is False and _old_from_paths(out) is True:
        for p in out:
            p["conds"].append({"name": "a condition not saved in the registry line", "latest": False, "passed": None})
    return out


def paths_from_numbers(nm: dict, sound_given: bool = True) -> list[dict]:
    """The old rule rebuilt from saved numbers (small win or better, and the sound path)."""
    info = _info(nm)
    pz, cz, cg, k = nm.get("pooled_z"), nm.get("current_z"), nm.get("current_gain"), nm.get("k")
    if cg is None and cz is not None:
        cg = cz                                           # the sign is all the old condition read
    if k is None and nm.get("seasons"):
        k = sum(1 for d in nm["seasons"].values() if d["z"] is not None and d["z"] >= TIE_Z)
    small = [{"name": "pooled z > 2", "latest": False, "passed": None if pz is None else pz > 2},
             {"name": "wins or ties in 4 of 6", "latest": False, "passed": None if k is None else k >= seasons_needed(nm.get("n") or 6)},
             {"name": f"not worse on {CURRENT}", "latest": True, "passed": None if cg is None else cg >= 0, "info": info}]
    sound = [{"name": "a stated reason", "latest": False, "passed": bool(sound_given)},
             {"name": "pooled z >= -1", "latest": False, "passed": None if pz is None else pz >= -1}]
    if nm.get("has_targeted"):
        tz = nm.get("targeted_z")
        sound.append({"name": "targeted rows z >= -1", "latest": False, "passed": None if tz is None else tz >= -1})
    sound.append({"name": f"{CURRENT} z >= -1", "latest": True, "passed": None if cz is None else cz >= -1, "info": info})
    return [{"name": "small win or better", "conds": small}, {"name": "sound", "conds": sound}]


def _old_from_paths(paths) -> bool | None:
    res = []
    for p in paths:
        ps = [c["passed"] for c in p["conds"]]
        res.append(False if False in ps else None if None in ps else True)
    return True if True in res else None if None in res else False


# Inference, stated: a registered check of the form "<rows> 2026 z >= -1" (not worse beyond noise) is the sound
# path's form of the latest-season condition, so it is read as the season check alone; a "not worse on 2026" (gain
# >= 0) condition belongs to the 2-SE / small-win paths and keeps the count.
Z_FORM = "inferred: a 'z >= -1' not-harmful check is the sound path's form"


def flat_entry(result: dict, report: dict | None, variant: str) -> dict | None:
    """later_weeks_r1_flat's registered rule: both legs pass; a leg passes when protocol.verdict adopts
    and checks 1, 2, 4 hold and check 3 holds at each position (pooled, 2026 and starters z >= -1)."""
    dec = result.get("decision")
    if not isinstance(dec, dict):                          # a result whose "decision" is a sentence, not this rule's dict
        return None
    legs = dec.get("legs")
    if not isinstance(legs, dict) or not any("check3" in (v or {}) for v in legs.values()):
        return None
    conds, detail = [], {}
    for leg, L in legs.items():
        loss = L.get("loss")
        rv = (((report or {}).get("variants") or {}).get(variant) or {}).get(leg, {}).get(loss) or {}
        leg_seasons = seasons_of(rv.get("seasons"))
        conds.append({"name": f"{leg}: protocol.verdict adopts ({L.get('path')})", "latest": False, "passed": bool(L.get("verdict_adopt"))})
        conds.append({"name": f"{leg}: protocol's own season condition (all {loss} rows)", "latest": True, "passed": True,
                      "count": not is_sound(L.get("path") or ""), "count_from": f"the leg's recorded path ({L.get('path')})",
                      "info": {"seasons": leg_seasons} if leg_seasons else {"k": L.get("wins_or_ties"), "n": 6, "current_z": L.get("z_2026")}})
        for c in ("check1", "check2", "check4_te_exactly_zero"):
            if c in L:
                conds.append({"name": f"{leg}: {c}", "latest": False, "passed": bool(L[c])})
        z3 = L.get("check3_position_z") or L.get("check3_wr_rows_z") or {}
        if "check3_position_z" not in L:
            z3 = {"WR": z3} if z3 else {}
        for pos, zz in z3.items():
            cells = ((report or {}).get("position_cells_leg_loss") or {}).get(leg, {}).get(pos, {})
            ps = seasons_of(cells.get("by_season"))
            for key in ("pooled", "starters"):
                if key in zz:
                    conds.append({"name": f"{leg}: check 3 {pos} {key} z >= -1", "latest": False, "passed": zz[key] >= -1})
            zc = zz.get(str(CURRENT), zz.get(CURRENT))
            conds.append({"name": f"{leg}: check 3 {pos} {CURRENT} z >= -1", "latest": True, "count": False, "count_from": Z_FORM,
                          "passed": None if zc is None else zc >= -1, "info": {"seasons": ps} if ps else None})
            detail[f"{leg} {pos}"] = ps
        detail[f"{leg} all rows ({loss})"] = leg_seasons
    return {"cell": "both legs", "old_pass": dec.get("primary_passes"), "paths": [{"name": "registered rule", "conds": conds}],
            "seasons_by_cell": detail, "reader": "flat"}


def checks_entry(v: dict, parent: dict) -> dict | None:
    """A verdict saved as named boolean checks (play_calib_qb_k): '<leg>_2026_z_ge_-1' is the latest-season one."""
    keys = [k for k, x in v.items() if isinstance(x, bool) and k != "adopt"]
    if "adopt" not in v or not any(str(CURRENT) in k for k in keys):
        return None
    conds, detail = [], {}
    for k in keys:
        if str(CURRENT) in k:
            leg = k.split("_")[0]
            src = parent.get(f"{leg}_gain") or parent.get({"points": "mae_gain"}.get(leg, ""))
            ss = seasons_of(src)
            detail[leg] = ss
            conds.append({"name": k, "latest": True, "passed": v[k], "count": False, "count_from": Z_FORM,
                          "info": {"seasons": ss} if ss else None})
        else:
            conds.append({"name": k, "latest": False, "passed": v[k]})
    return {"old_pass": v["adopt"], "paths": [{"name": "registered checks", "conds": conds}], "seasons_by_cell": detail, "reader": "checks"}


def text_entries(text: str) -> list[dict]:
    """A result that kept only a summary line: 'X +0.03% z 0.67 2026 z 0.51 targeted z 0.17 path sound / ...'."""
    out = []
    for seg in re.split(r" / | \|\| | \| ", text):
        m = re.search(r"adopt (True|False)|path (None|sound|small win|2-SE)", seg)
        if not m:
            continue
        old = (m.group(1) == "True") if m.group(1) else (m.group(2) != "None")
        zs = re.search(r"(?<!2026 )(?<!targeted )(?<!starters )\bz " + NUM, seg)
        cz = re.search(r"2026 z " + NUM, seg)
        tz = re.search(r"(?:targeted|starters) (?:[-+\d.%]+ )?z " + NUM, seg)
        kk = re.search(r"(\d) of 6|(\d)/6", seg)
        nm = {"pooled_z": _f(zs.group(1)) if zs else None, "current_z": _f(cz.group(1)) if cz else None,
              "targeted_z": _f(tz.group(1)) if tz else None, "has_targeted": bool(tz), "seasons": None,
              "k": int(kk.group(1) or kk.group(2)) if kk else None, "n": 6, "current_gain": None}
        paths = paths_from_numbers(nm)
        why = re.search(r"adopt False \((.*)\)", seg)
        if why:                                            # the reasons were kept: read them, not the numbers
            strs = [s.strip() for s in re.split(r"; ", why.group(1))]
            paths = paths_from_strings({"two_se": ["not reported"], "reasons": strs, "adopt": False}, nm)[1:]
        lab = re.search(r"\b(RB|WR|TE|QB|DEF|K|weekly|ROS sum|ros|pooled)\b", seg)
        label = lab.group(1) if lab else seg.strip().split(" ")[0][:12]
        out.append({"cell": label, "old_pass": old, "paths": paths, "numbers": nm, "reader": "summary text"})
    return out


def entries_from_result(result, report: dict | None = None, variant: str = "") -> list[dict]:
    """Every decision cell in one registry result -> entries for rescore()."""
    if not isinstance(result, dict):
        return []
    fe = flat_entry(result, report, variant)
    if fe:
        return [fe]
    out = []

    def walk(d, path):
        if not isinstance(d, dict):
            return
        child = next((d[k] for k in ("protocol", "verdict", "off_verdict") if is_protocol(d.get(k))), None)
        if is_protocol(d) or child is not None:
            v = d if is_protocol(d) else child
            nm = numbers(d, v)
            old = d.get("passes") if isinstance(d.get("passes"), bool) else v.get("adopt")
            out.append({"cell": path or str(d.get("pos") or "all"), "old_pass": old, "paths": paths_from_strings(v, nm), "numbers": nm,
                        "reader": "protocol.verdict saved", "protocol_saved": v})
            return
        if isinstance(d.get("verdict"), dict):
            ce = checks_entry(d["verdict"], d)
            if ce:
                out.append(dict(ce, cell=path or "all"))
                return
        dec = None
        for k in ("passes", "primary_passes", "adopt"):
            if isinstance(d.get(k), bool):
                dec = d[k]
                break
        if dec is None and "path" in d and (d["path"] is None or d["path"] in ("sound", "small win", "2-SE")) \
                and any(k in d for k in ("seasons", "pooled", "z", "pooled_pct")):
            dec = d["path"] is not None
        if dec is not None:
            nm = numbers(d)
            paths = paths_from_numbers(nm)
            e = {"cell": path or str(d.get("pos") or "all"), "old_pass": dec, "paths": paths, "numbers": nm, "reader": "numbers saved"}
            if _old_from_paths(paths) is True and dec is False:
                e["note"] = "recorded fail, yet every saved number passes: the failing condition is not in the registry line"
                for p in paths:
                    p["conds"].append({"name": "a condition not saved in the registry line", "latest": False, "passed": None})
            if dec is True and _old_from_paths(paths) is False:
                e["note"] = "recorded pass under its own registered rule, not protocol's (see spec); the season clause is still read"
                for p in paths:                           # keep only the season condition: its own rule passed it
                    p["conds"] = [dict(c, passed=True) if not c["latest"] else c for c in p["conds"]]
            out.append(e)
            return
        for k, x in d.items():
            if isinstance(x, dict):
                walk(x, f"{path}.{k}" if path else str(k))

    walk(result, "")
    if not out and isinstance(result.get("summary"), str):
        out = text_entries(result["summary"])
    return out


# ----------------------------------------------------------------------------- git collection

def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def refs() -> list[str]:
    rs = git("for-each-ref", "--format=%(refname:short)", "--sort=-committerdate", "refs/remotes/origin").splitlines()
    return [r for r in rs if r == "origin/main" or r.startswith("origin/claude/")]


def collect() -> dict:
    rs = refs()
    by_path: dict[str, dict[str, str]] = {}
    for r in rs:
        for line in git("ls-tree", "-r", r, "reports/registry").splitlines():
            meta, p = line.split("\t")
            by_path.setdefault(p, {}).setdefault(meta.split()[2], r)     # first = newest ref holding this blob
    main = {line.split("\t")[1] for line in git("ls-tree", "-r", "origin/main", "reports/registry").splitlines()}
    files, other = [], []
    for p, blobs in sorted(by_path.items()):
        if Path(p).name.startswith("season_rule"):         # this rule's own registrations and re-scores: not past verdicts
            continue
        best = None
        for h, r in blobs.items():
            txt = git("cat-file", "-p", h)
            lines = []
            for ln in txt.splitlines():
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(d, dict) and d.get("kind") in ("register", "result") and "idea" in d and "variant" in d:
                    lines.append(d)
            if best is None or len(lines) > len(best["lines"]):       # append-only: the longest is the newest
                best = {"path": p, "ref": r, "blob": h, "lines": lines, "text": txt}
        best["on_main"] = p in main
        best["versions"] = len(blobs)
        if best["lines"]:
            files.append(best)
        else:
            t = best["text"]
            near = bool(re.search(r"(2026|latest)[^\n]{0,40}(z\b|worse)|(z\b|worse)[^\n]{0,40}2026", t))
            other.append({"path": p, "ref": r, "on_main": best["on_main"], "bytes": len(t), "mentions_latest": near})
    return {"refs": rs, "files": files, "other": other}


def report_for(f: dict) -> tuple[dict | None, str | None]:
    stem = Path(f["path"]).stem
    for name in (stem, re.sub(r"_results$", "", stem), re.sub(r"_2026\d{4}$", "", stem)):
        txt = git("show", f"{f['ref']}:reports/{name}.json")
        if txt:
            try:
                d = json.loads(txt)
            except ValueError:
                continue
            if isinstance(d, dict):
                return d, f"reports/{name}.json"
    return None, None


def rows_from(col: dict) -> list[dict]:
    rows = []
    for f in col["files"]:
        reg, res = {}, {}
        for d in f["lines"]:
            key = (d["idea"], d["variant"])
            if d["kind"] == "register":
                reg[key] = d
            else:
                res.setdefault(key, []).append(d)
        report = None
        for key, results in res.items():
            r0 = reg.get(key, {})
            primary = bool(results[-1].get("primary", r0.get("primary")))
            spec = str(r0.get("spec", ""))
            cells: dict[str, dict] = {}
            for d in results:                               # a later result line replaces an earlier one, cell by cell
                if report is None and isinstance(d.get("result"), dict) and "decision" in d["result"]:
                    report = report_for(f)
                for e in entries_from_result(d.get("result"), (report or (None, None))[0], key[1]):
                    cells[e["cell"]] = dict(e, at=d.get("at"))
            if not cells:
                rows.append({"file": f["path"], "branch": f["ref"].replace("origin/", ""), "on_main": f["on_main"], "idea": key[0],
                             "variant": key[1], "cell": "", "primary": primary, "post_hoc": False, "old_pass": None, "paths": [],
                             "results": len(results)})
            for e in cells.values():
                rows.append(dict(e, file=f["path"], branch=f["ref"].replace("origin/", ""), on_main=f["on_main"], idea=key[0],
                                 variant=key[1], primary=primary, post_hoc=bool(primary and POST_HOC_RE.search(spec)),
                                 results=len(results)))
    return rows


def protocol_check(e: dict) -> bool | None:
    """Where a saved protocol.verdict kept its seasons, the new protocol.verdict must agree with rescore()."""
    v = e.get("protocol_saved")
    if not v or not isinstance(v.get("seasons"), dict):
        return None
    sys.path.insert(0, str(ROOT / "scripts"))
    import protocol
    per = {}
    for s, d in v["seasons"].items():
        if not isinstance(d, dict) or d.get("gain") is None:
            return None
        a = d.get("mae_a") or (d["gain"] / d["pct"] if d.get("pct") else 1.0)     # the saved dict dropped the MAEs
        per[int(s)] = dict(d, n=d.get("n") or 1, mae_a=a, mae_b=d.get("mae_b") or a - d["gain"])
    try:
        new = protocol.verdict(per, subset=v.get("subset"), sound=v.get("sound"), seasons=tuple(sorted(per)), current=max(per))
    except (KeyError, TypeError, ZeroDivisionError):
        return None
    return bool(new["adopt"])


def run(col: dict | None = None) -> dict:
    col = col or collect()
    rows = rows_from(col)
    for e in rows:
        e["new"] = rescore(e)
        e["sens"] = {str(b): rescore(e, b)["status"] for b in (-1.5, -2.5)}
        pc = protocol_check(e)
        e["protocol_agrees"] = None if pc is None or e["new"]["new_pass"] is None else (pc == bool(e["new"]["new_pass"]))
        e.pop("protocol_saved", None)
    return {"rule": RULE, "refs": len(col["refs"]), "files": len(col["files"]), "other": col["other"], "rows": rows,
            "file_list": [{"path": f["path"], "branch": f["ref"].replace("origin/", ""), "on_main": f["on_main"],
                           "versions": f["versions"]} for f in col["files"]]}


def counts(rows, key=lambda e: e["new"]["status"]) -> dict:
    out: dict[str, int] = {}
    for e in rows:
        if e["primary"] or key(e) == "diagnostic":
            out[key(e)] = out.get(key(e), 0) + 1
    return dict(sorted(out.items()))


# ----------------------------------------------------------------------------- report

# Read by hand (24 Dec 2026) for the rows the re-score surfaces: where the change lives and whether it is on today.
NOTES = {
    ("later_r1_flat", "flat_030_rbwr"): {
        "mae_by_season": "see the table under 'The first case by hand' (RB median leg +0.03% / +1.14% / +0.57% / +0.77% / +0.05% / -0.34%)",
        "switch": "`later_weeks.DERIVED_R1_FLAT` (branch claude/later-r1-flat): OFF",
        "pick_right": "mean leg +2.50 points (z 6.3); median leg +2.29 points (z 5.6)",
        "mae": "mean leg, rest-of-season sums 9.424 to 9.336, +0.88% (z 7.0); median leg, weekly 4.7799 to 4.7633, +0.32% (z 6.0)",
        "realised": "mean leg +0.61% (2-SE, x0.69); median leg +0.05% (small win, x0.15)",
        "change": "Weeks after next: an RB's and a WR's number leans 30% toward the Base model (RB starters move 0.40 points a "
                  "week on average, 1.1 at the 95th percentile; a rest-of-season sum about 1.2). Future lineups, rest-of-season "
                  "values, waiver and trade ranks read it. Nothing moves this season: no week after next is left."},
    ("share_denominator", "part_n4"): {
        "switch": "`own_model.PART_POS = (\"WR\", \"TE\")`: already ON since 16 Dec as a fact fix under the owner's rule",
        "pick_right": "not saved", "mae": "served WR number -0.00% (z -0.2); targeted rows z +0.3",
        "mae_by_season": "-0.05% / +0.01% / +0.06% / +0.02% / +0.02% / -0.09% of the error (the registry line)",
        "realised": "about 0 (sound path, x0.16)",
        "change": "Nothing: it is already live at WR and TE. The flip only removes the note 'short of the sound path'."},
    ("triggered_recency", "grid pick 2021-25 per position"): {
        "switch": "`blend_model.TRIGGER_RECENT_POS = (\"RB\", \"WR\", \"TE\")`: already ON at all three under the owner's rule (on unless clearly harmful)",
        "pick_right": "not saved", "mae": "TE -0.01% (z -0.3); moved rows z -0.3",
        "mae_by_season": "-0.03% / -0.03% / +0.08% / -0.02% / -0.00% / -0.05% of the error (`reports/research_triggered_recency.md`; "
                         "the z by season was not saved, only the count 5 of 6 and 2026 z -1.10)",
        "realised": "about 0 (sound path, x0.16)",
        "change": "Nothing: it is already live. The protocol verdict beside the owner's rule now reads 'sound' at TE."},
    ("PART_N", "PART_N: derived per position, by cell"): {
        "switch": "`own_model.DERIVED_R4` / `R4_VALUES`: TE's values were dropped on the owner's word (23 Dec); RB and WR are on",
        "mae": "TE, proposed 2 against today's 4: pooled +0.01% (z +0.4); 2026 -0.03% (z -1.1); targeted rows (teammate out) z +1.0",
        "realised": "about 0",
        "change": "Nothing unless TE's Base priors are reopened: it would set the share-denominator window to 2 games at TE."},
    ("LEVEL_K", "LEVEL_K: proxy, derived per position"): {
        "switch": "`own_model.DERIVED_R4` / `R4_VALUES`: TE's values were dropped on the owner's word (23 Dec)",
        "mae": "TE, proposed 2: pooled -0.01% (z -0.6); 2026 -0.04% (z -1.9); its bound read is at z -1.8, so another condition may fail too",
        "realised": "none (the pooled gain is negative)",
        "change": "Nothing unless TE's Base priors are reopened."},
    ("wr_input_recent_targets", "xtgt_l4"): {"switch": "OFF: `reports/wr_fix.md` left it out as level ('the member already reads the last-4 share')"},
    ("Rule 1 share split by games played, served number", "split"): {
        "switch": "`model.SHARE_SPLIT_POS` is WR and TE: OFF at RB (the cell that fails), on at WR/TE by the owner's word"},
}


def _note(e):
    return NOTES.get((e["idea"], e["variant"]), {})


def _zs(ss) -> str:
    if not ss:
        return "not saved"
    return " / ".join(f"{d['z']:+.2f}" if d.get("z") is not None else "?" for _, d in sorted(ss.items(), key=lambda x: int(x[0])))


def _cells(e) -> dict:
    if e.get("seasons_by_cell"):
        return {k: v for k, v in e["seasons_by_cell"].items() if v}
    nm = e.get("numbers") or {}
    if nm.get("seasons"):
        return {e["cell"]: nm["seasons"]}
    return {}


def _name(e) -> str:
    return f"{e['idea']} / {e['variant']}" + (f" ({e['cell']})" if e["cell"] not in ("", "all") else "")


def _cand_paths(e) -> list:
    ps = [p for p in e["new"]["paths"] if not p["other_fail"] and not p["other_unknown"] and p["latest_fail"]]
    return ps or e["new"]["paths"]


def _failed(e) -> str:
    fs = []
    for p in _cand_paths(e):
        fs += [f"{p['path']}: {x}" for x in p["other_fail"] + p["latest_fail"]]
    return "; ".join(dict.fromkeys(fs))[:260] or "not saved"


def _known(e) -> str:
    nm = e.get("numbers") or {}
    bits = []
    if nm.get("pooled_z") is not None:
        bits.append(f"pooled z {nm['pooled_z']:+.2f}")
    if nm.get("current_z") is not None:
        bits.append(f"{CURRENT} z {nm['current_z']:+.2f}")
    if nm.get("targeted_z") is not None:
        bits.append(f"targeted z {nm['targeted_z']:+.2f}")
    if nm.get("k") is not None:
        bits.append(f"{nm['k']} of {nm['n']} won or tied")
    return ", ".join(bits) or "no numbers in the line"


def summary(out: dict) -> dict:
    rows = [e for e in out["rows"] if e["primary"]]
    st = lambda name: [e for e in rows if e["new"]["status"] == name]
    names = lambda es: [_name(e) for e in es]
    sens = {}
    for b in ("-1.5", "-2.5"):
        sens[b] = {"flips": names([e for e in rows if e["sens"][b] == "flip"]),
                   "reverse_flips": names([e for e in rows if e["sens"][b] == "reverse_flip"])}
    cand = [e for e in rows if e["new"].get("candidate")]
    return {"rule": RULE, "block_z": BLOCK_Z, "refs_read": out["refs"], "registry_files": out["files"],
            "other_format_files": len(out["other"]),
            "primaries": len({(e["file"], e["idea"], e["variant"]) for e in rows}),
            "decision_cells": sum(1 for e in rows if e["old_pass"] is not None),
            "recorded_fail": sum(1 for e in rows if e["old_pass"] is False),
            "recorded_pass": sum(1 for e in rows if e["old_pass"] is True),
            "candidates": names(cand), "flips": names(st("flip")), "stays_failed": names(st("stays_failed")),
            "undetermined": names(st("undetermined")), "fail_reason_not_saved": len(st("unknown_reason")),
            "failed_for_other_reasons_too": len([e for e in st("not_candidate") if e["new"].get("latest_among")]),
            "reverse_flips": names(st("reverse_flip")), "passes_not_recheckable": len(st("reverse_undetermined")),
            "holds": len(st("holds")), "sensitivity": sens,
            "post_hoc_never_adoptable": names([e for e in out["rows"] if e["post_hoc"]]),
            "round": ROUND, "changed_vs_round1": out.get("changed_vs_round1"),
            "reverse_flip_reasons": {_name(e): "; ".join(dict.fromkeys(c.get("why", "") for p in e["new"]["paths"] for c in p["clauses"]
                                                                        if c["state"] == "fail")) for e in st("reverse_flip")},
            "every_reverse_flip_is_a_season_below_the_cut": all(
                any(c.get("blocks") for p in e["new"]["paths"] for c in p["clauses"] if c["state"] == "fail")
                and not any(c["state"] == "fail" and not c.get("blocks") for p in e["new"]["paths"] if is_sound(p["path"]) for c in p["clauses"])
                for e in st("reverse_flip")),
            "triggered_recency_wr": next((e["new"]["status"] for e in rows if e["idea"] == "triggered_recency" and e["cell"] == "WR"), None),
            "protocol_disagreements": names([e for e in rows if e["protocol_agrees"] is False])}


def registry_lines(out: dict, at: str) -> list[dict]:
    lines = []
    for e in out["rows"]:
        if not e["primary"] or e["old_pass"] is None:
            continue
        n = e["new"]
        cl = [c for p in n["paths"] for c in p["clauses"]]
        lines.append({"kind": "result", "rule": RULE, "idea": e["idea"], "variant": e["variant"], "cell": e["cell"],
                      "branch": e["branch"], "source_file": e["file"],
                      "old": {"passes": e["old_pass"], "failed": _failed(e) if e["old_pass"] is False else None},
                      "new": {"passes": n["new_pass"], "path": n["path"], "status": n["status"],
                              "season_block": [b for c in cl for b in c.get("blocks", [])][:6],
                              "seasons_needed": next((c.get("need") for c in cl if c.get("need")), None),
                              "per_season_z": {k: {str(s): d.get("z") for s, d in v.items()} for k, v in _cells(e).items()} or None,
                              "adoptable": not e["post_hoc"]},
                      "flipped": n["status"] == "flip", "at": at})
    return lines


def markdown(out: dict) -> str:
    S = summary(out)
    rows = out["rows"]
    prim = [e for e in rows if e["primary"]]
    st = lambda name: [e for e in prim if e["new"]["status"] == name]
    L = []
    A = L.append
    A("# Season rule: past verdicts re-scored (24 Dec 2026, round 2; 25 Dec 2026, round 3)\n")
    A(round3_text(out))
    A("Owner, 24 Dec 2026: \"2026 should not be the final call every time\"; \"Equal season, veto only if clearly worse\"; "
      "past verdicts: \"Re-score, then ask me\". This is the re-score. **Nothing is switched on or off, no data file is "
      "rewritten and no saved registry line is changed.** Rule `" + RULE + "`. Round 1 was registered in "
      "`reports/registry/season_rule_20261224.jsonl` (primary `season_equal_block_z2`; its verdicts are in "
      "`reports/registry/season_rule_rescore.jsonl`, kept as written). Round 2 was registered before this re-score in "
      "`reports/registry/season_rule_r2_20261224.jsonl` (primary `sound_block_only_one_season_check`; its results are "
      "appended there). Scripts `scripts/dev/seasonrule/rescore.py` and `others.py`; rows `reports/season_rule_rescore.json`.\n")
    A(round2_text(out, S))
    A(f"**Read:** {S['registry_files']} registry files written by `protocol.Registry` (plus {S['other_format_files']} files in "
      f"other formats, listed at the end) on origin/main and the pushed claude branches ({S['refs_read']} refs, each file once), "
      f"holding {S['primaries']} primary variants and {S['decision_cells']} recorded pass/fail decisions "
      f"({S['recorded_fail']} fails, {S['recorded_pass']} passes; the other primaries derived a constant and recorded no verdict). "
      f"**Candidates** (failed only on a latest-season condition): {len(S['candidates'])}. **Flips: {len(S['flips'])}**, of which "
      "one would change a number (later-week RB); the other two are already live under the owner's own switch rule. "
      f"**Undetermined** (per-season numbers not saved): {len(S['undetermined'])}; a further {S['fail_reason_not_saved']} fails did "
      f"not save why they failed in the registry line (15 of them settled by hand as not candidates, below). **Reverse flips** (recorded passes the new rule would fail): {len(S['reverse_flips'])}; "
      f"{S['passes_not_recheckable']} more passes kept no per-season numbers and cannot be re-checked from the line.\n")
    A("The clause by path: on the 2-SE and small-win paths, a win or tie (z at least -1) in 4 of 6 seasons and no season, "
      "2026 included, clearly worse (z below -2); on the sound path, no season below -2 and no count. Season columns below "
      "are z by season, 2021 / 2022 / 2023 / 2024 / 2025 / 2026. \"Read as\" says which clause a condition got and why.\n")
    A("## Flips and candidates\n")
    for e in [x for x in prim if x["new"].get("candidate")]:
        n, note = e["new"], _note(e)
        A(f"### {_name(e)}: {'FLIPS to pass' if n['status'] == 'flip' else n['status'].replace('_', ' ')}\n")
        A(f"- **Miss size (MAE vs actual points), pooled:** {note.get('mae', _known(e))}.")
        A(f"- **Miss size by season, 2021 to 2026:** {note.get('mae_by_season', 'not saved')}.")
        A(f"- **Pick-right, close pairs:** {note.get('pick_right', 'not saved')}.")
        A(f"- **Old verdict:** failed. The condition that failed: {_failed(e)}.")
        A(f"- **New verdict:** {'passes' if n['new_pass'] else 'not decided' if n['new_pass'] is None else 'fails'}"
          + (f" ({n['path']})" if n["path"] else "") + ". Each latest-season condition read as the season clause:")
        A("\n| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Read as | Clause |\n|---|---|---|---|---|---|")
        seen = set()
        cells = _cells(e)
        for p in _cand_paths(e):
            for c in p["clauses"]:
                key = c["cond"].split(": latest")[0] if not cells or len(cells) == 1 else c["cond"]
                if (key, c.get("why")) in seen and len(cells) <= 1:
                    continue
                seen.add((key, c.get("why")))
                zs = next((_zs(v) for k, v in cells.items() if all(w in c["cond"] for w in k.split()[:2])), None) \
                    or (_zs(next(iter(cells.values()))) if len(cells) == 1 else c.get("why", "not saved") if c["state"] == "unknown" else
                        f"only the count and {CURRENT} were saved ({CURRENT} z {((e.get('numbers') or {}).get('current_z') or 0):+.2f}; the others at -1 or better)")
                A(f"| {c['cond']} | {zs} | {c.get('wins', '?')} of {c.get('n', '?')} | "
                  f"{', '.join(str(b[0]) for b in c.get('blocks', [])) or 'none'} | "
                  f"{'count and block' if c.get('count') else 'block only'} ({c.get('mode_from')}) | {c['state']} |")
        A("")
        A(f"- **Expected realised gain:** {note.get('realised', 'not computed')}.")
        A(f"- **Where it lives:** {note.get('switch', 'not found')}.")
        A(f"- **What switching it on would change:** {note.get('change', 'not read')}")
        A(f"- Source: `{e['file']}` on `{e['branch']}`" + (" (also on main)" if e["on_main"] else " (not on main)") + ".\n")
    A(FLAT_TEXT)
    A("## Undetermined: failed on a latest-season condition, per-season numbers not saved\n")
    A("Never a flip. Each needs its per-season z before the clause can be read.\n")
    A("| Name | Branch | What the line saved | Re-run needed |\n|---|---|---|---|")
    for e in st("undetermined"):
        A(f"| {_name(e)} | {e['branch']} | {_known(e)} | per-season gain and SE for this cell, and its targeted rows "
          f"(`scripts/dev/r4/r4run.py` wrote this line; see `reports/{Path(e["file"]).stem}.md`) |")
    A("\n## Fails that did not save why they failed\n")
    A(f"{S['fail_reason_not_saved']} recorded fails kept a pooled number but neither the failing condition nor a {CURRENT} "
      "number, so the registry line cannot say whether the latest season was the reason. They are not candidates and not "
      "flips; a hand read of each report (or a re-run that saves `protocol.verdict`'s output) would settle them.\n")
    A("| Registry file | Branch | Fails | Names |\n|---|---|---|---|")
    grp: dict = {}
    for e in st("unknown_reason"):
        grp.setdefault((Path(e["file"]).name, e["branch"]), []).append(f"{e['idea'].split(':')[0]} {e['cell']}".strip())
    for (f, b), ns in sorted(grp.items()):
        A(f"| {f} | {b} | {len(ns)} | {', '.join(ns)[:230]} |")
    A(HAND_TEXT)
    A("\n## Failed for other reasons too (a latest-season condition was among the failures)\n")
    A("These stay failed: replacing the latest-season condition leaves another registered condition failing.\n")
    A("| Name | Branch | Other failing condition | Saved numbers |\n|---|---|---|---|")
    for e in [x for x in st("not_candidate") if x["new"].get("latest_among")]:
        best = min(e["new"]["paths"], key=lambda p: len(p["other_fail"]) + len(p["other_unknown"]))     # the path nearest to passing
        oth = [f"{best['path']}: {x}" for x in best["other_fail"] + best["other_unknown"]] or ["a condition not saved"]
        A(f"| {_name(e)} | {e['branch']} | {'; '.join(oth)[:150]} | {_known(e)} |")
    A("\n## Diagnostics and post-hoc variants: never adoptable\n")
    A("A variant that was not its idea's registered primary, or whose own registration says it was exploratory or chosen "
      "after seeing a result, cannot flip to an adoption whatever the clause says.\n")
    A("| Name | Branch | Why | Under the clause |\n|---|---|---|---|")
    for e in [x for x in rows if x["post_hoc"]]:
        A(f"| {_name(e)} | {e['branch']} | its registration calls it exploratory / chosen after an earlier round | "
          f"{'would pass' if e['new'].get('would_pass') else 'not decided from saved numbers'}; never adoptable |")
    nd = out.get("rows_not_primary", sum(1 for x in rows if not x["primary"]))
    A(f"| {nd} other non-primary result lines in the same files | | registered as diagnostics | not re-scored |")
    A("\n## Reverse flips: recorded passes the new rule would fail (diagnostic `reverse_flips`)\n")
    A("The amended rule is stricter than the old one in one place only: any past season below z -2 blocks, on every path. "
      "The sound path has no season count (round 1 gave it one; that is withdrawn). "
      f"Every reverse flip below is a season below the cut: **{'yes' if S['every_reverse_flip_is_a_season_below_the_cut'] else 'NO'}**. "
      "**Nothing is switched off.**\n")
    A("| Name | Branch | Recorded path | What blocks now | z by season, 2021 to 2026 | On today? |\n|---|---|---|---|---|---|")
    for e in st("reverse_flip"):
        why = "; ".join(dict.fromkeys(c.get("why", "") for p in e["new"]["paths"] for c in p["clauses"] if c["state"] == "fail"))
        nm = e.get("numbers") or {}
        zs = _zs(nm.get("seasons")) if nm.get("seasons") else f"only the count saved: {nm.get('k')} of {nm.get('n')} won or tied, {CURRENT} z {(nm.get('current_z') or 0):+.2f}"
        A(f"| {_name(e)} | {e['branch']} | {e.get('note') and "'sound' by its own read (the line's sound_z_ok flag is False)" or 'sound'} | {why} | {zs} | {_note(e).get('switch', 'not found')} |")
    A(f"\n{S['passes_not_recheckable']} more recorded passes saved no per-season z (or only a count with a past season below "
      "-1 whose z was not kept), so a past-season block cannot be ruled in or out from the line:\n")
    grp = {}
    for e in st("reverse_undetermined"):
        grp.setdefault((Path(e["file"]).name, e["branch"]), []).append(e["cell"])
    A("| Registry file | Branch | Passes not re-checkable |\n|---|---|---|")
    for (f, b), ns in sorted(grp.items()):
        A(f"| {f} | {b} | {len(ns)} |")
    A("\n## How much rests on the cut (diagnostic `block_z_sensitivity_r2`)\n")
    A("The amended re-score at two other cuts. The rule's cut is -2.0, fixed in round 1 and not re-tuned.\n")
    A("| Block cut | Flips | Reverse flips |\n|---|---|---|")
    for b, d in (("-1.5", S["sensitivity"]["-1.5"]), ("-2.0 (the rule)", {"flips": S["flips"], "reverse_flips": S["reverse_flips"]}),
                 ("-2.5", S["sensitivity"]["-2.5"])):
        A(f"| {b} | {len(d['flips'])}: {'; '.join(d['flips']) or 'none'} | {len(d['reverse_flips'])}: {'; '.join(d['reverse_flips']) or 'none'} |")
    A("\nUnder the old rule (the latest season a veto, no block on past seasons) every row above reads as recorded: 0 flips, 0 reverse flips.\n")
    A(others_text(out))
    A("## Other-format registries (not written by `protocol.Registry`)\n")
    A("Listed, not re-scored by the script. \"Mentions\" = the text has 2026 or 'latest' near a z or 'worse'.\n")
    A("| File | Branch | On main | Mentions a latest-season number | Read |\n|---|---|---|---|---|")
    for o in out["other"]:
        nm = Path(o["path"]).name
        A(f"| {nm} | {o['ref'].replace('origin/', '')} | {'yes' if o['on_main'] else 'no'} | {'yes' if o['mentions_latest'] else 'no'} | "
          f"{OTHER_READ.get(nm, 'numbers file beside a registry of the same name, or a note; no verdict of its own' if o['path'].endswith(('.json', '.md')) else 'not re-scored')} |")
    A("\n## What this did not do\n")
    A("- No scoring was re-run and nothing was fitted: every number is one a past run saved.\n"
      "- Where a registry line kept only a summary, the failing condition is rebuilt from the saved z values with the "
      "sound path taken as open; rows where that rebuild disagrees with the recorded verdict are in the tables above as "
      "'did not save why', not guessed.\n"
      f"- `protocol.verdict` (the new rule) was called on every saved verdict that kept its per-season rows; it disagrees "
      f"with this script on {len(S['protocol_disagreements'])} row(s)"
      + (f" ({'; '.join(S['protocol_disagreements'])}: a result the registry refused as not the primary, so not a season matter)" if S["protocol_disagreements"] else "") + ".\n"
      "- The own-model switch was re-read from saved tables only; nothing was re-scored against the live design. The "
      "hurt-family blocks were rebuilt in memory from the raw cache for the per-season numbers the saved table lacks; "
      "`data/returns_params.json` and `data/own_switch.json` were not written.\n"
      "- 'No 2026 rows' stays a failure only when the current season is entirely absent from the scored frame (a broken "
      "frame). No re-scored verdict turned on it.\n")
    A("## Questions for the owner\n")
    A(questions_text(out, S))
    return "\n".join(L) + "\n"


FLAT_TEXT = """### The first case by hand: later_r1_flat / flat_030_rbwr

Registered rule (branch claude/later-r1-flat, `reports/registry/later_weeks_r1_flat.jsonl`): both legs must pass; a leg
passes when `protocol.verdict` adopts and (1) pick-right z is -1 or better, (2) its other loss pooled z is -1 or better,
(3) at RB and at WR separately pooled, 2026 and starters z are each -1 or better, (4) TE scores exactly 0.

| Leg, rows | Miss size, pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Won or tied | Old check 3 | Clause |
|---|---|---|---|---|---|---|---|---|---|---|
| Median leg (weekly MAE), RB | +0.42% (z 4.3) | +0.14 | +4.34 | +1.99 | +3.54 | +0.30 | -1.64 | 5 of 6 | **failed** (2026 z -1.638) | passes |
| Median leg, WR | +0.43% (z 4.7) | +2.10 | +1.74 | +2.89 | +2.06 | +1.29 | +1.41 | 6 of 6 | held | passes |
| Mean leg (rest-of-season sums), RB | +1.02% (z 5.0) | +2.03 | +3.53 | +1.63 | +2.69 | +1.32 | -1.00 | 6 of 6 | held (2026 z -0.997) | passes |
| Mean leg, WR | +1.21% (z 5.3) | +1.94 | +1.57 | +4.83 | +2.07 | +2.06 | +0.87 | 6 of 6 | held | passes |
| Median leg, all rows | +0.32% (z 6.0) | +1.78 | +4.21 | +3.47 | +3.53 | +1.33 | +0.40 | 6 of 6 | protocol: small win | passes |
| Mean leg, all rows | +0.88% (z 7.0) | +2.61 | +4.17 | +5.48 | +2.83 | +2.27 | +0.56 | 6 of 6 | protocol: 2-SE | passes |

Miss size by season, side by side (gain as % of the error on that cell's rows; + is better; from
`position_cells_leg_loss` in `reports/later_weeks_r1_flat.json`; project-manager review, 24 Dec, also re-run through
`protocol.verdict`: RB median cell adopts on small win, 5 of 6, no season blocked, 2026 z -1.638):

| Leg, rows | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Median leg, RB | +0.42% | +0.03% | +1.14% | +0.57% | +0.77% | +0.05% | -0.34% |
| Median leg, WR | +0.43% | +0.55% | +0.38% | +0.57% | +0.42% | +0.28% | +0.34% |
| Mean leg, RB | +1.02% | +1.01% | +2.02% | +0.76% | +1.41% | +0.55% | -0.27% |
| Mean leg, WR | +1.21% | +1.22% | +0.92% | +2.09% | +0.98% | +1.19% | +0.54% |

RB gained in each of 2021-25 on both legs and lost in 2026 (gain -0.34% on the median leg, -0.27% on the mean leg). Its
worst season z is -1.64, above the -2 block. By hand and by the script the result is the same: check 3 at RB now holds on
the median leg, both legs pass, **the primary passes**. Pick-right on close pairs: mean leg +2.50 points (z 6.3), median
leg +2.29 points (z 5.6). Round 2 reads check 3 (a "z >= -1" check) as the sound form, the season check alone; RB's median
cell has 5 of 6 seasons won or tied, so it passes under either reading.

Wiring the registered rule implies, now that both legs pass: one switch, OFF, 0.30 at RB and WR on both bases. The report
recorded two readings while the median leg failed: by leg (mean basis RB and WR, median basis nothing) and by position
(mean basis RB and WR, median basis WR only). What is wired on the branch is the part both agreed on: the mean basis
(`R1_FLAT_BASES = ("mean",)`), behind `later_weeks.DERIVED_R1_FLAT`, OFF. The owner has already said "WR-only on for
2027" for the post-hoc WR-only version (`later_r1_flat_wr`, never adoptable by itself). The open question is whether RB
joins, and whether the median basis is wired too.
"""

HAND_TEXT = """
Read by hand, 24 Dec (the numbers files that sit in `reports/registry/` beside these lines):

- **stage11_base_priors (15 of the 20):** `reports/registry/stage11_base_priors.json` keeps the 17 nested-pick verdicts.
  Each was judged with the sound path closed and each fails first on "pooled gain not above 2 SE" (z -1.8 to +1.6).
  None fails only on the latest season: not candidates.
- **The other 5** (healthy_share RB, rz_window WR and ALL, rz_vacated_RB, MIN_START_GAIN at the derived q) kept a pooled
  z between -0.9 and -0.2 and nothing else. Their reports' numbers files hold no saved verdict that fails only on the
  latest season for the primary variant. They stay failed until a re-run saves the per-season rows.
- **Cells and variants that fail only on the latest season but are not a registered primary decision** (listed, never
  adoptable from here): in `derive_qb_priors_input.json` the WR cell of `qc_dvol` (2026 z -1.60, 4 of 6 won or tied; the
  primary is judged on RB+WR+TE together, which fails pooled, z -1.33) and the diagnostics `qc_d` (WR), `qc_d + qc_dvol`
  (WR), `qc_dvol, old priors`, `qc_qvol` (all, WR, TE); `l5_for_l4` in `keeper_last6.json` (2026 z -1.3, 3 of 6: the
  count fails anyway); `served_045` in `qb_in_doubt_cut.json`; `window_only` (TE) in `research_healthy_share.json`
  (2026 z -1.33, 5 of 6); `rb_split10`, `te_x10`, `rb_keyf` in `research_rz_weight.json` (3, 4 and 3 of 6).
"""

OTHER_READ = {
    "stage11_base_priors.json": "read by hand: 17 saved verdicts, each fails on pooled z with the sound path closed; none fails only on the latest season",
    "redo_r4_base_priors.json": "read by hand: per cell pooled, 2026 and the targeted ('bound') cell; no per-season rows (PART_N TE stays undetermined; LEVEL_K TE also fails its targeted cell, z -1.8)",
    "derive_qb_priors_input.json": "read by hand: 7 cells or diagnostics fail only on the latest season; none is a registered primary decision (see above)",
    "keeper_last6.json": "read by hand: diagnostic l5_for_l4 fails only on 2026 and on the count (3 of 6); the primary l6_for_l4 passed",
    "qb_in_doubt_cut.json": "read by hand: diagnostic served_045 fails the small-win path only on 2026; the primary passed",
    "derive_qb_priors.json": "read by hand: 13 saved verdicts, none fails only on the latest season",
    "keeper_recent_role.json": "read by hand: 10 saved verdicts, none fails only on the latest season",
    "hi_line_check_20261216.json": "read by hand: 2 saved verdicts, none fails only on the latest season",
    "rival_demand_20261217.jsonl": "read by hand: lines keyed 'registered'; a claims-demand derivation, no adoption verdict, no latest-season condition",
    "player_effect_banded.json": "read by hand: a shadow challenger's registration (never promoted); no verdict to re-score",
}

def _key(e) -> str:
    return " | ".join((Path(e["file"]).name, e["idea"], e["variant"], e["cell"]))


def changed_vs_round1(out: dict) -> dict:
    """Round 1's saved statuses (reports/season_rule_rescore.json at ROUND1_COMMIT) against this run's."""
    txt = git("show", f"{ROUND1_COMMIT}:reports/season_rule_rescore.json")
    try:
        old = {_key(e): e["new"]["status"] for e in json.loads(txt)["rows"]}
    except (ValueError, KeyError):
        return {"read": False, "rows": []}
    new = {_key(e): e["new"]["status"] for e in out["rows"] if e["primary"] or e["post_hoc"]}
    rows = [{"row": k, "round1": old.get(k), "round2": new.get(k)} for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)]
    return {"read": True, "round1_rows": len(old), "round2_rows": len(new), "rows": rows}


def _pc(x, d=2) -> str:
    return "not saved" if x is None else f"{100 * x:+.{d}f}%"


def _zrow(zs: dict | None) -> str:
    if not zs:
        return "not saved"
    return " / ".join("none" if zs[k] is None else f"{zs[k]:+.2f}" for k in sorted(zs))


def changed_vs_r2(out: dict) -> dict:
    """Every verdict whose answer moved from round 2's saved file (R2_COMMIT) to this run, on the same set:
    registry decisions (status not no_decision / diagnostic), own-model switch tables, hurt-family rows."""
    try:
        old = json.loads(git("show", f"{R2_COMMIT}:reports/season_rule_rescore.json"))
    except (subprocess.CalledProcessError, ValueError):
        return {"read": False}
    key = lambda e: (e["file"], e["idea"], e["variant"], e.get("cell"))  # noqa: E731
    om = {key(e): e for e in old["rows"]}
    dec = lambda e: e["new"]["status"] not in ("no_decision", "diagnostic")  # noqa: E731
    same = [e for e in out["rows"] if key(e) in om and dec(om[key(e)])]
    ch = []
    for e in same:
        a, b = om[key(e)]["new"], e["new"]
        if (a.get("new_pass"), a.get("status")) != (b.get("new_pass"), b.get("status")) or b.get("guard"):
            nm = e.get("numbers") or {}
            ch.append({"kind": "registry", "row": f"{e['idea']} / {e['variant']} ({e.get('cell') or 'all'})",
                       "before": a.get("status"), "after": b.get("status"), "passes_before": a.get("new_pass"),
                       "passes_after": b.get("new_pass"), "guard": b.get("guard"), "pooled_z": nm.get("pooled_z"),
                       "targeted_z": nm.get("targeted_z"),
                       "seasons_z": {s: (v or {}).get("z") for s, v in sorted((nm.get("seasons") or {}).items())}})
    osw = {(r["source"], r["table"], r["pos"]): r for r in old.get("switch", {}).get("rows", [])}
    nsw = (out.get("switch") or {}).get("rows", [])
    for r in nsw:
        a = osw.get((r["source"], r["table"], r["pos"]))
        if a is not None and (a["new"] != r["new"] or r.get("guard")):
            ch.append({"kind": "switch", "row": f"{r['source']} {r['table']} {r['pos']}", "before": a["new"], "after": r["new"],
                       "passes_before": a["new"], "passes_after": r["new"], "guard": r.get("guard") and [r["guard"]["season"], r["guard"]["z"]],
                       "pooled_z": r.get("pooled_z"), "pooled_pct": r.get("pooled_pct"), "seasons_z": r.get("z_by_season")})
    ret = out.get("returns") or {}
    oret = old.get("returns") or {}
    nret = 0
    for part in ("week", "later"):
        orow = {(r["group"], r["name"]): r for r in (oret.get(part) or [])}
        for r in ret.get(part) or []:
            a = orow.get((r["group"], r["name"]))
            nret += a is not None
            if a is not None and (a["new"] != r["new"] or r.get("guard")):
                g = r.get("guard")
                ch.append({"kind": "returns", "row": f"{part} {r['group']} {r['name']}", "before": a["new"], "after": r["new"],
                           "passes_before": a["new"], "passes_after": r["new"], "guard": g and [int(g["season"]), g["z"]],
                           "pooled_z": r.get("z"), "brier_gain": r.get("brier_gain"), "n": r.get("n"), "seasons_z": r.get("z_by_season")})
    to_guard = [c for c in ch if c["passes_after"] and not c["passes_before"] and c["guard"]]
    other_way = [c for c in ch if c["passes_before"] and not c["passes_after"]]
    newly_blocked = [c for c in ch if c["passes_before"] is not False and c["passes_after"] is False]
    found = {(c["kind"], c["row"]): [int(c["guard"][0]), round(c["guard"][1], 2)] for c in to_guard}
    new_rows = [{"row": f"{e['idea']} / {e['variant']} ({e.get('cell') or 'all'})", "status": e["new"]["status"],
                 "guard": e["new"].get("guard")} for e in out["rows"] if key(e) not in om and dec(e)]
    return {"read": True, "commit": R2_COMMIT, "registry_decisions": len(same), "switch_tables": len(nsw),
            "hurt_family_rows": nret, "changed": ch, "flips_to_guard": len(to_guard), "other_way": len(other_way),
            "newly_blocked": len(newly_blocked), "found": {f"{k[0]}: {k[1]}": v for k, v in found.items()},
            "expected": {f"{k[0]}: {k[1]}": v for k, v in R3_EXPECTED.items()},
            "acceptance": found == {k: v for k, v in R3_EXPECTED.items()} and not other_way and not newly_blocked,
            "rows_added_since_r2": len(new_rows), "rows_added_with_guard": [r for r in new_rows if r["guard"]]}


def round3_text(out: dict) -> str:
    c = out.get("changed_vs_r2") or {}
    if not c.get("read"):
        return "## Round 3: adopt with guard\n\nRound 2's saved file could not be read: no what-changed table.\n"
    z = lambda x: "n/a" if x is None else f"{x:+.2f}"  # noqa: E731
    L = ["## Round 3: adopt with guard (25 Dec 2026): every verdict that changed\n",
         f"Rule `{RULE}` (`protocol.season_guard`; `reports/one_season_blocks.md` section 2): one season clearly worse "
         "(z < -2) is remembered by a season guard, not a veto; two or more block, and so does the latest complete season "
         "with a measured cause (no recorded verdict named a cause subset before scoring, so that clause blocks none here). "
         f"Pre-registered in `reports/registry/adopt_and_guard_20261225.jsonl` (primary `{R3_PRIMARY}`). Compared with "
         f"round 2's saved file (commit {c['commit']}) on the same set: {c['registry_decisions']} registry decisions, "
         f"{c['switch_tables']} own-model switch tables, {c['hurt_family_rows']} hurt-family rows.\n",
         f"**Acceptance: {'PASS' if c['acceptance'] else 'FAIL'}.** Flips to adopt-with-guard: {c['flips_to_guard']} "
         f"(registered: 4); the other way: {c['other_way']}; newly blocked: {c['newly_blocked']}.\n",
         "| Verdict | Kind | Before | After | Season remembered (z) | Miss size pooled z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in c["changed"]:
        ss = {str(k): v for k, v in (r.get("seasons_z") or {}).items()}
        g = r.get("guard")
        L.append(f"| {r['row']} | {r['kind']} | {r['before']} | {r['after']} | {g and f'{g[0]} ({g[1]:+.2f})'} | "
                 f"{z(r.get('pooled_z'))}{' (Brier)' if r['kind'] == 'returns' else ''} | "
                 + " | ".join(z(ss.get(str(y))) for y in range(2021, 2027)) + " |")
    L.append(f"\nRegistry rows added since round 2 (not in the registered set, reported only): {c['rows_added_since_r2']}; "
             f"with a guard: {len(c['rows_added_with_guard'])}.\n")
    return "\n".join(L) + "\n"


def round2_text(out: dict, S: dict) -> str:
    ch = out.get("changed_vs_round1") or {}
    sw, rt = out.get("switch") or {}, out.get("returns") or {}
    L = ["## Round 2: what changed and why\n"]
    L.append("The chief of staff's review of round 1 found the brief wrong on one point: the owner's sound-and-not-harmful path "
             "(27 Nov: \"If our data makes sense but doesn't approve our rating, it should still be included\") is meant to be the "
             "looser path, and round 1 had given it the 4-of-6 season count. Round 2 takes the count off the sound path (pooled z "
             "at least -1, targeted rows z at least -1, no season below -2), keeps it on the 2-SE and small-win paths, and puts "
             "the own-model switch and the hurt-family verdicts on the same season check.\n")
    L.append(f"- **Past verdicts, flips: {len(S['flips'])}, the same {len(S['flips'])} as round 1.** Miss size (MAE vs actual points) and pick-right for each:")
    for e in [x for x in out["rows"] if x["primary"] and x["new"]["status"] == "flip"]:
        n = _note(e)
        L.append(f"  - {_name(e)}: {n.get('mae', 'not saved')}; pick-right on close pairs: {n.get('pick_right', 'not saved')}.")
    L.append(f"- **Undetermined: {len(S['undetermined'])}**, the same as round 1 ({'; '.join(S['undetermined']) or 'none'}).")
    L.append(f"- **Reverse flips: {len(S['reverse_flips'])}** (round 1: 3): " + "; ".join(f"{k}: {v}" for k, v in S["reverse_flip_reasons"].items()) + ".")
    tw = S.get("triggered_recency_wr")
    L.append("- **Expectation registered in advance:** triggered recency at WR is no longer a reverse flip: "
             + ("**confirmed**" if tw != "reverse_flip" else "**REFUTED**")
             + (". It is now 'not re-checkable': its registry line kept only the count (3 of 6 won or tied) and 2026 (z +2.05), "
                "so whether one of the three past seasons under z -1 is also under -2 cannot be read from it. By season the report "
                "kept the gain only (-0.00% / -0.06% / -0.10% / +0.09% / -0.05% / +0.08% of the error), not the z. Miss size pooled "
                "-0.01% (z -0.4); pick-right not saved." if tw == "reverse_undetermined" else f" (status {tw}).")
             + " Every remaining reverse flip is a season below z -2: "
             + ("**confirmed**." if S["every_reverse_flip_is_a_season_below_the_cut"] else "**REFUTED**."))
    if ch.get("read"):
        L.append(f"- **Row by row against round 1** ({ch['round1_rows']} rows then, {ch['round2_rows']} now): "
                 + ("; ".join(f"{r['row']}: {r['round1']} -> {r['round2']}" for r in ch["rows"]) or "no row changed")
                 + ". No other row moved: no other recorded pass or candidate sat on the sound path with fewer than 4 of 6 seasons.")
    if sw:
        fl = sw.get("flips") or []
        L.append(f"- **Own-model switch (diagnostic `switch_verdict_flips`): {len(fl)} saved verdict(s) differ**: "
                 + ("; ".join(f"{r['pos']} in `{r['source']}` {'on' if r['old'] else 'off'} -> {'on' if r['new'] else 'off'} "
                              f"({'; '.join(r['new_reasons'] or r['old_reasons'])}; miss size {_pc(r['pooled_pct'])}, z {r['pooled_z']})" for r in fl) or "none")
                 + f". {len(sw.get('not_recheckable') or [])} older saved verdicts kept no per-season z. `data/own_switch.json` is untouched.")
    if rt:
        fl = rt.get("flips") or []
        L.append(f"- **Hurt-family verdicts (diagnostic `returns_verdict_flips`): {len(fl)} group(s) differ**: "
                 + ("; ".join(f"{r['name']} ({'this week' if r['group'] != 'later' else 'later weeks'}) "
                              f"{'served' if r['old'] else 'not served'} -> {'served' if r['new'] else 'not served'}" for r in fl) or "none")
                 + ". `data/returns_params.json` is untouched.")
    L.append("- **Sensitivity (diagnostic `block_z_sensitivity_r2`):** at -1.5, "
             f"{len(S['sensitivity']['-1.5']['flips'])} flips and {len(S['sensitivity']['-1.5']['reverse_flips'])} reverse flips; at -2.5, "
             f"{len(S['sensitivity']['-2.5']['flips'])} and {len(S['sensitivity']['-2.5']['reverse_flips'])}. Table below.\n")
    return "\n".join(L)


def others_text(out: dict) -> str:
    sw, rt = out.get("switch"), out.get("returns")
    if not sw and not rt:
        return ""
    L = ["## Other verdicts that read the latest season\n"]
    L.append("`own_model.switch_verdict` and `returns_fit.week_verdict` / `later_verdict` now read `protocol.season_check` "
             "(no season below z -2) where they read \"the current season's z at least -1\". Old against amended, on what was "
             "saved. **Nothing is switched and no data file is rewritten.**\n")
    if sw:
        L.append("### The own-model switch (diagnostic `switch_verdict_flips`)\n")
        L.append("Our own model against the live (matrix) design, per position; gain + = ours better. Old rule: " + sw["old_rule"]
                 + ". Amended: " + sw["amended_rule"] + ". Pick-right on close pairs: not saved in any of these tables.\n")
        L.append("| Table | Pos | Miss size, pooled (MAE) | Pooled z | Won or tied | z by season, 2021 to 2026 | Old | Amended | Why |\n|---|---|---|---|---|---|---|---|---|")
        for r in sw["rows"]:
            mae = f" ({r['mae'][0]} -> {r['mae'][1]})" if r.get("mae") else ""
            why = "; ".join(r["new_reasons"] or []) if r["new"] is False else r.get("why", "") if r["new"] is None else ""
            if r["old"] is False and r["new"] is False:
                why = "; ".join(r["old_reasons"])
            L.append(f"| `{r['source'][8:]}` {r['table']} | {r['pos']} | {_pc(r['pooled_pct'])}{mae} | {r['pooled_z']} | {r['wins_or_ties']} of 6 | "
                     f"{_zrow(r['z_by_season'])} | {'on' if r['old'] else 'off'} | "
                     f"{'**' if r['differs'] else ''}{'on' if r['new'] else 'not re-checkable' if r['new'] is None else 'off'}{'**' if r['differs'] else ''} | {why} |")
        L.append("")
        for r in sw["flips"]:
            L.append(f"- **{r['pos']} flips {'on' if r['old'] else 'off'} -> {'on' if r['new'] else 'off'}** in `{r['source']}`: "
                     f"miss size pooled {_pc(r['pooled_pct'])} (z {r['pooled_z']}); by season "
                     + " / ".join(_pc(r["pct_by_season"][k]) for k in sorted(r["pct_by_season"])) + f"; {r['wins_or_ties']} of 6 won or tied; "
                     + "; ".join(r["new_reasons"] or r["old_reasons"]) + ". Pick-right: not saved.")
        of = sw.get("old_false_only_on_current") or []
        L.append("- Saved verdicts that were off only because of the current season: "
                 + ("; ".join(f"{r['pos']} in `{r['source']}` {r['table']}" for r in of) or "none in the tables read") + ".")
        nr = sw.get("not_recheckable") or []
        if nr:
            L.append(f"- Not re-checkable ({len(nr)}): " + "; ".join(f"{r['pos']} in `{r['source'][8:]}` {r['table']} ({r['why']})" for r in nr)
                     + ". These are older research tables; `reports/own_model.json` is the table the switch is judged on.")
        o = sw["own_switch"]
        L.append(f"- **`data/own_switch.json` (read only):** every position is on. Owner overrides are recorded for "
                 f"{', '.join(o['owner_overrides'])}. On the saved table those positions pass the old rule "
                 f"({', '.join(o['overrides_not_needed_under_the_old_rule']) or 'none'}) and the amended rule "
                 f"({', '.join(o['overrides_not_needed_under_the_amended_rule']) or 'none'}) alike, so no override stops being needed "
                 "because of the amendment; they were already not needed on this table (the file's own WR note says as much). "
                 f"On with neither a passing amended verdict nor an override: {', '.join(o['on_without_a_passing_verdict_or_override']) or 'none'}.\n")
    if rt:
        L.append("### The hurt-family verdicts (diagnostic `returns_verdict_flips`)\n")
        L.append("A player hurt in the game just played. Old rule: " + rt["old_rule"] + ". Amended: " + rt["amended_rule"] + ".\n")
        if rt.get("week"):
            L.append(f"**This week's chance** (adopted on calibration, the stated exception; from {rt['week_basis']}"
                     + (f"; the in-memory rebuild gives the same verdict for every group: {'yes' if rt.get('week_rebuild_agrees') else 'NO'}" if "week_rebuild_agrees" in rt else "")
                     + "). Brier gain + = the family's chance is closer than today's reading.\n")
            L.append("| Group | n | Brier gain | z | z by season, 2021 to 2026 | Judged on | Old | Amended |\n|---|---|---|---|---|---|---|---|")
            for r in rt["week"]:
                L.append(f"| {r['name']} | {r['n']} | {r['brier_gain']} | {r['z']} | {_zrow(r['z_by_season'])} | {r['judged']} | "
                         f"{'served' if r['old'] else 'not served'} | {'**' if r['differs'] else ''}{'served' if r['new'] else 'not served'}{'**' if r['differs'] else ''} |")
            L.append("")
        else:
            L.append(f"This week's chance: {rt.get('week_not_rescored')}.\n")
        if rt.get("later") is not None:
            L.append(f"**Later weeks** (rest-of-season points, absolute error; {rt['later_basis']}). The saved table kept only the "
                     "pooled z and 2026's.\n")
            L.append("| Group | n | Miss size (MAE today -> family) | Pooled | z | z by season, 2021 to 2026 | Old | Amended |\n|---|---|---|---|---|---|---|---|")
            for r in rt["later"]:
                L.append(f"| {r['name']} | {r['n']} | {r['mae'][0]} -> {r['mae'][1]} | {r['pct']}% | {r['z']} | {_zrow(r['z_by_season'])} | "
                         f"{'passes' if r['old'] else 'fails'} | {'**' if r['differs'] else ''}{'passes' if r['new'] else 'fails'}{'**' if r['differs'] else ''}"
                         f"{'' if r['judged'] == 'own rows' else ' (under 30 rows)'} |")
            L.append("")
            if "rebuild_identical" in rt:
                d = [f"{k} n {a} -> {b}, z {c} -> {e}" for sec in rt["rebuild_matches_saved"].values() for k, (a, b, c, e) in sec.items() if (a, c) != (b, e)]
                L.append("The rebuild reads today's raw cache, so it is not the saved table to the digit: "
                         + ("identical." if rt["rebuild_identical"] else f"{len(d)} group numbers moved ({'; '.join(d[:6])}{'; ...' if len(d) > 6 else ''}); "
                            + ("no verdict moved with them: the rebuilt week verdicts equal the saved blocks' and the groups passing the later-weeks rule are the saved ones."
                               if rt.get("week_rebuild_agrees") and not rt["served_set_would_change"]["later_passes"] else "A VERDICT MOVED WITH THEM: see the tables.")) + "\n")
        else:
            L.append(f"Later weeks: {rt.get('later_not_rescored')}.\n")
        for r in rt["flips"]:
            L.append(f"- **{r['name']} ({'this week' if r['group'] != 'later' else 'later weeks'}) flips "
                     f"{'served' if r['old'] else 'not served'} -> {'served' if r['new'] else 'not served'}:** n {r['n']}, "
                     + (f"Brier gain {r['brier_gain']} (z {r['z']})" if r["group"] != "later" else f"points {r['pct']}% (z {r['z']})")
                     + f"; z by season {_zrow(r['z_by_season'])}."
                     + (f" This week's points on the same rows (MAE today -> family): {r['points_week']['mae_base']} -> {r['points_week']['mae_new']} "
                        f"({r['points_week']['pct']}%, z {r['points_week']['z']})." if r.get("points_week")
                        else " Miss size in points for this group: not saved (the points records hold RB, WR and TE rows only)." if r["group"] == "pos" else ""))
        if not rt["flips"]:
            L.append("- No group's verdict differs.")
        sc, sv, am = rt["served_set_would_change"], rt["saved_table"], rt["amended"]
        L.append(f"- **Would the served set change if refitted?** This week: {'yes' if sc['week'] else 'no'} (injury groups served "
                 f"{len(sv['week_served'])} -> {len(am['week_served'])}; positions {', '.join(sv['week_pos_served'])} -> "
                 f"{', '.join(am['week_pos_served'])}). Later weeks: the groups that pass the points rule are "
                 f"{', '.join(am['later_passes'] or []) if am['later_passes'] is not None else 'not re-scored'} "
                 f"(saved: {', '.join(sv['later_passes'] or [])}); the served set stays `returns.HURT_SERVED` = {sc['HURT_SERVED']} "
                 "unless `hurt-served --later-by-rule` is run. **Nothing was refitted or written.**\n")
    return "\n".join(L)


def questions_text(out: dict, S: dict) -> str:
    sw, rt = out.get("switch") or {}, out.get("returns") or {}
    Q = ["**RB joins WR in later weeks for 2027? (yes / no)** Registered primary `flat_030_rbwr` now passes: RB+WR together, "
         "miss size on rest-of-season sums +0.88% (z 7.0), weekly +0.32% (z 6.0), pick-right +2.5 points (z 6.3); RB alone "
         "+1.02% on sums (z 5.0), seasons 2021-25 all up, 2026 z -1.0 (sums) and -1.6 (weekly). Off until you say.",
         "**If RB joins: both bases, as the registered rule says when both legs pass? (yes / no; no = mean basis only, as "
         "wired)** Median leg: weekly +0.32%, expected realised +0.05%; mean leg: sums +0.88%, expected realised +0.61%."]
    for r in sw.get("flips") or []:
        Q.append(f"**{r['pos']} stays on our own model? (yes / no)** On the saved table the amended switch verdict is "
                 f"{'on' if r['new'] else 'off'} where the old one was {'on' if r['old'] else 'off'}: "
                 + "; ".join(r["new_reasons"] or r["old_reasons"]) + f". Miss size against the live design pooled {_pc(r['pooled_pct'])} "
                 f"(z {r['pooled_z']}), {r['wins_or_ties']} of 6 won or tied; pick-right not saved. It is on today with no override "
                 "recorded; your standing rule (30 Nov: everything on our own model) would keep it on, written down as an "
                 "override like RB's. 2023's z is 0.04 past the cut.")
    for r in rt.get("flips") or []:
        if r["group"] == "pos":
            Q.append(f"**Refit the hurt-family table so a {r['name']} hurt in his last game stops reading the family's chance this week? "
                     f"(yes / no; no = keep {r['name']} served)** Amended verdict: not served, because one past season is clearly worse "
                     f"(z by season {_zrow(r['z_by_season'])}); pooled the family is closer (Brier gain {r['brier_gain']}, z {r['z']}, "
                     f"n {r['n']}). If refitted, such a {r['name']} reads today's chance (0 for a left-over Out) and a starting "
                     f"{r['name']} is no longer priced at the family's chance. Not refitted here.")
        else:
            Q.append(f"**Refit the hurt-family table for {r['name']} ({'this week' if r['group'] == 'body' else 'later weeks'})? (yes / no)** "
                     f"{'served' if r['old'] else 'not served'} -> {'served' if r['new'] else 'not served'}; z by season {_zrow(r['z_by_season'])}.")
    Q += ["**Re-run triggered recency at WR to save its z by season? (yes / no)** It stays on under your rule (on unless clearly "
          "harmful: pooled z -0.35, moved rows z +0.09) either way. The sound path no longer fails it on the count; whether a "
          "past season is below z -2 cannot be read from what was saved (3 of 6 won or tied, 2026 z +2.05).",
          f"**Re-check the {S['passes_not_recheckable']} recorded passes that kept no per-season numbers? (yes / no)** A past season "
          "below z -2 cannot be ruled out from their registry lines (list in \"Reverse flips\"); a re-run that saves "
          "`protocol.verdict`'s seasons would settle each.",
          "**Re-run the one undetermined cell (TE's PART_N, share-denominator window 2 against 4)? (yes / no)** It failed only on "
          "2026 (z -1.1; pooled +0.01%, z +0.4; teammate-out rows z +1.0). You dropped TE's R4 values on 23 Dec, so this "
          "matters only if TE's priors are reopened.",
          "**Nothing to decide, for the record:** " + ("; ".join(f"{k} ({v})" for k, v in S["reverse_flip_reasons"].items()) or "no reverse flips")
          + ". Both were recorded 'sound', both are already off, and both now fail on a past season. Share denominator (`part_n4`) "
          "and triggered recency at TE flip to 'sound' and are already on. 'No 2026 rows' fails only when the current season is "
          "entirely absent from the scored frame."]
    return "\n".join(f"{i}. {q}" for i, q in enumerate(Q, 1)) + "\n"


def record_round2(out: dict) -> None:
    """Append round 2's four results with protocol.Registry.record (once; a variant with a result is left alone)."""
    reg = _P.Registry(R2_REGISTRY)
    S, sw, rt = out["summary"], out["switch"], out["returns"]
    prim = [e for e in out["rows"] if e["primary"]]

    def cell(e):
        n = e["new"]
        return {"name": _name(e), "branch": e["branch"], "source_file": e["file"], "status": n["status"], "path": n["path"],
                "per_season_z": {k: {str(s): d.get("z") for s, d in v.items()} for k, v in _cells(e).items()} or None,
                "numbers": {k: (e.get("numbers") or {}).get(k) for k in ("pooled_z", "current_z", "targeted_z", "k", "n")},
                "clauses": [{"cond": c["cond"], "state": c["state"], "why": c.get("why"), "read_as": "count and block" if c.get("count") else "block only",
                             "read_from": c.get("mode_from")} for p in _cand_paths(e) for c in p["clauses"]],
                "miss_size": _note(e).get("mae", "not saved"), "miss_size_by_season": _note(e).get("mae_by_season", "not saved"),
                "pick_right_close_pairs": _note(e).get("pick_right", "not saved"), "where": _note(e).get("switch")}

    results = {
        R2_PRIMARY: {
            "rule": RULE, "round": ROUND, "block_z": BLOCK_Z, "nothing_switched": True,
            "read": {k: S[k] for k in ("refs_read", "registry_files", "primaries", "decision_cells", "recorded_fail", "recorded_pass")},
            "candidates": S["candidates"],
            "flips": [cell(e) for e in prim if e["new"]["status"] == "flip"],
            "undetermined": [cell(e) for e in prim if e["new"]["status"] == "undetermined"],
            "stays_failed": S["stays_failed"],
            "reverse_flips": [cell(e) for e in prim if e["new"]["status"] == "reverse_flip"],
            "passes_not_recheckable": S["passes_not_recheckable"],
            "expectation": {"triggered_recency_WR_no_longer_a_reverse_flip": S["triggered_recency_wr"] != "reverse_flip",
                            "triggered_recency_WR_status": S["triggered_recency_wr"],
                            "every_reverse_flip_is_a_season_below_z_-2": S["every_reverse_flip_is_a_season_below_the_cut"]},
            "changed_vs_round1": S["changed_vs_round1"],
            "report": "reports/season_rule_rescore.md", "rows": "reports/season_rule_rescore.json"},
        "block_z_sensitivity_r2": {
            str(b): {"flips": d["flips"], "reverse_flips": d["reverse_flips"], "n_flips": len(d["flips"]), "n_reverse_flips": len(d["reverse_flips"])}
            for b, d in (("-1.5", S["sensitivity"]["-1.5"]), ("-2.0", {"flips": S["flips"], "reverse_flips": S["reverse_flips"]}),
                         ("-2.5", S["sensitivity"]["-2.5"]))},
        "switch_verdict_flips": {
            "old_rule": sw["old_rule"], "amended_rule": sw["amended_rule"], "tables_read": sw["tables_read"],
            "flips": sw["flips"], "old_false_only_on_current": [f"{r['pos']} {r['source']} {r['table']}" for r in sw["old_false_only_on_current"]],
            "not_recheckable": [{k: r[k] for k in ("source", "table", "pos", "old", "why")} for r in sw["not_recheckable"]],
            "rows": [{k: r.get(k) for k in ("source", "table", "pos", "old", "new", "differs", "pooled_pct", "pooled_z", "wins_or_ties", "z_by_season")}
                     for r in sw["rows"]],
            "own_switch": sw["own_switch"], "data_own_switch_json_edited": False},
        "returns_verdict_flips": {
            "old_rule": rt["old_rule"], "amended_rule": rt["amended_rule"], "week_basis": rt.get("week_basis"), "later_basis": rt.get("later_basis"),
            "later_not_rescored": rt.get("later_not_rescored"), "flips": rt["flips"],
            "week": rt.get("week") and [{k: r.get(k) for k in ("group", "name", "n", "brier_gain", "z", "z_by_season", "judged", "old", "new", "differs")} for r in rt["week"]],
            "later": rt.get("later"), "week_rebuild_agrees": rt.get("week_rebuild_agrees"), "rebuild_identical_to_saved": rt.get("rebuild_identical"),
            "saved_table": rt["saved_table"], "amended": rt["amended"], "served_set_would_change": rt["served_set_would_change"],
            "data_returns_params_json_rewritten": False}}
    for variant, res in results.items():
        if (reg.entry(R2_IDEA, variant) or {}).get("result") is not None:
            print(f"{variant}: a result is already recorded; not appended again")
            continue
        reg.record(R2_IDEA, variant, res)
        print(f"{variant}: recorded")


def main(argv):
    out = run()
    out["changed_vs_round1"] = changed_vs_round1(out)
    rows = out["rows"]
    out["round"] = ROUND
    prim = {(e["file"], e["idea"], e["variant"]) for e in rows if e["primary"]}
    print(f"refs {out['refs']}  registry files {out['files']}  other-format files {len(out['other'])}  "
          f"primaries {len(prim)}  decision cells {sum(1 for e in rows if e['primary'] and e['cell'])}")
    print("status at -2.0:", counts(rows))
    for b in ("-1.5", "-2.5"):
        print(f"status at {b}:", counts(rows, lambda e: e["sens"][b]))
    bad = [e for e in rows if e["protocol_agrees"] is False]
    print("protocol.verdict disagreements:", len(bad), [(e["idea"], e["variant"], e["cell"]) for e in bad])
    show = ("flip", "undetermined", "stays_failed", "reverse_flip", "unknown_reason")
    for e in rows:
        st = e["new"]["status"]
        if st in show or (st == "not_candidate" and e["new"].get("latest_among")) or (st == "diagnostic" and e["post_hoc"]):
            print(f"{st:20} {Path(e['file']).name} | {e['idea']} / {e['variant']} | {e['cell']} | {e['branch']}")
            for p in e["new"]["paths"]:
                print("    ", p["path"], "| other fail:", p["other_fail"][:3], "| unknown:", p["other_unknown"][:2],
                      "| latest fail:", p["latest_fail"], "| clause:", [(c["state"], c.get("why")) for c in p["clauses"]][:6])
    if "--write" in argv:
        import others
        out["switch"] = others.switch_flips()
        out["returns"] = others.returns_flips(argv[argv.index("--ret-cache") + 1] if "--ret-cache" in argv else None)
        out["summary"] = summary(out)
        out["changed_vs_r2"] = changed_vs_r2(out)
        print("round 3 vs round 2:", json.dumps({k: v for k, v in out["changed_vs_r2"].items() if k != "changed"}))
        out["rows_not_primary"] = sum(1 for e in out["rows"] if not e["primary"])
        md, lines_out = markdown(out), None
        slim = dict(out, rows=[{k: v for k, v in e.items() if k != "paths"} for e in out["rows"] if e["primary"] or e["post_hoc"]])
        (ROOT / "reports" / "season_rule_rescore.json").write_text(json.dumps(slim, indent=None, sort_keys=True, default=str) + "\n")
        (ROOT / "reports" / "season_rule_rescore.md").write_text(md)
        reg = ROOT / "reports" / "registry" / "season_rule_rescore.jsonl"
        if "--record" in argv:
            record_round2(out)
        if reg.exists():
            print(f"{reg.name} exists (round 1's verdicts): not rewritten")
        else:
            import datetime
            at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            reg.write_text("".join(json.dumps(x, sort_keys=True, default=str) + "\n" for x in registry_lines(out, at)))
        print(json.dumps(out["summary"], indent=1)[:3000])
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
