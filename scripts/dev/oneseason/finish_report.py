"""One-season blocks: finish reports/one_season_blocks.md (the owner's report). Research only.

Run after replay_guard.py and rule_141.py (and after reread_report.py if that is re-run):
    python3 scripts/dev/oneseason/finish_report.py
Fills the lead table's recommendation column, writes sections 2 to 5 between the final markers from
reports/one_season_blocks_replay.json and reports/one_season_blocks_rule141.json, and moves the
supporting sections to appendices. Idempotent. Standard library; reads the registry through protocol.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

MD = ROOT / "reports" / "one_season_blocks.md"
REG = ROOT / "reports" / "registry" / "one_season_blocks.jsonl"
A, B = "<!-- final:start -->", "<!-- final:end -->"
TA, TB = "<!-- answer:start -->", "<!-- answer:end -->"

# lead-table row prefix -> recommendation (every one of the 20 items)
REC = {
    "Teammate-in-doubt mix, RB, WR and TE together": "**Already on; passes today** on the served number. Guard entry optional (question 6)",
    "Teammate-in-doubt mix at RB": "**Already on; passes today.** Same entry as the row above",
    "A QB hurt in the game just played": "**Adopt now with a guard**, if the owner takes the wording (question 2). The guard needs a tally form first",
    "QB on our own model": "**Already on (owner's override); add a guard entry** remembering 2023 (question 5). The season is real",
    "RB share split by games played": "**Already on, guard entry in its PR.** Nothing more",
    "WR input: last-4 target share": "**Keep off: real.** 2022 repeats on three seeds and it now fails the pooled bar too (question 3)",
    "WR triggered recency in its 16 Dec form": "Nothing to do: that form is not served; the served form passes",
    "Weeks after next: RB and WR lean 30%": "**Waiting only for the owner's word** for the median basis (question 4); passes today's rule",
    "RB later weeks from our own model": "Already on; nothing to do",
    "The forward replay's nine adoptions": "Already in (a sibling of each idea passed); nothing to do",
    "Share denominator counts the games": "Already on; the 4-graded-weeks check stands",
    "Conditional shares (teammate out again) at TE": "**Needs a trace to tell:** whether TE reads it today was not traced",
    "TE share-denominator window 2 games": "Passes today; level (a TE moves 0.02 points). **Waiting only for the owner's word**; recommended: leave (question 7)",
    "Pooled trigger weight derived": "Keep today's 0.10: level, nothing to gain",
    "Triggered recency at TE": "Already on; nothing to do",
    "Switching WR's level-shift table off": "Already in effect; nothing to do",
    "WR player effect on rows under 8 points": "**Needs a re-run to tell:** its 2026 z was never saved (shadow challenger)",
    "Weekly expert rank as a quarter-weight WR member": "Passes today's season rule; off on the owner's ranks rule. **Waiting only for the owner's word**; recommended: leave (question 7)",
    "Traded or released opposing linemen": "Already on (fact rule); nothing to do",
    "TE on our own model (26 Nov)": "Already on; passes the rule today (+2.73%, z 5.59)",
}

RENAME = [("## 2. Looked at, not only the season", "## Appendix B. Looked at, not only the season"),
          ("## 3. Not settled in this part", "## Appendix C. Not settled"),
          ("## 4. Re-read of each blocking season", "## Appendix D. Re-read of each blocking season"),
          ("## 5. What adopting with a guard needs, item by item", "## Appendix E. What adopting with a guard needs, item by item"),
          ("(section 5)", "(Appendix E)"),
          ("\"z now\" and \"recommendation\" are filled by the later parts.", "\"z now\" is the re-read (Appendix D)."),
          ("**Where each stands today** (switch or constant read on this branch):",
           "## Appendix A. Where each stands today\n\nSwitch or constant read on this branch."),
          ("## 1. The inventory: lead table", "## 1. What one season kept out: the lead table")]

SUMMARY = {
    "adopt_and_guard_single_season": None,  # filled from the replay
    "inventory_one_season_only": "20 items where one season decided (7 by a season below -2, 11 by the old latest-season veto, 0 by a count missed by one, 8 owner calls); 19 one-season-only; 18 more listed as not only the season",
    "blocking_season_reread": "15 noise, 2 real (WR recent-targets input, QB own model), 2 still blocked (QB hurt chance: 17 cases; a WR form no longer served), 0 not cheap",
    "guard_entry_and_switch_needs": "entries and switch kinds written as text (Appendix E); no board built, so board effect not measured except the mix (25 Dec: no start or sit changes)",
}


def f(x, d=3):
    return "n/a" if x is None else f"{x:+.{d}f}"


def cellrow(lab, c):
    bt = c["by_target"]
    return (f"| {lab} | {c['n']} | {c['ideas']} | {f(c['measured'])} | {f(c['next'])} ({'n/a' if c['next_se'] is None else format(c['next_se'], '.3f')}) | "
            f"{f(c['next_z'], 2)} | {c['worse_again']} of {c['n']} | " + " | ".join(f"{f(bt[y]['next'])} ({bt[y]['n']})" if bt[y]["n"] else "none" for y in ("2023", "2024", "2025", "2026")) + " |")


def sections():
    rp = json.loads((ROOT / "reports" / "one_season_blocks_replay.json").read_text())
    r1 = json.loads((ROOT / "reports" / "one_season_blocks_rule141.json").read_text())
    R = rp["results"]
    prim = R["adopt_and_guard_single_season"]
    c, call, cm = prim["pooled_new_only"], prim["pooled_new_only_all"], prim["pooled_new_only_idea_means"]
    snd = prim["bars"]["sound (mechanical)"]
    lat, fl = R["variant_latest_complete_always_blocks"], R["variant_floor_z3"]
    seen = rp["seen_seasons_below_cut"]
    two_plus = sum(v for k, v in seen.items() if int(k) >= 2)
    SUMMARY["adopt_and_guard_single_season"] = (
        f"**{prim['verdict']}**: {c['n']} adoptions, {c['ideas']} ideas, all on the mechanical sound bar; next season {f(c['next'])}% of the error "
        f"(SE {c['next_se']:.3f}, z {f(c['next_z'], 2)}); {c['worse_again']} of {c['n']} clearly worse again")
    SUMMARY["variant_two_seasons_only"] = "identical to the primary in the replay (the primary reads clause ii as never blocking); 4 of the recorded verdicts flip"
    SUMMARY["variant_latest_complete_always_blocks"] = (
        f"{lat['verdict']}: {lat['pooled_new_only']['n']} adoptions, {lat['pooled_new_only']['ideas']} ideas, next season {f(lat['pooled_new_only']['next'])}% "
        f"(z {f(lat['pooled_new_only']['next_z'], 2)}); 2 of the recorded verdicts flip (RB split and QB hurt chance stay blocked on 2025)")
    SUMMARY["variant_floor_z3"] = (
        f"{fl['verdict']}: {fl['pooled_new_only']['n']} adoptions, {fl['pooled_new_only']['ideas']} ideas, next season {f(fl['pooled_new_only']['next'])}% "
        f"(z {f(fl['pooled_new_only']['next_z'], 2)}); 4 of the recorded verdicts flip (none is below -3)")
    SUMMARY["count_missed_by_one"] = "none in the pool: no variant met a pooled bar (z over 2) and missed the season count by exactly one with no season below -2"
    SUMMARY["rule_on_141"] = (f"{len(r1['flips'])} flip to adopt-and-guard on the recorded numbers, exactly the four registered; none the other way; "
                              f"expectation {'confirmed' if r1['expectation']['confirmed'] else 'NOT confirmed'}")
    L = []
    w = L.append
    w("## 2. The proposed rule")
    w("")
    w("A proposal only. `scripts/protocol.py`, `CLAUDE.md` and `reports/rules_detail.md` are unchanged; nothing below is switched on.")
    w("")
    w("**As it would read in CLAUDE.md, under \"How a change is adopted\"** (registered word for word before any score):")
    w("")
    w("> - **One season clearly worse is remembered, not a veto** (owner, 25 Dec 2026: \"It should actually just be a trigger in future seasons\"; `reports/one_season_blocks.md`): a change that meets every other condition of its path and has exactly one season clearly worse (z < -2) is adopted with a season-guard entry that remembers that season (`data/season_guard.json`: watch and tell, flag below z -2 after 6 graded weeks). It still blocks when two or more seasons are below -2, or when the one season is the latest complete season and a cause is measured.")
    w("")
    w("**The longer text for `reports/rules_detail.md` (Adoption):**")
    w("")
    w("> *Today* (rule `" + rp["rule_today"] + "`): any one season below z -2, the current one included, blocks every path. *Proposed:* the season check counts the seasons below -2 instead of stopping at the first.")
    w("> - **None:** as today.")
    w("> - **Exactly one,** every other condition of the path met (2-SE and small win: the pooled bar and wins or ties in two thirds of seasons; sound: a stated reason, pooled and targeted-row z >= -1): **adopted with a guard.** The verdict names the season and its z; the adoption is not complete until `data/season_guard.json` holds an entry for it (id, position, the season and z it remembers, the switch that turns it off, the owner's words). Each graded week the guard compares the miss size with and without the change on the same rows and, from the 6th graded week, tells the owner if the running season reads below -2. It tells; it never switches anything off itself.")
    w("> - **Two or more:** blocked, as today.")
    w("> - **Exactly one, and it is the latest complete season, and a cause is measured:** blocked. A cause is measured when a targeted subset named before scoring is also below -2 in that season and the same subset reads below -1 in the current season's rows so far. That is the sign of something that changed in the game and is still there, not a one-off.")
    w("> - The season count is not loosened: a change that misses two thirds of seasons still fails the 2-SE and small-win paths.")
    w("> - One method: `protocol.season_check` stays the reader; `protocol.verdict`, `own_model.switch_verdict` and `returns_fit.week_verdict` / `later_verdict` would all return the remembered season the same way.")
    w("")
    w("### The test, against the bar registered in advance")
    w("")
    w(f"**Verdict: {prim['verdict']}.** Miss size (MAE against actual fantasy points), % of the position's error, + = misses by less. The replay decides at the end of 2022, 2023, 2024 and 2025 on what it could see then, and scores each adoption on the next season; every season weighs the same and 2026 is one scored season of four.")
    w("")
    w(f"- **Who is in the scored set:** changes the proposed wording admits and today's rule rejects. One per idea and decision season (the idea's best pooled z): **{c['n']} adoptions from {c['ideas']} ideas** ({call['n']} counting every variant).")
    w(f"- **Miss size the season after:** **{f(c['next'])}%** (SE {c['next_se']:.3f}, **z {f(c['next_z'], 2)}**; registered bar: z >= -1). Counting every variant: {f(call['next'])}% (z {f(call['next_z'], 2)}). Averaging each idea's variants: {f(cm['next'])}% (z {f(cm['next_z'], 2)}), the reading closest to the bar. All three pass.")
    w(f"- **Clearly worse again the next season:** **{c['worse_again']} of {c['n']} ({100 * c['share_worse_again']:.0f}%)**; registered bar: under one in three. For comparison, {snd['today']['worse_again']} of {snd['today']['n']} ({100 * snd['today']['share_worse_again']:.1f}%) of the changes today's rule lets through the same bar were clearly worse the next season. A bad season in the record did not make a bad next season more likely.")
    w(f"- **By scored season:** 2023 {f(c['by_target']['2023']['next'])}% ({c['by_target']['2023']['n']} adoptions), 2024 {f(c['by_target']['2024']['next'])}% ({c['by_target']['2024']['n']}), 2025 {f(c['by_target']['2025']['next'])}% ({c['by_target']['2025']['n']}), 2026 {f(c['by_target']['2026']['next'])}% ({c['by_target']['2026']['n']}).")
    w("- **What it means in plain words:** these changes were level before (measured " + f(c["measured"]) + "%) and level after. The one bad season did not come back. So the block was mostly throwing away noise, but what it threw away was not a hidden gain either: the case for each such change is its stated reason (it models something real), as on the sound path today.")
    w("- **Where the set lives:** only on the mechanical sound bar. **On the 2-SE and small-win bars the set is empty**: in six seasons of saved tests no change that cleared a pooled bar with two thirds of its seasons had a season below -2. The wording changes nothing there, in either direction.")
    w("- **Pick-right on close pairs:** not in the pool. It is in the lead table for each item whose own test saved it.")
    w("- **Checks:** with today's rule the script reproduces the 24 Dec replay (small win 165 adoptions, next season +0.540%; 2-SE 118, +0.718%); the no-change control gives an empty set.")
    w("")
    w("| Set (mechanical sound bar unless said) | Adoptions | Ideas | Measured | Next season (SE) | z | Clearly worse again | 2023 | 2024 | 2025 | 2026 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    w(cellrow("**Primary: new only, one per idea and decision season**", c))
    w(cellrow("Primary: new only, every variant", call))
    w(cellrow("Primary: new only, each idea's average", cm))
    w(cellrow("2-SE bar: new only", prim["bars"]["2-SE"]["new_only"]))
    w(cellrow("Small-win bar: new only", prim["bars"]["small win"]["new_only"]))
    w(cellrow("Today's rule, whole sound bar (comparison)", snd["today"]))
    w(cellrow("Variant: two seasons only (same set as the primary)", R["variant_two_seasons_only"]["pooled_new_only"]))
    w(cellrow("Variant: latest complete season always blocks", lat["pooled_new_only"]))
    w(cellrow("... what that variant blocks (51 the primary admits, and the 1 below)", lat["bars"]["sound (mechanical)"]["still_blocked_by_season"]))
    w(cellrow("Variant: floor at z -3", fl["pooled_new_only"]))
    w(cellrow("... what the floor blocks (11 the primary admits, and the 1 below)", fl["bars"]["sound (mechanical)"]["still_blocked_by_season"]))
    w(cellrow("Two or more seasons below -2 (blocked by every wording)", snd["still_blocked_by_season"]))
    w("| Count missed by exactly one, all else met (2-SE, small win) | 0 | 0 | | | | | | | | |")
    w("")
    w("**Every variant, read plainly:**")
    w("")
    w("- **Two seasons only** (clause ii dropped): the same set as the primary in the replay, because the replay cannot measure a cause and reads clause (ii) as never blocking. The clause costs nothing measurable; it is kept as a safety for a real change in the game.")
    w(f"- **Latest complete season always blocks:** {lat['pooled_new_only']['n']} adoptions, next season {f(lat['pooled_new_only']['next'])}% (z {f(lat['pooled_new_only']['next_z'], 2)}). The ones it blocks (the bad season was the newest one seen) scored {f(lat['bars']['sound (mechanical)']['still_blocked_by_season']['next'])}% the next season (z {f(lat['bars']['sound (mechanical)']['still_blocked_by_season']['next_z'], 2)}), 1 clearly worse again: a bad newest season was no better a warning than an old one. This variant would keep the QB hurt chance off and, on its recorded number, RB's split too.")
    w(f"- **Floor at z -3:** same adoptions per idea. The {fl['bars']['sound (mechanical)']['still_blocked_by_season']['n']} variant-seasons it blocks (4 ideas) scored {f(fl['bars']['sound (mechanical)']['still_blocked_by_season']['next'])}% the next season (z {f(fl['bars']['sound (mechanical)']['still_blocked_by_season']['next_z'], 2)}): a hint that a very bad season is worth more caution, on too few ideas to act on. None of the recorded items is below -3 on its recorded number (the WR recent-targets input reads -3.0 on the re-read, and is kept off anyway).")
    w("- **Count missed by one:** nothing in the pool, and nothing in the inventory (class c is empty). The count stays as it is.")
    w(f"- **Two or more seasons below -2:** {two_plus} of {rp['variant_seasons']} variant-decisions; all but 1 also fail the pooled bar, so the replay cannot score them. They stay blocked on judgment, as today.")
    w("")
    w("### What it would have changed on the 141 recorded verdicts")
    w("")
    w(f"Read from `reports/season_rule_rescore.json`: {r1['decision_rows']} registry verdicts, {r1['switch_tables']} own-model switch tables, {r1['hurt_family_rows']} hurt-family rows. **{len(r1['flips'])} flip to adopt-and-guard, the four registered in advance; none flips the other way** (the wording only removes a block). Expectation: **{'confirmed' if r1['expectation']['confirmed'] else 'not confirmed'}**.")
    w("")
    w("| Recorded verdict | Miss size, pooled (z) | Seasons z, 2021 to 2026 | Pick-right, close pairs | One season, z | Re-read | Proposed wording | Latest-complete variant | Floor -3 |")
    w("|---|---|---|---|---|---|---|---|---|")
    extra = {"rb_share_split": ("-0.014% (z -1.12)", "54.31% -> 54.28%", "already on, guard in its PR"),
             "wr_recent_targets_xtgt_l4": ("-0.00% (z -1.00)", "55.51% -> 55.52% (re-read)", "flips on the recorded number only: today it also fails the pooled bar (z -1.30 to -1.44, 3 of 6), so not adopted"),
             "qb_own_model_switch": ("+0.10% (z +0.17)", "53.97% -> 53.49% (re-read)", "flips on the recorded number (4 of 6); on today's rows 3 of 6, so it stays an owner override, with a guard entry"),
             "qb_hurt_family_this_week": ("Brier gain 0.0508 (z +1.37), 90 cases", "no points rows", "adopt and guard: 2025 is the latest complete season but no cause is measured (no subset was pre-named; 2026 reads -0.24)")}
    for fl_ in r1["flips"]:
        e = extra[fl_["item"]]
        zs = " / ".join(f"{float(fl_['seasons_z'][y]):+.2f}" for y in ("2021", "2022", "2023", "2024", "2025", "2026"))
        w(f"| {fl_['row']} | {e[0]} | {zs} | {e[1]} | {fl_['season']}, {fl_['z']:.2f} | {fl_['reread_label'].lower()} | {e[2]} | {fl_['under']['variant_latest_complete_always_blocks']} | {fl_['under']['variant_floor_z3']} |")
    w("")
    w("- **So the wording, applied honestly with the re-reads, newly adopts one thing: the QB hurt chance this week.** RB's split is already on with its guard; the other two flip only on numbers that no longer hold.")
    w("- **Still blocked under every wording:** WR's share split (2024 z -3.29, and pooled z -1.37), the WR end-zone input (2024 z -2.49, and pooled z -2.02), the QB/K chance calibration (all six seasons below -2). Each has one bad season or more plus another failed condition.")
    w("- No recorded verdict has two or more seasons below -2 with every other condition met.")
    w("")
    w("### Limits")
    w("")
    w("- **Only the sound path could be replayed, and only mechanically:** the pool has no targeted rows and no stated reasons, so the bar is 'pooled z >= -1' alone. Real sound-path adoptions are a stricter, hand-picked set.")
    w("- **The pass says 'not harmful', not 'a gain':** the registered bar was z >= -1 and the set scored -0.63. The 2023 scored season is the weakest (-0.148% on 9 adoptions).")
    w("- **Clause (ii) and the guard's weekly flag cannot be replayed** (no cause data, no weekly rows). Read as never blocking, the looser reading.")
    w("- **No pick-right in the pool.** Small counts on the recorded side: four flips, one of them 90 cases.")
    w("- **One choice the registration left open:** which variant stands for an idea in a decision season. The best pooled z is used; the two other readings are in the table and agree.")
    w("")
    w("## 3. Item by item: adopt with a guard or not")
    w("")
    w("Only the items where one season is the only reason. The guard today reads one switch kind, `share_split_pos`; every other entry below needs its kind added first (text and tests in Appendix E). Actions minutes are per month; the budget today is about 1,650 of 2,000 before RB's 77 to 102.")
    w("")
    w("| Item | Adopt now with a guard? | Guard entry (remembers) | Switch kind the guard needs | To switch on | Extra minutes | This week's boards |")
    w("|---|---|---|---|---|---|---|")
    w("| QB hurt in the game just played: the hurt family's chance this week | **Yes, on the owner's word** (question 2). Off today | `qb_hurt_this_week`: 2025, z -2.57, 1 of 17 played where the family said 42% | `hurt_served_week_pos` (new), with a tally or Brier form: about 15 cases a season, so the 6-week z rule cannot work | the served table's QB entry in `data/returns_params.json` (written only by `returns_fit.py hurt-served`); needs the rule change or an override because `week_verdict` blocks on 2025. No model input changes, no rebuild | 0 | not measured (no board built). Moves a card only when a QB who played last game is listed Out or Doubtful before the report rules |")
    w("| RB share split | Already on | in its PR: 2025, z -2.10 (re-read -0.63) | `share_split_pos` (exists) | nothing; the 23 starting files go to the training branch after the guard PR merges (owner, 25 Dec) | 77 to 102 (measured) | already live |")
    w("| QB on our own model | Already on by override. Not a rule adoption: on today's rows it wins or ties 3 of 6 | `qb_own_model`: 2023, z -2.04 (real) | `own_switch_pos` (new); the ledger row must keep the benchmark QB number (one field) | nothing | 0 | already live; an 'off' word would move every QB card by 1.5 points on average |")
    w("| Teammate-in-doubt mix | Already on; passes today's rule on the served number | optional, `mate_in_doubt_mix`: 2022, z -1.97 (was -2.32) | `mate_mix_pos` (new); 'off' is the number less the ledger's `mate_doubt` line | nothing | 0 | measured 25 Dec: no start or sit changes on the 12 boards |")
    w("| WR recent-targets input `xtgt_l4` | **No.** 2022 is real (z -3.0 on three seeds) and pooled now fails (z -1.30 to -1.44) | none | `blend_input` if ever adopted | a new WR input, `FIELDS_VERSION` 20 to 21, a WR rebuild on the training branch, all on the owner's OK | about 2 to 5 (estimate) | not measured; a top-36 WR moves 0.012 points on average |")
    w("| WR triggered recency, flat 0.10 form | No: not served; the served form passes | none | none | nothing | 0 | none |")
    w("")
    w("**Not blocked by a season any more (they pass today's rule), listed so nothing is lost:**")
    w("")
    w("- **Later weeks, RB and WR, median basis:** pooled +0.88% (z 6.98), close pairs +2.29 points right on the median leg; RB's 2026 cell reads -1.64. One line in `later_weeks.R1_FLAT_BASES`; no model input changes; 0 minutes. Waiting only for the owner's word (question 4).")
    w("- **TE share window 2 against 4:** level (pooled +0.008%, z 0.71; close pairs 55.92% to 55.80%). Switching on needs a `FIELDS_VERSION` bump, a TE rebuild on the training branch and about 35 to 45 minutes a month if guarded. Recommended: leave.")
    w("- **WR weekly rank member:** +0.31% (z 3.8) pooled, fading in 2025 and 2026; off on the owner's ranks rule. Recommended: leave.")
    w("- The other eleven are on or in effect already (Appendix D).")
    w("")
    w("**Guard build this implies, if the owner says yes to questions 2, 5 and 6** (one job, not started): three new switch kinds in the guard's `APPLIED` table, a tally or Brier form of its weekly check with a cases floor, one ledger field for the benchmark QB number, and an offline test per kind (breaking the kind must fail). No training minutes.")
    w("")
    w("## 4. Questions for the owner")
    w("")
    w("1. **Adopt the wording?**")
    w("   - **(a) Yes, as written in section 2 (recommended).** The replay passes its registered bar; the bad season came back 3% of the time, the same as for changes with no bad season.")
    w("   - (b) Yes, but the latest complete season always blocks. Keeps the QB hurt chance off.")
    w("   - (c) Yes, with a floor: one season below -3 still blocks. Changes none of today's items.")
    w("   - (d) No: one season below -2 keeps blocking; exceptions stay owner overrides.")
    w("2. **QB hurt in the game just played: put the family's chance back on for this week?** (You said \"Follow the rule\" on 24 Dec, then \"Out curve both weeks\".)")
    w("   - **(a) On, with a guard that tallies cases (recommended if 1a).** Five of six seasons read above or near level; 2025 was 1 of 17. Build the guard's tally form first.")
    w("   - (b) Leave it off until the cases across seasons pass 30 more.")
    w("   - (c) Leave it off.")
    w("3. **WR recent-targets input (`xtgt_l4`, the McConkey case).**")
    w("   - **(a) Leave it off (recommended).** 2022 repeats on every seed and it no longer passes pooled; it moves a WR by about 0.01 points.")
    w("   - (b) Look for a better form of the idea (a backlog item, not this input).")
    w("4. **Later weeks, RB and WR: use the flat lean on the median basis too?**")
    w("   - **(a) Yes (recommended).** Passes today's rule; the biggest measured gain in this report. A small build with a review.")
    w("   - (b) Leave it on the mean basis only.")
    w("5. **QB on our own model: 2023 is a real bad season.**")
    w("   - **(a) Keep your override and add a guard entry that remembers 2023 (recommended).** It tells you if 2027 goes the same way. It cannot become a rule adoption: on today's rows it wins or ties 3 of 6.")
    w("   - (b) Keep the override, no guard.")
    w("   - (c) Re-open QB against the benchmark design (a research job).")
    w("6. **Teammate-in-doubt mix: add a guard entry though it passes today (2022 at -1.97)?**")
    w("   - **(a) Yes, in the same guard build as 2 and 5 (recommended): 0 minutes.**")
    w("   - (b) No entry.")
    w("7. **TE share window 2, and the WR weekly rank: both pass today's season rule and are off on your earlier words.**")
    w("   - **(a) Leave both (recommended):** the TE window is level; the WR rank fades and is against your ranks rule.")
    w("   - (b) Re-open one of them.")
    w("")
    w("## 5. Every registered variant, and what was dropped or not run")
    w("")
    w("Registered before any score in `reports/registry/one_season_blocks.jsonl`; the full cells are `protocol.registry_table('reports/registry/one_season_blocks.jsonl')`. Only the primary could ever support the proposal; the rest are diagnostics.")
    w("")
    w("| Variant | Role | Registered | Result |")
    w("|---|---|---|---|")
    for e in P.Registry(str(REG)).entries():
        res = SUMMARY.get(e["variant"]) if e["result"] is not None else "not run"
        assert res, e["variant"]
        w(f"| `{e['variant']}` | {'primary' if e['primary'] else 'diagnostic'} | {e['registered_at'][:10]} | {res} |")
    w("")
    w("**Dropped or not run:**")
    w("")
    w("- **Clause (ii)'s cause** and **how often the guard would have fired:** not replayable (no pre-named subsets, no weekly rows in the pool).")
    w("- **The 2-SE and small-win bars:** scored, and empty. Nothing to report beyond that.")
    w("- **Board effect:** no board was built with any change; only the mix's 25 Dec measurement exists.")
    w("- **Not walked again:** RB split and the mix (read from the 25 Dec runs); twelve items labelled from their recorded number.")
    w("- **Not settled:** the WR player effect `pe30_lt8` (2026 z never saved), TE conditional shares (live state not traced), `rz_vacated_RB` and `rz_window` (per-season rows gone), five older own-model switch tables (only the verdict saved), reports older than the registry (searched by words). Appendix C.")
    w("- **Nothing was built, switched or pushed.** `scripts/protocol.py`, the guard, every switch and every file under `data/` are as they were.")
    w("")
    w("**For the chief of staff: the backlog note the owner's words require** (working agreement, 1 Dec; to be written into `BACKLOG.md` section 3, not written here):")
    w("")
    w("> *Owner, 25 Dec 2026:* \"It should actually just be a trigger in future seasons if it could be the same, rather than throwing that specific set of data away and not incorporating it because of one season that did not align with what we projected or built in.\" *Today:* any one season below z -2 blocks every path (`protocol.season_check`); only RB's share split is adopted with a season guard, by his word. *Tested:* `reports/one_season_blocks.md`: 20 items found, 19 re-read (15 noise, 2 real, 2 still blocked); the adopt-and-guard wording passes its registered replay bar (98 adoptions, 40 ideas, next season -0.015%, z -0.63, 3 clearly worse again). *To incorporate, on his answers to its seven questions:* the wording in CLAUDE.md and rules_detail; `protocol.verdict` returning the remembered season; three guard switch kinds and a tally form; the QB hurt chance on with its entry; the later-weeks median basis wired.")
    return "\n".join(L)


ANSWER = """**The short answer.** Twenty changes were found where one season decided. Fifteen no longer block and nothing is lost, the changes are on already or level: four dropped out of the clearly-worse range when walked again on today's model, and eleven never read below z -2 (the old latest-season veto stopped them; the 24 Dec rule already lifted it; these are recorded numbers, not new walks). Two were real (a WR recent-targets input, which stays off, and QB on our own model, which is on by your override). **One thing is still off because of a single season and would come on under your idea: the chance we give a QB hurt in the game just played** (2025: 1 of 17 played where we said 42%; the other five seasons are fine). The wording you asked for, adopt it and remember the season, passes the test registered for it: of 98 past changes it would have let in, the bad season came back in 3. It is a proposal; nothing is switched on. Seven questions for you are in section 4.

