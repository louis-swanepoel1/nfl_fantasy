#!/usr/bin/env python3
"""RB first game, Step 3: reports/research_rb_first_game.md from reports/research_rb_first_game.json.
Standard library. Research only.   python3 scripts/dev/rbfirst/report.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

J = json.loads((ROOT / "reports" / "research_rb_first_game.json").read_text())
OUT = ROOT / "reports" / "research_rb_first_game.md"
SEASONS = ("2021", "2022", "2023", "2024", "2025", "2026")
V = J["variants"]
PR = V["net_median_k20"]
VD = J["verdicts"]["net_median_k20"]


def f(x, nd=2, sign=True):
    return "n/a" if x is None else (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def pc(x, nd=2):
    return "n/a" if x is None else f"{100 * x:.{nd}f}%"


def pp(x, nd=2):
    return "n/a" if x is None else f"{100 * x:+.{nd}f}"


def main():
    o = []
    c, t, pk = PR["cmp"], PR["T"], PR["pick"]
    pkp = pk["pooled"]
    ok = VD["adopt"]
    o.append("# RB first game: a shift for the promoted back's first game without a key back\n")
    o.append("Research only: nothing live changed, no switch touched, nothing wired. Pre-registration: "
             "`reports/registry/rb_first_game.jsonl` (commit b6afa594; definitions in `scripts/dev/rbfirst/reg.py`). "
             "Code: `scripts/dev/rbfirst/measure.py`, `shift.py`, `score.py`, `split.py`, `report.py`; tests "
             "`tests/test_rbfirst.py`. Every number: `reports/research_rb_first_game.json`.\n")
    o.append("## Bottom line\n")
    o.append(f"**Primary `rb_first_game_shift / net_median_k20`: {'PASS' if ok else 'FAIL'}"
             f"{' on the ' + VD['path'] + ' path only' if ok else ''}.** The shift lowers the miss a little on the "
             "rows it moves and orders a few more close pairs right, but neither is clear of noise. It may be wired "
             "behind a switch that stays OFF; that wiring is the next task's job.\n")
    o.append(f"- **Miss size, all RB rows (n {c['n']}):** MAE {f(c['mae_a'], 4, False)} before, "
             f"{f(c['mae_b'], 4, False)} after: gain {f(c['gain'], 5)} a row (SE {f(c['se'], 5, False)}, "
             f"z {f(c['z'])}, {pp(c['pct'], 3)}% of the error).")
    tp = t["pooled"]
    o.append(f"- **Miss size, the targeted rows (n {tp['n']}; {PR['moved']} moved, 2021's 25 are unchanged):** MAE "
             f"{f(tp['mae_before'], 3, False)} before, {f(tp['mae_after'], 3, False)} after: gain {f(tp['gain'], 3)} "
             f"a row (SE {f(tp['se'], 3, False)}, z {f(tp['z'])}). Mean miss (actual less ours) {f(tp['bias_before'])} "
             f"before, {f(tp['bias_after'])} after; median {f(tp['median_before'])} before, {f(tp['median_after'])} "
             "after.")
    o.append(f"- **Pick-right on close pairs (served numbers within 1.0, same pairs), all RB pairs "
             f"(n {pkp['same']['close_pairs']}):** {pc(pkp['same']['before'])} before, {pc(pkp['same']['after'])} "
             f"after: {pp(pkp['diff_same']['diff'], 3)} points (z {f(pkp['diff_same']['z'])}; weeks bootstrap).")
    o.append(f"- **Pick-right, close pairs holding a targeted row (n {pkp['same_l']['close_pairs']}, few):** "
             f"{pc(pkp['same_l']['before'])} before, {pc(pkp['same_l']['after'])} after: "
             f"{pp(pkp['diff_same_l']['diff'])} points (z {f(pkp['diff_same_l']['z'])}).")
    o.append(f"- **The shift:** d by season {', '.join(s + ' ' + f(PR['d'][s]) for s in SEASONS)}. "
             f"**The value a switch would hold for 2027: {f(PR['d_2027'])} points** (from all 97 rows, 2021-26).")
    o.append(f"- **Verdict (`protocol.verdict`):** adopt {VD['adopt']}, path {VD['path']}. 2-SE fails, small win "
             f"fails (pooled z {VD['pooled']['z']}, not above 2 SE). Sound path passes: pooled z "
             f"{VD['pooled']['z']} and targeted z {f(VD['subset']['z'])} are both at least -1; no season is below "
             f"z -2. Expected realised gain {pp(VD['expected_realised'], 3)}% of the RB error.")
    o.append("- **Size in plain words:** about 14 rows a season are moved, by 1.0 to 1.5 points each. On the "
             "whole RB board that is 0.03% of the miss. The lead's +2.52 was a mean; the median miss on these rows "
             "is +1.72 (net +1.92), and a median number can only be moved by the median.")
    o.append("- **The placebos behave:** the same recipe on stand-in backs and on the top-1 back's later games "
             "scores slightly negative (z -0.8 each); at WR +0.6, at TE -0.6. The RB top-1 first game is "
             "positive on every variant run.")
    o.append("- **In sample, the curve is flat:** one fixed shift of 0.5 to 3.0 all score above 0 on the targeted "
             "rows; best 1.75 (bootstrap 0.5 to 3.0), plateau centre 1.625. The nested 2027 value, "
             f"{f(PR['d_2027'], 2, False)}, sits in the middle.\n")

    o.append("## Miss size by season (served = before, shifted = after; + = the shift better)\n")
    o.append("Paired on identical rows, SE clustered by team-game; pooled = seasons at equal weight. 2026 is one "
             "season among six.\n")
    o.append("| Season | d | All RB rows n | MAE before | MAE after | Gain | z | Targeted n | MAE before | MAE after | "
             "Gain | z |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in SEASONS:
        a, b = c["per"][s], t[s]
        o.append(f"| {s} | {f(PR['d'][s])} | {a['n']} | {f(a['mae_a'], 4, False)} | {f(a['mae_b'], 4, False)} | "
                 f"{f(a['gain'], 5)} | {f(a['z'])} | {b['n']} | {f(b['mae_before'], 3, False)} | "
                 f"{f(b['mae_after'], 3, False)} | {f(b['gain'], 3)} | {f(b['z'])} |")
    o.append(f"| pooled | | {c['n']} | {f(c['mae_a'], 4, False)} | {f(c['mae_b'], 4, False)} | {f(c['gain'], 5)} | "
             f"{f(c['z'])} | {tp['n']} | {f(tp['mae_before'], 3, False)} | {f(tp['mae_after'], 3, False)} | "
             f"{f(tp['gain'], 3)} | {f(tp['z'])} |\n")
    o.append("The targeted pooled row is row-pooled (97 rows, the registered subset). Seasons of 9 to 20 rows have "
             "wide SEs; none is clearly worse.\n")

    o.append("## Pick-right on close pairs by season (after less before, percentage points)\n")
    o.append("Pairs of RB rows in the same season and week, served numbers within 1.0 before the shift; the same "
             "pairs read before and after. SE: 1,000 resamples of weeks, seed 20261225.\n")
    o.append("| Season | All close pairs | Before | After | Diff | z | Pairs with a targeted row | Before | After | "
             "Diff | z |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for s in SEASONS + ("pooled",):
        q = pkp if s == "pooled" else pk["seasons"][s]
        o.append(f"| {s} | {q['same']['close_pairs']} | {pc(q['same']['before'])} | {pc(q['same']['after'])} | "
                 f"{pp(q['diff_same']['diff'], 3)} | {f(q['diff_same']['z'])} | {q['same_l']['close_pairs']} | "
                 f"{pc(q['same_l']['before'])} | {pc(q['same_l']['after'])} | {pp(q['diff_same_l']['diff'])} | "
                 f"{f(q['diff_same_l']['z'])} |")
    o.append("\n2021 is unchanged by construction (d 0). Pairs holding a targeted row are under 2% of close pairs.\n")

    o.append("## The verdict in full (`protocol.verdict`, `protocol.season_check` inside)\n")
    o.append(f"- adopt: **{VD['adopt']}**; path: **{VD['path']}**; registry refusal: {VD['registry']} (the primary, "
             "registered before its result).")
    o.append(f"- 2-SE path failed: {'; '.join(VD['two_se'])}.")
    o.append(f"- Small-win path failed: {'; '.join(VD['small_win'])}.")
    o.append(f"- Sound path: {'passed, no reason against' if not VD['reasons'] else '; '.join(VD['reasons'])}. "
             f"Stated reason: \"{VD['sound']}\".")
    o.append(f"- Pooled: gain {VD['pooled']['gain']} (SE {VD['pooled']['se']}, z {VD['pooled']['z']}, "
             f"{pp(VD['pooled']['pct'], 2)}% of the error), {VD['pooled']['n']} rows, {VD['pooled']['seasons']} "
             "seasons.")
    o.append(f"- Targeted rows: gain {f(VD['subset']['gain'], 4)} (SE {f(VD['subset']['se'], 4, False)}, z "
             f"{f(VD['subset']['z'])}, n {VD['subset']['n']}).")
    o.append(f"- Seasons won or tied: {VD['wins_or_ties']} of 6 (needs {VD['seasons_needed']}; count met: "
             f"{VD['season_count_ok']}). season_block: {VD['season_block'] or 'none'}.")
    o.append(f"- 2026 (one season): gain {f(VD['current']['gain'], 5)}, z {f(VD['current']['z'])}, n "
             f"{VD['current']['n']}.")
    o.append(f"- watch: {VD['watch']}; expected_realised: {VD['expected_realised']} of the error (factor "
             f"{VD['realised_factor']}).\n")

    o.append("## Every variant\n")
    o.append("Only the primary can adopt. d = the shift per season; 2027 = the value all of 2021-26 gives.\n")
    o.append("| Variant | Frame | Targeted n | d 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | All-rows gain | z | "
             "Targeted gain | z | Pick-right diff, all (z) | Pick-right diff, targeted pairs (z) |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, v in V.items():
        d = v["d"]
        dv = [(d[s]["mean"] if isinstance(d[s], dict) else d[s]) if d[s] is not None else None for s in SEASONS[1:]]
        q = v["pick"]["pooled"]
        o.append(f"| {name}{' (PRIMARY)' if name == 'net_median_k20' else ''} | {v.get('frame', 'RB')} | {v['n_T']} | "
                 + " | ".join(f(x) for x in dv) + f" | {f(v['d_2027'])} | {f(v['cmp']['gain'], 5)} | "
                 f"{f(v['cmp']['z'])} | {f(v['subset_T']['gain'], 3)} | {f(v['subset_T']['z'])} | "
                 f"{pp(q['diff_same']['diff'], 3)} ({f(q['diff_same']['z'])}) | "
                 f"{pp(q['diff_same_l']['diff'])} ({f(q['diff_same_l']['z'])}) |")
    o.append("")
    o.append("- `control` scores exactly 0 (asserted: no row moved, every season's gain 0).")
    o.append("- z here is gain over SE before rounding (+1.03 for the primary); `protocol.verdict` rounds both "
             "first and says 1.04.")
    o.append("- `net_median_weeks` shows each season's mean shift over its targeted rows; it also moves 2021 after "
             "the first event (mean -0.09 there).")
    o.append("- Pick-right is identical for the five variants whose shift is about 1.0 or more: they flip the same "
             "close pairs.")
    o.append("- `placebo_top1_second` is second game or later (27 + 3 rows). Its mean miss nets to +0.13; the shift "
             "its recipe learns (a median, +0.8 to +1.5) makes those rows a little worse (z -0.8).")
    fg = J["fixed_grid"]
    o.append(f"\n**`fixed_grid` (in sample, cannot adopt).** One fixed shift in all six seasons. Optimum on the "
             f"targeted rows {fg['optimum_T']:g}; team-game bootstrap (97 team-games, 1,000) 5th to 95th percentile "
             f"{fg['boot']['p05']:g} to {fg['boot']['p95']:g}, median {fg['boot']['p50']:g}, 0 best in "
             f"{pc(fg['boot']['share_at_0'], 1)} of resamples; plateau centre {fg['plateau_centre']:g}. The curve "
             "falls after 1.75, so the grid's upper edge (4.0) was not extended; 1.25 and 1.75 were added round the "
             "best.\n")
    o.append("| Fixed shift | " + " | ".join(k for k in fg["curve"]) + " |")
    o.append("|---|" + "---|" * len(fg["curve"]))
    o.append("| Targeted gain | " + " | ".join(f(v["gain"], 3) for v in fg["curve"].values()) + " |")
    o.append("| z | " + " | ".join(f(v["z"]) for v in fg["curve"].values()) + " |")
    o.append("| All-rows gain | " + " | ".join(f(v["all_gain"], 4) for v in fg["curve"].values()) + " |")
    sp = J.get("split_matrix_flag")
    if sp:
        a, b = sp["matrix_flags"], sp["matrix_does_not"]
        o.append(f"\n**`split_matrix_flag` (registered after the primary was scored, before its own score; cannot "
                 f"adopt).** The primary's result split by the matrix's live column. Rows the matrix also flags "
                 f"(`a_mate_out_new_csh` >= 0.40), n {a['n']}: mean miss before {f(a['bias_before'])}, gain "
                 f"{f(a['gain'], 3)} (z {f(a['z'])}). Rows it does not, n {b['n']}: mean miss before "
                 f"{f(b['bias_before'])}, gain {f(b['gain'], 3)} (z {f(b['z'])}).\n")

    m = J["measure"]
    o.append("## Step 1: the lead reproduced, before any shift\n")
    ld = m["lead"]
    o.append(f"- T rebuilt: n {ld['n']}; Blend mean miss {f(ld['bias'])} against the no-sign top-1 {f(ld['base_bias'])} "
             f"(n {ld['base_n']}): net {f(ld['net'])} (SE {f(ld['se'], 2, False)}, z {f(ld['z'])}) with "
             "`mategap/lib.net_stats` and its seed. Published: +2.52, z 2.98, n 97. Reproduced.")
    o.append(f"- Pack sha256 `{m['pack_sha256'][:12]}...`; RB frame {m['frame_RB_rows']} rows, sha256 "
             f"`{m['frame_RB_sha256'][:12]}...` (both in full in the json).\n")
    o.append("| Season | T n | T mean miss | T median miss | T MAE | B n | B mean miss | B median miss | B MAE | "
             "Net mean | Net median |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for s in SEASONS + ("pooled",):
        d = m["describe"][s]
        nm = m["net_by_season"][s]["net"] if s != "pooled" else ld["net"]
        o.append(f"| {s} | {d['T']['n']} | {f(d['T']['mean'])} | {f(d['T']['median'])} | {f(d['T']['mae'], 2, False)} "
                 f"| {d['B']['n']} | {f(d['B']['mean'])} | {f(d['B']['median'])} | {f(d['B']['mae'], 2, False)} | "
                 f"{f(nm)} | {f(d['net_median'])} |")
    dp = m["describe"]["pooled"]
    o.append(f"\nMiss = actual points less the served number (+ = we were under). The targeted backs are served "
             f"{f(dp['T']['mean_served'], 1, False)} on average and score {f(dp['T']['mean_actual'], 1, False)}; the "
             f"no-sign top-1 backs are served {f(dp['B']['mean_served'], 1, False)} and score "
             f"{f(dp['B']['mean_actual'], 1, False)}. The promoted back scores like a starter and is priced "
             "about 3 points under one. The mean net is positive in all six seasons; the median net in five "
             "(2023: -0.04).\n")
    lv = m["live"]
    o.append("### What the pack calls it, and what a live build knows before kickoff\n")
    o.append("- **Promoted starter (pack):** the team's top-1 back present, `share_rank` 1 by prior carry share "
             "(the team's last four games), not absent, played, with own_model's number.")
    o.append("- **Key back out (pack):** the largest carry share among backs known out before kickoff "
             "(`out_row`, `no_row`, `res_roster`, `out_report`) is 40%+ (`spikes.KEY_SHARE[\"RB\"]`).")
    o.append("- **First game (pack):** `mategap/lib.since_table` = 1: that back was not listed known-out in the "
             "team's previous game of the season. A bye is not a game; another season never counts.")
    o.append(f"- **Counts on T:** {lv['team_games']} distinct team-games for {lv['n']} rows (one row a team-game); "
             f"{lv['team_first_game_of_season_in_pack']} are the team's first game in the pack that season (all "
             f"week 2; none in week 1); weeks 1-6 {lv['by_week_band']['1-6']}, 7-12 {lv['by_week_band']['7-12']}, "
             f"13-18 {lv['by_week_band']['13-18']}; mean share out {pc(lv['mean_s'], 0)}.")
    o.append(f"- **The matrix's columns on T:** `a_mate_out_new_csh` >= 0.40 on **{lv['matrix_out_new_csh_ge_0.40']} "
             f"of {lv['n']}**; `a_mate_key_out` = 1 on {lv['matrix_key_out_1']}; `a_mate_out_csh` >= 0.40 on "
             f"{lv['matrix_out_csh_ge_0.40']}. The pack's known-out classes are wider than the matrix's "
             "(roster and no-row classes), so the two definitions overlap on 6 rows in 10, not all.")
    o.append("- **`spikes.key_mates` (live board):** a teammate in `mates_out` who is ruled out, not in doubt, with "
             "share >= `KEY_SHARE` (RB 0.40 of carries); `key_doubts` are the in-doubt ones and are not this event.")
    o.append("- **`matrix.vacated_who`:** display only; names the teammates counted as out with their share of "
             "targets and carries over the same four team games.")
    o.append(f"- **The Blend's own mate trigger** (`blend_model.recent_triggers`, `TRIG_KEY_CSH`): fires only when "
             f"`a_mate_out_csh - a_mate_out_new_csh >= 0.40`, that is once the back has already missed a game. On T "
             f"it would fire on {lv['blend_mate_trigger_would_fire']} of {lv['n']} rows. The first game is the game "
             "the Blend does not react to.")
    o.append("- **The older back-out lift** (`blend_model.MATE_OUT_POS`, off; `reports/research_rb_mate_out.md`) is "
             "a different thing: every RB of the team, every game the back is out, a multiplier. This job is one "
             "seat, one game, an additive shift.")
    o.append("- **Where the served RB number is set:** `model.blend_values` (through `blend_live.apply`) puts the "
             "Blend's this-week number into `ctx.matrix_values`; a wired shift would act after it, on this week's "
             "row only.")
    o.append("- **What a build knows before kickoff:** the teammate's status (ruled out), his carry share over the "
             "last four games, whether he missed the team's previous game, and who the top back present is. All "
             "four are known; the row set a live rule picks will differ from the pack's where the matrix and the "
             "pack disagree about who is out (39 of 97 here).\n")

    o.append("## Blend-input route (scope only, not built)\n")
    o.append("A first-game term as a Blend input (for example `a_mate_out_new_csh` crossed with the top-1 seat) "
             "would let the trees and the regression size the effect themselves instead of a fixed shift. It changes "
             "Blend inputs, so it needs a `FIELDS_VERSION` bump, a `blend-train` rebuild and the owner's OK. Not "
             "built, not scored here. The split above says the matrix column catches 58 of the 97 rows, and the gain "
             "is larger on those (+0.17 against +0.03 a row; not a clear difference at these sizes).\n")

    o.append("## Readings taken where the registration is silent\n")
    o.append("- The verdict's subset is all 97 targeted rows, the 25 unchanged 2021 rows included (gain 0 there). On "
             "the 72 moved rows alone the gain is the same total over fewer rows (about +0.15 a row).")
    o.append("- Close pairs: `lean.pair_tally` reads close as a gap of at most 1.0 (the registration says under "
             "1.0); with unrounded numbers the two are the same pairs. Pairs are formed among all RB frame rows of "
             "a season-week.")
    o.append("- The residual for d reads the pack's actual points; scoring reads the frame's (the join found none "
             "differing by more than 0.05).")
    o.append("- With no earlier targeted row, or no earlier baseline row, d is 0.")
    o.append("- `net_mean_k20`: mean miss on T less mean miss on B over the earlier seasons together (not season by "
             "season as the lead's net).")
    o.append("- `net_median_weeks`: n is the targeted rows in earlier team-weeks; 2021 moves once it has an earlier "
             "event.")
    o.append("- `fixed_grid`: the fixed shift is applied in 2021 too; the optimum and its bootstrap are read on the "
             "targeted rows, row-pooled (other rows never move).")
    o.append("- WR and TE: the pack's receiving group has one top-1 seat a team-week (WR and TE together by target "
             "share); each diagnostic takes that seat's rows of its own position, baseline the same position's "
             "no-sign top-1 rows.")
    o.append("- The registry's result lines were written by one `score.py --record` run; `split_matrix_flag` was "
             "registered and recorded by `split.py`.\n")

    o.append("## What was not checked\n")
    o.append("- No live replay and no board build: the shift was scored on the walk-forward served frame at "
             "today's constants (`cuts.py`), not through `blend_live`.")
    o.append("- The live rule's own row set. The pack's event and the matrix's columns agree on 58 of 97 rows; the "
             "wiring task has to choose one definition and re-score on it before any switch-on.")
    o.append("- Played rows only: a back who was promoted and then did not play has no row.")
    o.append("- The mean, the range on the card and the later weeks: the shift was scored on this week's median "
             "number only.")
    o.append("- Interaction with the Blend's triggers, the high-line lift or the off back-out lift: not tested "
             "together.")
    o.append("- Whether the shift should scale with the share out or the back's own prior share: one flat number "
             "was registered, nothing else was tried.")
    o.append("- Top-24 starters, week bands and other views of `own_views.py`: not run (97 rows).")
    o.append("- The 2027 value is reported, not scored: there is no 2027 row.\n")
    o.append("## Registry\n")
    o.append(P.registry_table(P.REGISTRY_DIR / "rb_first_game.jsonl") + "\n")
    OUT.write_text("\n".join(o))
    print("wrote", OUT, len(o))


if __name__ == "__main__":
    main()
