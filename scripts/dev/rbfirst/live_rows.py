"""RB first game, round 2, step 1: the rows the WIRED live rule picks, point in time, 2021-26. Counts and overlap
only: no residual, MAE, bias or shift is computed here (scoring is the next step). Research only.

    OPENBLAS_NUM_THREADS=1 python3 scripts/dev/rbfirst/live_rows.py [--fresh] [--record]

Definitions: scripts/dev/rbfirst/reg_live.py docstring (binding, registered at ab633aec). The live rule's own
functions are imported and called, never re-written: model.rb_first_team (gsis as the id) and
derived_rbfirst.applies. Per team-week (season, week w, team with a REG game in week w and an earlier team game):
  shares   spikes.team_shares(d, team, w) carry share (d = model.Data(s, w, ...) from
           research_teammate_doubt.universe().inputs(s, w), as keyshare/rows.py _week2)
  played   gsis with a stat line in the team's previous game: d.by_team_week[(team, prev)]
  roster   .cache/roster_weekly_{s}.csv rows for (w, team), REG; back = position "RB"; a share holder with no row on
           this team's week-w roster is a back when his stat lines say RB
  out      a back with a carry-share entry who is: report (injury report_status for (w, team) passes
           status.expected_out), reserve (roster status RES), gone (no row on this team's week-w roster, or status
           CUT/RET/TRD/TRC). report_only (registered diagnostic): report or gone, no reserve.
  present  roster backs not out (INA, DEV, EXE, ACT, anything else). INA, snaps and week-w stat lines never decide.
Classes of a pick: T_live (a cuts_RB frame row on season, week, gsis, same team), sat (no stat line for his team in
week w), unserved (played, no frame row). The week-w stat lines and the frame are read only to classify a pick.

Output: reports/research_rb_first_game_live_rows.json; the counts table printed; with --record, the counts as the
registry result of rb_first_game_live_measure / rows.
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "mategap"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

CACHE = ROOT / ".cache"
SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad")
WK_DIR = SCRATCH / "rbfirst_r2"
JOIN = SCRATCH / "mategap" / "join.json.gz"
CUTS = SCRATCH / "mategap" / "cuts"
PACK2 = ROOT / "reports" / "research_key_share" / "rows_r2.json.gz"
OUT_JSON = ROOT / "reports" / "research_rb_first_game_live_rows.json"
REG_PATH = ROOT / "reports" / "registry" / "rb_first_game.jsonl"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
GONE_STATUS = ("CUT", "RET", "TRD", "TRC")          # reg_live.GONE_STATUS
RESERVE_STATUS = ("RES",)                           # reg_live.RESERVE_STATUS
KNOWN2 = ("out_row", "no_row", "res_roster", "out_report")   # the pack's before-kickoff classes (round 1)
TEAM_MAP: dict = {}         # csv team code -> matrix team code: none needed (checked in main, see `team_codes`)
RULES = ("primary", "report_only")


# ---------------------------------------------------------------------------
# The rule for one team-week (pure; the tests drive this)
# ---------------------------------------------------------------------------
def out_sources(status, report, on_roster, expected_out, reserve=True) -> list:
    """Which before-kickoff sources rule a back out: report / reserve / gone (registered order)."""
    src = []
    if report and expected_out(report):
        src.append("report")
    if reserve and on_roster and status in RESERVE_STATUS:
        src.append("reserve")
    if not on_roster or status in GONE_STATUS:
        src.append("gone")
    return src


def team_week(roster: dict, report: dict, shares: dict, played_prev, pos_of: dict, expected_out,
              reserve=True) -> dict:
    """One team-week under the live rule.
    roster {gsis: (position, status)} this team's week-w rows; report {gsis: report_status}; shares {gsis: carry
    share}; played_prev: gsis with a stat line in the previous team game; pos_of {gsis: position from stat lines}.
    Returns {top1, new, pick, present {gsis: status}, out {gsis: [sources]}}; pick is the top-1 gsis when
    derived_rbfirst.applies, else None."""
    import derived_rbfirst as RF
    import model as M
    backs = {g: st for g, (pos, st) in roster.items() if pos == "RB"}
    for g in shares:                                 # a share holder with no row on this team: a back by stat lines
        if g not in roster and pos_of.get(g) == "RB":
            backs.setdefault(g, None)
    out, present = {}, {}
    for g, st in backs.items():
        src = out_sources(st, report.get(g), g in roster, expected_out, reserve)
        if src and g in shares:
            out[g] = src
        elif not src:
            present[g] = st
        # a back ruled out with no carry-share entry: neither (share 0 cannot be top-1 or the event)
    res = M.rb_first_team({g: g for g in present}, {g: g for g in out}, shares, set(played_prev))
    top = next((g for g, (t, _) in res.items() if t), None)
    new = next(iter(res.values()))[1] if res else 0.0
    pick = top if top is not None and RF.applies("RB", True, new) else None
    return {"top1": top, "new": new, "pick": pick, "present": present, "out": out}


def largest_out(out: dict, shares: dict):
    """The back rb_first_team reads the event on: the largest share out (its own tie order: higher gsis)."""
    if not out:
        return None
    return sorted(((shares.get(g) or 0.0, g) for g in out), reverse=True)[0][1]


# ---------------------------------------------------------------------------
# Historical harness
# ---------------------------------------------------------------------------
_CSV = {}


def _csv(kind, s):
    """{(week, team): {gsis: row}} of a season's REG rows (roster_weekly or injuries), cached."""
    key = (kind, s)
    if key not in _CSV:
        by = defaultdict(dict)
        path = CACHE / f"{kind}_{s}.csv"
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("gsis_id") and r.get("game_type", "REG") == "REG" and r.get("week"):
                    by[(int(r["week"]), TEAM_MAP.get(r.get("team"), r.get("team")))][r["gsis_id"]] = r
        _CSV[key] = by
    return _CSV[key]


