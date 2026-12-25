"""Season re-score gaps T3: live passes whose original run did save a per-season table, read under the season rule.

    PY scripts/dev/rescoregaps/saved_tables.py register
    PY scripts/dev/rescoregaps/saved_tables.py score

The 41 "not re-checkable" passes were judged from their registry result lines. For these eight the run's own report
JSON (or, for the QB cut, a nested part of the line) holds the paired comparison per season. This script feeds that
table to protocol.verdict under rule season-equal-r2-2026-12-24 and records it in the gaps registry. It is a season
check on the ORIGINAL run's numbers (rows of that date), not a re-walk on today's rows, and it has no pick-right on
close pairs (the runs kept no per-row numbers). Each line says so (source.from_saved_table). Standard library only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "season_rescore_gaps.jsonl"
SEASONS = tuple(P.ADOPT_SEASONS)
TAIL = ("Season check on the original run's saved per-season table, not a re-walk on today's rows; no pick-right "
        "on close pairs (the run kept no per-row numbers). Per season {gain,se,z,n} as saved (gain + = B better), "
        "seasons pooled equally, the original run's control exactly 0, verdict protocol.verdict under "
        "season-equal-r2-2026-12-24 (any season, 2026 included, blocks only below z -2; 2026 one season among "
        "six). Nothing is tuned or switched.")


def _rep(name):
    return json.loads((ROOT / "reports" / name).read_text())


def _seasons(tab, mae_a):
    """A saved {season: {gain, se, z, n, pct}} with the pooled base error on every season (the runs kept the
    per-season error only as a rounded pct)."""
    return {int(s): {"gain": d["gain"], "se": d["se"], "z": d["z"], "n": d["n"], "pct": d.get("pct"),
                     "mae_a": mae_a, "mae_b": mae_a - d["gain"]} for s, d in tab.items()}


def rz(pos):
    d = _rep("research_rz_window.json")
    t, c = d["table"][pos], d["control"][pos]
    return {"per": _seasons(t["seasons"], t["pooled"]["mae_a"]), "targeted": d["subsets"][pos]["changed rows (targeted)"],
            "base": t["pooled"]["mae_a"], "control": c["pooled"]["gain"], "objective": f"Base MAE on {pos} rows",
            "file": "reports/research_rz_window.json (scripts/dev/rz_window.py walk, 15 Dec)"}


def mix(pos):
    d = _rep("research_teammate_doubt.json")
    t = d["mix"]["mix_p_play"][pos]
    return {"per": _seasons(t["seasons"], t["pooled"]["mae_a"]), "targeted": t["targeted"], "base": t["pooled"]["mae_a"],
            "control": 0.0 if d["info"]["control_zero"] else None,
            "objective": f"own_model MAE on {'RB, WR and TE' if pos == 'ALL' else pos} rows",
            "file": "reports/research_teammate_doubt.json (scripts/research_teammate_doubt.py check, 7 Dec)"}


def qb():
    e = P.Registry(ROOT / "reports" / "registry" / "qb_in_doubt_cut.jsonl").entry("qb_in_doubt_cut", "qb_nested")
    r = e["result"]
    J = r["at_proposed_all_seasons"]["J"]
    per = {int(s): {k: d[k] for k in ("gain", "se", "z", "n", "mae_a", "mae_b")} for s, d in J["per_season"].items()}
    n21 = r["frame"]["scored_by_season"]["2021"]
    per[2021] = {"gain": 0.0, "se": 0.0, "z": 0.0, "n": n21, "mae_a": 0.0, "mae_b": 0.0}   # no earlier season: keeps 0.95
    return {"per": per, "targeted": J["targeted"], "base": None, "control": 0.0,
            "objective": "J per scored QB row: sum over rows flagged at the cut of (sat - 0.05), higher is better; "
                         "MAE and pick-right change by exactly 0 (the run asserted it)",
            "file": "reports/registry/qb_in_doubt_cut.jsonl result at_proposed_all_seasons.J (24 Dec)",
            "extra": {"points_unchanged": r["points_unchanged"], "unit": "team-game clusters (n per season)"}}


def hurt(key):
    d = _rep("research_hurt_this_week.json")[key]
    per = {}
    for s, x in d["chance"]["by_season"].items():
        b = x["brier"]
        g = b["base"] - b["new"]
        per[int(s)] = {"gain": g, "se": abs(g / b["z"]) if b["z"] else None, "z": b["z"], "n": b["n"],
                       "pct": g / b["base"], "mae_a": b["base"], "mae_b": b["new"]}
    t = d["chance"]["targeted"]["brier"]
    pts = {s: x["ev_sq"] for s, x in d["points"]["by_season"].items()}
    return {"per": per, "targeted": {"gain": t["base"] - t["new"], "z": t["z"], "n": t["n"]},
            "base": d["chance"]["pooled"]["brier"]["base"], "control": d["chance"]["pooled"]["brier"]["control"],
            "objective": "Brier score of this week's chance of playing on game 0 (the stated adoption exception); "
                         "the registered points measure (squared error of expected points) is saved beside it",
            "file": "reports/research_hurt_this_week.json (returns_fit, 4 Dec)",
            "extra": {"points_ev_sq_by_season": pts, "points_ev_sq_z": d["verdict"]["ev_sq_z"],
                      "points_seasons_below_z_minus_2": [s for s, x in pts.items() if x["z"] is not None and x["z"] < -2],
                      "chance_by_pos": {p: x["brier"] for p, x in d["chance"]["by_pos"].items()}}}


# idea -> (variant, loader, sound reason, A against B, why not re-walked)
ITEMS = {
    "rz_window_20261215/rz_window/RB": ("zero_fill", lambda: rz("RB"),
        "a played game with no red-zone touch is a zero, not a missing game",
        "A = rz and gl read the old way (a game without a touch skipped), B = zero-filled as matrix.RZ_ZERO_FILL serves RB",
        "the side-by-side file (.cache/rz_window_side.json) is gone; remaking it runs matrix.week_rows on every week 2020-26"),
    "rz_window_20261215/rz_window/TE": ("zero_fill", lambda: rz("TE"),
        "a played game with no red-zone touch is a zero, not a missing game",
        "A = rz and gl read the old way (a game without a touch skipped), B = zero-filled as matrix.RZ_ZERO_FILL serves TE",
        "the side-by-side file (.cache/rz_window_side.json) is gone; remaking it runs matrix.week_rows on every week 2020-26"),
    **{f"teammate_doubt/mix/{p}": ("mix_p_play", (lambda p=p: mix(p)),
        "a key teammate in doubt either plays or sits; the number should be the chance-weighted mix of both",
        "A = today's number without the mix, B = the mix by the mate's chance of playing (with_without.MIX, on)",
        "its rows step rebuilds every week 2020-26 and each flipped team-week twice") for p in ("ALL", "RB", "WR")},
    "qb_in_doubt_cut/qb_in_doubt_cut/adoption": ("qb_nested", qb,
        "the flag should say a QB is over 5% to sit, and a healthy expected starter served 93-96% sits 1-2%",
        "A = the QB in-doubt cut 0.95, B = 0.83 as derived_r6 QB_IN_DOUBT_P serves (2021 has no earlier season and keeps 0.95: gain 0)",
        "the line already holds the comparison by season for 2022-26; the frame rebuild is a job of its own"),
    "hurt_this_week/hurt_this_week_concussion/all": ("family_game0_served_concussion", lambda: hurt("concussion"),
        "a left-over Out after a concussion is not a ruling; the family's chance is the calibrated reading",
        "A = chance 0 this week for a served concussion case, B = the hurt family's chance (returns.HURT_SERVED)",
        "the returns rows are not cached and the Brier by season is already saved"),
    "hurt_this_week/hurt_this_week_table/all": ("family_game0_as_served_table", lambda: hurt("table"),
        "a left-over Out is not a ruling; the family's chance is the calibrated reading",
        "A = chance 0 this week, B = the family's chance for every group the table served on 4 Dec, QB included "
        "(PARTLY live: QB left the served positions on 24 Dec; RB, WR and TE still read it)",
        "the returns rows are not cached and the Brier by season is already saved"),
}


def register():
    reg = P.Registry(REG)
    for idea, (variant, load, sound, ab, why) in ITEMS.items():
        if reg.entry(idea, variant) is None:
            x = load()
            reg.register(idea, variant, (
                f"One of the 41 not re-checkable passes, live (rule: live_not_recheckable / per_item). {ab}. "
                f"Objective, as originally registered: {x['objective']}. Source: {x['file']}. Not re-walked "
                f"because {why}. Sound reason: {sound}. " + TAIL), primary=True)
    print(len(reg.entries()), "entries")


def score():
    reg = P.Registry(REG)
    out = {}
    for idea, (variant, load, sound, ab, why) in ITEMS.items():
        x = load()
        per = x["per"]
        assert sorted(per) == list(SEASONS) and all(d["z"] is not None and d["n"] for d in per.values()), idea
        assert x["control"] == 0.0, (idea, x["control"])
        v = P.verdict(per, subset=x["targeted"], sound=sound, registry_entry=reg.entry(idea, variant))
        assert v["rule"] == "season-equal-r2-2026-12-24"
        res = {"seasons": {s: {k: per[s].get(k) for k in ("gain", "se", "z", "n", "pct")} for s in sorted(per)},
               "pooled": v["pooled"], "targeted": x["targeted"], "wins_or_ties": v["wins_or_ties"],
               "seasons_needed": v["seasons_needed"], "season_check": P.season_check(per),
               "season_block": v["season_block"], "any_season_below_z_minus_2": bool(P.season_check(per)),
               "pick_right": None, "base_mae": x["base"], "control": x["control"], "objective": x["objective"],
               "verdict": {k: v.get(k) for k in ("adopt", "path", "two_se", "small_win", "reasons", "registry",
                                                 "watch", "season_count_ok", "expected_realised")},
               "rule": v["rule"], "source": {"from_saved_table": True, "file": x["file"], "not_rewalked_because": why},
               "deviations": ["the original run's rows, not today's", "no pick-right on close pairs",
                              "each season's base error is the pooled one (only a rounded pct was kept per season)"],
               **(x.get("extra") or {})}
        reg.record(idea, variant, res)
        out[idea] = res
        print(f"{idea}: pooled {v['pooled']['gain']} z {v['pooled']['z']}; z "
              + " ".join(f"{per[s]['z']:+.2f}" for s in SEASONS) + f"; targeted z {x['targeted'].get('z')} n "
              f"{x['targeted'].get('n')}; W/T {v['wins_or_ties']}; block {v['season_block']}; adopt {v['adopt']} "
              f"{v['path']} {v['reasons']}")
    reg.record("season_rescore_gaps", "control", {"task": "T3 saved tables", "exactly_zero": True,
                                                  "A_vs_A": {i: 0.0 for i in out}, "note": "the original runs' controls"})
    return out


if __name__ == "__main__":
    {"register": register, "score": score}[sys.argv[1]]()
