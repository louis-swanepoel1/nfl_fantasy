# Event-rate guard for the blend's event inputs (BACKLOG plan row 12; blendrb review N1)

Branch `claude/event-rate-guard`, built 11 Dec 2026. No model refit, no export touched.

## The gap
`input_guard`, `column_guard` and `output_guard` don't catch a sparse event input that loses its event: the flag stuck at 0, or missing on the event rows only. With no event rows left, `_derived_check` has nothing to judge (`events_unjudged`, a log line only). WR and TE derived inputs weren't guarded at all, because they aren't influential. Worst case today: a Questionable WR is off by about 0.6 points, TE wind by about 0.4.

## What was built
- **`blend_model.event_inputs(pos)`**: the position's derived inputs whose flag is an event (`DERIVED_X` minus `DERIVED_QUANTITY`), sorted.
- **`blend_model.EVENT_BASE = {"a_rep_qd": "a_report_final"}`**: the listing's share is read only on rows whose team's final report is out.
  - Training rows always read the final report. A live midweek row doesn't have it yet, so a Tuesday or Wednesday build can't trip on "nobody listed".
- **Export side, `train_blend.event_profile(I, keep)`**: over the same 8 guard weeks as the input profile, each event input gets `[share, min_week_share, weeks]`.
  - share: non-zero values among the finite ones, on the base rows.
  - It is written in `train_blend.guards()` next to the input profile, as `guards.inputs.events`, with `guards.inputs.event_fields`. The 5-field `cols` entries are unchanged, so older code still reads newer exports.
- **Live side, `blend_live.event_guard(model, rows, week)`**: runs on this week's rows after `column_guard` in `_score`.
  - A trip takes the same fallback as the other input guards: the position is removed from `models`, own_model serves it, and the page shows `fallback_line([p], "inputs")`.
  - The detail goes to the log as `"<pos> event guard: {...}"`.
  - An export without `events` (every export today) passes, with the note "older export: event rates not judged". A missing column entry or field also passes, listed under `unjudged`.

### The trip rule (all must hold)
1. The week is GUARD_FROM_WEEK (3) or later.
2. EVENT_MIN_ROWS (= GUARD_MIN_ROWS, 20) or more base rows have a finite value.
3. The profile share is EVENT_SHARE_MIN (0.05) or more.
4. Every guard week in the profile had at least one event (min_week_share > 0). A clustered event like wind 15+ has calm weeks, so it isn't judged; for it, a week with no event isn't evidence of a fault.
5. share × rows is EVENT_MIN_EXPECTED (5) or more.
6. This week has **0** event rows.

Columns are walked in sorted order. Nothing depends on set or row order; a test checks that reversed rows give the same answer.

## Constants (`scripts/blend_live.py`)
| name | value |
|---|---|
| EVENT_SHARE_MIN | 0.05 |
| EVENT_MIN_EXPECTED | 5.0 |
| EVENT_MIN_ROWS | GUARD_MIN_ROWS (20) |

## Inputs now covered (the QB-quality change is excluded; it already has whole-week tests)
| position | event inputs |
|---|---|
| WR | `qd_x`, `qsw_x`, `w15_x` |
| TE | `qd_x`, `w15_x` |
| RB | `rqdc_x`, `rqdt_x`, `rqswt_x`, `rw15i_x` |

Whether each one is actually judged depends on its profile share (rule 3 and rule 4).

## Tests
`tests/test_blend_event_rate.py` has 16 tests and is added to `OFFLINE_TESTS` in `board.yml`. It covers:
- a normal week passes, at every position;
- a flag stuck at 0 trips: WR listing, TE wind, WR and RB swap, RB wind;
- a flag missing on the event rows only trips;
- a profile share under 5% never trips;
- a guard week with no event never trips;
- too few rows, or too few events expected, doesn't trip;
- a midweek listing (no final report) isn't judged;
- an export without the event profile, without a column's entry, or without the weekly field passes with a note;
- weeks 1–2 aren't checked;
- the same answer every run;
- `_score` falls back with the plain page line, and keeps the blend on a normal week;
- `event_profile`'s shares on a synthetic matrix (needs numpy; it skips without it and runs in the numpy job).

Results:
- `python -m unittest tests.test_blend_event_rate tests.test_blend_live tests.test_blend_derived`: 161 OK.
- Plus `test_blend_model`, `test_blend_extra_train`, `test_blendrb_rebuild`: 219 OK (12 skipped).
- `python3 scripts/dev/gate.py --no-numpy`: 94 modules, 2707 tests OK (69 skipped).

**Break-it check** (`scripts/dev/mutate.py`): 5 of 5 caught.

| id | mutation | caught by |
|---|---|---|
| E1 | the guard never trips | `test_a_flag_stuck_at_zero_trips` |
| E2 | the check removed from `_score` | `Fallback.test_a_trip_falls_back_to_own_model_with_the_page_line` |
| E3 | the 5% floor dropped | `test_a_rare_profile_never_trips` |
| E4 | the final-report base ignored | `test_listing_read_on_final_reports_only` |
| E5 | a missing profile trips | `test_an_export_without_the_event_profile_passes_with_a_note` |

## Left open
- **Inactive until the next export.** No export carries `events` yet, and none was re-exported (out of scope). The weekly training job writes the field on its next export (`guards()` is called by `export` and `add_guards`). Until then every build passes with the log note.
- **The real shares weren't measured.** This machine has no training matrix. From the profile means (mean ÷ typical level) the listing is about 4–5% of rows. TE `qd_x` may fall under the 5% floor and stay unjudged; WR `qd_x` and RB `rqdc_x` are near it.
  - Check the first new export's `guards.inputs.events` and replay 2022–26 weeks for false trips.
  - If the listing sits just under 5%, consider a lower floor together with EVENT_MIN_EXPECTED.
- **Wind is unjudged today.** The current guard weeks hold wind 15+ at 0, because nflverse stopped filling wind after 2026 Week 4. Even with wind filled, a calm guard week turns its check off (rule 4).
  - A dead forecast that reads the 8 mph default is therefore not caught.
  - A check on `wind_missing`/`wind_src` would be the route.
- **Not covered:** the level scaled ×3 (N1's third case). It is partly covered by `_derived_check`'s event bound when five or more events exist; this guard reads the event count only.
- **Next week's rows aren't judged.** The listing is unread there, so a zero share there is by design.
- **Docs:** CLAUDE.md's "Any doubt falls back" bullet could name the event guard; BACKLOG line ~536 (Guard gap) can be marked built. Both are left to the chief of staff.