def game_teams(schedule, s, w) -> set:
    out = set()
    for g in schedule:
        if str(g.get("season")) == str(s) and str(g.get("week")) == str(w) and g.get("game_type", "REG") == "REG":
            out |= {g.get("home_team"), g.get("away_team")}
    return {TEAM_MAP.get(t, t) for t in out if t}


def _week(U, s, w):
    import model as M
    import spikes
    import status as AV
    inp = U.inputs(s, w)
    d = M.Data(s, w, inp.player_weeks, inp.team_weeks, inp.snaps, inp.injuries, inp.schedule)
    pos_of, names, now = {}, {}, defaultdict(set)
    for r in inp.player_weeks:
        g = r.get("player_id")
        if not g:
            continue
        pos_of[g] = r.get("position") or pos_of.get(g)
        names[g] = r.get("player_display_name") or names.get(g)
        if str(r.get("season")) == str(s) and str(r.get("week")) == str(w) and r.get("season_type", "REG") == "REG":
            now[r.get("team")].add(g)       # classification only (sat), never the rule
    rost, inj = _csv("roster_weekly", s), _csv("injuries", s)
    recs, missing = [], []
    for team in sorted(game_teams(inp.schedule, s, w)):
        prev = next((x for x in range(w - 1, 0, -1) if (team, x) in d.team), None)
        if prev is None:
            continue
        rows = rost.get((w, team), {})
        if not rows:
            missing.append(team)
            continue
        roster = {g: (r.get("position"), r.get("status") or None) for g, r in rows.items()}
        report = {g: r.get("report_status") or None for g, r in inj.get((w, team), {}).items()}
        shares = {g: c for g, (_, c) in spikes.team_shares(d, team, w).items()}
        played = {r["player_id"] for r in d.by_team_week.get((team, prev), [])}
        for g, r in rows.items():
            names.setdefault(g, r.get("full_name"))
        rec = {"season": s, "week": w, "team": team, "prev": prev, "stat_lines_now": bool(now)}
        for rule in RULES:
            x = team_week(roster, report, shares, played, pos_of, AV.expected_out, reserve=rule == "primary")
            lo = largest_out(x["out"], shares)
            rec[rule] = {
                "top1": x["top1"], "new": round(x["new"], 4), "pick": x["pick"],
                "largest_out": lo, "largest_out_share": round(shares.get(lo) or 0.0, 4) if lo else None,
                "largest_out_played_prev": (lo in played) if lo else None,
                "out": {g: {"share": round(shares.get(g) or 0.0, 4), "src": src, "played_prev": g in played,
                            "name": names.get(g), "status": roster.get(g, (None, None))[1],
                            "report": report.get(g)} for g, src in x["out"].items()},
                "present_top": sorted(((round(shares.get(g) or 0.0, 4), g, x["present"][g]) for g in x["present"]),
                                      reverse=True)[:3],
            }
        pk = {rec[r]["pick"] for r in RULES} - {None}
        rec["names"] = {g: names.get(g) for g in pk}
        rec["sat"] = {g: g not in now.get(team, set()) for g in pk}
        recs.append(rec)
    return {"season": s, "week": w, "team_weeks": recs, "missing_roster": missing}


