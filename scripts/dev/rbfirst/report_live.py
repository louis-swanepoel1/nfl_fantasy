#!/usr/bin/env python3
"""RB first game, round 2: the report section '## Round 2: the live rule' of reports/research_rb_first_game.md,
written from reports/research_rb_first_game_live.json (score_live.py) and research_rb_first_game_live_rows.json
(live_rows.py). Standard library. The section sits right after 'Bottom line'; a re-run replaces it and touches
nothing else in the report.

    python3 scripts/dev/rbfirst/report_live.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "reports" / "research_rb_first_game.md"
J = ROOT / "reports" / "research_rb_first_game_live.json"
R = ROOT / "reports" / "research_rb_first_game_live_rows.json"
HEAD = "## Round 2: the live rule"
NEXT = "## Project review"
SEASONS = ("2021", "2022", "2023", "2024", "2025", "2026")
PRIMARY = "live_net_median_k20"


def f(x, nd=4, sign=True):
    if x is None:
        return "n/a"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def pc(x, nd=2):
    return "n/a" if x is None else f"{100 * x:.{nd}f}%"


def pp(x, nd=3):
    return "n/a" if x is None else f"{100 * x:+.{nd}f}"


def section() -> str:
    j, r = json.loads(J.read_text()), json.loads(R.read_text())
    V, vd = j["variants"], j["verdicts"][PRIMARY]
    p = V[PRIMARY]
    c, t, pk = p["cmp"], p["T"], p["pick"]
    cp, cro = r["counts"]["primary"], r["counts"]["report_only"]
    rd = j["reading"]
    o = [HEAD, ""]
    o.append("Written by `scripts/dev/rbfirst/report_live.py` from `reports/research_rb_first_game_live.json` "
             "(scorer `score_live.py`) and `reports/research_rb_first_game_live_rows.json` (rows `live_rows.py`). "
             "Registered before any live-rule row was built or scored (commit ab633aec): idea `rb_first_game_live`, "
             "primary `live_net_median_k20`; binding definitions in `scripts/dev/rbfirst/reg_live.py`. Tests: "
             "`tests/test_rbfirst_live.py`. Research only: nothing live changed.")
    o.append("")
    if rd["no_measurable_gain"]:
        o.append(f"**Plain verdict: the live rule has no measurable gain.** The reading was fixed before the result: "
                 f"no measurable gain if the verdict does not adopt or the pooled all-RB z is under 1. The pooled "
                 f"z is {f(c['z'], 2)}. **The switch stays OFF and the wiring stays** (nothing is deleted).")
    else:
        o.append(f"**Plain verdict: the live rule passes its registered reading** (verdict adopts, pooled all-RB z "
                 f"{f(c['z'], 2)}). **The switch stays OFF; the switch-on is the owner's call.**")
    o.append("")
    o.append(f"- **Miss size, all RB rows (n {c['n']}):** MAE {c['mae_a']:.4f} before, {c['mae_b']:.4f} after: gain "
             f"{f(c['gain'], 5)} a row (SE {c['se']:.5f}, z {f(c['z'], 2)}, {pp(c['pct'])}% of the error).")
    tp = t["pooled"]
    o.append(f"- **Miss size, the live rule's rows (n {tp['n']}; {p['moved']} moved, 2021's {t['2021']['n']} are "
             f"unchanged):** MAE {tp['mae_before']:.3f} before, {tp['mae_after']:.3f} after: gain {f(tp['gain'], 3)} "
             f"a row (SE {tp['se']:.3f}, z {f(tp['z'], 2)}). Mean miss (actual less ours) {f(tp['bias_before'], 2)} "
             f"before, {f(tp['bias_after'], 2)} after; median {f(tp['median_before'], 2)} before, "
             f"{f(tp['median_after'], 2)} after.")
    q = pk["pooled"]
    o.append(f"- **Pick-right on close pairs (served numbers within 1.0, same pairs), all RB pairs "
             f"(n {q['same']['close_pairs']}):** {pc(q['same']['before'])} before, {pc(q['same']['after'])} after: "
             f"{pp(q['diff_same']['diff'])} points (z {f(q['diff_same']['z'], 2)}; weeks bootstrap).")
    o.append(f"- **Pick-right, close pairs holding a live-rule row (n {q['same_l']['close_pairs']}, few):** "
             f"{pc(q['same_l']['before'])} before, {pc(q['same_l']['after'])} after: "
             f"{pp(q['diff_same_l']['diff'], 2)} points (z {f(q['diff_same_l']['z'], 2)}).")
    o.append("- **The shift:** d by season " + ", ".join(f"{s} {f(p['d'][s], 2)}" for s in SEASONS)
             + f". The value all 91 rows give for 2027: {f(p['d_2027'], 2)} (the wired `SHIFT` is 1.5888, from "
               "round 1's 97 pack rows).")
    o.append(f"- **`protocol.verdict`:** adopt {vd['adopt']}, path {vd['path']}. The sound path asks only that "
             f"nothing is clearly worse (pooled and targeted z at least -1, no season below -2). It passes at z "
             f"{f(c['z'], 2)} and {f(tp['z'], 2)}. That is not a gain: 2-SE and small-win both fail, and the "
             f"registered reading needed z 1.")
    o.append(f"- **Size in plain words:** about 15 rows a season, moved by 0.9 to 2.1 points. On the whole RB board "
             f"that is {pp(c['pct'])}% of the miss, about a fifth of one SE. Round 1 on the pack's rows was "
             f"+0.030% (z +1.03).")
    o += ["", "### Miss size by season (served = before, shifted = after; + = the shift better)", "",
          "Paired on identical rows, SE clustered by team-game; pooled = seasons at equal weight. 2026 is one season "
          "among six.", "",
          "| Season | d | All RB rows n | MAE before | MAE after | Gain | z | Live rows n | MAE before | MAE after | "
          "Gain | z |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in SEASONS:
        a, b = c["per"][s], t[s]
        o.append(f"| {s} | {f(p['d'][s], 2)} | {a['n']} | {a['mae_a']:.4f} | {a['mae_b']:.4f} | {f(a['gain'], 5)} | "
                 f"{f(a['z'], 2)} | {b['n']} | {b['mae_before']:.3f} | {b['mae_after']:.3f} | {f(b['gain'], 3)} | "
                 f"{f(b['z'], 2)} |")
    o.append(f"| pooled | | {c['n']} | {c['mae_a']:.4f} | {c['mae_b']:.4f} | {f(c['gain'], 5)} | {f(c['z'], 2)} | "
             f"{tp['n']} | {tp['mae_before']:.3f} | {tp['mae_after']:.3f} | {f(tp['gain'], 3)} | {f(tp['z'], 2)} |")
    worse = [s for s in SEASONS if c["per"][s]["gain"] < 0]
    better = [s for s in SEASONS if c["per"][s]["gain"] > 0]
    o += ["", f"Better in {', '.join(better)}; worse in {', '.join(worse)}; 2021 unchanged by construction (d 0). "
              f"No season is below z -2. The live-rows pooled line is row-pooled (the registered subset)."]
    o += ["", "### Pick-right on close pairs by season (after less before, percentage points)", "",
          "Pairs of RB rows in the same season and week, served numbers within 1.0 before the shift; the same pairs "
          "read before and after. SE: 1,000 resamples of weeks, seed 20261225.", "",
          "| Season | All close pairs | Before | After | Diff | z | Pairs with a live row | Before | After | Diff | z |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in SEASONS + ("pooled",):
        x = pk["pooled"] if s == "pooled" else pk["seasons"][s]
        o.append(f"| {s} | {x['same']['close_pairs']} | {pc(x['same']['before'])} | {pc(x['same']['after'])} | "
                 f"{pp(x['diff_same']['diff'])} | {f(x['diff_same']['z'], 2)} | {x['same_l']['close_pairs']} | "
                 f"{pc(x['same_l']['before'])} | {pc(x['same_l']['after'])} | {pp(x['diff_same_l']['diff'], 2)} | "
                 f"{f(x['diff_same_l']['z'], 2)} |")
    o += ["", "No season orders fewer close pairs right; none is clear of noise. 2023 changes no pair."]
    o += ["", "### The verdict in full (`protocol.verdict`, `protocol.season_check` inside)", "",
          f"- adopt: **{vd['adopt']}**; path: **{vd['path']}**; registry refusal: {vd['registry']} (the primary, "
          f"registered before its result).",
          f"- 2-SE path failed: {'; '.join(vd['two_se'])}.",
          f"- Small-win path failed: {'; '.join(vd['small_win'])}.",
          f"- Sound path: {'passed, no reason against' if not vd['reasons'] else '; '.join(vd['reasons'])}. Its bars: "
          f"pooled z {f(c['z'], 2)} and live-rows z {f(tp['z'], 2)}, both at least -1. Stated reason: \"{vd['sound']}\".",
          f"- Pooled: gain {f(c['gain'], 5)} (SE {c['se']:.5f}, z {f(c['z'], 2)}, {pp(c['pct'])}% of the error), "
          f"{c['n']} rows, 6 seasons.",
          f"- Live-rule rows: gain {f(tp['gain'], 4)} (SE {tp['se']:.4f}, z {f(tp['z'], 2)}, n {tp['n']}).",
          f"- Seasons won or tied: {vd['wins_or_ties']} of 6 by the protocol's count (needs {vd['seasons_needed']}; "
          f"count met: {vd['season_count_ok']}). Read plainly: {len(better)} better, 1 unchanged by construction, "
          f"{len(worse)} worse within one SE. The sound path does not read the count.",
          f"- season_block: {'none' if not vd['season_block'] else vd['season_block']} (lowest season z "
          f"{f(min(c['per'][s]['z'] for s in SEASONS), 2)}).",
          f"- 2026 (one season): gain {f(vd['current']['gain'], 5)}, z {f(vd['current']['z'], 2)}, n "
          f"{vd['current']['n']}.",
          f"- watch: {vd['watch']}; expected_realised: {vd['expected_realised']} of the error (factor "
          f"{vd['realised_factor']}).",
          f"- **The registered reading:** verdict adopts {rd['adopt']}, pooled all-RB z {rd['pooled_all_rb_z']}, "
          f"under 1: **no measurable gain**."]
    o += ["", "### Rows the live rule picks, and the overlap with round 1's 97 pack rows", "",
          "Point in time on every 2021-26 team-week with an earlier game that season: `model.rb_first_team` and "
          "`derived_rbfirst.applies` imported and called. A back is out when the injury report says Out or Doubtful "
          "(`status.expected_out`), or the weekly roster says reserve (RES), or he is gone (no roster row, or CUT, "
          "RET, TRD, TRC). Game-day inactives, snaps and the week's own stat lines are never read.", "",
          "| Season | Team-weeks | Picks | Live rows (served) | Sat | Unserved | Pack rows | Pack rows picked |",
          "|---|---|---|---|---|---|---|---|"]
    tw = r["counts"]["team_weeks_by_season"]
    for s in SEASONS:
        k, pt = cp["by_season_class"][s], cp["pack_T_by_season"][s]
        o.append(f"| {s} | {tw[s]} | {k['T_live'] + k['sat'] + k['unserved']} | {k['T_live']} | {k['sat']} | "
                 f"{k['unserved']} | {pt['n']} | {pt['picked']} |")
    bc = cp["by_class"]
    o.append(f"| all | {sum(tw.values())} | {sum(bc.values())} | {bc['T_live']} | {bc['sat']} | {bc['unserved']} | "
             f"97 | {cp['T_live_in_pack_T']} |")
    src = cp["by_out_source"]
    o += ["", "2026 is weeks 2 to 12, the served frame's span.",
          "- **By out source, all picks:** " + ", ".join(f"{k} {v}" for k, v in sorted(src.items())) + ".",
          f"- **Live to pack:** {cp['T_live_in_pack_T']} of the {bc['T_live']} live rows are among the pack's 97. "
          f"The other {cp['T_live_not_in_pack_T']}: " + "; ".join(
              f"{v} {k}" for k, v in cp["T_live_not_pack_reasons"].items()) + ".",
          f"- **Pack to live:** the live rule picks {cp['T_live_in_pack_T']} of the 97. It misses 10: 6 where the out "
          f"back did not play the team's previous game, 2 ties for top back, 2 a different top back. None is missed "
          f"because the out back is not out under the live statuses.",
          f"- **Without the reserve list (`report_only`, the literal reading of the brief):** "
          f"{cro['by_class']['T_live']} live rows, {cro['by_class']['sat']} sat, {cro['by_class']['unserved']} "
          f"unserved; it picks {cro['T_live_in_pack_T']} of the 97."]
    ws = V["with_sat"]
    o += ["", "### Picks where the promoted back then sat", "",
          f"- **Count:** {ws['sat']['n']} of {sum(bc.values())} picks (by season: "
          + ", ".join(f"{s} {ws['sat']['by_season'][s]}" for s in SEASONS) + ")."]
    for x in ws["sat"]["rows"]:
        o.append(f"- {x['name']} ({x['team']}, {x['season']} Week {x['week']}): actual 0, no stat line. "
                 f"{'No served number exists, so the loss is the shift itself' if x['served'] is None else 'Served ' + f(x['served'], 2, False)}"
                 f": the shift adds {x['loss']:.2f} points of miss (d {f(x['d'], 2)}).")
    wc, wt = ws["cmp"], ws["T"]["pooled"]
    o.append(f"- **With the sat pick in as a row:** all RB rows gain {f(wc['gain'], 5)} (z {f(wc['z'], 2)}); live "
             f"rows n {wt['n']}, gain {f(wt['gain'], 3)} (z {f(wt['z'], 2)}). Still nothing.")
    ro = V["report_only"]["sat"]
    o.append(f"- Under `report_only` {ro['n']} picks sat (a back on the reserve list stays 'present' and can be named "
             f"top back); their losses sum to {ro['loss_sum']:.2f} points.")
    o.append("- The 2 unserved picks (played, no served number) cannot be scored and would not be shifted live "
             "(only entries the Blend served move).")
    o += ["", "### Every variant", "",
          "Only the primary can adopt. All rows = the 7,967 RB rows; live rows = that variant's own targeted rows.", "",
          "| Variant | What | d 2022..2026 | All rows gain | z | Live rows n | Gain | z | Close pairs diff (pts) | z | "
          "Pairs with a live row | z |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    what = {"control": "d 0; must be exactly 0", PRIMARY: "**primary**: walk-forward net median, K 20",
            "report_only": "out = report or gone, no reserve list; its own rows and d",
            "pack_d_on_live_rows": "round 1's d (from the pack's rows) on the live rows",
            "wired_shift_fixed": "in sample: 1.5888 every season, 2021 too",
            "with_sat": "the primary with the sat pick added as a row"}
    for n, w in what.items():
        x = V[n]
        xc, xs, xp = x["cmp"], x["subset_T"], x["pick"]["pooled"]
        ds = " / ".join(f(x["d"][s], 2) for s in SEASONS[1:])
        o.append(f"| {n} | {w} | {ds} | {f(xc['gain'], 5)} | {f(xc['z'], 2)} | {xs['n']} | {f(xs['gain'], 4)} | "
                 f"{f(xs['z'], 2)} | {pp(xp['diff_same']['diff'])} | {f(xp['diff_same']['z'], 2)} | "
                 f"{pp(xp['diff_same_l']['diff'], 2)} | {f(xp['diff_same_l']['z'], 2)} |")
    so = V["split_overlap"]
    a, b, m = so["in_pack_T"], so["not_in_pack_T"], so["pack_T_missed_by_live"]
    o += ["", f"- **`split_overlap`** (the primary's d): live rows also in the pack's 97: n {a['n']}, gain "
              f"{f(a['gain'], 3)} (z {f(a['z'], 2)}), mean miss before {f(a['bias_before'], 2)}. Live rows not in "
              f"the pack: n {b['n']}, gain {f(b['gain'], 3)} (z {f(b['z'], 2)}). Pack rows the live rule misses: n "
              f"{m['n']}, mean miss before {f(m['bias_before'], 2)}, median {f(m['median_before'], 2)} (no shift is "
              f"applied to them live).",
          f"- **What is wired** is `wired_shift_fixed`'s number, 1.5888. On the live rows in sample it scores z "
          f"{f(V['wired_shift_fixed']['cmp']['z'], 2)} on all rows, and it was estimated on these same seasons. Out "
          f"of sample, round 1's d on the live rows scores z {f(V['pack_d_on_live_rows']['cmp']['z'], 2)} and the "
          f"live rows' own d z {f(c['z'], 2)}.",
          "- **Why round 2 is weaker than round 1 (z +1.03):** two things, neither clear of noise. The d moved "
          "(2023 +1.47 for +1.24, 2025 +2.11 for +1.48), and 2023 is the season where these backs scored under the "
          "served number (median miss -1.27). And the row set moved: the 10 pack rows dropped had a mean miss of "
          f"{f(m['bias_before'], 2)}, and the 4 new rows lose {f(-b['gain'], 2)} a row. All of these differences "
          "are inside one SE of each other.",
          "- **The reserve list matters to the row count, not to the result.** Without it the rule finds 64 rows "
          f"and scores z {f(V['report_only']['cmp']['z'], 2)}; with it 91 and z {f(c['z'], 2)}. Neither is a gain."]
    o += ["", "### Readings taken where the registration is silent", "",
          "- The live rows' actual and served numbers are the RB frame's (`y`, `ref`). The baseline rows keep round "
          "1's pack numbers; none of the 2,050 baseline rows is a live row, so the baseline is round 1's unchanged.",
          "- The verdict's subset is all 91 live rows, the 23 unchanged 2021 rows included.",
          "- The sat pick has no served number. For `with_sat` he enters as a row with actual 0 and before number 0, "
          "so his after miss is d: the registered loss, exactly.",
          "- `pack_d_on_live_rows` and `wired_shift_fixed` report 1.5888 as their 2027 value (what is wired).",
          "- `report_only` builds its own baseline (round 1's less its own rows) and its own d; its 2022 d is "
          "negative (-0.46) and is applied as registered (not clipped).",
          "- One `score_live.py --record` run wrote every registry result of this round; the script refuses a second.",
          "- Step 1's readings (universe, statuses counted as present, ties, duplicates) are in "
          "`scripts/dev/rbfirst/live_rows.py` and its json."]
    o += ["", "### What changed from round 1, and why", "",
          "- Round 1 scored the shift on the research pack's definition of the event. The wired rule "
          "(`model.rb_first_inputs`, `rb_first_team`) is a third definition; the pack and the matrix agree on only "
          "58 of 97 rows. The chief of staff's point: a switch-on cannot be judged until the recipe is scored on "
          "the rows the live rule itself picks.",
          "- So the same recipe (walk-forward net median, K 20, on the served Blend median) was registered as a new "
          "primary and scored on the live rule's own rows, judged exactly as round 1.",
          "- Round 1's primary and its result are unchanged. The registry holds both.",
          "- One reading added at registration: the reserve list counts as out, because a live build reads "
          "Sleeper's IR as ruled out. The literal reading is the diagnostic `report_only`.",
          "- **Result:** the live rule finds almost the same rows (87 of 97), and the gain does not survive "
          "(z +1.03 to +0.22). Round 1's pass was inside noise, and so is this."]
    o += ["", "### The Ctx cache key (checked, no change)", "",
          "`model.rb_first_game` caches under `shared(ctx, (\"rb_first\", wk), run)`. The key is per week and "
          "league-wide, and that is right: all 12 boards get the same objects.",
          "- `mv` and `pv` come from `shared(ctx, (\"blend\", wk))`: one pair of objects per build.",
          "- `rb_first_inputs` reads every team's RBs from `inp.sleeper_players` and stat lines from `ctx.cur`; "
          "`league_boards.team_inputs` shares both by reference and replaces only the roster fields. No roster id, "
          "roster players or starters are read.",
          "- `waivers.hurt_pending_ids(ctx)` reads `ctx.matrix_values`, league-wide values. `waivers.mates_out` is "
          "called with an empty player id and a fresh local cache; its report index is itself shared per week; "
          "`d.out_now` is set from league-wide statuses.",
          "- `shared` does not cache a failure, so a later board retries with the same inputs.",
          "- No runtime logic changed. Only the evidence paragraph of `scripts/derived_rbfirst.py`'s docstring was "
          "updated (comment only; `ON`, `SHIFT` and the code untouched).",
          "- Gate after that docstring change: `python3 scripts/dev/gate.py --no-numpy`: 161 modules, network "
          "blocked, numpy hidden, 3,981 tests OK (89 skipped)."]
    o += ["", "### What was not checked (round 2)", "",
          "- No live replay and no board build: the live rule ran on nflverse's weekly rosters and injury reports "
          "standing in for Sleeper's team and status. Sleeper's own history does not exist.",
          "- Hurt-pending backs: at the last build before kickoff the report has ruled, so none exists in this "
          "history. A midweek build would differ.",
          "- A traded or released back is read from the weekly roster; live it also needs `d.out_now`.",
          "- The 2 unserved picks and the mean, range and later weeks: not scored.",
          "- 2026 stops at Week 12, the served frame's span.", ""]
    return "\n".join(o)


def main():
    md = MD.read_text()
    sec = section()
    if HEAD in md:
        i, k = md.index(HEAD), md.index(NEXT)
        md = md[:i] + sec + "\n" + md[k:]
    else:
        k = md.index(NEXT)
        md = md[:k] + sec + "\n" + md[k:]
    MD.write_text(md)
    print(sec[:1500])


if __name__ == "__main__":
    main()
