# On-time builds (29 Dec 2026)

Owner, option card 29 Dec 2026: "Start builds on time ourselves (Recommended)". A free outside timer
(cron-job.org) calls GitHub's workflow dispatch API at each regular build time; GitHub's own late cron for a slot
already built builds nothing. Measured before: GitHub started 33 of the last 35 regular ':10' builds over an hour
late (median 5 h 13 min; `scripts/dev/build_lag.py`).

Branch `claude/on-time-builds`. Pre-registered in `reports/registry/on_time_builds.jsonl` (commit 3a7e3eb9, before
any work). Plan, t1-board, t2-train-docs, t3-check and this PM review ran on Opus because the Fable call failed
(owner 26 Dec 2026: "Carry on on Opus (Recommended)").

## Result: miss size and pick-right

- **Miss size (MAE vs actual fantasy points): unchanged**, pooled and in every season 2021-2026 (2026 one season
  among them). **Pick-right on close pairs: unchanged.** Proved by identity, not scored: the diff against
  origin/main touches only the two workflows, the new `scripts/slot_gate.py`, tests, `docs/timer_setup.md`,
  `CLAUDE.md` and `reports/`. No file the board build reads changes; `build_due.py`, `ci_gate.py` and their tests
  are unchanged; `build_due.crons` and `regular_prefix` ('10 ') read the same on main and the branch, and
  `build_due.build_due` gave 0 differences over 112 times x others on/off (checker).
- **Primary `on_time_builds`: protocol.verdict on the all-zero paired comparison** (2021-2026 each gain 0, se 0,
  subset 0, sound reason "identity"): adopt True, path `sound`, verdict `adopt`, expected_realised 0.0;
  `protocol.season_check` [] (no season blocks). Nothing refits, so no seeds.

## Bars (all pass)

- S1: board.yml's `slot` accepts exactly the 5 regular crons (`build_due.crons` + `regular_prefix`);
  train_blend.yml's exactly its 2 crons; an unknown slot, or a slot dispatch that also sets another input, exits 1
  at the slot job, before any build or training.
- S2: a slot dispatch builds like the slot's schedule run: gate skipped, FAST_BUILD '0', OTHER_TEAMS_BUDGET 600
  only for '10 4 * * *' and '10 16 * * 3' (owner first, 30 Nov, unchanged), no live-tests; ledger steps untouched.
- S3: dedupe (`slot_gate.decide`): a run for slot C skips when another main run for C created at or after C's
  latest firing (2 min tolerance) counts as a build (`ci_gate.build_start`; training: train job success or
  running); builds when none, failed or cancelled, another slot, before the firing, or the API is unreadable
  (fail-open). 16 extra checker cases and 5 training cases behave as stated.
- S4: 9 of 9 mutations caught (dedupe job removed, build/train no longer needing it, decide always builds,
  train_done never counts, budget without inputs.slot, live-tests on a slot run, unknown slot accepted).
- S5: no token value in the diff, history or tree; the doc carries only `Bearer <token>`.
- S6: `docs/timer_setup.md` (URLs, POST, 4 headers, a body per slot, UTC and SAST, token settings, how to check,
  failure table); CLAUDE.md Build > Schedule one sentence; replaced wording in
  `reports/archive/2026-12-29-claude-on-time-builds.md`.

## Every variant (diagnostics, reported only, never adoptable)

- `on_time_builds_double_count`: 19 full builds for 19 firings (1.00) over Sun 27 Dec 2026 - Sat 2 Jan 2027,
  timer on time and GitHub 5 h 13 min late (expected 1). Also 1 per firing with a timer retry, no timer, and
  GitHub 1 min late. Training: December's 10 firings each trained once.
- `on_time_builds_lag_dispatch`: not yet measurable (the owner's timer isn't live).

## Behaviour to know

- A Tuesday training dispatch whose preflight stops ("nothing to fit yet") counts as done, so that day's late cron
  trains nothing; Wednesday's catch-up slot covers it (the late cron used to run about 5 h later, when data was
  more likely out).
- The slot job runs on every schedule run (about 1 free minute each; the repo is public) and the build waits for
  it, a few seconds to a minute added to team-news builds.
- A dispatch pending in the pages-main queue can be replaced by a newer pending run (GitHub keeps one pending per
  concurrency group); GitHub's late cron then builds, so the site is at worst as late as before.
- The 29 Dec option card is not yet a line in `reports/owner_decisions.jsonl` (only "Yes, count it" is).

## Owner's next step

Make the token and the seven cron-job.org jobs (`docs/timer_setup.md`), after this merges to main.