def build(fresh=False):
    import research_teammate_doubt as RT
    WK_DIR.mkdir(parents=True, exist_ok=True)
    U, weeks, t0 = None, [], time.time()
    for s in SEASONS:
        for w in RT.weeks(s):
            wp = WK_DIR / f"wk_{s}_{w:02d}.json"
            if wp.exists() and not fresh:
                weeks.append(json.loads(wp.read_text()))
                continue
            t = time.time()
            if U is None:
                U = RT.universe()
            x = _week(U, s, w)
            wp.write_text(json.dumps(x, sort_keys=True))
            weeks.append(x)
            print(f"{s} W{w}: {len(x['team_weeks'])} team-weeks ({time.time() - t:.0f}s)", flush=True)
    print(f"built in {time.time() - t0:.0f}s", flush=True)
    return weeks


# ---------------------------------------------------------------------------
# Classes, pack overlap, counts
# ---------------------------------------------------------------------------
def frame_keys(cuts=CUTS):
    """{(season, week, gsis): team} of the RB served frame. Keys and team only (no outcome is read)."""
    import numpy as np
    F = np.load(Path(cuts) / "cuts_RB.npz", allow_pickle=True)
    return {(int(s), int(w), str(g)): str(t) for s, w, g, t in zip(F["season"], F["week"], F["pid"], F["team"])}


