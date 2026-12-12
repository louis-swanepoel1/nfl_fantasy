# Event-rate guard for the blend's event inputs (BACKLOG plan row 12; blendrb review N1)

Branch `claude/event-rate-guard`, built 11 Dec 2026. No model refit, no export touched.

## The gap
`input_guard`, `column_guard` and `output_guard` don't catch a sparse event input that loses its event: the flag stuck at 0, or missing on the event rows only. With no event rows left, `_derived_check` has nothing to judge (`events_unjudged`, a log line only). WR and TE derived inputs weren't guarded at all, because they aren't influential. Worst case today: a Questionable WR is off by about 0.6 points, TE wind by about 0.4.

## What was built
- **`blend_model.event_inputs(pos)`**: the position's derived inputs whose flag is an event (`DERIVED_X` minus `DERIVED_QUANTITY`), sorted.
- **`blend_model.EVENT_BASE = {"a_rep_qd": "a_report_final", "q_swap": "a_report_final"}`**: the listing's and the swapped QB's shares are read only on rows whose team's final report is out.
  - Training rows always read the final report. A live midweek row doesn't have it yet, so a Tuesday or Wednesday build can't trip on "nobody listed".
  - The swapped QB is report-derived too (`fsg/cross.py`: the final report rules the last passer out), so midweek it reads 0 live.