Research only: nothing live changed, no switch moved, nothing pushed. Registered before any score in `reports/registry/one_season_blocks.jsonl` (primary `adopt_and_guard_single_season`). Numbers: `reports/one_season_blocks_inventory.json`, `one_season_blocks_reread.json`, `one_season_blocks_replay.json`, `one_season_blocks_rule141.json`; scripts in `scripts/dev/oneseason/`."""


def main():
    s = MD.read_text()
    for a, b in ((A, B), (TA, TB)):
        if a in s:
            s = s[:s.index(a)].rstrip("\n") + "\n\n" + s[s.index(b) + len(b):].lstrip("\n")
    for old, new in RENAME:
        s = s.replace(old, new)
    # the answer replaces the first part's "Research only" paragraph
    s = re.sub(r"\nResearch only: nothing live changed[^\n]*\n", "\n", s, count=1)
    head = s.index("## 1. ")
    s = s[:head].rstrip("\n") + "\n\n" + TA + "\n" + ANSWER + "\n" + TB + "\n\n" + s[head:]
    # recommendation column of the lead table
    start, end = s.index("## 1. "), s.index("## Appendix A.")
    out, done = [], set()
    for line in s[start:end].splitlines():
        if line.startswith("| ") and not line.startswith(("| What", "|---")):
            hit = [k for k in REC if line[2:].startswith(k)]
            assert len(hit) == 1, line[:90]
            cells = line.rstrip().rstrip("|").split(" | ")
            cells[-1] = REC[hit[0]] + " "
            line = " | ".join(cells) + "|"
            done.add(hit[0])
        out.append(line)
    assert done == set(REC), set(REC) - done
    lead = "\n".join(out).rstrip("\n")
    # the lead table ends at "What stands out"; the notes under it move behind Appendix A
    rest = s[end:]
    s = s[:start] + lead + "\n\n" + A + "\n" + sections() + "\n" + B + "\n\n" + rest
    assert "| pending |" not in s and "pending re-read" not in s
    MD.write_text(s)
    print("report finished:", s.count("\n"), "lines")


if __name__ == "__main__":
    main()
