"""Re-score past registered verdicts under the season rule 'season-equal-2026-12-24' (stdlib only).

Registered in reports/registry/season_rule_20261224.jsonl (primary season_equal_block_z2) BEFORE this
ran: the current season is one season, not a veto. A recorded fail whose EVERY failing condition is a
latest-season condition is a candidate; each latest-season condition is replaced, on the same rows or
cell, by the season clause (wins or ties, z >= -1, in ceil(2n/3) of the n seasons and no season at
z < -2); it flips when every condition then passes. Missing per-season numbers: undetermined, never a
flip. Diagnostics and post-hoc variants never flip. Nothing is switched; no old registry line is edited.

    python3 scripts/dev/seasonrule/rescore.py            # collect from git objects, print the tables
    python3 scripts/dev/seasonrule/rescore.py --write    # also write reports/season_rule_rescore.json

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
RULE = "season-equal-2026-12-24"
TIE_Z = -1.0
BLOCK_Z = -2.0
CURRENT = 2026
LATEST_RE = re.compile(r"worse on (20\d\d)|(20\d\d) worse beyond noise|^no (20\d\d) rows$")
POST_HOC_RE = re.compile(r"explorator|post[- ]hoc|chosen after (seeing|round)|not a blind test of a new idea", re.I)
NUM = r"([-+\u2212]?\d+(?:\.\d+)?)"


# ----------------------------------------------------------------------------- the clause (pure)

def seasons_needed(n: int) -> int:
    return -(-2 * int(n) // 3) if n > 0 else 0


def _f(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x):
        return float(x)
    if isinstance(x, str):
        try:
            return float(x.replace("\u2212", "-"))
        except ValueError:
            return None
    return None


def season_clause(info: dict | None, block_z: float = BLOCK_Z) -> dict:
    """The season clause on one set of rows. info is {"seasons": {season: {"z": z, "gain": g}}} (exact)
    or {"k": seasons at z >= -1, "n": seasons scored, "current_z": z} (what an old verdict kept).
    Returns {"state": "pass" | "fail" | "unknown", "wins", "n", "need", "blocks": [[season, z]], "why"}."""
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
        out = {"wins": wins, "n": n, "need": need, "blocks": blocks}
        if missing:
            return dict(out, state="unknown", why=f"no z for {missing}")
        if blocks:
            return dict(out, state="fail", why="clearly worse in " + ", ".join(f"{s} (z {z})" for s, z in blocks))
        if wins < need:
            return dict(out, state="fail", why=f"wins or ties in {wins} of {n} (needs {need})")
        return dict(out, state="pass", why=f"{wins} of {n} seasons won or tied, none below {block_z:g}")
    k, n, cz = info.get("k"), info.get("n"), _f(info.get("current_z"))
    if k is None or not n:
        return {"state": "unknown", "why": "per-season z not saved"}
    need = seasons_needed(n)
    out = {"wins": k, "n": n, "need": need, "blocks": []}
    if k < need:
        return dict(out, state="fail", why=f"wins or ties in {k} of {n} (needs {need})")
    lost = n - k
    if lost == 0:
        return dict(out, state="pass", why=f"{k} of {n} seasons won or tied (so none below -1)")
    if lost == 1 and cz is not None and cz < TIE_Z:      # the one season lost is the current one, z known
        if cz < block_z:
            return dict(out, state="fail", blocks=[[CURRENT, round(cz, 3)]], why=f"{CURRENT} clearly worse (z {cz:.2f})")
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
        cl = [dict(season_clause(c.get("info"), block_z), cond=c["name"]) for c in latest]
        states = [c["state"] for c in cl]
        state = "fail" if "fail" in states else "unknown" if "unknown" in states else "pass"
        evals.append({"path": p["name"], "other_fail": other_fail, "other_unknown": other_unknown,
                      "latest_fail": latest_fail, "latest_unknown": latest_unknown, "clauses": cl, "clause": state,
                      "new_pass": (not other_fail and not other_unknown and state == "pass")})
    out = {"old_pass": old, "paths": evals, "block_z": block_z, "new_pass": None, "path": None, "candidate": False}
    passing = [e for e in evals if e["new_pass"]]
    if passing:
        out.update(new_pass=True, path=passing[0]["path"])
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


def flat_entry(result: dict, report: dict | None, variant: str) -> dict | None:
    """later_weeks_r1_flat's registered rule: both legs pass; a leg passes when protocol.verdict adopts
    and checks 1, 2, 4 hold and check 3 holds at each position (pooled, 2026 and starters z >= -1)."""
    dec = result.get("decision") or {}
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
            conds.append({"name": f"{leg}: check 3 {pos} {CURRENT} z >= -1", "latest": True,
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
            conds.append({"name": k, "latest": True, "passed": v[k], "info": {"seasons": ss} if ss else None})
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
        "realised": "about 0 (sound path, x0.16)",
        "change": "Nothing: it is already live at WR and TE. The flip only removes the note 'short of the sound path'."},
    ("triggered_recency", "grid pick 2021-25 per position"): {
        "switch": "`blend_model.TRIGGER_RECENT_POS = (\"RB\", \"WR\", \"TE\")`: already ON at all three under the owner's rule (on unless clearly harmful)",
        "pick_right": "not saved", "mae": "TE -0.01% (z -0.3); moved rows z -0.3",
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
    A("# Season rule: past verdicts re-scored (24 Dec 2026)\n")
    A("Owner, 24 Dec 2026: \"2026 should not be the final call every time\"; \"Equal season, veto only if clearly worse\"; "
      "past verdicts: \"Re-score, then ask me\". This is the re-score. **Nothing is switched on or off and no saved registry "
      "line is changed.** Rule `" + RULE + "`, registered before this ran in `reports/registry/season_rule_20261224.jsonl` "
      "(primary `season_equal_block_z2`); script `scripts/dev/seasonrule/rescore.py`; rows `reports/season_rule_rescore.json`; "
      "new verdicts `reports/registry/season_rule_rescore.jsonl`.\n")
    A(f"**Read:** {S['registry_files']} registry files written by `protocol.Registry` (plus {S['other_format_files']} files in "
      f"other formats, listed at the end) on origin/main and the pushed claude branches ({S['refs_read']} refs, each file once), "
      f"holding {S['primaries']} primary variants and {S['decision_cells']} recorded pass/fail decisions "
      f"({S['recorded_fail']} fails, {S['recorded_pass']} passes; the other primaries derived a constant and recorded no verdict). "
      f"**Candidates** (failed only on a latest-season condition): {len(S['candidates'])}. **Flips: {len(S['flips'])}**, of which "
      "one would change a number (later-week RB); the other two are already live under the owner's own switch rule. "
      f"**Undetermined** (per-season numbers not saved): {len(S['undetermined'])}; a further {S['fail_reason_not_saved']} fails did "
      f"not save why they failed in the registry line (15 of them settled by hand as not candidates, below). **Reverse flips** (recorded passes the new rule would fail): {len(S['reverse_flips'])}; "
      f"{S['passes_not_recheckable']} more passes kept no per-season numbers and cannot be re-checked from the line.\n")
    A("The clause every season now meets: a win or tie (z at least -1) in 4 of 6 seasons, and no season, 2026 included, "
      "clearly worse (z below -2). Season columns below are z by season, 2021 / 2022 / 2023 / 2024 / 2025 / 2026.\n")
    A("## Flips and candidates\n")
    for e in [x for x in prim if x["new"].get("candidate")]:
        n, note = e["new"], _note(e)
        A(f"### {_name(e)}: {'FLIPS to pass' if n['status'] == 'flip' else n['status'].replace('_', ' ')}\n")
        A(f"- **Miss size (MAE):** {note.get('mae', _known(e))}.")
        A(f"- **Pick-right, close pairs:** {note.get('pick_right', 'not saved')}.")
        A(f"- **Old verdict:** failed. The condition that failed: {_failed(e)}.")
        A(f"- **New verdict:** {'passes' if n['new_pass'] else 'not decided' if n['new_pass'] is None else 'fails'}"
          + (f" ({n['path']})" if n["path"] else "") + ". Each latest-season condition read as the season clause:")
        A("\n| Rows | z by season, 2021 to 2026 | Won or tied | Below -2 | Clause |\n|---|---|---|---|---|")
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
                  f"{', '.join(str(b[0]) for b in c.get('blocks', [])) or 'none'} | {c['state']} |")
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
    A("The new rule is stricter in two places: any past season below z -2 blocks, and the sound path now needs 4 of 6 "
      "seasons won or tied. **Nothing is switched off.**\n")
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
    A("\n## How much rests on the cut (diagnostic `block_z_sensitivity`)\n")
    A("| Block cut | Flips | Reverse flips |\n|---|---|---|")
    for b, d in (("-1.5", S["sensitivity"]["-1.5"]), ("-2.0 (the rule)", {"flips": S["flips"], "reverse_flips": S["reverse_flips"]}),
                 ("-2.5", S["sensitivity"]["-2.5"])):
        A(f"| {b} | {len(d['flips'])}: {'; '.join(d['flips']) or 'none'} | {len(d['reverse_flips'])}: {'; '.join(d['reverse_flips']) or 'none'} |")
    A("\nUnder the old rule (the latest season a veto, no block on past seasons) every row above reads as recorded: 0 flips, 0 reverse flips.\n")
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
      "- Rules outside `protocol.verdict` that still read the latest season on their own (`own_model.switch_verdict`, "
      "`returns_fit.week_verdict` / `later_verdict`) were not re-scored here: their saved verdicts are not in `reports/registry/`.\n")
    A("## Questions for the owner\n")
    A(QUESTIONS)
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

RB gained in each of 2021-25 on both legs and lost in 2026 (gain -0.34% on the median leg, -0.27% on the mean leg). Its
worst season z is -1.64, above the -2 block. By hand and by the script the result is the same: check 3 at RB now holds on
the median leg, both legs pass, **the primary passes**. Pick-right on close pairs: mean leg +2.50 points (z 6.3), median
leg +2.29 points (z 5.6).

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

QUESTIONS = """1. **RB joins WR in later weeks for 2027?** Registered primary `flat_030_rbwr` now passes: RB+WR together, rest-of-season sums +0.88% (z 7.0), weekly +0.32% (z 6.0), pick-right +2.5 points; RB alone +1.02% on sums (z 5.0), seasons 2021-25 all up, 2026 z -1.0 (sums) and -1.6 (weekly). Off until you say.
2. **If RB joins: mean basis only (as wired) or both bases (what the registered rule says when both legs pass)?** Median leg: weekly +0.32%, expected realised +0.05%; mean leg: sums +0.88%, expected realised +0.61%.
3. **Triggered recency at WR stays on?** It is on under your rule (on unless clearly harmful: pooled z -0.35, moved rows z +0.09). Under the new season count the protocol's sound path fails it: 3 of 6 seasons won or tied (needs 4); 2026 z +2.05.
4. **Nothing to decide, for the record:** the WR recent-targets input (`xtgt_l4`, recorded 'sound', pooled -0.00%, z -1.0) and the RB share split by games (recorded 'sound', pooled z -1.12) would both now fail on a past season (2022 z -2.43; 2025 z -2.10). Both are already off.
5. **Re-check the 40 recorded passes that kept no per-season numbers?** A past season below z -2 cannot be ruled out from their registry lines (list in "Reverse flips"); a re-run that saves `protocol.verdict`'s seasons would settle each.
6. **Re-run the one undetermined cell (TE's PART_N, share-denominator window 2 against 4) to save per-season numbers?** It failed only on 2026 (z -1.1; pooled +0.01%, z +0.4; teammate-out rows z +1.0). You dropped TE's R4 values on 23 Dec, so this matters only if TE's priors are reopened.
7. **Should the rules outside `protocol.verdict` follow?** `own_model.switch_verdict` (own model vs Sleeper) and `returns_fit`'s hurt-family verdicts still treat the latest season as a veto.
8. **Keep 'no 2026 rows' as a failure?** Kept as registered; no re-scored verdict turned on it.
"""


def main(argv):
    out = run()
    rows = out["rows"]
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
        out["summary"] = summary(out)
        out["rows_not_primary"] = sum(1 for e in out["rows"] if not e["primary"])
        md, lines_out = markdown(out), None
        slim = dict(out, rows=[{k: v for k, v in e.items() if k != "paths"} for e in out["rows"] if e["primary"] or e["post_hoc"]])
        (ROOT / "reports" / "season_rule_rescore.json").write_text(json.dumps(slim, indent=None, sort_keys=True, default=str) + "\n")
        (ROOT / "reports" / "season_rule_rescore.md").write_text(md)
        reg = ROOT / "reports" / "registry" / "season_rule_rescore.jsonl"
        if reg.exists():
            print(f"{reg.name} exists: not appended again")
        else:
            import datetime
            at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            reg.write_text("".join(json.dumps(x, sort_keys=True, default=str) + "\n" for x in registry_lines(out, at)))
        print(json.dumps(out["summary"], indent=1)[:3000])
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