def pack_targets():
    """Round 1's 97 T rows: {(season, week, gsis): team}, and the pack's RB team-weeks {(season, week, team): t}."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("rbfirst_measure", HERE / "measure.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    T, _ = m.targets(m.load(JOIN)["rows"])
    tkeys = {(r["season"], r["week"], r["gsis"]): r["team"] for r in T}
    pack = json.loads(gzip.decompress(PACK2.read_bytes()))
    tws = {(t["season"], t["week"], t["team"]): t for t in pack["team_weeks"] if t["group"] == "RB"}
    import lib as L
    since = L.since_table(pack["team_weeks"], "RB", KNOWN2)
    return tkeys, tws, since


def classify(pick_key, team, sat, fkeys) -> str:
    if fkeys.get(pick_key) == team:
        return "T_live"
    return "sat" if sat else "unserved"


def pack_miss_reason(rec_rule: dict, gsis, pack_out) -> str:
    """Why a pack T row is not a live pick (first reason in the event's order: out side, then top-1)."""
    out = rec_rule["out"]
    if pack_out and pack_out not in out:
        return "out back not out under the live statuses"
    lo = rec_rule["largest_out"]
    if lo and pack_out and lo != pack_out:
        return "another back out holds a larger share"
    if lo and not rec_rule["largest_out_played_prev"]:
        return "out back did not play the previous game"
    if rec_rule["new"] < 0.40:
        return "share under 0.40"
    if rec_rule["top1"] is None:
        return "tie (or no present back with a share)"
    if rec_rule["top1"] != gsis:
        return "different top-1"
    return "other"


def live_miss_reason(pick_key, cls, team, ptws, since, out_gsis) -> str:
    """Why a live pick is not a pack T row, where cheaply known."""
    s, w, g = pick_key
    if cls == "sat":
        return "sat (no stat line: the pack's top-1 must play)"
    if cls == "unserved":
        return "no served frame row"
    t = ptws.get((s, w, team))
    if t is None:
        return "no pack team-week"
    import lib as L
    top = L.top_absent(t["absent"], KNOWN2)
    if top is None or top["share"] < 0.40:
        a = next((a for a in t["absent"] if a["gsis"] == out_gsis), None)
        if a is None:
            return "pack: the live out back is not absent there (a row on this team: stale after a trade or cut)"
        return f"pack: the live out back is absent but not known out ({a['cls']})"
    sn = since.get((s, w, team))
    if sn and sn[1] != 1:
        return "pack: not the first game out"
    p1 = [p["gsis"] for p in t["players"] if p.get("share_rank") == 1]
    if g not in p1:
        return "pack: different top-1"
    return "other"


def summarise(weeks, fkeys, tkeys, ptws, since):
    picks = {r: [] for r in RULES}
    tw_by = {}
    missing = []
    for x in weeks:
        missing += [[x["season"], x["week"], t] for t in x["missing_roster"]]
        for rec in x["team_weeks"]:
            tw_by[(rec["season"], rec["week"], rec["team"])] = rec
            for rule in RULES:
                rr = rec[rule]
                g = rr["pick"]
                if g is None:
                    continue
                key = (rec["season"], rec["week"], g)
                cls = classify(key, rec["team"], rec["sat"][g], fkeys)
                lo = rr["largest_out"]
                o = rr["out"][lo]
                p = {"season": rec["season"], "week": rec["week"], "team": rec["team"], "gsis": g,
                     "name": rec["names"].get(g), "new": rr["new"],
                     "out_gsis": lo, "out_name": o["name"], "out_share": o["share"], "out_source": o["src"],
                     "class": cls, "in_pack_T": key in tkeys}
                if not p["in_pack_T"]:
                    p["why_not_pack"] = live_miss_reason(key, cls, rec["team"], ptws, since, lo)
                picks[rule].append(p)
    for rule in RULES:
        picks[rule].sort(key=lambda p: (p["season"], p["week"], p["team"]))
    # pack T rows against the primary rule
    pack_rows = []
    for (s, w, g), team in sorted(tkeys.items()):
        rec = tw_by.get((s, w, team))
        t = ptws.get((s, w, team))
        import lib as L
        top = L.top_absent(t["absent"], KNOWN2) if t else None
        row = {"season": s, "week": w, "team": team, "gsis": g, "pack_out": top["gsis"] if top else None,
               "pack_out_cls": top["cls"] if top else None, "pack_out_share": top["share"] if top else None}
        for rule in RULES:
            if rec is None:
                row[rule] = "no live team-week"
            elif rec[rule]["pick"] == g:
                row[rule] = "picked"
            else:
                row[rule] = pack_miss_reason(rec[rule], g, row["pack_out"])
        if rec is not None:
            pr = rec["primary"]
            ob = pr["out"].get(row["pack_out"]) if row["pack_out"] else None
            row["live"] = {"top1": pr["top1"], "new": pr["new"], "largest_out": pr["largest_out"],
                           "pack_out_live": ob and {"src": ob["src"], "played_prev": ob["played_prev"]},
                           "pack_out_status": (ob or {}).get("status"), "present_top": pr["present_top"]}
        pack_rows.append(row)
    return picks, pack_rows, missing, tw_by


def counts(picks, pack_rows, tw_by, missing):
    c = {"team_weeks": Counter(), "missing_roster_team_weeks": len(missing)}
    for (s, _, _) in tw_by:
        c["team_weeks"][s] += 1
    out = {"team_weeks_by_season": {str(s): c["team_weeks"][s] for s in SEASONS},
           "missing_roster_team_weeks": missing}
    for rule in RULES:
        P = picks[rule]
        by = {str(s): Counter(p["class"] for p in P if p["season"] == s) for s in SEASONS}
        src = {str(s): Counter("+".join(p["out_source"]) for p in P if p["season"] == s) for s in SEASONS}
        out[rule] = {
            "picks": len(P),
            "by_class": {k: sum(v[k] for v in by.values()) for k in ("T_live", "sat", "unserved")},
            "by_season_class": {s: {k: v[k] for k in ("T_live", "sat", "unserved")} for s, v in by.items()},
            "by_out_source": dict(sorted(sum(src.values(), Counter()).items())),
            "by_season_out_source": {s: dict(sorted(v.items())) for s, v in src.items()},
            "T_live_in_pack_T": sum(1 for p in P if p["class"] == "T_live" and p["in_pack_T"]),
            "T_live_not_in_pack_T": sum(1 for p in P if p["class"] == "T_live" and not p["in_pack_T"]),
            "picks_in_pack_T": sum(1 for p in P if p["in_pack_T"]),
            "live_not_pack_reasons": dict(sorted(Counter(p["why_not_pack"] for p in P if not p["in_pack_T"])
                                                 .items())),
            "T_live_not_pack_reasons": dict(sorted(Counter(p["why_not_pack"] for p in P
                                                           if not p["in_pack_T"] and p["class"] == "T_live")
                                                   .items())),
            "pack_T_picked": sum(1 for r in pack_rows if r[rule] == "picked"),
            "pack_T_missed_reasons": dict(sorted(Counter(r[rule] for r in pack_rows if r[rule] != "picked")
                                                 .items())),
            "pack_T_by_season": {str(s): {"n": sum(1 for r in pack_rows if r["season"] == s),
                                          "picked": sum(1 for r in pack_rows if r["season"] == s
                                                        and r[rule] == "picked")} for s in SEASONS},
        }
    out["pack_T_rows"] = len(pack_rows)
    return out


def table(c) -> str:
    L = []
    for rule in RULES:
        x = c[rule]
        L.append(f"\n== {rule}: {x['picks']} picks; T_live {x['by_class']['T_live']}, sat {x['by_class']['sat']}, "
                 f"unserved {x['by_class']['unserved']}")
        L.append(f"{'season':<8}{'team-wks':>9}{'T_live':>8}{'sat':>6}{'unserv':>8}{'pack T':>8}{'picked':>8}  sources")
        for s in SEASONS:
            k, b = str(s), x["by_season_class"][str(s)]
            L.append(f"{s:<8}{c['team_weeks_by_season'][k]:>9}{b['T_live']:>8}{b['sat']:>6}{b['unserved']:>8}"
                     f"{x['pack_T_by_season'][k]['n']:>8}{x['pack_T_by_season'][k]['picked']:>8}  "
                     f"{x['by_season_out_source'][k]}")
        L.append(f"out source (all picks): {x['by_out_source']}")
        L.append(f"T_live also in pack T: {x['T_live_in_pack_T']} of {x['by_class']['T_live']}; "
                 f"pack T picked: {x['pack_T_picked']} of {c['pack_T_rows']}")
        L.append(f"pack T missed, by reason: {x['pack_T_missed_reasons']}")
        L.append(f"live picks not in pack T, by reason: {x['live_not_pack_reasons']}")
    L.append(f"\nteam-weeks with no roster rows (skipped): {len(c['missing_roster_team_weeks'])}")
    return "\n".join(L)


def team_codes(weeks, fkeys):
    """Csv/schedule team codes against the frame's (the TEAM_MAP check)."""
    ours = {rec["team"] for x in weeks for rec in x["team_weeks"]}
    return sorted(ours ^ set(fkeys.values()))


def main(fresh=False, record=False):
    weeks = build(fresh)
    fkeys = frame_keys()
    tkeys, ptws, since = pack_targets()
    assert len(tkeys) == 97, len(tkeys)
    picks, pack_rows, missing, tw_by = summarise(weeks, fkeys, tkeys, ptws, since)
    c = counts(picks, pack_rows, tw_by, missing)
    c["team_code_mismatch"] = team_codes(weeks, fkeys)
    for rule in RULES:                       # every pick reproduces from model.rb_first_team (already called)
        assert all(p["out_share"] >= 0.40 for p in picks[rule])
        assert len({(p["season"], p["week"], p["team"]) for p in picks[rule]}) == len(picks[rule])
    blob = {"about": "RB first game round 2: the wired live rule's picks, point in time (reg_live.py). Counts "
                     "and overlap only; no outcome-based number.",
            "counts": c, "picks": picks["primary"], "report_only_picks": picks["report_only"],
            "pack_T_rows": pack_rows}
    OUT_JSON.write_text(json.dumps(blob, sort_keys=True, indent=1) + "\n")
    print(table(c))
    print(f"team codes differing csv vs frame: {c['team_code_mismatch']}")
    if record:
        import protocol as P
        res = {"primary": {k: v for k, v in c["primary"].items()},
               "report_only": {k: v for k, v in c["report_only"].items()},
               "team_weeks_by_season": c["team_weeks_by_season"], "pack_T_rows": c["pack_T_rows"],
               "missing_roster_team_weeks": len(missing), "json": str(OUT_JSON.relative_to(ROOT))}
        P.Registry(REG_PATH).record("rb_first_game_live_measure", "rows", res)
        print("recorded rb_first_game_live_measure / rows")


if __name__ == "__main__":
    main(fresh="--fresh" in sys.argv, record="--record" in sys.argv)
