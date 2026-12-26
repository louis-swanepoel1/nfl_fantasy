"""The other verdicts that read the latest season, old rule against the amended one (round 2 diagnostics
`switch_verdict_flips` and `returns_verdict_flips`, registered in
reports/registry/season_rule_r2_20261224.jsonl before this ran). Research only: reads saved tables, writes
nothing, switches nothing.

    python3 scripts/dev/seasonrule/others.py [--ret-cache DIR]     # print both tables

Old rule, reproduced here and nowhere else: own_model.switch_verdict failed when the current season was
worse by more than 1 SE (z < -1); returns_fit.week_verdict / later_verdict failed when the current
season's z was under -1. Amended (the code as it stands): no season at z < protocol.SEASON_BLOCK_Z.

switch_flips(): own_model.switch_verdict is run on every saved table that kept the full per-season rows
(reports/own_model.json tables.own_model_vs_live, what own_model_eval feeds it); tables that kept only the
verdict (switch, reasons, the count) are read from those, and marked not re-checkable when a past season's
z is needed and was not saved.

returns_flips(): this week's blocks carry every season (reports/returns.json hurt_this_week); the
later-weeks blocks saved only the pooled z and the current season's, so they are rebuilt in memory with
returns_fit.hurt_now from its own caches (RET_CACHE; `returns_fit.py rows` then `hurt` fill them, about a
minute, no network when the raw cache is warm). Without those caches the later table is reported as not
re-scored.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
OLD_CUR_RE = re.compile(r"worse on (20\d\d) by more than .*\(z ([-\d.]+)\)")
SWITCH_FILES = ("own_model.json", "research_k_2026_12.json", "research_median_fit.json", "research_player_effect.json",
                "research_rb_2026_12.json")


def _load(name: str):
    try:
        return json.loads((ROOT / "reports" / name).read_text())
    except (OSError, ValueError):
        return None


# ----------------------------------------------------------------------------- the switch (pure parts)

def old_switch(v: dict, current: int = P.CURRENT) -> dict:
    """The verdict own_model.switch_verdict gave before 24 Dec 2026, from the amended function's output:
    the same pooled-loss, pooled-z and count conditions, and 'current season z >= -1' in place of the
    season check."""
    block = {P.season_block_reason(b) for b in v.get("season_block") or []}
    reasons = [r for r in v["reasons"] if r not in block]
    cur = (v.get("seasons") or {}).get(current) or (v.get("seasons") or {}).get(str(current))
    if cur and cur.get("z") is not None and cur["z"] < -P.TIE_SE:
        reasons.append(f"worse on {current} by more than {P.TIE_SE:g} SE (z {cur['z']})")
    return {"switch": not reasons, "reasons": reasons}


def from_full_table(per_season: dict) -> dict:
    """A table that kept every season's paired comparison: run the amended switch_verdict, rebuild the old."""
    import own_model as OM
    per = {int(s): d for s, d in per_season.items()}
    new = OM.switch_verdict(per)
    old = old_switch(new)
    return {"old": old["switch"], "new": new["switch"], "old_reasons": old["reasons"], "new_reasons": new["reasons"],
            "guard": new.get("guard"),
            "pooled_pct": new["pooled"]["pct"], "pooled_z": new["pooled"]["z"], "wins_or_ties": new["wins_or_ties"],
            "z_by_season": {str(s): d["z"] for s, d in new["seasons"].items()},
            "pct_by_season": {str(s): d.get("pct") for s, d in new["seasons"].items()},
            "mae": [new["pooled"]["mae_a"], new["pooled"]["mae_b"]], "basis": "per-season rows saved: switch_verdict run"}


def _season_z(v):
    if isinstance(v, dict):
        return v.get("z")
    if isinstance(v, (list, tuple)) and len(v) >= 2:
        return v[1]
    return None