- **`blend_model.EVENT_TEAM = {"q_swap": "team"}`**: a flag set for a whole team at once. Its evidence is the number of distinct teams (the rows' `team` field), not its rows.
- **Export side, `train_blend.event_profile(I, keep)`**: over the same 8 guard weeks as the input profile, each event input gets `[share, min_week_share, weeks]`.
  - share: non-zero values among the finite ones, on the base rows.
  - A column whose base field the matrix lacks gets no entry, with a log line. Live reads none of its rows then, so both sides agree ("no profile entry").
  - It is written in `train_blend.guards()` next to the input profile, as `guards.inputs.events`, with `guards.inputs.event_fields`. The 5-field `cols` entries are unchanged, so older code still reads newer exports.
- **Live side, `blend_live.event_guard(model, rows, week)`**: runs on this week's rows after `column_guard` in `_score`.
  - A trip takes the same fallback as the other input guards: the position is removed from `models`, own_model serves it, and the page shows `fallback_line([p], "inputs")`.
  - The detail goes to the log as `"<pos> event guard: {...}"`.
  - An export without `events` (every export today) passes, with the note "older export: event rates not judged". A missing column entry or field also passes, listed under `unjudged`.

### The trip rule (all must hold)
1. The week is GUARD_FROM_WEEK (3) or later.
2. EVENT_MIN_ROWS (= GUARD_MIN_ROWS, 20) or more base rows have a finite value.
3. The profile share is EVENT_SHARE_MIN (0.02) or more.
4. Every guard week in the profile had at least one event (min_week_share > 0). A clustered event like wind 15+ has calm weeks, so it isn't judged; for it, a week with no event isn't evidence of a fault.
5. share × rows is EVENT_MIN_EXPECTED (8) or more. For a team flag (EVENT_TEAM) it is share × distinct teams; rows with no team aren't counted.
6. This week has **0** event rows.

Columns are walked in sorted order. Nothing depends on set or row order; a test checks that reversed rows give the same answer.

## Constants (`scripts/blend_live.py`)
| name | value |
|---|---|
| EVENT_SHARE_MIN | 0.02 (was 0.05) |
| EVENT_MIN_EXPECTED | 8.0 (was 5.0): a healthy week shows 0 events with odds e^-8, about 0.03% per column-week |
| EVENT_MIN_ROWS | GUARD_MIN_ROWS (20) |

## Coverage per input (the QB-quality change is excluded; it already has whole-week tests)
Shares are estimates from the profile means, not measured (no training matrix here). "Rows needed" is 8 ÷ share.

| input | flag | est. share | judged? |
|---|---|---|---|
| WR `qd_x` | listing | ~0.049 | yes, once about 165 or more final-report WR rows have a value |
| TE `qd_x` | listing | ~0.042 | only with about 190 or more final-report TE rows: likely unjudged in most weeks |
| RB `rqdc_x`, `rqdt_x` | listing | ~0.045 | yes, once about 180 or more final-report RB rows have a value |
| WR `qsw_x`, RB `rqswt_x` | swapped QB | ~0.025 | **no, in practice.** Counted by teams: 0.025 × 32 teams = 0.8 expected, under 8. It would need a share of 0.25 or more |
| WR, TE `w15_x`, RB `rw15i_x` | wind 15+ | 0 in the current guard weeks | no: rule 4 (a calm guard week), and wind is unfilled after 2026 Week 4 |

So the listing is the only event this guard really protects. The swapped QB has its base and team counting right, so a midweek build or a 2–4-team week can't false-trip it, but it isn't judged.

## Tests
`tests/test_blend_event_rate.py` has 21 tests and is added to `OFFLINE_TESTS` in `board.yml`. It covers:
- a normal week passes, at every position;
- a flag stuck at 0 trips: WR listing, TE wind, RB listing (both forms), RB wind;
- one event row of 120 is enough (no trip); a flag None on every row is unjudged, not tripped;
- the listing at a realistic 4.5% share: stuck at 0 trips at 180 final-report rows, is unjudged at 150 (6.75 expected);
- the swap reads final-report rows only, and its expected count is share × distinct teams (0.3 × 30 teams trips; 0.3 × 20 teams, or no team field, doesn't);
- a flag missing on the event rows only trips;
- a profile share under 2% never trips;
- a guard week with no event never trips;
- too few rows, or too few events expected, doesn't trip;
- a midweek listing (no final report) isn't judged;
- an export without the event profile, without a column's entry, or without the weekly field passes with a note;
- weeks 1–2 aren't checked;
- the same answer every run;
- `_score` falls back with the plain page line, and keeps the blend on a normal week;
- `event_profile`'s shares on a synthetic matrix, and no entry for a column whose base field the matrix lacks (needs numpy; it skips without it and runs in the numpy job).

Results (after the review fixes):
- `python -m unittest tests.test_blend_event_rate tests.test_blend_live tests.test_blend_derived` with numpy: 166 OK.
- `tests.test_blend_event_rate` with numpy hidden: 21 OK (1 skipped).
- `test_blend_model`, `test_blend_extra_train`, `test_blendrb_rebuild`: 74 OK (12 skipped).
- `python3 scripts/dev/gate.py --no-numpy`: 94 modules, 2712 tests OK (69 skipped).

**Break-it check** (`scripts/dev/mutate.py`): 5 of 5 caught.

| id | mutation | caught by |
|---|---|---|
| E1 | the guard never trips | `test_a_flag_stuck_at_zero_trips` |
| E2 | the check removed from `_score` | `Fallback.test_a_trip_falls_back_to_own_model_with_the_page_line` |
| E3 | the 5% floor dropped | `test_a_rare_profile_never_trips` |
| E4 | the final-report base ignored | `test_listing_read_on_final_reports_only` |
| E5 | a missing profile trips | `test_an_export_without_the_event_profile_passes_with_a_note` |

Review-fix round, 8 of 8 caught:

| id | mutation | caught by |
|---|---|---|
| F1 | one event row still trips (`n_ev <= 1`) | `test_one_event_row_is_enough` |
| F2 | share floor back at 0.05 | `test_a_realistic_listing_share` |
| F3 | expected count back at 5 | `test_a_realistic_listing_share` |
| F4 | team flags counted by rows | `test_a_normal_week_passes` |
| F5 | q_swap without its final-report base | `test_swap_is_read_on_final_reports` |
| F6 | no base field: profile falls back to all rows | `test_event_profile_shares` |
| F7 | the expected-count rule dropped | `test_a_normal_week_passes` |
| F8 | rows with no team counted as a team | `test_swap_counts_teams_not_rows` |

## Left open
- **Inactive until the next export.** No export carries `events` yet, and none was re-exported (out of scope). The weekly training job writes the field on its next export (`guards()` is called by `export` and `add_guards`). Until then every build passes with the log note.
- **The real shares weren't measured.** This machine has no training matrix. The coverage table above uses estimates (mean ÷ typical level).
  - Check the first new export's `guards.inputs.events`, count final-report rows per position-week, and replay 2022–26 weeks for false trips.
- **The swapped QB is unjudged** (see the coverage table). Judging it would need a team-level test (e.g. a team whose listed-out starter has no swap), not a share.
- **Wind is also a clustered event** (by game), but rule 4 already keeps it unjudged; it isn't counted by games.
- **Wind is unjudged today.** The current guard weeks hold wind 15+ at 0, because nflverse stopped filling wind after 2026 Week 4. Even with wind filled, a calm guard week turns its check off (rule 4).
  - A dead forecast that reads the 8 mph default is therefore not caught.
  - A check on `wind_missing`/`wind_src` would be the route.
- **Not covered:** the level scaled ×3 (N1's third case). It is partly covered by `_derived_check`'s event bound when five or more events exist; this guard reads the event count only.
- **Next week's rows aren't judged.** The listing is unread there, so a zero share there is by design.
- **Docs:** CLAUDE.md's "Any doubt falls back" bullet could name the event guard; BACKLOG line ~536 (Guard gap) can be marked built. Both are left to the chief of staff.

## Independent review and the fixes (11 Dec 2026)
No blocker. Each finding and what was done:
- **S1** (the 5% floor left WR and TE `qd_x` and the swap unjudged): EVENT_SHARE_MIN lowered to 0.02, so the expected count decides.
- **S2** (5 expected gives about 0.7% false trips per column-week, and a trip drops the whole position): EVENT_MIN_EXPECTED raised to 8 (about 0.03%).
- **N1** (the swap is report-derived but had no base; it is team-clustered): `EVENT_BASE["q_swap"] = "a_report_final"`. `train_blend.event_profile` reads the same `EVENT_BASE`, so training applies the same base. New `blend_model.EVENT_TEAM = {"q_swap": "team"}`: the expected count reads share × distinct teams among the base rows with a value (the live rows carry `team`). Result: the swap is unjudged in practice; see the coverage table.
- **N2** (no base field: training read all rows, live none): `event_profile` now leaves such a column out and logs it; live passes with "no profile entry".
- **N3** (missing tests): added the one-event-row, flag-None-everywhere, realistic-share, swap-base and team-counting tests, and the no-base-field case of `event_profile`.
- **N6** (the dev exporters' `extra_in_guards` would over-report through `events`): `scripts/dev/blendrb/export_rb.py` and `scripts/dev/blendfix2/export2.py` now search `guards.inputs.cols` only.
- **Note on the brief's realistic case:** "share 0.045, about 150 rows, stuck at 0 → trips" doesn't hold at EVENT_MIN_EXPECTED 8 (6.75 expected). The test trips at 180 rows and checks that 150 is unjudged.
