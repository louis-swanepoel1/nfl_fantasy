"""One-season blocks: the inventory (diagnostic `inventory_one_season_only`, research only).

Reads reports/season_rule_rescore.json (nothing is scored, fitted or built) and writes
reports/one_season_blocks_inventory.json: every change, input, value or setting that was rejected,
switched off or kept off where ONE season decided it, in four classes:
  (a) protocol.season_check: one season below z -2, a path otherwise met;
  (b) the pre-24-Dec latest-season veto ('not worse on 2026', '2026 z >= -1'), all else met;
  (c) the season count missed by exactly one season, all else met;
  (d) an owner call that followed a one-season block.
Classes a, b, c are detected by rule from the re-score's rows, its own-model switch block and its
hurt-family block; HAND holds the items those rows do not carry (older reports, another branch),
each with its source. Everything that also fails a pooled or targeted condition goes to
`not_only_the_season`. Gain is always positive = misses by less (checked per source, see SIGN).

Run: python3 scripts/dev/oneseason/inventory.py   (standard library, offline, under a second)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "reports" / "season_rule_rescore.json"
OUT = ROOT / "reports" / "one_season_blocks_inventory.json"
BLOCK_Z, TIE_Z, SOUND_Z, SE_BAR = -2.0, -1.0, -1.0, 2.0     # protocol.py's cuts, read not changed
YEARS = ("2021", "2022", "2023", "2024", "2025", "2026")
GAPS = "origin/claude/season-rescore-gaps"
SIGN = ("Checked against each source's own words: in the re-score rows used here (share split, wr_fix, "
        "level shift, hi-line, triggered recency) numbers.pooled_z and seasons[].z are gain z, + = the change "
        "misses by less. level_shift_full_check is 'table against constant' (negative = the table is worse); "
        "the blocked change there was the reverse, switching the table off.")


def need(n: int) -> int:
    return -(-2 * n // 3) if n > 0 else 0


def key(r: dict) -> str:
    return " | ".join([r["file"].split("/")[-1], r["idea"], r["variant"], r.get("cell") or ""])


def zs(r: dict) -> dict:
    s = (r.get("numbers") or {}).get("seasons") or {}
    out = {}
    for y, v in s.items():
        z = v.get("z") if isinstance(v, dict) else v
        if z is not None:
            out[str(y)] = round(float(z), 3)
    return out


def rnd(x, n=2):
    return None if x is None else round(float(x), n)


# Hand-read facts laid over a machine-found row (key -> fields). Every number is the source's own.
OVER = {
    "share_split_r4_rebuild_20261223.jsonl | Rule 1 share split by games played, served number | split | RB": {
        "id": "rb_share_split", "what": "RB share split by games played (targets 0.75 season from the 4th healthy game, carries 0.35 from the 6th)",
        "pooled_gain_pct": -0.014, "pick_right": "all pairs 59.22% -> 59.21%; close pairs 54.31% -> 54.28%",
        "build": "23 Dec 2026 line, split alone on the build before R4, tree seed 1 (one seed)",
        "reads": "served Blend number",
        "reread_already_done": "build + R4, three tree seeds (reports/rb_split_on.md, 25 Dec): pooled -0.008% / -0.007% / -0.002% (z -0.60 / -0.55 / -0.14); no season below -2 on any seed (2025 z -0.14 to -1.15)",
        "live": "ON: model.SHARE_SPLIT_POS = ('WR', 'TE', 'RB') (PR 138, FIELDS_VERSION 20); season guard still open (PR 140, no data/season_guard.json on this branch)",
        "owner": "25 Dec 2026: on, with a season guard watching",
        "classes": ["a", "d"],
        "caveat": "on the recorded line the pooled z is -1.12, 0.12 under the sound path's -1; the line was a recorded pass under its own rule ('sound (a z under -1)'), so the season is the only failure the re-score names",
        "source_more": ["reports/share_split_r4_rebuild.md", "reports/rb_split_on.md"]},
    "wr_fix_20261216.json | wr_input_recent_targets | xtgt_l4 | all": {
        "id": "wr_recent_targets_xtgt_l4", "what": "WR input: last-4 target share x the team's expected targets (the McConkey case)",
        "pooled_gain_pct": -0.00, "pick_right": "not saved",
        "build": "16 Dec 2026, WR median-regression member at the light penalty, walked forward, on the served number at the member's weight; no tree refit (deterministic member)",
        "reads": "served Blend number",
        "live": "OFF: no xtgt_l4 field in scripts/ outside scripts/dev/wrfix (research)",
        "owner": "none on this input; reports/wr_fix.md left it out as 'level: off (the member already reads the last-4 share)'",
        "caveat": "pooled z is -1.0002, a hair under the sound path's -1, and the 16 Dec decision was 'level', not the season: 2022 became a block only when the 24 Dec rule was read back over it",
        "source_more": ["reports/wr_fix.md"]},
    "later_weeks_r1_flat.jsonl | later_r1_flat | flat_030_rbwr | both legs": {
        "id": "later_r1_flat_rbwr", "what": "Weeks after next: RB and WR lean 30% toward the Base model (failed on RB's 2026 cell of the median leg)",
        "position": "RB+WR", "pooled_gain_pct": 0.88, "pooled_z": 6.98,
        "pooled_note": "mean leg (rest-of-season sums) +0.88% z 7.0; median leg (weekly) +0.32% z 6.0; RB median cell +0.42% z 4.3",
        "z_by_season": {"2021": 0.14, "2022": 4.34, "2023": 1.99, "2024": 3.54, "2025": 0.30, "2026": -1.64},
        "z_by_season_note": "the cell that failed: RB, median leg; RB mean leg +2.03/+3.53/+1.63/+2.69/+1.32/-1.00",
        "wins_or_ties": 5, "blocking_season": "2026", "blocking_z": -1.638,
        "pick_right": "close pairs: mean leg +2.50 points (z 6.3), median leg +2.29 points (z 5.6)",
        "build": "round 1 rows, 2021-26 (55,658 graded weeks); nothing fitted, no trees refit",
        "reads": "served later-week number (Blend later value leaned to the Base)",
        "live": "PARTLY ON: later_weeks.DERIVED_R1_FLAT = True, R1_FLAT_POS = ('RB', 'WR'), R1_FLAT_BASES = ('mean',); the median basis (the leg that failed on RB 2026) is not wired",
        "owner": "24 Dec 2026: RB joins WR (round 2 of the switch-on)", "classes": ["b", "d"],
        "source_more": ["reports/later_weeks_r1_flat.md", "reports/season_rule_rescore.md"]},
    "triggered_recency_20261216.jsonl | triggered_recency | grid pick 2021-25 per position | TE": {
        "id": "triggered_recency_te", "what": "Triggered recency at TE (weight 0.10 on moved rows)",
        "pooled_gain_pct": -0.01, "pick_right": "not saved on the 16 Dec line; re-walk 56.16% -> 56.10% close pairs",
        "blocking_season": "2026", "blocking_z": -1.10, "wins_or_ties": 5,
        "build": "16 Dec 2026; re-walked on today's rows 25 Dec (" + GAPS + "): -0.009% z -0.40, z by season -0.54/-0.48/+1.13/-0.21/-0.08/-1.39",
        "reads": "served Blend number",
        "live": "ON: blend_model.TRIGGER_RECENT_POS = ('RB', 'WR', 'TE')", "owner": "on under the owner's rule (on unless clearly harmful)"},
    "wr_fix_20261216.json | share_denominator | part_n4 | all": {
        "id": "share_denominator_part_n4", "what": "Share denominator counts the games he took part in (WR, TE)",
        "pooled_gain_pct": -0.00, "pick_right": "not saved", "blocking_season": "2026", "blocking_z": -1.335,
        "build": "16 Dec 2026, served WR number", "reads": "served Blend number",
        "live": "ON: own_model.PART_POS covers WR and TE since 16 Dec (a fact fix)", "owner": "on as a fact fix, check after 4 graded weeks"},
    "redo_r4_base_priors.jsonl | PART_N | PART_N: derived per position, by cell | by_position.TE": {
        "id": "te_share_window_part_n2", "what": "TE share-denominator window 2 games against 4",
        "pooled_gain_pct": 0.01, "pick_right": "re-walk: close pairs 53.75% -> 53.81%",
        "blocking_season": "2026", "blocking_z": -1.10,
        "build": "22-23 Dec line kept no per-season z; re-walked on today's rows 25 Dec (" + GAPS + "): +0.006% z +0.56, z by season -0.33/+1.55/+2.90/-1.62/+0.08/-0.88, targeted +1.31: sound path, no season below -2",
        "reads": "Base model number only (the served Blend number was not scored)",
        "live": "OFF: own_model.R4_VALUES['PART_N'] has no TE (TE reads 4)", "owner": "23 Dec 2026: TE's R4 values dropped", "classes": ["b", "d"]},
}

# Items the re-score rows do not carry. Every number is copied from the source named; gain + = misses by less.
HAND = [
    {"id": "qb_own_model_switch", "class": "a", "classes": ["a", "d"], "position": "QB",
     "what": "QB on our own model against the live (matrix) design",
     "pooled_gain_pct": 0.10, "pooled_z": 0.17, "wins_or_ties": 4, "targeted_z": None,
     "z_by_season": {"2021": 1.10, "2022": 2.43, "2023": -2.04, "2024": -1.09, "2025": 1.02, "2026": -0.79},
     "blocking_season": "2023", "blocking_z": -2.04, "pick_right": "not saved",
     "build": "reports/own_model.json tables.own_model_vs_live, 2,953 rows, MAE 7.9053 -> 7.8971; deterministic (no trees)",
     "reads": "Base model (own_model) against the matrix design",
     "live": "ON: data/own_switch.json positions.QB = true, by owner_overrides.QB",
     "owner": "24 Dec 2026: stays on (standing rule, 30 Nov: 'Everything should use our own model. Always.')",
     "one_season_only": True, "reason": "the switch rule's other conditions pass on the saved table (pooled loss under 0.5%, z >= -2, 4 of 6); 2023 is the only failure",
     "caveat": "a fresh run on today's code (round 3, not committed) fails for two reasons: 3 of 6 won or tied and 2023 z -2.04 (pooled +0.05%, z 0.08, 2026 z -1.13)",
     "source": "reports/season_rule_rescore.json", "source_part": "switch.flips", "source_more": ["reports/own_model.json", "reports/season_rule_round3.md", "data/own_switch.json"], "branch": "main"},
    {"id": "qb_hurt_family_this_week", "class": "a", "classes": ["a", "d"], "position": "QB",
     "what": "A QB hurt in the game just played reads the hurt family's chance this week",
     "pooled_gain_pct": None, "pooled_note": "Brier 0.2667 -> 0.2158, gain 0.0508, n 90", "pooled_z": 1.37, "wins_or_ties": 5, "targeted_z": None,
     "z_by_season": {"2021": 0.82, "2022": 0.50, "2023": 1.26, "2024": 1.88, "2025": -2.57, "2026": -0.24},
     "blocking_season": "2025", "blocking_z": -2.57, "pick_right": "not saved (0 QB points rows)",
     "build": "data/returns_params.json hurt_served.week.pos.QB (refit 24 Dec); deterministic; 90 rows over six seasons, thin",
     "reads": "calibration (Brier), the stated exception",
     "live": "OFF: hurt_served.week.pos.QB.served = false; later weeks read the Out curve too (round 4)",
     "owner": "24 Dec 2026: 'Follow the rule'; then 'Out curve both weeks'",
     "one_season_only": True, "reason": "Brier gain > 0 and 30+ rows hold; 2025 is the only failure",
     "source": "reports/season_rule_rescore.json", "source_part": "returns.flips", "source_more": ["reports/season_rule_round3.md", "reports/season_rule_round4.md", "data/returns_params.json"], "branch": "main"},
    {"id": "mate_in_doubt_mix_rb", "class": "a", "position": "RB",
     "what": "Teammate-in-doubt mix at RB (the row's number is the mix of teammate plays / sits)",
     "pooled_gain_pct": -0.000, "pooled_z": -0.07, "wins_or_ties": 4, "targeted_z": -0.50,
     "z_by_season": {"2021": -1.16, "2022": -2.08, "2023": 0.50, "2024": 0.62, "2025": 0.13, "2026": 2.05},
     "blocking_season": "2022", "blocking_z": -2.08, "pick_right": "not saved by the run",
     "build": "7 Dec 2026 run's saved season table (reports/research_teammate_doubt.json), put through today's rule on 25 Dec; not re-walked; deterministic",
     "reads": "Base model number on that day's rows (not the served Blend number)",
     "live": "ON: with_without.MIX = True, MIX_POS = ('RB', 'WR', 'TE')", "owner": "none yet (asked in " + GAPS + ":reports/season_rescore_gaps.md, question 1)",
     "one_season_only": True, "reason": "recorded pass; pooled and targeted z above -1; 2022 is the only season below -2. It is still on: today's rule would block it, nobody switched it off",
     "source": GAPS + ":reports/season_rescore_gaps.md", "source_more": ["reports/research_teammate_doubt.json", "reports/registry/teammate_doubt.jsonl"], "branch": GAPS},
    {"id": "mate_in_doubt_mix_all", "class": "a", "position": "RB+WR+TE",
     "what": "Teammate-in-doubt mix, RB, WR and TE together",
     "pooled_gain_pct": -0.010, "pooled_z": -0.36, "wins_or_ties": 4, "targeted_z": -0.62,
     "z_by_season": {"2021": -1.22, "2022": -2.32, "2023": 0.01, "2024": 1.68, "2025": -0.28, "2026": 1.23},
     "blocking_season": "2022", "blocking_z": -2.32, "pick_right": "not saved by the run",
     "build": "as mate_in_doubt_mix_rb", "reads": "Base model number on 7 Dec rows",
     "live": "ON: with_without.MIX = True", "owner": "none yet",
     "one_season_only": True, "reason": "recorded pass; pooled and targeted z above -1; 2022 the only season below -2 (WR alone passes: worst -1.26)",
     "source": GAPS + ":reports/season_rescore_gaps.md", "source_more": ["reports/research_teammate_doubt.json"], "branch": GAPS},
    {"id": "wr_triggered_recency_flat010", "class": "a", "position": "WR",
     "what": "WR triggered recency in its 16 Dec form (flat 0.10 on every moved row); a diagnostic, not the served form",
     "pooled_gain_pct": -0.009, "pooled_z": -0.49, "wins_or_ties": 3, "targeted_z": -0.18,
     "z_by_season": {"2021": -0.22, "2022": -1.22, "2023": -2.46, "2024": 1.59, "2025": -1.08, "2026": 1.90},
     "blocking_season": "2023", "blocking_z": -2.46, "pick_right": "close pairs 53.24% -> 53.20%",
     "build": "re-walked on today's rows, 25 Dec (" + GAPS + ")", "reads": "served Blend number",
     "live": "not served in this form since 23 Dec; the served form (0.5 on a QB change) is ON and passes: +0.008% z +0.26, worst season 2023 z -1.72",
     "owner": "25 Dec 2026: asked for the re-score",
     "one_season_only": True, "reason": "sound path otherwise met; nothing to recover: the form that is served passes",
     "source": GAPS + ":reports/season_rescore_gaps.md", "branch": GAPS},
    {"id": "wr_weekly_rank_member", "class": "b", "classes": ["b", "d"], "position": "WR",
     "what": "Weekly expert rank as a quarter-weight WR member of the blend (scrape at most 3 days old)",
     "pooled_gain_pct": 0.31, "pooled_z": 3.8, "wins_or_ties": 5, "targeted_z": None,
     "z_by_season": {y: None for y in YEARS}, "gain_pct_by_season": {"2021": 0.61, "2022": 0.61, "2023": 0.62, "2024": 0.35, "2025": -0.02, "2026": -0.31},
     "z_by_season_note": "only 2026's z was saved (-1.1); wins or ties 5 is read from the gains (2025 -0.02% counted a tie), not saved",
     "blocking_season": "2026", "blocking_z": -1.1, "pick_right": "not saved",
     "build": "5 Dec 2026 (blendfix2 round), registered primary r_age3; one tree seed", "reads": "served Blend number",
     "live": "OFF: no rank at WR (CLAUDE.md 'Expert ranks: one use only')",
     "owner": "5 Dec 2026: 'Ranks at TE and RB' (no rank at WR)",
     "one_season_only": True, "reason": "pooled z 3.8 with 5 of 6 won or tied; the registered primary failed the 2026 bar only. Today's small-win path would not be stopped by 2026 (z -1.1)",
     "caveat": "the report itself notes the gain fades (loses 2025 and 2026 after +0.3 to +0.6% in 2021-24) and that a stale midweek rank costs far more than the gain; the owner's standing rule keeps ranks out of WR whatever the score",
     "source": "reports/blendfix2_round.md", "source_more": ["reports/research_ranks_back.md"], "branch": "main"},
    {"id": "wr_level_shift_table_off", "class": "b", "position": "WR",
     "what": "Switching WR's level-shift table off (back to the constant shift), as the change",
     "pooled_gain_pct": 0.065, "pooled_z": 2.5, "wins_or_ties": 6, "targeted_z": 0.4,
     "z_by_season": {"2021": 1.9, "2022": 1.4, "2023": 0.7, "2024": 1.2, "2025": 0.5, "2026": -0.4},
     "z_by_season_note": "the report's 'table against constant' z with the sign turned; targeted (top 24) likewise",
     "blocking_season": "2026", "blocking_z": -0.4, "pick_right": "not saved",
     "build": "22 Dec 2026, FIELDS_VERSION 18 walk-forward file, 13,331 rows, nothing refitted", "reads": "served Blend number",
     "live": "the blocked change is in effect: blend_model.LEVEL_SHIFT_POS = () (table off)",
     "owner": "22 Dec 2026: off under the owner's rule (pooled z -2.52 for the table)",
     "one_season_only": True, "reason": "small-win path: pooled z 2.5, 6 of 6; stopped only by 'worse on 2026 (-0.0008)'. Moot: the owner's rule switched the table off the same day",
     "source": "reports/level_shift_full_check.md", "source_more": ["reports/registry/level_shift_full_check.jsonl"], "branch": "main"},
    {"id": "later_weeks_rb_1dec", "class": "b", "position": "RB",
     "what": "RB later weeks from our own model (1 Dec test), read by position",
     "pooled_gain_pct": 1.47, "pooled_z": 5.1, "wins_or_ties": 5, "targeted_z": None,
     "z_by_season": {y: None for y in YEARS}, "z_by_season_note": "only 2026 saved: -0.85% (z -1.03)",
     "blocking_season": "2026", "blocking_z": -1.03, "pick_right": "not saved",
     "build": "1 Dec 2026, reports/research_later_weeks.json; deterministic", "reads": "later-week number (own_model)",
     "live": "ON: shipped with WR and TE on the all-positions verdict (scripts/later_weeks.py)", "owner": "none needed",
     "one_season_only": True, "reason": "'misses: 2026 worse (sound path needs z >= -1.0)' was RB's verdict alone; it shipped on the joint verdict, so nothing was lost",
     "source": "reports/research_later_weeks.md", "branch": "main"},
    {"id": "te_conditional_shares", "class": "b", "position": "TE",
     "what": "Conditional shares (teammate out again) at TE",
     "pooled_gain_pct": -0.07, "pooled_z": -0.9, "wins_or_ties": None, "targeted_z": -0.1,
     "z_by_season": {y: None for y in YEARS}, "z_by_season_note": "only 2026 saved: z -1.8",
     "blocking_season": "2026", "blocking_z": -1.8, "pick_right": "not saved",
     "build": "late Nov 2026, own_model Part A table; deterministic", "reads": "Base model number",
     "live": "not settled here: CLAUDE.md rule 3 names RB and WR; the code path was not traced in this task", "owner": "none found",
     "one_season_only": True, "reason": "sound path: pooled -0.9 and teammate-out rows -0.1 are above -1; 'TE fails 2026 (z -1.8)' was the only failure",
     "source": "reports/own_model.md", "branch": "main"},
    {"id": "trigger_recent_w_derived", "class": "b", "position": "RB+WR+TE",
     "what": "Pooled trigger weight derived as -0.025 against today's 0.10",
     "pooled_gain_pct": -0.001, "pooled_z": 0.0, "wins_or_ties": None, "targeted_z": None,
     "z_by_season": {y: None for y in YEARS}, "z_by_season_note": "only 2026 saved: -0.058% (z -1.5)",
     "blocking_season": "2026", "blocking_z": -1.5, "pick_right": "not saved",
     "build": "redo R1 (blend leans), nested pick", "reads": "served Blend number",
     "live": "OFF: today's 0.10 stays (blend_model)", "owner": "none",
     "one_season_only": True, "reason": "'fails: nested -0.001% (z 0.0), 2026 -0.058% (z -1.5)': level pooled, stopped on 2026 alone; no targeted rows saved. A level result, nothing to gain",
     "source": "reports/redo_r1_blend_leans.md", "branch": "main"},
    {"id": "wr_player_effect_pe30_lt8", "class": "b", "position": "WR",
     "what": "WR player effect on rows under 8 points (shadow challenger pe30_lt8), on the league-scored champion",
     "pooled_gain_pct": 0.13, "pooled_z": 2.1, "wins_or_ties": None, "targeted_z": None,
     "z_by_season": {y: None for y in YEARS}, "z_by_season_note": "not saved in the line read; 'worse on 2026'",
     "blocking_season": "2026", "blocking_z": None, "pick_right": "not saved",
     "build": "Dec 2026, league-points rebuild", "reads": "Base model number (challenger)",
     "live": "OFF: shadow challenger, never promoted", "owner": "4 Dec 2026: 'Test first'",
     "one_season_only": None, "reason": "not settled: the line gives pooled +0.13% (z 2.1) 'but worse on 2026'; the season count and 2026's z were not read",
     "source": "reports/league_points_build.md", "source_more": ["reports/research_player_effect.md"], "branch": "main"},
    {"id": "replay_nine_latest_season", "class": "b", "position": "RB, TE",
     "what": "The forward replay's nine adoptions the old veto stopped: RB expert-rank inputs (4 variants), RB usage spikes (3), RB spikes last snaps, TE median shift interpolated",
     "pooled_gain_pct": 0.63, "pooled_z": None, "pooled_note": "pooled z 2.0 to 2.9 each; next season +0.27% (SE 0.10), 8 of 9 positive, none clearly worse",
     "wins_or_ties": None, "targeted_z": None, "z_by_season": {y: None for y in YEARS},
     "z_by_season_note": "latest seen season z -0.03 to -1.16",
     "blocking_season": "latest seen (2023 or 2025)", "blocking_z": -1.16, "pick_right": "not in the pool",
     "build": "saved pool of 873 one-change variants (scripts/dev/seasonrule/replay.py)", "reads": "Base model number",
     "live": "the ideas are in: a sibling variant of each idea passed anyway (replay: old and new adopt the same 18 ideas). TE interpolated shift: own_model.CALIB_MODE = 'interp' ON; RB rank: the blend's fresh-only rank member ON; the RB usage-spike variants themselves were not traced",
     "owner": "24 Dec 2026: 'Equal season, veto only if clearly worse'",
     "one_season_only": True, "reason": "each met the small-win bar on the seasons seen and failed only the latest-season veto",
     "source": "reports/season_rule_replay.md", "source_more": ["reports/season_rule_replay.json"], "branch": "main"},
    {"id": "te_own_model_switch_nov", "class": "d", "position": "TE",
     "what": "TE on our own model (26 Nov): failed the switch rule only on 2026",
     "pooled_gain_pct": 0.35, "pooled_z": 0.8, "wins_or_ties": 5, "targeted_z": None,
     "z_by_season": {y: None for y in YEARS}, "z_by_season_note": "only 2026 saved: -2.0% (z -1.8), later -1.3% (z -1.04)",
     "blocking_season": "2026", "blocking_z": -1.8, "pick_right": "not saved",
     "build": "26 Nov 2026 own_model table; deterministic", "reads": "Base model against the matrix design",
     "live": "ON: data/own_switch.json positions.TE = true (override; TE passes the rule today, +2.73% z 5.59)", "owner": "26 Nov 2026: owner's call, on",
     "one_season_only": True, "reason": "the owner overrode a one-season miss; it now passes on its own",
     "source": "reports/own_model.md", "source_more": ["data/own_switch.json"], "branch": "main"},
    {"id": "def_gone_linemen", "class": "d", "position": "DEF",
     "what": "Traded or released opposing linemen counted as gone (ol_out part of 'gone, not out')",
     "pooled_gain_pct": -0.001, "pooled_z": -0.77, "wins_or_ties": 2, "targeted_z": -0.94,
     "z_by_season": {y: None for y in YEARS}, "z_by_season_note": "only 2026 saved: -0.003% (z -1.54)",
     "blocking_season": "2026", "blocking_z": -1.54, "pick_right": "not saved",
     "build": "5 Dec 2026, reports/research_def_gone.md; deterministic", "reads": "DEF model number",
     "live": "ON: def_absences.GONE_IN_MODEL", "owner": "5 Dec 2026: 'It's a fact/truth' (facts are modelled even when level or worse)",
     "one_season_only": True, "reason": "sound path: the linemen part failed on 2026 alone; adopted on the owner's word",
     "source": "reports/research_def_gone.md", "branch": "main"},
]

# Looked at, not only the season (one line each; hand-read where the row saved no reason).
NOT_ONLY_HAND = [
    {"what": "Red-zone zero-fill at WR (rz_window zero_fill WR)", "why": "2025 z -2.2 is the one season below -2, but the changed rows are also worse (z -1.3); pooled -0.03% z -0.94", "source": "reports/research_rz_window.md"},
    {"what": "Healthy-share k2 at RB", "why": "targeted rows z -1.4 and 2 of 6; 2026 level", "source": "reports/research_healthy_share.md"},
    {"what": "Hurt family, later weeks: soft tissue", "why": "2021 z -3.63 is the one season below -2, but pooled z -1.65 fails too (-9.9%)", "source": "data/returns_params.json"},
    {"what": "Hurt family, later weeks: ankle, hamstring, knee", "why": "two or three seasons below -2 and pooled z -2.93 / -1.96 / -4.18", "source": "data/returns_params.json"},
    {"what": "Blitz share at RB", "why": "2026 z -2.39, with pooled z -1.44 and targeted z -1.74", "source": "reports/research_blitz_share.md"},
    {"what": "RB median fit (3 Dec research table)", "why": "worse on 2026 and under 2 SE (z 1.81); adopted later on the owner's word", "source": "reports/research_median_fit.md"},
    {"what": "QB own-model switch on today's code (round 3 regen, not committed)", "why": "3 of 6 won or tied as well as 2023 z -2.04", "source": "reports/season_rule_round3.md"},
    {"what": "Diagnostics that fail only on the latest season (never adoptable): qc_dvol WR cell, qc_d, qc_qvol, l5_for_l4, served_045, window_only TE, rb_split10, te_x10, rb_keyf, nonstarters_only_mean, rb_rec_out, rb_level_shift", "why": "not a registered primary; several also miss the count", "source": "reports/season_rule_rescore.md"},
    {"what": "stage11 Base priors, 15 nested picks", "why": "each fails first on the pooled bar (z -1.8 to +1.6), sound path closed", "source": "reports/registry/stage11_base_priors.json"},
    {"what": "MIN_START_GAIN at the derived q", "why": "the derived value is today's 0.3: nothing to decide", "source": "reports/redo_r2_bars_rungs.md"},
]

NOT_SETTLED = [
    {"what": "rz_vacated_RB rb_v10f (pooled z -0.15) and rz_window ALL (z 0.03)", "why": "the registry line kept a pooled z only; per-season rows need the rz walk re-run (.cache/rz_window_side.json is gone)"},
    {"what": "Five older own-model switch tables (K, QB, K, RB, K in research_k_2026_12.json and research_median_fit.json)", "why": "only the verdict was saved; the table the switch is judged on (reports/own_model.json) has every season and only QB 2023 below -2"},
    {"what": "wr_player_effect_pe30_lt8", "why": "season count and 2026 z not read; a shadow challenger, never promoted"},
    {"what": "te_conditional_shares live state", "why": "code path not traced in this task"},
    {"what": "Reports before the registry", "why": "searched by words (latest-season, 2026, 3 of 6 with pooled z over 2), not table by table; 110 reports mention a season condition"},
]


def exists(path: str, branch: str | None) -> bool:
    if ":" in path:
        ref = path
    elif branch and branch != "main" and not (ROOT / path).exists():
        ref = f"{branch}:{path}"
    else:
        return (ROOT / path).exists()
    return subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", ref], capture_output=True).returncode == 0


def machine(d: dict):
    items, not_only, flagged = [], [], []
    for r in d["rows"]:
        n = r.get("numbers") or {}
        z = zs(r)
        k = key(r)
        st = r["new"]["status"]
        below = {y: v for y, v in z.items() if v < BLOCK_Z}
        wins = sum(1 for v in z.values() if v >= TIE_Z)
        nd = need(len(z)) if z else None
        one_below = len(below) == 1
        by_one = bool(z) and not below and wins == nd - 1
        k_rec = n.get("k")
        k_by_one = k_rec is not None and (n.get("n") or len(z) or 6) and k_rec == need(n.get("n") or len(z) or 6) - 1
        latest_only = st in ("flip", "undetermined")
        if not (one_below or by_one or k_by_one or latest_only):
            continue
        flagged.append(k)
        pz, tz = n.get("pooled_z"), n.get("targeted_z")
        base = {"id": k, "key": k, "position": r.get("cell") or "", "what": f"{r['idea']} / {r['variant']}",
                "pooled_gain_pct": None, "pooled_z": rnd(pz), "targeted_z": rnd(tz),
                "z_by_season": {y: z.get(y) for y in YEARS}, "wins_or_ties": wins if z else k_rec,
                "recorded_k": k_rec, "pick_right": "not saved", "recorded_pass": r.get("old_pass"),
                "rescore_status": st, "at": r.get("at"), "source": r["file"], "branch": r.get("branch"),
                "on_main": r.get("on_main"), "detected_by": "rule"}
        if one_below:
            y, v = next(iter(below.items()))
            base.update({"class": "a", "blocking_season": y, "blocking_z": v})
        elif latest_only:
            base.update({"class": "b", "blocking_season": "2026", "blocking_z": rnd(n.get("current_z"), 3)})
        else:
            base.update({"class": "c", "blocking_season": None, "blocking_z": None})
        base.update(OVER.get(k, {}))
        why = []
        if pz is not None and pz < SOUND_Z:
            why.append(f"pooled z {pz:.2f} under -1")
        if tz is not None and tz < SOUND_Z:
            why.append(f"targeted rows z {tz:.2f} under -1")
        if base["class"] == "c" and (pz is None or pz <= SE_BAR):
            why.append("the count applies only to the 2-SE and small-win paths, and the pooled gain is not over 2 SE")
        if st == "holds" or (r.get("old_pass") and not one_below):
            # a recorded pass with no season below -2 on what was saved: the sound path has no season count
            not_only.append({"what": base["what"] + " (" + base["position"] + ")", "key": k, "source": r["file"],
                             "why": "not a rejection: a recorded pass on the sound path, which has no season count (recorded k "
                                    f"{k_rec}" + (f"; won or tied by z {wins} of {len(z)})" if z else "; per-season z not saved)")})
            continue
        if r.get("old_pass") or latest_only:
            base["one_season_only"] = True
            base.setdefault("reason", "recorded pass; the season check is the only failure under today's rule"
                            if r.get("old_pass") else "failed only on the latest-season condition (the re-score's reading)")
            items.append(base)
        elif not why and base["class"] == "a":
            base["one_season_only"] = True
            base.setdefault("reason", "sound path otherwise met")
            items.append(base)
        else:
            not_only.append({"what": base["what"] + " (" + base["position"] + ")", "key": k, "source": r["file"],
                             "why": "; ".join(why) + (f"; {base['blocking_season']} z {base['blocking_z']}" if base.get("blocking_season") else f"; {wins} of {len(z)} won or tied, none below -2" if z else "")})
    return items, not_only, flagged


def main() -> int:
    d = json.loads(SRC.read_text())
    items, not_only, flagged = machine(d)
    # the switch and hurt-family blocks, by rule, checked against the hand items that carry them
    sw = [f for f in d["switch"]["flips"] if len([z for z in f["z_by_season"].values() if z is not None and z < BLOCK_Z]) == 1]
    rt = [f for f in d["returns"]["flips"] if len([z for z in f["z_by_season"].values() if z is not None and z < BLOCK_Z]) == 1]
    hand = {h["id"]: h for h in HAND}
    assert [f["pos"] for f in sw] == ["QB"] and [f["name"] for f in rt] == ["QB"], (sw, rt)
    assert hand["qb_own_model_switch"]["z_by_season"] == {k: v for k, v in sw[0]["z_by_season"].items()}
    assert hand["qb_own_model_switch"]["pooled_z"] == sw[0]["pooled_z"] and sw[0]["wins_or_ties"] == 4
    assert hand["qb_hurt_family_this_week"]["z_by_season"] == rt[0]["z_by_season"] and rt[0]["z"] == 1.37 and rt[0]["n"] == 90
    for h in HAND:
        h.setdefault("classes", [h["class"]])
        h["detected_by"] = "hand"
    for it in items:
        it.setdefault("classes", [it["class"]])
    items += HAND
    not_only += NOT_ONLY_HAND
    # acceptance: every flagged row is in one of the two lists; the known numbers match their source
    seen = {i.get("key") for i in items} | {n.get("key") for n in not_only}
    missing = [k for k in flagged if k not in seen]
    assert not missing, missing
    by = {i["id"]: i for i in items}
    rb, xt = by["rb_share_split"], by["wr_recent_targets_xtgt_l4"]
    assert rb["blocking_season"] == "2025" and f"{rb['blocking_z']:.3f}" == "-2.098", rb
    assert xt["blocking_season"] == "2022" and f"{xt['blocking_z']:.3f}" == "-2.433" and xt["wins_or_ties"] == 5, xt
    bad = []
    for i in items:
        for p in [i["source"]] + i.get("source_more", []):
            if not exists(p, i.get("branch")):
                bad.append((i["id"], p))
    assert not bad, bad
    counts = {c: sum(1 for i in items if c in i["classes"]) for c in "abcd"}
    out = {"diagnostic": "inventory_one_season_only", "registry": "reports/registry/one_season_blocks.jsonl",
           "source": "reports/season_rule_rescore.json", "sign": SIGN, "rows_read": len(d["rows"]),
           "rows_flagged_by_rule": len(flagged), "counts_by_class": counts,
           "counts_primary_class": {c: sum(1 for i in items if i["class"] == c) for c in "abcd"},
           "one_season_only": [i["id"] for i in items if i.get("one_season_only")],
           "still_off_or_at_risk": [i["id"] for i in items if str(i.get("live", "")).startswith(("OFF", "ON: with_without"))],
           "items": items, "not_only_the_season": not_only, "not_settled": NOT_SETTLED}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"items {len(items)} by class {counts}; not only the season {len(not_only)}; flagged rows {len(flagged)}; wrote {OUT.relative_to(ROOT)}")
    for i in items:
        print(f"  {i['class']} {i['id'][:70]:70s} block {i.get('blocking_season')} z {i.get('blocking_z')} only={i.get('one_season_only')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