def from_saved_verdict(d: dict, n: int = len(P.ADOPT_SEASONS)) -> dict:
    """A table that kept only switch_verdict's answer ({"switch", "reasons", "wins_or_ties"} and at most a
    pct by season). new is None (not re-checkable) when a past season's z is needed and was not saved."""
    old, reasons, k = bool(d.get("switch")), list(d.get("reasons") or []), d.get("wins_or_ties")
    zs = {str(s): _season_z(v) for s, v in (d.get("seasons") or {}).items()}
    cur = [OLD_CUR_RE.search(r) for r in reasons]
    cur_z = next((float(m.group(2)) for m in cur if m), None)
    rest = [r for r, m in zip(reasons, cur) if not m]
    out = {"old": old, "old_reasons": reasons, "pooled_pct": d.get("pct"), "pooled_z": d.get("z"), "wins_or_ties": k,
           "z_by_season": zs if any(z is not None for z in zs.values()) else None,
           "pct_by_season": {str(s): v for s, v in (d.get("seasons") or {}).items() if isinstance(v, (int, float))} or None,
           "basis": "only the verdict was saved"}
    if rest:                                                # another condition fails: the season rule cannot change it
        return dict(out, new=False, new_reasons=rest, why="fails a pooled or count condition either way")
    if all(z is not None for z in zs.values()) and zs:
        g = P.season_guard(P.season_check({int(s): z for s, z in zs.items()}))
        return dict(out, new=g["state"] != "blocked", new_reasons=g["fails"], guard=g["guard"], why="every season's z saved")
    lost = None if k is None else n - k
    if cur_z is not None and P.clearly_worse(cur_z):
        if lost == 1:                                       # the one season under -1 is the current one: exactly one
            return dict(out, new=True, new_reasons=[], guard={"season": P.CURRENT, "z": cur_z},
                        why="the current season's z is in the saved reason; the count says it is the only one under z -1")
        return dict(out, new=None, new_reasons=None, why=f"the current season clearly worse (z {cur_z}) and past season(s) "
                                                         f"under z -1 whose z was not saved: one season or two?")
    if lost == 0 or (lost == 1 and cur_z is not None):      # no season under -1, or the one under -1 is the current one
        return dict(out, new=True, new_reasons=[], why="the count says no past season is under z -1")
    return dict(out, new=None, new_reasons=None,
                why=f"{'?' if lost is None else lost - (cur_z is not None)} past season(s) under z -1 whose z was not saved")


def switch_tables() -> list[dict]:
    rows = []

    def add(src, table, pos, r):
        rows.append(dict(r, source=f"reports/{src}", table=table, pos=pos,
                         differs=None if r["new"] is None else r["new"] != r["old"]))

    def walk(src, d, path):
        if not isinstance(d, dict):
            return
        ss = d.get("seasons")
        full = isinstance(ss, dict) and ss and all(isinstance(v, dict) and "gain" in v and "mae_a" in v and v.get("n") for v in ss.values())
        pos = path[-1] if path else ""
        is_switch_table = any(re.search(r"vs_live|vs_matrix|switch", p) for p in path) and "vs_sleeper" not in "/".join(path)
        if full and is_switch_table and pos in POSITIONS:
            add(src, ".".join(path[:-1]), pos, from_full_table(ss))
            return
        if isinstance(d.get("switch"), bool) and "reasons" in d and "wins_or_ties" in d and "pooled" not in d:
            add(src, ".".join(path[:-1]) if pos in POSITIONS else ".".join(path), pos if pos in POSITIONS else "K" if "research_k" in src else "", from_saved_verdict(d))
            return
        for k, v in d.items():
            if isinstance(v, dict):
                walk(src, v, path + [str(k)])

    for name in SWITCH_FILES:
        d = _load(name)
        if d is None:
            continue
        if name == "own_model.json":                       # the table own_model_eval feeds the switch, and nothing else there
            walk(name, {"tables": {"own_model_vs_live": (d.get("tables") or {}).get("own_model_vs_live")}}, [])
        else:
            walk(name, d, [])
    return rows


def switch_flips() -> dict:
    rows = switch_tables()
    try:
        sw = json.loads((ROOT / "data" / "own_switch.json").read_text())
    except (OSError, ValueError):
        sw = {}
    live = [r for r in rows if r["source"].endswith("own_model.json")]
    over = sw.get("owner_overrides") or {}
    return {"old_rule": "pooled loss under 0.5% and pooled z >= -2, wins or ties in 4 of 6, current season z >= -1",
            "amended_rule": f"the same, with the season check (protocol.season_guard: at most one season at z < {P.SEASON_BLOCK_Z:g}, remembered as a guard) in place of the current-season condition",
            "tables_read": sorted({f"{r['source']} {r['table']}" for r in rows}),
            "rows": rows,
            "flips": [r for r in rows if r["differs"]],
            "not_recheckable": [r for r in rows if r["differs"] is None],
            "old_false_only_on_current": [r for r in rows if r["old"] is False and r["old_reasons"]
                                          and all(OLD_CUR_RE.search(x) for x in r["old_reasons"])],
            "own_switch": {"positions": sw.get("positions"), "owner_overrides": sorted(over),
                           "saved_verdict_now": {r["pos"]: {"old": r["old"], "amended": r["new"]} for r in live},
                           # an override the saved table no longer needs, and whether the amendment is why
                           "overrides_not_needed_under_the_amended_rule": sorted(p for p in over
                                                                                 if any(r["pos"] == p and r["new"] for r in live)),
                           "overrides_not_needed_under_the_old_rule": sorted(p for p in over
                                                                             if any(r["pos"] == p and r["old"] for r in live)),
                           "on_without_a_passing_verdict_or_override": sorted(
                               p for p, on in (sw.get("positions") or {}).items()
                               if on and p not in over and any(r["pos"] == p and r["new"] is False for r in live))}}


# ----------------------------------------------------------------------------- returns (pure parts)

def old_week(block: dict, current: int) -> bool | None:
    """returns_fit.week_verdict before 24 Dec 2026: Brier gain > 0 and the current season's z >= -1."""
    import returns_fit as RF
    if block.get("n", 0) < RF.SERVE_MIN_ROWS:
        return None
    z_now = ((block.get("by_season") or {}).get(current) or (block.get("by_season") or {}).get(str(current)) or {}).get("vs_today", {}).get("z")
    return block["vs_today"]["brier_gain"] > 0 and (z_now is None or z_now >= -1)


def old_later(block: dict) -> bool | None:
    """returns_fit.later_verdict before 24 Dec 2026: pooled z >= -1 and the current season's z >= -1."""
    import returns_fit as RF
    if block.get("n", 0) < RF.SERVE_MIN_ROWS:
        return None
    return block.get("z") is not None and block["z"] >= -1 and (block.get("z_now") is None or block["z_now"] >= -1)


def _zs(d: dict) -> dict:
    return {str(s): z for s, z in d.items()}


def week_rows(res: dict) -> list[dict]:
    """Each week group (every injury, each injury group, each position): old and amended verdict."""
    import returns_fit as RF
    cur = RF.CURRENT
    out = []

    def row(kind, name, b, parent_old, parent_new):
        o, d = old_week(b, cur), RF.week_verdict_detail(b)
        n = None if d is None else d["ok"]
        own = o is not None
        r = {"group": kind, "name": name, "n": b.get("n", 0), "judged": "own rows" if own else "every injury" if kind == "body" else "none (not served)",
             "brier_gain": (b.get("vs_today") or {}).get("brier_gain"), "z": (b.get("vs_today") or {}).get("z"),
             "z_by_season": _zs(RF.season_zs(b)) if b.get("n", 0) >= 2 else {},
             "old": o if own else parent_old, "new": n if own else parent_new, "guard": d["guard"] if own and d else None}
        r["differs"] = r["old"] != r["new"]
        return r

    ev = row("every", "every injury", res["every_injury"], None, None)
    out.append(ev)
    out += [row("body", k, b, ev["old"], ev["new"]) for k, b in sorted(res["by_body"].items())]
    out += [row("pos", k, b, False, False) for k, b in res["by_pos"].items()]
    return out


def later_rows(res: dict) -> list[dict] | None:
    import returns_fit as RF
    pl = res.get("points_later")
    if not pl:
        return None
    out = []
    for k, b in sorted(pl["by_body"].items()):
        if "z_seasons" not in b and b.get("n", 0) >= RF.SERVE_MIN_ROWS:
            return None                                     # an older block: only the current season's z
        o, d = old_later(b), RF.later_verdict_detail(b)
        n = None if d is None else d["ok"]
        out.append({"guard": d["guard"] if d else None, "group": "later", "name": k, "n": b.get("n", 0), "pct": b.get("pct"), "z": b.get("z"), "mae": [b.get("mae_base"), b.get("mae_new")],
                    "z_by_season": _zs(b.get("z_seasons") or {}), "old": bool(o), "new": bool(n),
                    "judged": "own rows" if o is not None else "under the row minimum: no verdict, not served", "differs": bool(o) != bool(n)})
    return out


def returns_flips(ret_cache: str | None = None) -> dict:
    import returns as R
    import returns_fit as RF
    saved = ((R.load_params() or {}).get("hurt_served")) or {}
    rep = (_load("returns.json") or {}).get("hurt_this_week") or {}
    out = {"old_rule": "week: Brier gain > 0 and 2026 z >= -1; later: pooled z >= -1 and 2026 z >= -1; 30+ rows",
           "amended_rule": f"week: Brier gain > 0 and the season check (protocol.season_guard: at most one season at z < "
                           f"{P.SEASON_BLOCK_Z:g}, remembered as a guard); later: pooled z >= {P.SOUND_Z:g} and the season check; "
                           f"a season without the group's own rows gives no verdict",
           "saved_table": {"week_served": sorted(k for k, r in (saved.get("week") or {}).get("body", {}).items() if r.get("served")),
                           "week_pos_served": sorted(k for k, r in (saved.get("week") or {}).get("pos", {}).items() if r.get("served")),
                           "later_served": (saved.get("later") or {}).get("body"), "later_passes": (saved.get("later") or {}).get("passes")}}
    res, basis = None, None
    cache = Path(ret_cache or os.environ.get("RET_CACHE") or RF.OWN)
    if (cache / "ret_hurt_ros.json").exists() and (cache / "ret_hurt_rows.json").exists() and (cache / "ret_rows.json").exists():
        rows = json.loads((cache / "ret_rows.json").read_text())["rows"]
        hurt = json.loads((cache / "ret_hurt_rows.json").read_text())
        ros = json.loads((cache / "ret_hurt_ros.json").read_text())
        keep = tuple((saved.get("later") or {}).get("body") or R.HURT_SERVED)
        res = RF.hurt_now(hurt, rows, ros, keep)             # in memory: nothing is written
        basis = "rebuilt in memory with returns_fit.hurt_now (rows, hurt rows and points records refitted from the raw cache; nothing written)"
    # this week: the saved blocks (every season kept) decide; the rebuild is shown beside them as a check
    out["week_basis"] = "reports/returns.json hurt_this_week (every season saved)" if rep.get("every_injury") else basis
    wk_src = rep if rep.get("every_injury") else res or {}
    if wk_src.get("every_injury"):
        out["week"] = week_rows(wk_src)
        if res and wk_src is rep:
            rb = {(r["group"], r["name"]): r for r in week_rows(res)}
            for r in out["week"]:
                x = rb.get((r["group"], r["name"]))
                r["rebuilt"] = x and {"n": x["n"], "z": x["z"], "old": x["old"], "new": x["new"], "z_by_season": x["z_by_season"]}
            out["week_rebuild_agrees"] = all(r["rebuilt"] and (r["rebuilt"]["old"], r["rebuilt"]["new"]) == (r["old"], r["new"]) for r in out["week"])
    else:
        out["week"] = None
        out["week_not_rescored"] = "no saved week blocks with by_season (reports/returns.json hurt_this_week missing)"
    lr = later_rows(res) if res else None
    out["later"] = lr
    out["later_basis"] = basis if lr is not None else None
    if lr is None:
        out["later_not_rescored"] = ("not re-scored: blocks not saved. data/returns_params.json hurt_served.later.table and "
                                     "reports/returns.json hurt_this_week.points_later.by_body carry only z and z_now; the field "
                                     "missing is z_seasons (each past season's z), and returns_fit's caches ret_rows.json, "
                                     "ret_hurt_rows.json, ret_hurt_ros.json were not found")
    if res:                                                 # does the rebuild reproduce the saved table?
        sv_w, sv_l = (saved.get("week") or {}).get("body", {}), (saved.get("later") or {}).get("table", {})
        out["rebuild_matches_saved"] = {
            "week": {r["name"]: [sv_w.get(r["name"], {}).get("n"), r["n"], sv_w.get(r["name"], {}).get("z"), r["z"]]
                     for r in out["week"] if r["group"] == "body"},
            "later": {r["name"]: [sv_l.get(r["name"], {}).get("n"), r["n"], sv_l.get(r["name"], {}).get("z"), r["z"]] for r in lr or []}}
        out["rebuild_identical"] = all(a == b and c == d for sec in out["rebuild_matches_saved"].values() for a, b, c, d in sec.values())
    if res:                                                 # miss size beside the calibration verdict: this week's points, same rule pair
        for r in out["week"] or []:
            sub = ros if r["group"] == "every" else [x for x in ros if x["body" if r["group"] == "body" else "pos"] == r["name"]]
            b = RF._pts_vs(sub, "hurt", "today", "week")
            if b.get("n", 0) >= 2:
                r["points_week"] = {k: b.get(k) for k in ("n", "mae_base", "mae_new", "pct", "z", "z_seasons")}
    allr = (out["week"] or []) + (lr or [])
    out["flips"] = [r for r in allr if r["differs"]]
    new_week = sorted(r["name"] for r in out["week"] or [] if r["group"] == "body" and r["new"])
    new_later = sorted(r["name"] for r in lr or [] if r["new"])
    out["amended"] = {"week_served": new_week, "week_pos_served": sorted(r["name"] for r in out["week"] or [] if r["group"] == "pos" and r["new"]),
                      "later_passes": new_later if lr is not None else None}
    out["served_set_would_change"] = {
        "week": None if out["week"] is None else new_week != out["saved_table"]["week_served"]
        or out["amended"]["week_pos_served"] != out["saved_table"]["week_pos_served"],
        "later_passes": None if lr is None else new_later != sorted(out["saved_table"]["later_passes"] or []),
        "later_served_body": False,   # the served set is later_keep (the adopted set) unless hurt-served --later-by-rule is run
        "HURT_SERVED": list(R.HURT_SERVED)}
    return out


def main(argv):
    cache = argv[argv.index("--ret-cache") + 1] if "--ret-cache" in argv else None
    sw = switch_flips()
    for r in sw["rows"]:
        print(f"{r['source'][8:]:32} {r['table'][:34]:34} {r['pos']:4} old {str(r['old']):5} new {str(r['new']):5} "
              f"pooled {r['pooled_pct']} z {r['pooled_z']} k {r['wins_or_ties']} z {r['z_by_season']} {r.get('why', '')} {r['new_reasons']}")
    print(json.dumps(sw["own_switch"], indent=1))
    rt = returns_flips(cache)
    for r in (rt["week"] or []) + (rt["later"] or []):
        print(f"{r['group']:6} {r['name']:13} n {r['n']:4} z {r['z']} old {r['old']} new {r['new']} {r['z_by_season']} {r['judged']}")
    print(json.dumps({k: v for k, v in rt.items() if k not in ("week", "later", "flips")}, indent=1)[:3000])
    print("returns flips:", [(r["group"], r["name"]) for r in rt["flips"]])


if __name__ == "__main__":
    main(sys.argv[1:])
